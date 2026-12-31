"""Reference-only controls for source-authoring empty-decision threading.

No native compiler, generated executable or native memory fixture is invoked.
"""
from __future__ import annotations

import ast
from copy import deepcopy
from pathlib import Path
import unittest

from hepta.hia_agent_assembly import assemble_program, render_assembly
from hepta.hia_program import execute_program, verify_program, HIAProgramRejected
from hepta.hia_program_runtime import HIAProgramTrap, _Machine, _Owner, _View
from tools.generate_hia_selfhost import Builder, compact_authoring_cfg, function_names
from tools.hia_authoring_cfg import thread_authoring_branches

ROOT = Path(__file__).resolve().parents[1]


def authored(source):
    nodes = ast.parse(source).body
    names = {node.name: "f" + str(i) for i, node in enumerate(nodes)}
    signatures = {node.name: ([p.annotation.id for p in node.args.args],
                              node.returns.id) for node in nodes}
    functions = []
    for node in nodes:
        builder = Builder(node, names, signatures)
        builder.statements(node.body)
        functions.append({"name": names[node.name],
                          "params": [builder.param(p) for p in builder.params],
                          "returns": [builder.returns],
                          "effects": ["read", "write", "trap"],
                          "entry": "b0", "blocks": builder.blocks})
    return compact_authoring_cfg({"schema": "hepta.hia.program.v8",
                                  "module": "decision_controls",
                                  "functions": functions})


def observe_buffers(document, source, output, workspace=b"", entry="f0"):
    checked = verify_program(document)
    machine = _Machine(checked, 2_000_000, 16 << 20, None, 256)
    roots = [_Owner(-1, bytearray(source)), _Owner(-2, bytearray(output)),
             _Owner(-3, bytearray(workspace))]
    function = next(f for f in checked.as_dict()["functions"] if f["name"] == entry)
    values = [_View(roots[0], False), _View(roots[1], True), _View(roots[2], True)]
    if len(function["params"]) == 2:
        values = [values[0], values[2]]
    try:
        returned = machine.invoke(function, values)
        status = ("returned", returned)
    except HIAProgramTrap as error:
        status = ("trap", error.code)
    return status, bytes(roots[0].data), bytes(roots[1].data), bytes(roots[2].data)


def operations(document):
    return [(function["name"], block["id"], deepcopy(block["ops"]))
            for function in document["functions"] for block in function["blocks"]
            if block["ops"]]


PARALLEL = '''hia-asm.v1 hepta.hia.program.v8 parallel
fn f0(c:bool,x:u64,y:u64) -> (u64) effects() entry(start)
block start(c:bool,x:u64,y:u64)
  branch c decision(c,y,x) decision(c,x,y)
block decision(flag:bool,a:u64,b:u64)
  branch flag yes(a,b) no(a,b)
block yes(left:u64,right:u64)
  hundred:u64 = const() {"value":100}
  product:u64 = int.mul.wrap(left,hundred)
  total:u64 = int.add.wrap(product,right)
  ret(total)
block no(first:u64,second:u64)
  hundred_no:u64 = const() {"value":100}
  product_no:u64 = int.mul.wrap(first,hundred_no)
  total_no:u64 = int.add.wrap(product_no,second)
  ret(total_no)
end
'''


