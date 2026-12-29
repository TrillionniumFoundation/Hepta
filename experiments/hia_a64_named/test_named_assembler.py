"""Offline name-aware assembler checks, without starting an external executable."""
from __future__ import annotations

import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import checked_named as gate
import qualify_named as trial
from qualify_arm import checked, pin


class NativeNameTests(unittest.TestCase):
    def setUp(self):
        self.base = checked(trial.src.ROOT / "experiments/hia_assembler_android/toggle.hepta", trial.TOGGLE)

    def test_assembly_and_original_encoder(self):
        raw = checked(HERE/"named.hepta", trial.SOURCE)
        self.assertEqual(raw, trial.assembly())
        expected = trial.src.oracle(raw)
        self.assertEqual(pin(expected), gate.PRODUCT)
        self.assertEqual(gate.prepare(raw), expected)

    def test_namespaces_and_same_bucket(self):
        def bucket(word):
            h = 0
            for byte in word:
                h = (h*131 + byte) & 8191
            return h
        self.assertEqual(bucket(b"agX"), bucket(b"baa"))
        for name, sample in trial.positive(self.base).items():
            with self.subTest(name=name):
                self.assertEqual(pin(gate.prepare(sample)), trial.ARM_APP)

    def test_raw_bytes_are_the_only_assembler_input(self):
        with TemporaryDirectory() as tmp:
            tool = Path(tmp)/"tool"
            emulator = Path(tmp)/"emulator"
            tool.write_bytes(b"test double")
            emulator.write_bytes(b"test emulator")
            with patch.object(gate, "PRODUCT", pin(tool.read_bytes())):
                good = gate.prepare(self.base)
                result = SimpleNamespace(returncode=0, stdout=good, stderr=b"")
                with patch.object(gate.subprocess, "run", return_value=result) as call:
                    self.assertEqual(gate.emit(self.base, tool, emulator), good)
                    self.assertEqual(call.call_args.kwargs["input"], self.base)
                    result.stdout = good[:-1]
                    with self.assertRaisesRegex(ValueError, "different ELF"):
                        gate.emit(self.base, tool, emulator)

    def test_all_limits(self):
        for name, count in trial.LIMITS.items():
            with self.subTest(size=name):
                self.assertTrue(gate.prepare(trial.capacity(self.base, name, count)))
                with self.assertRaises(ValueError):
                    gate.prepare(trial.capacity(self.base, name, count+1))

    def test_unknown_and_duplicate_names(self):
        for label, raw in trial.negative(self.base).items():
            with self.subTest(name=label), self.assertRaises(ValueError):
                gate.prepare(raw)
        with self.assertRaisesRegex(ValueError, "explicit selfhost_exec"):
            gate.prepare(self.base.replace(b"selfhost_exec", b"object"))

    def test_raw_inventory(self):
        inventory = json.loads(checked(HERE/"inventory.json",
                                      "80378783a352dae028d216fb4534bebe98c94b32cfc491af89a6350ec670db4b"))
        self.assertEqual(inventory["counts"], {"direct": 426, "unsupported": 30})
        self.assertEqual(inventory["raw_statuses"], {"0": 426, "2": 30})
        self.assertEqual(inventory["explicit_selfhost_exec"], 85)
        self.assertEqual(len(inventory["newly_direct"]), 33)
        self.assertEqual(inventory["host_rewritten_inputs"], 0)
        checked(HERE/"named_inventory.py", inventory["driver_sha256"])
        checked(HERE/"checked_named.py", inventory["checked_api_sha256"])

    def test_qualification(self):
        record = json.loads(checked(HERE/"observation.json",
                                   "51cd042ba2dd5250b40924397d2139a927edc336bc6a33c00814663300b07d04"))
        self.assertEqual(len(record["calls"]), 42)
        self.assertEqual(record["negative_controls"], 13)
        self.assertEqual(record["host_rewritten_inputs"], 0)
        for key, digest in record["sources"].items():
            checked(HERE/key, digest)
        for i in range(4):
            self.assertEqual(record["tools"]["stage"+str(i)], gate.PRODUCT)
        self.assertEqual(record["tools"]["toggle"], trial.ARM_APP)


if __name__ == "__main__":
    unittest.main()
