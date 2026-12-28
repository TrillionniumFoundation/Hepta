# Copyright 2026 TrillionniumFoundation. SPDX-License-Identifier: Apache-2.0
"""Inert single-bit and semantic mutations. No process or emulator is started."""
import argparse
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from replay_entry import proof, controls, rebuild, ROSTER, RESULTS, EXTRA

REPLAYS = []


class EntryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        family, _, _, _ = rebuild.g.setup(rebuild.ROOT)
        cls.program = rebuild.assemble_program(rebuild.examples(family)["add_97"])
        cls.image = rebuild.emit(rebuild.encode(cls.program))
        roster = json.loads(rebuild.g.checked_file(rebuild.HERE/"rebuild.json", ROSTER))
        if proof.digest(cls.image) != roster["cases"]["add_97"]["image"]:
            raise ValueError("wrong subject")

    def test_composition(self):
        result = proof.verify_program(self.program, self.image)
        self.assertEqual(result["total_stack_bound_bytes"], 384)
        self.assertEqual(result["caller"]["exit_sp_below_initial_bytes"], 256)
        self.assertEqual(result["caller"]["stack_drift_per_call"], 0)
        self.assertTrue(result["caller_checked_under_model"])
        self.assertFalse(result["hardware_verified"] or result["kernel_verified"] or result["release_authority"])

    def test_all_2048_prefix_bits_before_body_gate(self):
        checked = 0
        for i in range(256):
            for bit in range(8):
                data = bytearray(self.image)
                data[i] ^= 1 << bit
                with self.subTest(offset=i, bit=bit), self.assertRaises(ValueError):
                    proof.check_caller(bytes(data))
                checked += 1
        self.assertEqual(checked, 2048)

    def test_size_alignment_and_type(self):
        for image in (self.image[:-4], self.image[:-1], self.image+b"\0", self.image+b"\0"*4, bytearray(self.image)):
            with self.assertRaises(ValueError):
                proof.check_caller(image)

    def test_semantic_mutations(self):
        errors = controls(self.program, self.image)
        self.assertEqual(len(errors), 28)
        self.assertEqual(sum(v.startswith("caller counterexample") for v in errors.values()), 19)
        self.assertTrue(errors["body_only"].startswith("A64 counterexample"))
        self.assertIn("loop edge", errors["loop_target"])
        self.assertIn("initialize", errors["allocation"])
        self.assertIn("exit ABI", errors["exit_condition"])

    def test_bad_premises_and_unknown(self):
        with self.assertRaisesRegex(ValueError, "unwitnessed premise"):
            proof._prove([("empty", proof.z.BoolVal(True))], [proof.z.BoolVal(False)])
        with patch.object(proof.z, "SolverFor") as create:
            create.return_value.check.return_value = proof.z.unknown
            with self.assertRaisesRegex(ValueError, "unresolved"):
                proof._prove([("unresolved", proof.z.BoolVal(True))], [])

    def test_report(self):
        expected = (HERE/"entry.json").read_bytes()
        data = json.loads(expected)
        self.assertEqual(data["verifier_sha256"], proof.digest((HERE/"entryproof.py").read_bytes()))
        self.assertEqual(data["driver_sha256"], proof.digest((HERE/"replay_entry.py").read_bytes()))
        self.assertEqual(data["body_verifier_sha256"], proof.BODY_VALIDATOR)
        self.assertEqual((data["images"], len(data["cases"])), (62,62))
        self.assertEqual(data["body_obligations"], 1037)
        self.assertEqual(data["maximum_total_stack_bytes"], 768)
        self.assertEqual(data["emulated_runs"], 62*len(RESULTS)+len(EXTRA))
        self.assertEqual(data["observed_body_calls"], data["observed_stores"])
        self.assertEqual(data["observed_stores"], 256*data["emulated_runs"])
        self.assertEqual(data["negative_controls"], controls(self.program, self.image))
        self.assertFalse(data["kernel_verified"] or data["loader_verified"] or data["native_execution"])
        for path in REPLAYS:
            self.assertEqual(path.read_bytes(), expected)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(add_help=False)
    parser.add_argument("--replay", type=Path, action="append", default=[])
    args, rest = parser.parse_known_args()
    REPLAYS = args.replay
    unittest.main(argv=[sys.argv[0], *rest])
