"""Callee checks on a small flat load block, the ABI domain and call stack."""
from pathlib import Path
import tempfile
import unittest

import z3 as z

from tools import qualify_hia_selfhost_flat_bodies as bodies


class BodyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        source = (bodies.ROOT / bodies.fragments.SOURCE).read_text(encoding="ascii")
        cls.functions = bodies.caller.assemble_program(source).as_dict()["functions"]
        cls.sig = bodies.fill.parser.signatures(cls.functions)

    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.q = bodies.caller.Queries(Path(directory.name) / "queries")

    def word(self, old="", replacement=""):
        raw = ("488b85d0ffffff 488985c0ffffff 488b8dc0ffffff 488b95e8ffffff "
               "4839d1 7602 0f0b 4829ca 4883fa08 7302 0f0b 488b85e0ffffff "
               "4801c8 488b00 488985b0ffffff 488b95f8ffffff 48898200000000 c9 c3")
        image = bytes.fromhex(raw.replace(old, replacement))
        code = bodies.flat.decode(image)
        fn = self.functions[37]
        intervals = {"f37": {"b0": (0, len(image))}}
        pre, issue, row = bodies.compare(fn, fn["blocks"][0], code, intervals, {}, self.sig)
        self.assertEqual(row["guards"], 2)
        solver = z.Solver()
        solver.add(pre, issue)
        return str(solver.check())

    def test_word_load_and_both_aborts(self):
        self.assertEqual(self.word(), "unsat")

    def test_wrong_width(self):
        self.assertEqual(self.word("4883fa08", "4883fa07"), "sat")

    def test_wrong_address(self):
        self.assertEqual(self.word("4801c8", "4829c8"), "sat")

    def test_wrong_guard(self):
        self.assertEqual(self.word("7302", "7202"), "sat")

    def test_missing_guard(self):
        with self.assertRaisesRegex(ValueError, "unmatched Core effects"):
            self.word("7302 0f0b", "")

    def test_access_width_changed(self):
        with self.assertRaisesRegex(ValueError, "changed flat access"):
            self.word("488b00", "0fb600")

    def test_interfaces_allow_empty_loans_and_output_rename(self):
        for values in ((0, 0, 23, 33), (0x100, 2, 10, 33)):
            self.assertTrue(z.is_true(z.simplify(bodies.interface(self.sig["f36"], list(map(bodies.bv, values))))))

    def test_bad_call_contracts(self):
        for types, values in ((("bool",), (2,)), (("readbuf",), (0, 1)),
                              (("mutbuf",), ((1 << 64) - 1, 1)), (("mutbuf",), (1, 1048577)),
                              (("readbuf", "mutbuf"), (16, 8, 17, 2))):
            self.assertTrue(z.is_false(z.simplify(bodies.interface(types, list(map(bodies.bv, values))))))

    def test_caller_contracts(self):
        calls = bodies.join(self.functions, self.sig, self.q)
        self.assertEqual((sum(calls.values()), len(self.q.results)), (50, 30))

    def test_stack_bound(self):
        bodies.stack_profile(69784, {"f0": 69712}, self.q)
        self.assertEqual(len(self.q.results), 4)
        self.assertEqual(self.q.results["flat_whole_stack"]["replay"], "unsat")

    def test_stack_overrun(self):
        with self.assertRaisesRegex(ValueError, "flat_whole_stack returned sat"):
            bodies.stack_profile(71688, {"f0": 71616}, self.q)

    def test_internal_call_cycle_rejected(self):
        code = {64: bodies.flat.Instruction("call", (78,), 5), 78: bodies.flat.Instruction("call", (78,), 5)}
        with self.assertRaisesRegex(ValueError, "unbounded flat CALL cycle"):
            bodies.stack_depth(self.functions, code, {78: "f0"})
