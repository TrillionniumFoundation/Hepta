"""Original pass, nested-loop and conditional progress checks. No execution."""
from copy import deepcopy
from dataclasses import replace
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from tests import test_hia_safe_core_compiler as previous
from tools import qualify_hia_selfhost_passes as passes


def block(fn, key):
    return next(b for b in fn["blocks"] if b["id"] == key)


class PassTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        fixture = previous.ActualCompilerTests
        fixture.setUpClass()
        cls.checked, cls.obj, cls.image = fixture.program, fixture.obj, fixture.final
        cls.functions = cls.checked.as_dict()["functions"]
        cls.sig = passes.signatures(cls.functions)
        work = tempfile.TemporaryDirectory()
        cls.addClassCleanup(work.cleanup)
        query = passes.caller.Queries(Path(work.name) / "caller")
        header, code, calls = passes.caller.read_inputs(cls.checked, cls.obj, cls.image)
        passes.caller.helper_lemmas(cls.checked, query)
        cls.parent = passes.caller.prove_blocks(cls.checked, header, code, calls, query)
        query = passes.caller.Queries(Path(work.name) / "scanner")
        cls.scanner = passes.scan.verify(cls.checked, cls.obj, cls.image, cls.parent, query)

    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.q = passes.caller.Queries(Path(work.name) / "passes")
        self.words, _ = passes.scan.scanner_inputs()

    def subject(self, name):
        return deepcopy(self.functions[int(name[1:])]), passes.read_body(name, self.obj, self.image)

    def prove(self, fn, inputs):
        return passes.prove_body(fn, inputs, self.words, self.sig, self.q)

    def test_all_actual_bodies_and_call_contracts(self):
        row = passes.verify(self.checked, self.obj, self.image, self.parent, self.scanner, self.q)
        self.assertEqual(len(self.q.results), 1685)
        self.assertTrue(all(v["result"] == v["replay"] for v in self.q.results.values()))
        self.assertEqual((len(row["functions"]), row["blocks"], row["source_operations"],
                          row["internal_instructions"], row["call_sites"]), (39, 322, 1866, 23239, 568))
        self.assertEqual((row["ranked_components"], len(row["caller_sites"])), (22, 12))
        self.assertEqual(row["open_sites"], [{"block": "b31", "target": "f1", "pc": 17197}])
        self.assertEqual(row["stack"]["maximum_charged_bytes"], 40992)
        self.assertEqual(len(row["functions"]["f45"]["recursive_sites"]), 1)
        self.assertEqual(len(row["functions"]["f12"]["ranks"]), 4)
        for k in ("f1_stall_exists", "f1_retry_reset_exists", "f42_disabled_stall_exists"):
            self.assertEqual(self.q.results[k]["result"], "sat")
        self.assertEqual(self.q.results["f42_disabled_stall"]["result"], "unsat")
        for key in ("b31", "b61", "b62"):
            self.assertEqual(self.q.results["f0_" + key + "_rank"]["result"], "unsat")

    def replace_increment(self, name, key):
        # Change both models in memory. Agreement alone must not mask a stall.
        fn, inputs = self.subject(name)
        b = block(fn, key)
        const, = [o for o in b["ops"] if o["op"] == "const" and o["attrs"]["value"] == 1]
        const["attrs"]["value"] = 0
        code, calls, starts, _ = inputs
        i = fn["blocks"].index(b)
        lo, hi = starts[i], (starts + [max(calls)])[i + 1]
        pc, = [k for k, insn in code.items() if lo <= k < hi and insn.op == "imm" and insn.args == (0, 1)]
        code[pc] = replace(code[pc], args=(0, 0))
        return fn, inputs

    def test_f22_stalled_cursor_rejected(self):
        with self.assertRaisesRegex(ValueError, "f22_b12_step returned sat"):
            self.prove(*self.replace_increment("f22", "b12"))

    def test_f45_recursion_must_decrease(self):
        with self.assertRaisesRegex(ValueError, "f45_b10_step returned sat"):
            self.prove(*self.replace_increment("f45", "b10"))

    def test_f111_wrong_identifier_xor_rejected(self):
        fn, inputs = self.subject("f111")
        code = inputs[0]
        pc, = [k for k, insn in code.items() if insn.op == "xor"]
        code[pc] = replace(code[pc], op="or")
        with self.assertRaisesRegex(ValueError, "f111_b7_step returned sat"):
            self.prove(fn, inputs)

    def test_disabled_padding_rejected_at_caller(self):
        fn, inputs = self.subject("f41")
        compare, = [op for op in block(fn, "b0")["ops"] if op["op"] == "compare.eq"]
        compare["op"] = "compare.ne"
        with self.assertRaisesRegex(ValueError, "f41_b0_frame returned sat"):
            self.prove(fn, inputs)

    def test_retry_byte_write_rejected(self):
        fn, inputs = self.subject("f81")
        block(fn, "b2")["ops"][0]["attrs"]["value"] = 432
        with self.assertRaisesRegex(ValueError, "f81_b2_frame returned sat"):
            self.prove(fn, inputs)

    def test_pass_retry_and_increment_are_both_required(self):
        for key, old in (("b61", 0), ("b62", 1)):
            with self.subTest(key=key), tempfile.TemporaryDirectory() as tmp:
                doc = self.checked.as_dict()
                op, = [o for o in block(doc["functions"][0], key)["ops"]
                       if o["op"] == "const" and o["attrs"]["value"] == old]
                op["attrs"]["value"] = 1 - old
                q = passes.caller.Queries(Path(tmp) / "rank")
                with patch.object(type(self.checked), "as_dict", return_value=doc), \
                     self.assertRaisesRegex(ValueError, "f0_" + key + "_rank returned sat"):
                    passes.caller_ranks(self.checked, self.parent, self.scanner, self.words, self.sig, q)

    def test_unresolved_parser_requires_the_original_loans(self):
        doc = self.checked.as_dict()
        call, = block(doc["functions"][0], "b31")["ops"]
        call["args"][1], call["args"][2] = call["args"][2], call["args"][1]
        with patch.object(type(self.checked), "as_dict", return_value=doc), \
             self.assertRaisesRegex(ValueError, "f0_b31_f1_arguments returned sat"):
            passes.caller_ranks(self.checked, self.parent, self.scanner, self.words, self.sig, self.q)

    def test_changed_scanner_site_rejected(self):
        scanner = deepcopy(self.scanner)
        scanner["caller_sites"][0]["pc"] += 1
        with self.assertRaisesRegex(ValueError, "scanner site changed"):
            passes.caller_ranks(self.checked, self.parent, scanner, self.words, self.sig, self.q)

    def test_insufficient_stack_reservation_rejected(self):
        with patch.object(passes, "RESERVED", 32768), \
             self.assertRaisesRegex(ValueError, "pass_stack_reservation returned sat"):
            passes.nested_stack(self.sig, self.q)

    def test_unexpected_recursion_or_changed_input_rejected(self):
        with patch.dict(passes.GRAPH, {"f25": {"f45"}}), self.assertRaisesRegex(ValueError, "recursion"):
            passes.nested_stack(self.sig, self.q)
        with self.assertRaisesRegex(ValueError, "different pinned inputs"):
            passes.read_body("f22", self.obj + b"x", self.image)
