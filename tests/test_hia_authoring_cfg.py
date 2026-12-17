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


if __name__ == "__main__":
    unittest.main()
