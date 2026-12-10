"""Observable controls for the separate private-result compiler candidate."""
from copy import deepcopy
import unittest

from hepta.hia_program_runtime import (
    HIAProgramBudgetExceeded, HIAProgramTrap, execute_program,
)
from tests.test_hia_program import b, branch, c, f, i, jump, m, ret
from tools.generate_hia_selfhost_compact import compact_private_results


class CompactSelfhostControls(unittest.TestCase):
    def test_retained_sample_writes_hash_byte_and_preserves_output_suffix(self):
        from hashlib import sha256
        from hepta.hia_agent_assembly import assemble_program
        from hepta.hia_program_runtime import _Machine, _Owner, _View
        from tools.qualify_hia_selfhost_compact import original, sample_observation

        checked = assemble_program(original.SAMPLE.read_bytes())
        for data in (b"", b"hello", bytes(range(256))):
            roots = [_Owner(-1, bytearray(data)), _Owner(-2, bytearray(b"\xa5" * 32)),
                     _Owner(-3, bytearray(8))]
            machine = _Machine(checked, 500000, 64 << 20, None, 256)
            values = machine.invoke(checked.as_dict()["functions"][0],
                [_View(roots[0], False), _View(roots[1], True), _View(roots[2], True)])
            expected = original.hash_reference(data)
            self.assertEqual(values, [expected])
            self.assertEqual(bytes(roots[0].data), data)
            self.assertEqual(bytes(roots[1].data), bytes([expected & 255]) + b"\xa5" * 31)
            self.assertEqual(bytes(roots[2].data), bytes([expected & 255]) + bytes(7))
            output = bytes(roots[1].data)
            observation = {"status": "returned", "abi_status": 0, "result_u64": expected,
                "core_u32": expected, "source_unchanged": True,
                "source_sha256": sha256(data).hexdigest(), "input_sha256": sha256(data).hexdigest(),
                "output_sha256": sha256(output).hexdigest(), "forbidden_compiler_modules_loaded": []}
            self.assertTrue(sample_observation(observation, output, data))
            # Neither the previous all-unchanged mistake nor a clobbered suffix
            # can masquerade as the sample's actual bounded write.
            self.assertFalse(sample_observation(observation, b"\xa5" * 32, data))
            self.assertFalse(sample_observation(observation, output[:-1] + b"\0", data))
            self.assertFalse(sample_observation({**observation, "source_unchanged": False}, output, data))

    def compare(self, document, arguments, expected):
        before = deepcopy(document)
        compact, report = compact_private_results(document)
        self.assertEqual(document, before)
        for program in (document, compact):
            self.assertEqual(execute_program(program, "f0", arguments)["result"], expected)
        return compact, report

    def test_transitive_returns_through_closed_edges_stay_live(self):
        document = m(
            f("f0", [("x", "u32")], ["u32"], [], [
                b("entry", [("x", "u32")], [
                    i("call", ["x"], [("y", "u32")], function="f1"),
                    i("call", [], [("unused", "u32")], function="f3"),
                ], jump("done", "y", "unused")),
                b("done", [("answer", "u32"), ("dead", "u32")], [], ret("answer")),
            ]),
            f("f1", [("x", "u32")], ["u32"], [], [
                b("entry", [("x", "u32")], [
                    i("call", ["x"], [("y", "u32")], function="f2"),
                ], jump("done", "y")),
                b("done", [("answer", "u32")], [], ret("answer")),
            ]),
            f("f2", [("x", "u32")], ["u32"], [], [
                b("entry", [("x", "u32")], [c("one", "u32", 1),
                    i("int.add.wrap", ["x", "one"], [("y", "u32")])], ret("y")),
            ]),
            f("f3", [], ["u32"], [], [b("entry", [], [c("unused", "u32", 19)], ret("unused"))]),
        )
        compact, report = self.compare(document, [41], 42)
        self.assertEqual(report["private_scalar_results_removed"], ["f3"])
        self.assertEqual([fn["returns"] for fn in compact["functions"]], [["u32"], ["u32"], ["u32"], []])

    def test_loop_backedge_values_remain_observable(self):
        document = m(
            f("f0", [("n", "u32")], ["u32"], [], [
                b("entry", [("n", "u32")], [c("zero", "u32", 0)], jump("loop", "n", "zero")),
                b("loop", [("remaining", "u32"), ("sum", "u32")], [
                    c("loop_zero", "u32", 0), i("compare.ne", ["remaining", "loop_zero"], [("more", "bool")]),
                ], branch("more", ("body", "remaining", "sum"), ("done", "sum"))),
                b("body", [("body_remaining", "u32"), ("body_sum", "u32")], [
                    i("call", ["body_sum"], [("nextsum", "u32")], function="f1"),
                    c("one", "u32", 1), i("int.sub.wrap", ["body_remaining", "one"], [("next", "u32")]),
                ], jump("loop", "next", "nextsum")),
                b("done", [("answer", "u32")], [], ret("answer")),
            ]),
            f("f1", [("x", "u32")], ["u32"], [], [
                b("entry", [("x", "u32")], [c("one", "u32", 1),
                    i("int.add.wrap", ["x", "one"], [("y", "u32")])], ret("y")),
            ]),
        )
        for n in (0, 1, 19):
            with self.subTest(n=n):
                self.compare(document, [n], n)

    def test_unused_call_result_keeps_writes_and_resource_flow(self):
        document = m(
            f("f0", [], ["u8"], ["alloc", "read", "write", "trap"], [
                b("entry", [], [c("one", "usize", 1), c("zero", "usize", 0),
                    i("call", ["one"], [("owner", "buffer")], function="f2"),
                    i("borrow.mut", ["owner"], [("writer", "mutbuf")]),
                    i("call", ["writer"], [("unused", "u32")], function="f1"),
                    i("loan.end", ["writer"]),
                    i("borrow.read", ["owner"], [("reader", "readbuf")]),
                    i("buffer.load", ["reader", "zero"], [("answer", "u8")]),
                    i("loan.end", ["reader"]), i("owner.drop", ["owner"]),
                ], ret("answer")),
            ]),
            f("f1", [("writer", "mutbuf")], ["u32"], ["write", "trap"], [
                b("entry", [("writer", "mutbuf")], [c("zero", "usize", 0), c("value", "u8", 42),
                    i("buffer.store", ["writer", "zero", "value"]), c("unused", "u32", 999),
                ], ret("unused")),
            ]),
            f("f2", [("size", "usize")], ["buffer"], ["alloc", "trap"], [
                b("entry", [("size", "usize")], [
                    i("buffer.new", ["size"], [("owner", "buffer")]),
                ], ret("owner")),
            ]),
        )
        compact, report = self.compare(document, [], 42)
        self.assertEqual(report["private_scalar_results_removed"], ["f1"])
        self.assertEqual(compact["functions"][2]["returns"], ["buffer"])
        old = execute_program(document, "f0", [])
        new = execute_program(compact, "f0", [])
        self.assertEqual(old["resources"], new["resources"])

    def test_unused_checked_result_keeps_overflow_trap(self):
        document = m(
            f("f0", [("x", "u32")], ["u32"], ["trap"], [
                b("entry", [("x", "u32")], [
                    i("call", ["x"], [("unused", "u32")], function="f1"), c("answer", "u32", 7),
                ], ret("answer")),
            ]),
            f("f1", [("x", "u32")], ["u32"], ["trap"], [
                b("entry", [("x", "u32")], [c("one", "u32", 1),
                    i("int.add.checked", ["x", "one"], [("sum", "u32")])], ret("sum")),
            ]),
        )
        compact, _ = self.compare(document, [41], 7)
        for program in (document, compact):
            with self.assertRaises(HIAProgramTrap) as caught:
                execute_program(program, "f0", [(1 << 32) - 1])
            self.assertEqual(caught.exception.code, "overflow")

    def test_zero_result_recursive_calls_keep_call_budget(self):
        document = m(
            f("f0", [], ["u32"], [], [b("entry", [], [
                i("call", [], [("unused", "u32")], function="f1"), c("answer", "u32", 7),
            ], ret("answer"))]),
            f("f1", [], ["u32"], [], [b("entry", [], [
                i("call", [], [("unused", "u32")], function="f1"),
            ], ret("unused"))]),
        )
        compact, report = compact_private_results(document)
        self.assertEqual(report["private_scalar_results_removed"], ["f1"])
        self.assertEqual(compact["functions"][1]["blocks"][0]["ops"][0]["out"], [])
        for program in (document, compact):
            with self.assertRaises(HIAProgramBudgetExceeded) as caught:
                execute_program(program, "f0", [], max_call_depth=5)
            self.assertEqual(caught.exception.code, "calls")

    def test_explicit_exports_are_roots_even_when_uncalled(self):
        document = m(
            f("f0", [], [], [], [b("entry", [], [], ret())]),
            f("api", [], ["u32"], [], [b("entry", [], [c("answer", "u32", 42)], ret("answer"))]),
        )
        document["exports"] = ["api"]
        compact, report = compact_private_results(document)
        self.assertEqual(report["private_scalar_results_removed"], [])
        self.assertEqual(execute_program(compact, "api", [])["result"], 42)
        for public in ((), ("missing",), ("f0", "f0"), ["f0"]):
            with self.subTest(public=public), self.assertRaises(ValueError):
                compact_private_results(document, public=public)


if __name__ == "__main__":
    unittest.main()
