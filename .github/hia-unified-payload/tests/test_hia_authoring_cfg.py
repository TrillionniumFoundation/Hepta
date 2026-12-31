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

if __name__ == "__main__":
    unittest.main()
