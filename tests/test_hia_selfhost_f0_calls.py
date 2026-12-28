"""Pin and negative-model controls for the separate f0 caller experiment."""
from dataclasses import replace
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from hepta.hia_safe_core_elf import SafeCoreELFRejected
from tests import test_hia_safe_core_compiler as previous
from tools import qualify_hia_selfhost_f0_calls as proof


class CallerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        fixture = previous.ActualCompilerTests
        fixture.setUpClass()
        cls.checked, cls.obj, cls.image = fixture.program, fixture.obj, fixture.final
        cls.wrapper, cls.body, cls.calls = proof.read_inputs(cls.checked, cls.obj, cls.image)

    def prove(self, *, wrapper=None, body=None, calls=None, helpers=False):
        with tempfile.TemporaryDirectory() as root:
            q = proof.Queries(Path(root) / "queries")
            if helpers:
                proof.helper_lemmas(self.checked, q)
            result = proof.prove_blocks(self.checked, wrapper or self.wrapper, body or self.body,
                                        calls or self.calls, q)
            return result, q.results

    def test_exact_caller_intervals_and_open_obligations(self):
        shape, queries = self.prove(helpers=True)
        self.assertEqual(len(queries), 115)
        self.assertTrue(all(v["result"] == v["replay"] for v in queries.values()))
        self.assertEqual((len(shape["blocks"]), shape["source_operations"]), (52, 209))
        self.assertEqual(shape["backedges"], [("b31", "b28"), ("b61", "b7"), ("b62", "b7")])
        self.assertEqual(shape["verified_helper_sites"], 26)
        self.assertEqual(shape["conditional_sites"], 24)
        self.assertEqual(shape["memset_sites"], 3)
        self.assertEqual(len(shape["conditional_functions"]), 16)
        self.assertEqual(shape["blocks"]["b6"]["interval"][0], 0x16c6)
        self.assertEqual(shape["blocks"]["b8"]["interval"][0], 0x1aca)

    def test_changed_object_or_image_rejected(self):
        for obj, image in ((self.obj + b"x", self.image), (self.obj, self.image + b"x")):
            with self.assertRaises(SafeCoreELFRejected):
                proof.read_inputs(self.checked, obj, image)

    def test_changed_guard_and_result_slot_rejected(self):
        # Only the decoded model is perturbed. No original ELF bytes change.
        for pc, args in ((0xabd69, (1, 0)), (0xabf09, (6, 5, -16))):
            bad = dict(self.wrapper)
            bad[pc] = replace(bad[pc], args=args)
            with self.assertRaisesRegex(ValueError, "unexpected"):
                self.prove(wrapper=bad)

    def test_wrong_descriptor_forwarding_is_refuted(self):
        bad = dict(self.body)
        self.assertEqual(bad[0x17eb].args, (0, 5, -488))
        bad[0x17eb] = replace(bad[0x17eb], args=(0, 5, -472))
        with self.assertRaisesRegex(ValueError, "b6_step returned sat"):
            self.prove(body=bad)

    def test_wrong_fill_and_wrong_helper_target_do_not_pass(self):
        bad = dict(self.body)
        bad[0x16d7] = replace(bad[0x16d7], args=(0, 17407))
        with self.assertRaisesRegex(ValueError, "b6_step returned sat"):
            self.prove(body=bad)
        with self.assertRaisesRegex(ValueError, "targets differ"):
            self.prove(calls={**self.calls, 0x1831: "f38"})

    def test_corrupting_loop_increment_is_refuted(self):
        # Last literal in the body before b64 is the increment of b62.
        pc = max(at for at, i in self.body.items() if i.op == "imm" and at < 0x671f)
        bad = dict(self.body)
        self.assertEqual(bad[pc].args, (0, 1))
        bad[pc] = replace(bad[pc], args=(0, 2))
        with self.assertRaisesRegex(ValueError, "b62_step returned sat"):
            self.prove(body=bad)

    def test_summary_mismatch_on_original_core_is_refuted(self):
        correct = proof.word_effect

        def incorrect(*args):
            val, memory = correct(*args)
            return val + 1, memory

        with patch.object(proof, "word_effect", incorrect), self.assertRaisesRegex(ValueError, "word_effect returned sat"):
            self.prove(helpers=True)
