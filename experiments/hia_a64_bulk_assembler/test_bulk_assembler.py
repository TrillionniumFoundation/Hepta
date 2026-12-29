"""Offline checks for the distinct ARM64 borrow and bulk candidate."""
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
sys.path.insert(0, str(HERE))
import checked_bulk as gate
import qualify_bulk as q
from qualify_arm import checked, pin, record


class BulkTests(unittest.TestCase):
    def sample(self):
        raw = checked(HERE / "trial.hepta", q.TRIAL)
        data, image = gate.prepare(raw)
        self.assertEqual(data, raw)
        self.assertEqual(pin(image), q.ARM_APP)
        return raw, image

    def test_frozen_candidate(self):
        raw = checked(HERE / "bulk.hepta", q.PROGRAM)
        self.assertEqual(raw, q.assembly())
        _, image = gate.prepare(raw)
        self.assertEqual(image, q.src.oracle(raw))
        self.assertEqual(pin(image), q.PRODUCT)

    def test_host_checks_and_private_loan_profile(self):
        raw, _ = self.sample()
        for case, invalid in q.malformed(raw).items():
            with self.subTest(case=case), self.assertRaises(ValueError):
                gate.prepare(invalid)
        with self.assertRaisesRegex(ValueError, "explicit selfhost_exec"):
            gate.prepare(raw.replace(b"selfhost_exec", b"object"), numbered=True)
        with self.assertRaises(ValueError):
            gate.prepare(bytes(q.CAP+1))

    def test_explicit_renaming_only(self):
        raw, _ = self.sample()
        named = raw.replace(b"fn f0(", b"fn process(")
        with self.assertRaisesRegex(ValueError, "function process"):
            gate.prepare(named)
        view, image = gate.prepare(named, numbered=True)
        self.assertNotEqual(view, named)
        self.assertNotIn(b"process(", view)
        self.assertEqual(gate.prepare(view), (view, image))

    def test_mismatch_has_no_product(self):
        raw, image = self.sample()
        with TemporaryDirectory() as tmp:
            tool = Path(tmp) / "tool"
            emulator = Path(tmp) / "qemu"
            tool.write_bytes(b"stub")
            emulator.write_bytes(b"stub")
            with patch.object(gate.subprocess, "run") as run:
                with self.assertRaises(ValueError):
                    gate.emit(raw, tool, emulator)
                run.assert_not_called()
            with patch.object(gate, "PRODUCT", pin(b"stub")):
                process = SimpleNamespace(returncode=0, stdout=image[:-1], stderr=b"")
                with patch.object(gate.subprocess, "run", return_value=process), self.assertRaises(ValueError):
                    gate.emit(raw, tool, emulator)

    def test_trial_observation_and_case_digest(self):
        report = json.loads(checked(HERE / "observation.json",
                                    "caeaf5feb39b07162b9e05da46111139b3ba9564af790bf2af432ffc32c03b7f"))
        for name, digest in report["sources"].items():
            checked(HERE / name, digest)
        for i in range(4):
            self.assertEqual(report["tools"]["stage" + str(i)], q.PRODUCT)
        self.assertEqual(report["trial_statuses"], {"0":523, "86":25})
        self.assertEqual(report["malformed_refused"], 16)
        cases = []
        for frame in q.frames():
            raw, status, output = q.expected(frame)
            cases.append(dict(tool="trial", input=record(raw), output=record(output), status=status, label=list(frame)))
        for length in (0,7,8,15,23,31,39,47,48,303):
            cases.append(dict(tool="trial", input=record(bytes(length)), output=record(b""), status=86,
                              label=["short", length]))
        self.assertEqual(len(cases), 548)
        self.assertEqual(report["cases_sha256"], pin(json.dumps(cases, sort_keys=True, separators=(",", ":")).encode()))

    def test_originals_and_views_are_separate(self):
        report = json.loads(checked(HERE / "recheck.json",
                                    "a50cde8ccc275c3ea7f01f39021ca30a5157aa9ad257eaae284a8df19445c8dc"))
        self.assertEqual(report["counts"], {"direct":393, "numbered":33, "unsupported":30})
        self.assertEqual(report["explicit_selfhost_exec"], {"direct":74, "numbered":11})
        self.assertEqual(report["raw_status_counts"], {"0":393, "2":63})
        self.assertEqual(len(report["new_since_copy"]), 17)
        for row in report["previous_exclusions"]:
            if row["status"] != "direct":
                self.assertEqual(row["raw_status"], 2)
                self.assertEqual(row["raw_output"], record(b""))
            if row["status"] == "numbered":
                self.assertTrue(row["inverse_core_equal"])

    def test_checked_executable_subset(self):
        result = json.loads(checked(HERE / "checked.json",
                                    "1812a8a8ab7b3a7a7dd43fc45f8b276cf226886677646b14b70ac9c6891c1f5f"))
        self.assertEqual(result["counts"], {"direct": 74, "numbered": 11})
        self.assertEqual(len({row["path"] for row in result["rows"]}), 85)
        checked(HERE / "checked_inputs.py", result["driver_sha256"])
        checked(HERE / "checked_bulk.py", result["gate_sha256"])

    @unittest.skipUnless(find_spec("z3"), "z3-solver required for move proof")
    def test_move_and_negative_control(self):
        import prove_move as proof
        _, image = self.sample()
        observed = proof.prove(image)
        observed["counterexample"] = proof.prove(image, negative=True)
        expected = json.loads(checked(HERE / "proof.json",
                                      "28f9d01c0d329602e8cf0962099c1f4596e323cdd4498c58102e67e9ef5cd10b"))
        expected["z3"] = observed["z3"]
        self.assertEqual(observed, expected)
        with self.assertRaises(ValueError):
            proof.prove(image[:-1])


if __name__ == "__main__":
    unittest.main()