class AuthoringBranchThreadingTests(unittest.TestCase):
    def test_parallel_arguments_and_both_incoming_edges(self):
        original = assemble_program(PARALLEL).as_dict()
        frozen = deepcopy(original)
        candidate = thread_authoring_branches(original)
        self.assertEqual(original, frozen)
        self.assertEqual(len(candidate["functions"][0]["blocks"]), 3)
        self.assertEqual(operations(original), operations(candidate))
        for condition in (False, True):
            for x, y in ((17, 73), (0, 0), ((1 << 64) - 1, 9)):
                a, b = (y, x) if condition else (x, y)
                expected = (a * 100 + b) & ((1 << 64) - 1)
                for document in (original, candidate):
                    self.assertEqual(execute_program(document, "f0", [condition, x, y])["values"],
                                     [expected])

    def test_unknown_incoming_condition_is_not_guessed(self):
        source = PARALLEL.replace("c:bool,x:u64", "c:bool,d:bool,x:u64")
        source = source.replace("decision(c,y,x)", "decision(d,y,x)")
        original = assemble_program(source).as_dict()
        self.assertEqual(thread_authoring_branches(original), original)

    def test_entry_self_loop_and_infinite_control_cycle_are_preserved(self):
        source = '''hia-asm.v1 hepta.hia.program.v8 loop
fn f0(c:bool,x:u64) -> (u64) effects() entry(start)
block start(c:bool,x:u64)
  jump decision(c,x)
block decision(flag:bool,value:u64)
  branch flag decision(flag,value) finish(value)
block finish(result:u64)
  ret(result)
end
'''
        original = assemble_program(source).as_dict()
        self.assertEqual(thread_authoring_branches(original), original)
        from hepta.hia_program_runtime import HIAProgramBudgetExceeded
        with self.assertRaises(HIAProgramBudgetExceeded):
            execute_program(original, "f0", [True, 11], max_steps=20)
        self.assertEqual(execute_program(original, "f0", [False, 11])["values"], [11])

    def test_operation_blocks_are_not_discarded_as_unreachable(self):
        source = '''hia-asm.v1 hepta.hia.program.v8 reachability
fn f0(c:bool) -> (u64) effects() entry(start)
block start(c:bool)
  branch c decision(c) success()
block decision(flag:bool)
  branch flag success() impossible()
block success()
  good:u64 = const() {"value":1}
  ret(good)
block impossible()
  bad:u64 = const() {"value":2}
  ret(bad)
end
'''
        original = assemble_program(source).as_dict()
        self.assertEqual(thread_authoring_branches(original), original)

    def test_invalid_input_cannot_be_repaired_by_the_transform(self):
        original = assemble_program(PARALLEL).as_dict()
        original["functions"][0]["blocks"][1]["term"]["cond"] = "a"
        with self.assertRaises(HIAProgramRejected):
            thread_authoring_branches(original)

    def test_short_circuit_calls_and_ordered_partial_writes(self):
        original = authored('''def entry(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    if length(s) > 0 and byte(s, 0) != 0 and hit(o, 1) > 0:
        store(o, 1, 11)
    else:
        store(o, 1, 22)
    if length(s) == 0 or byte(s, 0) == 0 or hit(o, 2) > 1:
        store(o, 2, 33)
    return byte(o, 0)
def hit(o:mutbuf,tag:u64) -> u64:
    before = byte(o, 0)
    store(o, 0, before * 10 + tag)
    return tag
''')
        candidate = thread_authoring_branches(original)
        self.assertLess(sum(len(f["blocks"]) for f in candidate["functions"]),
                        sum(len(f["blocks"]) for f in original["functions"]))
        self.assertEqual(operations(original), operations(candidate))
        for source in (b"", b"\x00", b"\x01", b"\xff"):
            for capacity in range(4):
                expected = observe_buffers(original, source, bytes(capacity))
                self.assertEqual(observe_buffers(candidate, source, bytes(capacity)), expected)
                if capacity == 3:
                    trace = 12 if source and source[0] else 0
                    self.assertEqual(expected[0], ("returned", [trace]))
                    self.assertEqual(expected[2], bytes((trace, 11 if trace else 22, 33)))
                else:
                    self.assertEqual(expected[0], ("trap", "bounds"))

    def test_loop_condition_laziness_and_parallel_loop_values(self):
        original = authored('''def entry(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    a = 17
    b = 73
    n = 0
    while n < length(s) and byte(s, n) != 0:
        old = a
        a = b
        b = old
        store(o, 0, a)
        store(o, 1, b)
        n = n + 1
    return a * 256 + b
''')
        candidate = thread_authoring_branches(original)
        self.assertEqual(operations(original), operations(candidate))
        for source in (b"", b"\x00", b"\x01", b"\x01\x01", b"\x01\x00\xff",
                       b"\xff\xff\xff"):
            n = next((i for i, value in enumerate(source) if value == 0), len(source))
            a, b = (73, 17) if n % 2 else (17, 73)
            for capacity in range(3):
                expected = observe_buffers(original, source, bytes([201] * capacity))
                self.assertEqual(observe_buffers(candidate, source, bytes([201] * capacity)), expected)
                if not n or capacity == 2:
                    self.assertEqual(expected[0], ("returned", [a * 256 + b]))

    def test_short_circuit_retains_checked_shift_refusal(self):
        for condition in ("x < 64 and (1 << x) == 2", "x >= 64 or (1 << x) == 2"):
            original = authored('''def entry(x:u64) -> u64:
    if CONDITION:
        return x
    else:
        return 1 << x
'''.replace("CONDITION", condition))
            candidate = thread_authoring_branches(original)
            for x in (*range(71), (1 << 64) - 1):
                results = []
                for document in (original, candidate):
                    try:
                        result = execute_program(document, "f0", [x])
                        results.append(("returned", result["values"]))
                    except HIAProgramTrap as error:
                        results.append(("trap", error.code))
                self.assertEqual(*results)
                if condition.startswith("x >=") and x >= 64:
                    self.assertEqual(results[0], ("returned", [x]))

    def test_current_compiler_preserves_operations_and_releases_block_capacity(self):
        original = assemble_program((ROOT / "examples/hia_bootstrap/selfhost.hepta").read_bytes()).as_dict()
        frozen = deepcopy(original)
        candidate = thread_authoring_branches(original)
        before = sum(len(f["blocks"]) for f in original["functions"])
        after = sum(len(f["blocks"]) for f in candidate["functions"])
        self.assertEqual(original, frozen)
        self.assertGreaterEqual(before - after, 63)
        self.assertEqual(operations(original), operations(candidate))
        self.assertEqual(candidate, thread_authoring_branches(candidate))
        self.assertEqual(assemble_program(render_assembly(candidate)).as_dict(), candidate)
        for old, new in zip(original["functions"], candidate["functions"], strict=True):
            self.assertEqual({k: v for k, v in old.items() if k != "blocks"},
                             {k: v for k, v in new.items() if k != "blocks"})

    def test_actual_export_validation_closure_matches_full_workspace_effects(self):
        original = assemble_program((ROOT / "examples/hia_bootstrap/selfhost.hepta").read_bytes()).as_dict()
        candidate = thread_authoring_branches(original)
        entry = function_names()["validate_exports"]

        def hash_name(value):
            result = 5381
            for byte in value:
                result = ((result * 33) ^ byte) & 0xffffffff
            return result

        source = b"firstsecondunknown"
        cases = []
        for exported, parameter, returned, count in (
                ((0, 5), 1, 1, 1), ((5, 6), 4, 3, 1),
                ((0, 5), 16, 1, 1), ((0, 5), 7, 1, 1),
                ((0, 5), 1, 7, 1), ((0, 5), 1, 1, 2),
                ((11, 7), 1, 1, 1)):
            workspace = bytearray(1 << 20)

            def put(at, value):
                workspace[at:at + 8] = value.to_bytes(8, "little")

            put(64, 2)
            put(640, 1)
            put(648, 1)
            for number, (start, length) in enumerate(((0, 5), (5, 6))):
                base = 4096 + number * 320
                for offset, value in ((24, 1), (32, returned), (48, parameter),
                                      (184, count), (240, start), (248, length),
                                      (256, hash_name(source[start:start + length]))):
                    put(base + offset, value)
            start, length = exported
            for offset, value in ((0, start), (8, length),
                                  (16, hash_name(source[start:start + length])), (24, 127)):
                put(1010448 + offset, value)
            cases.append(bytes(workspace))
        for workspace in cases:
            expected = observe_buffers(original, source, b"", workspace, entry)
            self.assertEqual(observe_buffers(candidate, source, b"", workspace, entry), expected)
            self.assertEqual(expected[0][0], "returned")
        self.assertEqual(int.from_bytes(observe_buffers(candidate, source, b"", cases[0], entry)[3][40:48],
                                        "little"), 0)
        for workspace in cases[2:]:
            self.assertEqual(int.from_bytes(observe_buffers(candidate, source, b"", workspace, entry)[3][40:48],
                                            "little"), 68)



