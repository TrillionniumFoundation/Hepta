"""Offline unit tests, including the final-byte proof when z3-solver is present."""
from __future__ import annotations

from importlib.util import find_spec
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "hia_a64_assembler")]
import checked_copy as gate
import check_inventory as corpus
import qualify_copy as q
from qualify_arm import checked, pin


class CopyTests(unittest.TestCase):
    def sample(self, name):
        identity, target, _ = q.APPS[name]
        source = checked(HERE / (name + ".hepta"), identity)
        data = gate.admit(source)
        self.assertEqual(pin(data), target)
        return source, data

    def test_source_and_seed_profile(self):
        src = checked(HERE / "copy.hepta", q.SOURCE)
        self.assertEqual(src, q.extend.assembly())
        image = q.extend.src.oracle(src)
        self.assertEqual(image, gate.admit(src))
        self.assertEqual(pin(image), corpus.PRODUCT)

    def test_scope_and_type_failures(self):
        raw, _ = self.sample("identity")
        with self.assertRaisesRegex(ValueError, "explicit selfhost_exec"):
            gate.admit(raw.replace(b"selfhost_exec", b"object"))
        with self.assertRaises(ValueError):
            q.extend.src.oracle(raw)
        with self.assertRaises(ValueError):
            gate.admit(bytes((1 << 20) + 1))
        for label, mutated in q.invalid(raw).items():
            with self.subTest(case=label), self.assertRaises(ValueError):
                gate.admit(mutated)

    def test_no_output_on_untrusted_tool_or_machine_disagreement(self):
        raw, expected = self.sample("window")
        with TemporaryDirectory() as tmp:
            tool = Path(tmp) / "tool"
            emulator = Path(tmp) / "emulator"
            emulator.write_bytes(b"controlled test stub")
            tool.write_bytes(b"untrusted")
            with patch.object(gate.subprocess, "run") as call:
                with self.assertRaises(ValueError):
                    gate.emit(raw, tool, emulator)
                call.assert_not_called()
            with patch.object(gate, "PRODUCT", pin(tool.read_bytes())):
                for rc, stdout, stderr in [(0, expected[:-1], b""), (0, expected, b"warning"), (2, expected, b"")]:
                    control = SimpleNamespace(returncode=rc, stdout=stdout, stderr=stderr)
                    with patch.object(gate.subprocess, "run", return_value=control), self.assertRaises(ValueError):
                        gate.emit(raw, tool, emulator)

    def test_recorded_machine_results(self):
        data = json.loads(checked(HERE / "observation.json",
                                  "c3bdc0e23037be492147af8fb2ae47ad9fc01d9ace4d1447679402c9c1e23b70"))
        for path, sha in data["sources"].items():
            checked(HERE / path, sha)
        for i in range(4):
            self.assertEqual(data["tools"]["stage" + str(i)], corpus.PRODUCT)
        expected = [(tool, pin(raw), pin(output), rc) for tool, raw, output, rc, _ in q.cases()]
        observed = [(r["tool"], r["input"]["sha256"], r["output"]["sha256"], r["status"])
                    for r in data["calls"] if r["tool"] in q.APPS]
        self.assertEqual(expected, observed)
        self.assertEqual(len(data["calls"]), 60)

    def test_corpus_counts_and_raw_status(self):
        result = json.loads(checked(HERE / "recheck.json",
                                    "ff585b4d4b35a1a3260da784f70ba6966a6cf7cfa4aacb193325195ec51b552c"))
        self.assertEqual(result["counts"], {"direct": 379, "numbered": 30, "unsupported": 47})
        self.assertEqual(result["raw_status_counts"], {"0": 379, "2": 77})
        self.assertEqual(result["original_rows_sha256"], corpus.ORIGINAL)
        self.assertEqual(len(result["newly_admitted"]), 16)
        checked(HERE / "inputs.txt", corpus.INPUTS)
        for row in result["previous_exclusions"]:
            if row["status"] == "numbered":
                self.assertTrue(row["inverse_core_equal"])
            if row["status"] != "direct":
                self.assertEqual(row["raw_status"], 2)
                self.assertEqual(row["raw_output"]["bytes"], 0)

    @unittest.skipUnless(find_spec("z3"), "install z3-solver to replay the proof")
    def test_proof_and_mutation(self):
        import prove_copy as proof
        _, image = self.sample("window")
        expected = json.loads((HERE / "proof.json").read_text())
        report = proof.prove(image)
        report["counterexample"] = proof.prove(image, negative=True)
        expected["z3"] = report["z3"]
        self.assertEqual(report, expected)
        with self.assertRaises(ValueError):
            proof.prove(bytes([image[0] ^ 1]) + image[1:])


if __name__ == "__main__":
    unittest.main()
