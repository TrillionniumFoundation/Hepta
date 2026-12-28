# Copyright 2026 TrillionniumFoundation. SPDX-License-Identifier: Apache-2.0
"""Standalone tests for byte-level translation validation. No executable launch."""
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
from prove_a64 import controls, digest, proof, rebuild, reference
from test_reference import invalid_cases


class ValidationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        q, _, _, _ = rebuild.g.setup(rebuild.ROOT)
        cls.programs = {}
        cls.samples = {}
        for name, source in rebuild.examples(q).items():
            program = rebuild.assemble_program(source)
            wire = reference.encode(program)
            cls.programs[name] = program
            cls.samples[name] = wire, reference.emit(wire)

    def test_all_profiles_without_emitter_access(self):
        counts, words, obligations = set(), 0, 0
        self.assertEqual(len(self.programs), 62)
        with patch.object(reference, "emit", side_effect=AssertionError("used emitter")):
            for name, program in self.programs.items():
                with self.subTest(name=name):
                    wire, image = self.samples[name]
                    report = proof.verify_program(program, image)
                    self.assertEqual(report["core"], program.sha256)
                    self.assertEqual(report["wire"], digest(wire))
                    self.assertEqual(report["elf"], digest(image))
                    self.assertEqual(report["counterexamples"], "unsat")
                    self.assertFalse(report["caller_proved"])
                    self.assertFalse(report["release_authority"])
                    self.assertEqual(report["shared_frame_lemmas"], 28)
                    counts.update(map(int, report["counts"]))
                    words += report["words"]
                    obligations += report["obligations"]
        self.assertEqual(counts, set(range(1, 25)))
        self.assertEqual((words, obligations), (2996, 1037))
        largest = proof.verify(*self.samples["max_rows"])
        self.assertEqual((largest["entry_stack_bound"], largest["max_slots"]), (512, 27))

    def test_specific_mutations(self):
        results = controls(self.samples)
        self.assertEqual(len(results), 41)
        self.assertEqual(sum(v.startswith("A64 counterexample") for v in results.values()), 26)
        self.assertIn("bl target", results["call_into_body"])
        self.assertIn("conditional target", results["conditional_destination"])
        self.assertIn("edge arguments", results["wrong_edge_argument"])

    def test_all_single_bit_changes_in_three_function_bodies(self):
        flips = 0
        for name in ("identity", "asymmetric", "add_97"):
            wire, image = self.samples[name]
            for offset in range(proof.ENTRY, len(image)):
                for bit in range(8):
                    changed = bytearray(image)
                    changed[offset] ^= 1 << bit
                    with self.subTest(name=name, offset=offset, bit=bit), self.assertRaises(ValueError):
                        proof.verify(wire, bytes(changed))
                    flips += 1
        self.assertEqual(flips, 1952)

    def test_input_validation(self):
        wire, image = self.samples["identity"]
        for bad in invalid_cases():
            with self.assertRaises(ValueError):
                proof.verify(bad, image)
        with self.assertRaises(ValueError):
            proof.verify(wire, bytearray(image))
        with self.assertRaises(ValueError):
            proof.verify_program(self.programs["add_98"], self.samples["add_97"][1])

    def test_solver_unknown_is_a_failure(self):
        with patch.object(proof.z, "SolverFor") as factory:
            factory.return_value.check.return_value = proof.z.unknown
            with self.assertRaisesRegex(ValueError, "unresolved"):
                proof.verify(*self.samples["identity"])


if __name__ == "__main__":
    unittest.main()