# Complete fixed57 oracle; test history is not a second production implementation.
from hashlib import sha256 as _cfg_sha256
from tools.generate_hia_selfhost import TYPES as _CFG_TYPES
from tests.test_hia_program import b as _b, f as _f, jump as _jump, ret as _ret
from tests.test_hia_program import branch as _branch, c as _const
_COMPACT_REFERENCE_SOURCE = "def compact_authoring_cfg(document):\n    \"\"\"Compose parameter-only forwarding edges in the authoring output.\n\n    This is not an optimization of programs supplied to the native compiler.\n    Both documents pass the ordinary Core verifier. Entry parameters, resource\n    parameters, operations, branch conditions and empty forwarding cycles are\n    retained. Unobserved scalar-only edge parameters are pruned by a backwards\n    fixed point; parallel arguments are substituted simultaneously, never as\n    sequential assignments. VM step counts are not an equivalence claim.\n    \"\"\"\n    from copy import deepcopy\n    from hepta.hia_program import verify_program\n    verify_program(document)\n    result = deepcopy(document)\n    for function in result['functions']:\n        def edges(block):\n            term = block['term']\n            return ([term] if term['op'] == 'jump' else\n                    [term['then'], term['else']] if term['op'] == 'branch' else [])\n\n        blocks = {b['id']: b for b in function['blocks']}\n        # Operations are NOT dead-code eliminated: every argument of every\n        # operation is a root, including checked/trapping and effectful ops.\n        # Keep ALL resource and entry parameters, even if syntactically unused.\n        scalar = set(TYPES) - {'readbuf', 'mutbuf', 'buffer', 'chain'}\n        live = set()\n        for block in function['blocks']:\n            used = {arg for op in block['ops'] for arg in op['args']}\n            term = block['term']\n            used.update(term['values'] if term['op'] == 'ret' else\n                        [term['cond']] if term['op'] == 'branch' else [])\n            for param in block['params']:\n                typ = param['type']\n                if (block['id'] == function['entry'] or not isinstance(typ, str)\n                        or typ not in scalar or param['name'] in used):\n                    live.add((block['id'], param['name']))\n        while True:\n            previous = set(live)\n            for block in function['blocks']:\n                params = {p['name'] for p in block['params']}\n                for edge in edges(block):\n                    for actual, formal in zip(edge['args'], blocks[edge['target']]['params'], strict=True):\n                        if (edge['target'], formal['name']) in live and actual in params:\n                            live.add((block['id'], actual))\n            if live == previous:\n                break\n        keep = {b['id']: [i for i, p in enumerate(b['params']) if (b['id'], p['name']) in live]\n                for b in function['blocks']}\n        for block in function['blocks']:\n            for edge in edges(block):\n                edge['args'] = [edge['args'][i] for i in keep[edge['target']]]\n            block['params'] = [block['params'][i] for i in keep[block['id']]]\n        while True:\n            candidates = {block['id']: block for block in function['blocks']\n                if block['id'] != function['entry'] and not block['ops']\n                and block['term']['op'] == 'jump'\n                and block['term']['target'] != block['id']\n                and set(block['term']['args']) <= {p['name'] for p in block['params']}}\n            selected = None\n            for name, block in candidates.items():\n                seen = {name}\n                target = block['term']['target']\n                while target in candidates and target not in seen:\n                    seen.add(target)\n                    target = candidates[target]['term']['target']\n                if target not in seen:\n                    selected = block\n                    break\n            if selected is None:\n                break\n            names = [p['name'] for p in selected['params']]\n            for block in function['blocks']:\n                for edge in edges(block):\n                    if edge['target'] == selected['id']:\n                        actual = dict(zip(names, edge['args'], strict=True))\n                        edge['args'] = [actual[name] for name in selected['term']['args']]\n                        edge['target'] = selected['term']['target']\n            function['blocks'] = [b for b in function['blocks'] if b is not selected]\n    verify_program(result)\n    return result\n\n"
if _cfg_sha256(_COMPACT_REFERENCE_SOURCE.encode()).hexdigest() != "f5ede999ce9a0db6ab188249128c7dcd639fd6086d72995792213050bd6d2d20":
    raise AssertionError("fixed57 compaction oracle changed")
_cfg_reference_namespace = {"TYPES": _CFG_TYPES}
exec(compile(_COMPACT_REFERENCE_SOURCE, "<fixed57-compact-authoring-cfg>", "exec"),
     _cfg_reference_namespace)
_compact_reference = _cfg_reference_namespace["compact_authoring_cfg"]

def _cfg_document(function):
    return {"schema": "hepta.hia.program.v8", "module": "compact_index_controls",
            "functions": [function]}

