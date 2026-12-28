"""Scanner checks and negative controls. Never execute the supplied image."""
from copy import deepcopy
from dataclasses import replace
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from tests import test_hia_safe_core_compiler as previous
from tools import qualify_hia_selfhost_scanner as scan


class ScannerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        fixture = previous.ActualCompilerTests
        fixture.setUpClass()
        cls.checked, cls.obj, cls.image = fixture.program, fixture.obj, fixture.final
        cls.functions = cls.checked.as_dict()["functions"]

    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.q = scan.caller.Queries(Path(self.folder.name) / "queries")
        self.words, self.assumptions = scan.scanner_inputs()

    def subject(self, name):
        return deepcopy(self.functions[int(name[1:])]), scan.read_body(name, self.obj, self.image)

    def prove(self, fn, inputs):
        return scan.prove_body(fn, inputs, self.words, self.assumptions, self.q)

    def test_all_real_scanner_bodies_and_joined_sites(self):
        wrapper, code, calls = scan.caller.read_inputs(self.checked, self.obj, self.image)
        base = scan.caller.Queries(Path(self.folder.name) / "caller")
        scan.caller.helper_lemmas(self.checked, base)
        parent = scan.caller.prove_blocks(self.checked, wrapper, code, calls, base)
        result = scan.verify(self.checked, self.obj, self.image, parent, self.q)
        self.assertEqual(len(self.q.results), 457)
        self.assertTrue(all(v["result"] == v["replay"] for v in self.q.results.values()))
        self.assertEqual((result["blocks"], result["internal_instructions"], result["ranked_scanner_loops"]),
                         (112, 8138, 4))
        self.assertEqual(len(result["remaining_open_sites"]), 13)
        self.assertEqual(len(result["caller_sites"]), 11)
        self.assertEqual(sum(row["normal_return_proved"] for row in result["caller_sites"]), 3)
        self.assertEqual(result["caller_sites"][0]["pc"], 0x1e8e)
        self.assertEqual(result["functions"]["f27"]["blocks"]["b1"]["events"][0]["kind"],
                         "unreachable_under_token_contract")
        self.assertEqual(result["stack"]["maximum_required_bytes_including_leaf_reservation"], 27168)
        self.assertEqual(self.q.results["f0_b16_f30_abstract_bad_cursor_exists"]["result"], "sat")

    def test_duplicate_cursor_stalls_even_when_source_and_machine_agree(self):
        # Corrupt BOTH mathematical models, keeping all object bytes intact.
        # A pure equality checker could accept this mutually matching stall.
        fn, inputs = self.subject("f30")
        block = next(b for b in fn["blocks"] if b["id"] == "b4")
        block["ops"][0]["attrs"]["value"] = 0
        code, _, starts, _ = inputs
        lo, hi = starts[4:6]
        pc, = [k for k, v in code.items() if lo <= k < hi and v.op == "imm" and v.args == (0, 1)]
        code[pc] = replace(code[pc], args=(0, 0))
        with self.assertRaisesRegex(ValueError, "f30_b4_step returned sat"):
            self.prove(fn, inputs)

    def test_changing_byte_trap_to_permit_endpoint_is_refuted(self):
        fn, inputs = self.subject("f30")
        code, _, starts, _ = inputs
        lo, hi = starts[7:9]
        pc, = [k for k, v in code.items() if lo <= k < hi and v.op == "jcc" and v.args[0] == 3]
        code[pc] = replace(code[pc], args=(7, code[pc].args[1]))
        with self.assertRaisesRegex(ValueError, "f30_b7_step returned sat"):
            self.prove(fn, inputs)

    def test_keyword_shift_reversal_and_wrong_select_join_rejected(self):
        fn, inputs = self.subject("f33")
        code = inputs[0]
        code[0x3f195] = replace(code[0x3f195], op="shr_rax_cl")
        with self.assertRaisesRegex(ValueError, "f33_b6_step returned sat"):
            self.prove(fn, inputs)
        _, (code, _, _, _) = self.subject("f33")
        pc = 0x3fdea
        code[pc] = replace(code[pc], args=(5, code[pc].args[1] + 1))
        with self.assertRaisesRegex(ValueError, "wrong select"):
            scan.select_shape(code, pc, scan.BODIES["f33"][0])

    def test_unproved_token_cannot_enter_excluded_block(self):
        fn, inputs = self.subject("f27")
        with patch.object(scan, "TOKENS", (*scan.TOKENS, 256)), \
             self.assertRaisesRegex(ValueError, "f27_unreachable_b0_b1 returned sat"):
            self.prove(fn, inputs)

    def test_unexpected_recursion_or_different_image_fails_closed(self):
        with patch.dict(scan.GRAPH, {"f31": {"f30"}}), self.assertRaisesRegex(ValueError, "recursive"):
            scan.nested_stack(self.q)
        with self.assertRaisesRegex(ValueError, "different pinned inputs"):
            scan.read_body("f30", self.obj, self.image + b"x")