def _cfg_chain(count, order="forward"):
    params = [("x", "u64"), ("y", "u64")]
    entry = _b("entry", params, [], _jump("hop0" if count else "finish", "y", "x"))
    chain = []
    for index in range(count):
        names = ("x" + str(index), "y" + str(index))
        target = "hop" + str(index + 1) if index + 1 < count else "finish"
        chain.append(_b("hop" + str(index), [(names[0], "u64"), (names[1], "u64")],
                        [], _jump(target, names[1], names[0])))
    if order == "reverse":
        chain.reverse()
    elif order == "rotated":
        chain = chain[len(chain) // 2:] + chain[:len(chain) // 2]
    finish = _b("finish", [("left", "u64"), ("right", "u64")], [], _ret("left", "right"))
    return _cfg_document(_f("run", params, ["u64", "u64"], [], [entry, *chain, finish]))


class AuthoringCompactionIndexTests(unittest.TestCase):
    def assert_reference(self, original):
        import json
        frozen = deepcopy(original)
        expected = _compact_reference(original)
        self.assertEqual(original, frozen)
        candidate = compact_authoring_cfg(original)
        self.assertEqual(original, frozen)
        self.assertEqual(candidate, expected)
        wire = lambda x: json.dumps(x, sort_keys=True, separators=(",", ":"), allow_nan=False)
        self.assertEqual(wire(candidate).encode(), wire(expected).encode())
        self.assertEqual(verify_program(candidate).canonical_bytes,
                         verify_program(expected).canonical_bytes)
        return candidate

    def test_long_chains_and_all_original_block_orders_match_exactly(self):
        for count in (0, 1, 2, 8, 64):
            for order in ("forward", "reverse", "rotated"):
                with self.subTest(count=count, order=order):
                    candidate = self.assert_reference(_cfg_chain(count, order))
                    self.assertEqual([x["id"] for x in candidate["functions"][0]["blocks"]],
                                     ["entry", "finish"])
        self.assert_reference(_cfg_chain(1100))

    def test_parallel_arguments_and_both_incoming_branch_arms(self):
        source = _cfg_chain(3)
        fn = source["functions"][0]
        fn["params"].insert(0, {"name": "condition", "type": "bool"})
        fn["blocks"][0]["params"].insert(0, {"name": "condition", "type": "bool"})
        fn["blocks"][0]["term"] = _branch("condition", ("hop0", "x", "y"),
                                                       ("hop0", "y", "x"))
        candidate = self.assert_reference(source)
        for condition in (False, True):
            for args in ((17, 73), (0, (1 << 64) - 1)):
                self.assertEqual(execute_program(candidate, "run", [condition, *args])["values"],
                                 execute_program(source, "run", [condition, *args])["values"])

    def test_candidate_cycle_and_its_feeder_are_retained(self):
        p = [("condition", "bool"), ("value", "u64")]
        source = _cfg_document(_f("run", p, ["u64"], [], [
            _b("entry", p, [], _branch("condition", ("feeder", "value"), ("finish", "value"))),
            _b("feeder", [("feed", "u64")], [], _jump("first", "feed")),
            _b("first", [("one", "u64")], [], _jump("second", "one")),
            _b("second", [("two", "u64")], [], _jump("first", "two")),
            _b("finish", [("answer", "u64")], [], _ret("answer")),
        ]))
        candidate = self.assert_reference(source)
        self.assertEqual([x["id"] for x in candidate["functions"][0]["blocks"]],
                         ["entry", "feeder", "first", "second", "finish"])


    def test_chain_to_retained_self_loop_is_removed(self):
        p = [("condition", "bool"), ("value", "u64")]
        source = _cfg_document(_f("run", p, ["u64"], [], [
            _b("entry", p, [], _branch("condition", ("relay", "value"), ("finish", "value"))),
            _b("relay", [("middle", "u64")], [], _jump("loop", "middle")),
            _b("loop", [("loop_value", "u64")], [], _jump("loop", "loop_value")),
            _b("finish", [("answer", "u64")], [], _ret("answer")),
        ]))
        candidate = self.assert_reference(source)
        self.assertEqual([x["id"] for x in candidate["functions"][0]["blocks"]],
                         ["entry", "loop", "finish"])

    def test_shared_branch_edge_dictionary_is_rewritten_once(self):
        source = _cfg_chain(2)
        fn = source["functions"][0]
        fn["params"].insert(0, {"name": "condition", "type": "bool"})
        fn["blocks"][0]["params"].insert(0, {"name": "condition", "type": "bool"})
        edge = {"target": "hop0", "args": ["y", "x"]}
        fn["blocks"][0]["term"] = {"op": "branch", "cond": "condition",
                                   "then": edge, "else": edge}
        self.assert_reference(source)
        self.assertIs(fn["blocks"][0]["term"]["then"], fn["blocks"][0]["term"]["else"])

    def test_shared_terminator_keeps_all_live_owners_in_the_index(self):
        p = [("condition", "bool")]
        source = _cfg_document(_f("run", p, ["u64"], [], [
            _b("entry", p, [], _branch("condition", ("discard",), ("keep",))),
            _b("discard", [], [], _jump("middle")),
            _b("middle", [], [], _jump("finish")),
            _b("keep", [], [_const("unobserved", "u64", 4)], _jump("middle")),
            _b("finish", [], [_const("answer", "u64", 9)], _ret("answer")),
        ]))
        fn = source["functions"][0]
        fn["blocks"][3]["term"] = fn["blocks"][1]["term"]
        candidate = self.assert_reference(source)
        self.assertEqual([x["id"] for x in candidate["functions"][0]["blocks"]],
                         ["entry", "keep", "finish"])


    def test_scalar_liveness_fixed_point_and_entry_parameters_are_unchanged(self):
        source = _cfg_chain(8)
        fn = source["functions"][0]
        fn["returns"] = ["u64"]
        fn["blocks"][-1]["term"] = _ret("left")
        candidate = self.assert_reference(source)
        self.assertEqual(candidate["functions"][0]["params"], fn["params"])

    def test_returned_loan_contract_and_resource_parameters_are_preserved(self):
        source = assemble_program("""hia-asm.v1 hepta.hia.program.v8 compact_loan
fn f0(input:readbuf) -> (readbuf) effects() entry(start) return_loans(["input"])
block start(input:readbuf)
  jump relay(input)
block relay(middle:readbuf)
  jump finish(middle)
block finish(result:readbuf)
  ret(result)
end
""").as_dict()
        candidate = self.assert_reference(source)
        self.assertEqual(candidate["functions"][0]["return_loans"], ["input"])
        self.assertEqual(candidate["functions"][0]["blocks"][1]["params"],
                         [{"name": "result", "type": "readbuf"}])

    def test_invalid_edges_ssa_and_entry_backedge_still_fail_before_transform(self):
        for mutation in ("unknown-value", "arity", "duplicate-value", "entry-backedge"):
            source = _cfg_chain(2)
            fn = source["functions"][0]
            if mutation == "unknown-value":
                fn["blocks"][0]["term"]["args"][0] = "absent"
            elif mutation == "arity":
                fn["blocks"][0]["term"]["args"].pop()
            elif mutation == "duplicate-value":
                fn["blocks"][1]["params"][0]["name"] = "x"
            else:
                fn["blocks"][1]["term"] = _jump("entry", "x0", "y0")
            frozen = deepcopy(source)
            codes = []
            for transform in (_compact_reference, compact_authoring_cfg):
                with self.assertRaises(HIAProgramRejected) as raised:
                    transform(source)
                codes.append(raised.exception.code)
                self.assertEqual(source, frozen)
            self.assertEqual(codes[0], codes[1])


# Liveness controls use the complete immutable fixed57 function oracle above.
# The candidate changes only its first fixed-point loop; no timing assertion or
# native/compiler execution is part of these reference-only cases.
def _cfg_liveness_chain(count, order="forward"):
    source = _cfg_chain(count, order)
    function = source["functions"][0]
    function["returns"] = ["u64"]
    function["blocks"][-1]["term"] = _ret("left")
    for block in function["blocks"][1:]:
        # Retain the block independently of the forwarding transform, so the
        # exact live parameter and edge-argument inventories remain observable.
        block["ops"].append(_const("marker_" + block["id"], "u64", 1))
    return source


def _cfg_liveness_cycle(observe_value=False):
    params = [("condition", "bool"), ("x", "u64"), ("y", "u64")]
    first_ops = [_const("marker_first", "u64", 1)]
    if observe_value:
        first_ops.append({"op": "int.add.wrap", "args": ["first_x", "marker_first"],
                          "out": [{"name": "unused_sum", "type": "u64"}], "attrs": {}})
    return _cfg_document(_f("run", params, ["u64"], [], [
        _b("entry", params, [], _jump("first", "condition", "x", "y")),
        _b("first", [("first_flag", "bool"), ("first_x", "u64"), ("first_y", "u64")],
           first_ops, _branch("first_flag", ("second", "first_flag", "first_x", "first_y"),
                             ("finish",))),
        _b("second", [("second_flag", "bool"), ("second_x", "u64"), ("second_y", "u64")],
           [_const("marker_second", "u64", 2)],
           _branch("second_flag", ("first", "second_flag", "second_y", "second_x"),
                                 ("finish",))),
        _b("finish", [], [_const("cycle_answer", "u64", 9)], _ret("cycle_answer")),
    ]))


class AuthoringLivenessWorklistTests(unittest.TestCase):
    assert_reference = AuthoringCompactionIndexTests.assert_reference

    def test_reverse_dependency_chains_keep_the_exact_original_parameter_order(self):
        for count in (0, 1, 8, 64):
            for order in ("forward", "reverse", "rotated"):
                with self.subTest(count=count, order=order):
                    source = _cfg_liveness_chain(count, order)
                    candidate = self.assert_reference(source)
                    blocks = candidate["functions"][0]["blocks"]
                    self.assertEqual([block["id"] for block in blocks],
                                     [block["id"] for block in source["functions"][0]["blocks"]])
                    self.assertEqual([p["name"] for p in blocks[0]["params"]], ["x", "y"])
                    self.assertTrue(all(len(block["params"]) == 1 for block in blocks[1:]))
                    self.assertEqual([p["name"] for p in blocks[-1]["params"]], ["left"])
                    self.assertEqual(operations(candidate), operations(source))
                    for arguments in ([17, 73], [0, (1 << 64) - 1]):
                        self.assertEqual(execute_program(candidate, "run", arguments)["values"],
                                         execute_program(source, "run", arguments)["values"])

    def test_both_branch_edges_duplicate_actuals_and_parallel_formals(self):
        params = [("condition", "bool"), ("x", "u64"), ("y", "u64"), ("unused", "u64")]
        for returned in ("join_a", "join_b"):
            source = _cfg_document(_f("run", params, ["u64"], [], [
                _b("entry", params, [],
                   _branch("condition", ("left", "x", "y", "unused"),
                                        ("right", "x", "y", "unused"))),
                _b("left", [("left_a", "u64"), ("left_b", "u64"), ("left_unused", "u64")],
                   [_const("marker_left", "u64", 1)],
                   _jump("join", "left_a", "left_a", "left_unused")),
                _b("right", [("right_a", "u64"), ("right_b", "u64"), ("right_unused", "u64")],
                   [_const("marker_right", "u64", 1)],
                   _jump("join", "right_b", "right_a", "right_unused")),
                _b("join", [("join_a", "u64"), ("join_b", "u64"), ("join_unused", "u64")],
                   [], _ret(returned)),
            ]))
            candidate = self.assert_reference(source)
            blocks = {block["id"]: block for block in candidate["functions"][0]["blocks"]}
            self.assertEqual([p["name"] for p in blocks["left"]["params"]], ["left_a"])
            self.assertEqual([p["name"] for p in blocks["right"]["params"]],
                             ["right_b" if returned == "join_a" else "right_a"])
            self.assertEqual([p["name"] for p in blocks["join"]["params"]], [returned])
            for condition in (False, True):
                arguments = [condition, 17, 73, 99]
                self.assertEqual(execute_program(candidate, "run", arguments)["values"],
                                 execute_program(source, "run", arguments)["values"])

    def test_unrooted_scalar_cycle_is_pruned_without_deleting_blocks_or_branch_roots(self):
        source = _cfg_liveness_cycle()
        candidate = self.assert_reference(source)
        blocks = {block["id"]: block for block in candidate["functions"][0]["blocks"]}
        self.assertEqual(list(blocks), ["entry", "first", "second", "finish"])
        self.assertEqual([p["name"] for p in blocks["first"]["params"]], ["first_flag"])
        self.assertEqual([p["name"] for p in blocks["second"]["params"]], ["second_flag"])
        self.assertEqual(operations(candidate), operations(source))
        self.assertEqual(execute_program(candidate, "run", [False, 17, 73])["values"],
                         execute_program(source, "run", [False, 17, 73])["values"])

    def test_one_operation_root_reaches_every_parameter_in_a_permuted_cycle(self):
        source = _cfg_liveness_cycle(observe_value=True)
        candidate = self.assert_reference(source)
        self.assertEqual([block["params"] for block in candidate["functions"][0]["blocks"]],
                         [block["params"] for block in source["functions"][0]["blocks"]])
        self.assertEqual(operations(candidate), operations(source))

    def test_operation_result_actual_does_not_keep_an_unrelated_source_parameter(self):
        source = _cfg_document(_f("run", [("entry_unused", "u64")], ["u64"], [], [
            _b("entry", [("entry_unused", "u64")], [], _jump("produce", "entry_unused")),
            _b("produce", [("discard", "u64")], [_const("literal", "u64", 17)],
               _jump("finish", "literal")),
            _b("finish", [("answer", "u64")], [], _ret("answer")),
        ]))
        candidate = self.assert_reference(source)
        blocks = {block["id"]: block for block in candidate["functions"][0]["blocks"]}
        self.assertEqual(blocks["produce"]["params"], [])
        self.assertEqual([p["name"] for p in blocks["entry"]["params"]], ["entry_unused"])
        self.assertEqual([p["name"] for p in blocks["finish"]["params"]], ["answer"])
        self.assertEqual(execute_program(candidate, "run", [99])["values"], [17])

    def test_unused_external_resource_parameters_remain_while_scalar_parameters_drop(self):
        source = assemble_program("""hia-asm.v1 hepta.hia.program.v8 unused_resource_roots
fn f0(input:readbuf,output:mutbuf,dead:u64) -> () effects() entry(start)
block start(input:readbuf,output:mutbuf,dead:u64)
  jump middle(input,output,dead)
block middle(middle_input:readbuf,middle_output:mutbuf,middle_dead:u64)
  marker:u64 = const() {"value":1}
  ret()
end
""").as_dict()
        candidate = self.assert_reference(source)
        middle = candidate["functions"][0]["blocks"][1]
        self.assertEqual([p["name"] for p in middle["params"]], ["middle_input", "middle_output"])
        self.assertEqual(candidate["functions"][0]["params"], source["functions"][0]["params"])
        self.assertEqual(operations(candidate), operations(source))

    def test_unused_checked_result_keeps_all_trapping_arguments_and_first_trap(self):
        source = assemble_program("""hia-asm.v1 hepta.hia.program.v8 unused_checked_root
fn f0(value:u64,count:u64,dead:u64) -> (u64) effects(trap) entry(start)
block start(value:u64,count:u64,dead:u64)
  jump calculate(value,count,dead)
block calculate(operand:u64,amount:u64,discard:u64)
  ignored:u64 = int.shl.checked(operand,amount)
  answer:u64 = const() {"value":9}
  ret(answer)
end
""").as_dict()
        candidate = self.assert_reference(source)
        self.assertEqual([p["name"] for p in candidate["functions"][0]["blocks"][1]["params"]],
                         ["operand", "amount"])
        self.assertEqual(operations(candidate), operations(source))
        for count in (0, 1, 63, 64, (1 << 64) - 1):
            observed = []
            for document in (source, candidate):
                try:
                    observed.append(("returned", execute_program(document, "f0", [1, count, 99])["values"]))
                except HIAProgramTrap as error:
                    observed.append(("trap", error.code))
            self.assertEqual(observed[0], observed[1])
            self.assertEqual(observed[0][0], "trap" if count >= 64 else "returned")

    def test_identical_parameter_names_do_not_share_state_between_functions_or_calls(self):
        first = _cfg_liveness_chain(4)
        second = _cfg_liveness_chain(4)
        first["functions"][0]["name"] = "first_run"
        second["functions"][0]["name"] = "second_run"
        second["functions"][0]["blocks"][-1]["term"] = _ret("right")
        combined = deepcopy(first)
        combined["functions"].append(deepcopy(second["functions"][0]))
        candidate = self.assert_reference(combined)
        self.assertEqual(candidate["functions"][0], self.assert_reference(first)["functions"][0])
        self.assertEqual(candidate["functions"][1], self.assert_reference(second)["functions"][0])
        baseline = self.assert_reference(first)
        first["functions"][0]["blocks"][-1]["term"] = _ret("right")
        changed = self.assert_reference(first)
        self.assertNotEqual(changed["functions"][0]["blocks"][-1]["params"],
                            baseline["functions"][0]["blocks"][-1]["params"])
        first["functions"][0]["blocks"][-1]["term"] = _ret("left")
        self.assertEqual(self.assert_reference(first), baseline)

    def test_malformed_dependency_edges_still_reject_before_mutating_the_input(self):
        for mutation in ("missing-target", "wrong-parameter-type", "non-list-arguments"):
            source = _cfg_liveness_chain(2)
            if mutation == "missing-target":
                source["functions"][0]["blocks"][0]["term"]["target"] = "absent"
            elif mutation == "wrong-parameter-type":
                source["functions"][0]["blocks"][1]["params"][0]["type"] = "bool"
            else:
                source["functions"][0]["blocks"][0]["term"]["args"] = "x"
            frozen = deepcopy(source)
            codes = []
            for transform in (_compact_reference, compact_authoring_cfg):
                with self.assertRaises(HIAProgramRejected) as raised:
                    transform(source)
                codes.append(raised.exception.code)
                self.assertEqual(source, frozen)
            self.assertEqual(codes[0], codes[1])


class CheckedAuthoringExitTests(unittest.TestCase):
    """Real fresh-verifier controls; no native selection or artifact authority."""

    SOURCE = "def keep(value:u64) -> u64:\n    return value\n"

    def setUp(self):
        import os
        from unittest.mock import patch
        from hepta.hia_native_helpers import current_core_json_intake
        environment = {key: value for key, value in os.environ.items()
                       if not key.startswith("HEPTA_HIA_")}
        replacement = patch.dict(os.environ, environment, clear=True)
        replacement.start()
        self.addCleanup(replacement.stop)
        self.assertIsNone(current_core_json_intake())

    def _render_observation(self, transform, *, explicit_selector=False):
        import os
        from unittest.mock import patch
        from hepta import hia_agent_assembly as assembly
        from hepta import hia_program as core
        source = _cfg_chain(3)
        frozen = deepcopy(source)
        calls = []
        original = core.verify_program

        def observed(value):
            checked = original(value)
            calls.append((value, checked))
            return checked

        environment = ({"HEPTA_HIA_CHECKED_AUTHORING_CONTROL": "1"}
                       if explicit_selector else {})
        with patch.dict(os.environ, environment):
            self.assertEqual(core._reference_json_wire_unselected(), not explicit_selector)
            with patch.object(core, "verify_program", observed), \
                    patch.object(assembly, "verify_program", observed), \
                    patch.object(core, "_bounded_detached_snapshot",
                                 wraps=core._bounded_detached_snapshot) as snapshots, \
                    patch.object(core, "_structure", wraps=core._structure) as structures:
                value = transform(source)
                rendered = assembly.render_assembly(value)
                counts = (snapshots.call_count, structures.call_count)
        self.assertEqual(source, frozen)
        self.assertEqual(len(calls), 4)
        self.assertIs(calls[0][0], source)
        self.assertIs(calls[2][0], value)
        self.assertEqual(calls[1][1].canonical_bytes, calls[2][1].canonical_bytes)
        self.assertEqual(calls[2][1].canonical_bytes, calls[3][1].canonical_bytes)
        return value, rendered, calls, counts

    def test_checked_exit_returns_this_invocations_actual_final_verification(self):
        from unittest.mock import patch
        from hepta import hia_program as core
        from tools.generate_hia_selfhost import compact_authoring_cfg_checked
        source = _cfg_chain(3)
        frozen = deepcopy(source)
        calls = []
        original = core.verify_program

        def observed(value):
            result = original(value)
            calls.append((value, result))
            return result

        with patch.object(core, "verify_program", observed):
            result = compact_authoring_cfg_checked(source)
        self.assertEqual(len(calls), 2)
        self.assertIs(result, calls[-1][1])
        self.assertIs(type(result), core.VerifiedProgram)
        self.assertIsNone(result.structured_bytes)
        self.assertEqual(source, frozen)
        self.assertIsNot(calls[1][0], source)

    def test_old_dictionary_and_checked_bytes_are_independent(self):
        from hepta.hia_program import VerifiedProgram
        from tools.generate_hia_selfhost import compact_authoring_cfg_checked
        source = _cfg_chain(4)
        frozen = deepcopy(source)
        old = compact_authoring_cfg(source)
        checked = compact_authoring_cfg_checked(source)
        self.assertIs(type(old), dict)
        self.assertIs(type(checked), VerifiedProgram)
        self.assertEqual(old, _compact_reference(source))
        self.assertEqual(verify_program(old).canonical_bytes, checked.canonical_bytes)
        frozen_bytes = checked.canonical_bytes
        old["module"] = "caller_changed_old_result"
        detached = checked.as_dict()
        detached["module"] = "caller_changed_decoded_result"
        self.assertEqual(checked.canonical_bytes, frozen_bytes)
        self.assertEqual(source, frozen)
        self.assertNotEqual(verify_program(old).canonical_bytes, frozen_bytes)

    def test_fresh_input_mutations_are_rechecked_on_every_call(self):
        from tools.generate_hia_selfhost import compact_authoring_cfg_checked
        source = _cfg_chain(3)
        first = compact_authoring_cfg_checked(source)
        source["module"] = "second_call"
        second = compact_authoring_cfg_checked(source)
        self.assertIsNot(first, second)
        self.assertNotEqual(first.canonical_bytes, second.canonical_bytes)
        self.assertEqual(second.as_dict()["module"], "second_call")
        for transform in (compact_authoring_cfg, compact_authoring_cfg_checked):
            invalid = deepcopy(source)
            invalid["functions"][0]["blocks"][0]["term"]["target"] = "missing"
            frozen = deepcopy(invalid)
            with self.assertRaises(HIAProgramRejected):
                transform(invalid)
            self.assertEqual(invalid, frozen)
        self.assertEqual(compact_authoring_cfg_checked(source).canonical_bytes,
                         second.canonical_bytes)

    def test_reference_wire_retains_four_complete_verifications(self):
        from hepta.hia_program import VerifiedProgram
        from tools.generate_hia_selfhost import compact_authoring_cfg_checked
        old = self._render_observation(compact_authoring_cfg)
        new = self._render_observation(compact_authoring_cfg_checked)
        self.assertEqual(old[1], new[1])
        self.assertEqual([type(value) for value, _ in old[2]], [dict] * 4)
        self.assertEqual([type(value) for value, _ in new[2]],
                         [dict, dict, VerifiedProgram, dict])
        self.assertEqual(old[3], (4, 4))
        self.assertEqual(new[3], (3, 3))

    def test_explicit_selector_bridge_keeps_the_complete_structure_pass(self):
        from tools.generate_hia_selfhost import compact_authoring_cfg_checked
        old = self._render_observation(compact_authoring_cfg, explicit_selector=True)
        new = self._render_observation(compact_authoring_cfg_checked, explicit_selector=True)
        self.assertEqual(old[1], new[1])
        self.assertEqual(old[3], (4, 4))
        self.assertEqual(new[3], (3, 4))

    def test_forged_checked_wrappers_cannot_bypass_renderer_validation(self):
        import json
        from hepta.hia_program import VerifiedProgram
        invalid = _cfg_chain(1)
        invalid["functions"][0]["returns"][0] = "bool"
        wires = (
            b"{",
            b'{"schema":"hepta.hia.program.v8","schema":"hepta.hia.program.v8"}',
            json.dumps(invalid, sort_keys=True, separators=(",", ":")).encode(),
            json.dumps({"schema": "hepta.hia.program.v8", "functions": []}).encode(),
        )
        for wire in wires:
            with self.subTest(wire=wire[:80]):
                with self.assertRaises(HIAProgramRejected):
                    render_assembly(VerifiedProgram(wire))
        valid = verify_program(_cfg_chain(1))
        with self.assertRaises(HIAProgramRejected):
            render_assembly(VerifiedProgram(valid.canonical_bytes, b"{}"))

    def test_noncanonical_wrapper_is_normalized_by_fresh_verification(self):
        import json
        from unittest.mock import patch
        from hepta import hia_agent_assembly as assembly
        from hepta import hia_program as core
        document = _cfg_chain(2)
        valid = core.verify_program(document)
        submitted = json.dumps(document, indent=3).encode()
        self.assertNotEqual(submitted, valid.canonical_bytes)
        wrapper = core.VerifiedProgram(submitted)
        calls = []
        original = core.verify_program

        def observed(value):
            result = original(value)
            calls.append((value, result))
            return result

        with patch.object(core, "verify_program", observed), \
                patch.object(assembly, "verify_program", observed):
            rendered = assembly.render_assembly(wrapper)
        self.assertEqual(len(calls), 2)
        self.assertIs(calls[0][0], wrapper)
        self.assertIsNot(calls[0][1], wrapper)
        self.assertEqual(calls[0][1].canonical_bytes, valid.canonical_bytes)
        self.assertEqual(calls[1][1].canonical_bytes, valid.canonical_bytes)
        self.assertEqual(rendered, assembly.render_assembly(valid))

    def test_lowering_service_bridge_and_audit_preserve_old_document_apis(self):
        from hepta.hia_program import VerifiedProgram
        from tools import generate_hia_core_lowering as lowering
        from tools import generate_hia_mcp_service as service
        from tools import generate_hia_mcp_job_bridge as bridge
        from tools import generate_hia_mcp_request_audit as audit
        self.assertIs(audit.document, service.document)
        self.assertIs(audit.checked_document, service.checked_document)
        for author in (lowering, service, bridge, audit):
            with self.subTest(author=author.__name__):
                old = author.document(self.SOURCE, "checked_authoring_api")
                checked = author.checked_document(self.SOURCE, "checked_authoring_api")
                self.assertIs(type(old), dict)
                self.assertIs(type(checked), VerifiedProgram)
                self.assertEqual(verify_program(old).canonical_bytes, checked.canonical_bytes)
                self.assertEqual(render_assembly(old), render_assembly(checked))

    def test_schema_returns_only_the_final_renumber_result_and_keeps_eight_checks(self):
        from unittest.mock import patch
        from hepta import hia_agent_assembly as assembly
        from hepta import hia_program as core
        from tools import generate_hia_agent_schema as schema
        calls = []
        original = core.verify_program

        def observed(value):
            result = original(value)
            calls.append((value, result))
            return result

        with patch.object(core, "verify_program", observed), \
                patch.object(assembly, "verify_program", observed):
            checked = schema.checked_document(profile="plan")
            self.assertEqual(len(calls), 6)
            self.assertIs(checked, calls[-1][1])
            rendered = assembly.render_assembly(checked)
            self.assertEqual(len(calls), 8)
        old = schema.document(profile="plan")
        self.assertIs(type(old), dict)
        self.assertEqual(core.verify_program(old).canonical_bytes, checked.canonical_bytes)
        self.assertEqual(rendered, assembly.render_assembly(old))
        old_renumbered = schema._renumber_schema_values(_cfg_chain(2))
        self.assertIs(type(old_renumbered), dict)
        core.verify_program(old_renumbered)

    def test_actual_unit_writers_choose_checked_input_for_their_render_call(self):
        import json
        import tempfile
        from unittest.mock import patch
        from hepta.hia_program import VerifiedProgram
        from tools import generate_hia_core_lowering as lowering
        from tools import generate_hia_machine_object as machine
        # This small generated-input fixture exercises the real writer. The
        # component's four public authors separately compare all116 real outputs.
        for author in (lowering, machine):
            expected = render_assembly(author.document(self.SOURCE, "writer_probe"))
            seen = []
            original = author.render_assembly

            def observed(value):
                seen.append(value)
                return original(value)

            with tempfile.TemporaryDirectory(prefix="hia-checked-author-writer-") as temporary:
                folder = Path(temporary)
                metadata = {"schema": "checked-writer-control", "units": ["writer_probe"]}
                with patch.object(author, "generated",
                                  return_value=([("writer_probe", self.SOURCE)], metadata)), \
                        patch.object(author, "render_assembly", observed):
                    written = author.write(folder / "products", folder / "ABI.json")
                self.assertEqual(written, [str(folder / "products" / "writer_probe.hepta")])
                self.assertEqual((folder / "products" / "writer_probe.hepta").read_text(), expected)
                self.assertEqual(json.loads((folder / "ABI.json").read_bytes()), metadata)
                self.assertEqual(len(seen), 1)
                self.assertIs(type(seen[0]), VerifiedProgram)

if __name__ == "__main__":
    unittest.main()
