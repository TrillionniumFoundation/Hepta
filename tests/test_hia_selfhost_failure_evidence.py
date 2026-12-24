"""Synthetic stopped-child evidence controls; no cold/native/solver calls."""
from __future__ import annotations

import copy
from hashlib import sha256
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from tools import hia_selfhost_failure_evidence as evidence


def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, sort_keys=True) + "\n")


def fixture(root):
    output = root / "cold.json"
    directory = output.with_suffix(".cold")
    qualification = directory / "qualification.evidence"
    qualification.mkdir(parents=True)
    result = {"status": "FAIL", "returncode": -9, "wall_elapsed_ns": 180450289132,
              "checks": {"nested_full_qualification_pass": False},
              "process_owner": {"status": "QUALIFICATION_TIMEOUT", "timed_out": True,
                  "qualification_seconds": 180, "cleanup_seconds": 3,
                  "cleanup": {"complete": True, "observed_echild": True,
                              "leader_reaped": True, "remaining_direct_children": [], "errors": []}}}
    write_json(output, result)
    write_json(directory / "process-owner.json", result["process_owner"])
    rows = [{"family": family, "compiler_label": label, "state": "pending"}
            for family in evidence.QUALIFICATION_FAMILIES for label in ("original", "modified")]
    for row in rows[:2]:
        row["state"] = "completed"
        stem = "phase-" + row["family"] + "-" + row["compiler_label"]
        write_json(qualification / (stem + ".request.json"), row)
        write_json(qualification / (stem + ".process.json"), {
            **row, "schema": "hepta.hia.selfhost-phase-process.v1", "worker_pid": 123,
            "returncode": 0, "started_monotonic_ns": 100, "completed_monotonic_ns": 120,
            "wall_elapsed_ns": 20, "archive_requested_monotonic_ns": 121,
            "archive_slot_acquired_monotonic_ns": 122, "archive_started_monotonic_ns": 125,
            "archive_completed_monotonic_ns": 130,
            "native_transport_profile": {"schema": "hepta.hia.native-transport-profile.v1",
                "calls": 3, "returned": 2, "timeouts": 1, "stdin_bytes_offered": 700,
                "excluded_unbounded_payload": "x" * 1000},
            "report_sha256": "1" * 64})
    index = {"schema": "hepta.hia.selfhost-phase-index.v1", "phases": rows,
             "completed": 2, "exceptions": 0}
    write_json(qualification / "phase-index.json", index)
    write_json(qualification / "reference-core.worker.json", {
        "schema": "hepta.hia.selfhost-independent-reference-process.v1", "family": "core",
        "before_B0": True, "worker_pid": 22, "wall_elapsed_ns": 50,
        "source_manifest_sha256": "2" * 64, "reference_sha256": "3" * 64})
    write_json(qualification / "B0.receipt.json", {
        "source_sha256": "4" * 64, "artifact_sha256": "5" * 64, "seed_only": True})
    return output, result, index


@unittest.skipUnless(os.name == "posix", "cold owner evidence uses POSIX file custody")
class ColdFailureEvidenceTests(unittest.TestCase):
    def test_existing_cold_test_wrapper_uses_explicit_retention(self):
        from tests.test_hia_selfhost_contract import cold_failure_diagnostic
        with tempfile.TemporaryDirectory() as root_name:
            root = Path(root_name)
            output, result, index = fixture(root / "ephemeral")
            retained = root / "retained"
            with patch.dict(os.environ, {evidence.EVIDENCE_ENV: str(retained)}):
                report = cold_failure_diagnostic(output, result)
            self.assertEqual(report["status"], "FAIL")
            self.assertEqual(report["process_owner"]["qualification_seconds"], 180)
            self.assertEqual(report["process_owner"]["cleanup_seconds"], 3)
            self.assertEqual(report["phase_index_document"], index)
            self.assertTrue((retained / "SUMMARY.json").is_file())

    def test_complete_existing_index_and_timing_survive_temporary_cleanup(self):
        with tempfile.TemporaryDirectory() as root_name:
            root = Path(root_name)
            retained = root / "retained"
            with tempfile.TemporaryDirectory(dir=root) as ephemeral:
                output, result, index = fixture(Path(ephemeral))
                original = copy.deepcopy(result)
                raw_index = (output.with_suffix(".cold") / "qualification.evidence/phase-index.json").read_bytes()
                report = evidence.cold_failure_evidence(output, result, destination=retained)
                self.assertEqual(result, original)
                self.assertEqual(report["status"], "FAIL")
                self.assertEqual(report["phase_index_document"], index)
                self.assertEqual(report["retention"]["state"], "retained")
                self.assertFalse(report["qualification_authority"])
            self.assertFalse(output.exists())
            saved = retained / "artifacts/qualification.evidence/phase-index.json"
            self.assertEqual(saved.read_bytes(), raw_index)
            self.assertEqual(json.loads((retained / "SUMMARY.json").read_bytes())["status"], "FAIL")
            self.assertEqual(report["files"]["qualification.evidence/phase-index.json"]["source_sha256"],
                             sha256(raw_index).hexdigest())
            self.assertEqual(len(report["phase_observations"]), 38)
            self.assertEqual(report["limits"]["fixed_candidate_files"], 107)
            self.assertEqual(len(report["files"]), 107)
            self.assertEqual(report["phase_observations"][0]["recorded_worker"]["archive_completed_monotonic_ns"], 130)
            self.assertEqual(report["phase_observations"][0]["recorded_worker"]["archive_started_monotonic_ns"], 125)
            profile = report["phase_observations"][0]["native_transport_profile"]
            self.assertEqual(profile["calls"], 3)
            self.assertEqual(profile["stdin_bytes_offered"], 700)
            self.assertNotIn("excluded_unbounded_payload", profile)
            self.assertIsNone(report["phase_observations"][2]["native_transport_profile"])
            self.assertIsNone(report["phase_observations"][2]["recorded_worker"])
            self.assertEqual(report["reference_observations"][-1]["recorded_reference"]["wall_elapsed_ns"], 50)
            self.assertEqual(report["generation_observations"][0]["recorded_identity"]["artifact_sha256"], "5" * 64)

    def test_no_read_or_output_before_every_cleanup_condition(self):
        with tempfile.TemporaryDirectory() as root_name:
            output, result, _ = fixture(Path(root_name) / "ephemeral")
            for field, value in (("complete", False), ("observed_echild", False), ("leader_reaped", False),
                                 ("remaining_direct_children", [7]), ("errors", ["unreaped"])):
                with self.subTest(field=field), patch.object(evidence, "_snapshot") as snapshot:
                    changed = copy.deepcopy(result)
                    changed["process_owner"]["cleanup"][field] = value
                    report = evidence.cold_failure_evidence(output, changed, destination=Path(root_name) / "retained")
                    snapshot.assert_not_called()
                    self.assertEqual(report["status"], "FAIL")
                    self.assertIn("not_read", report["capture_state"])
                    self.assertFalse((Path(root_name) / "retained").exists())

    def test_pass_has_no_capture_or_output(self):
        checks = {"actual_pass": True}
        with patch.object(evidence, "_snapshot") as snapshot:
            result = evidence.cold_failure_evidence("absent.json", {
                "status": "COLD_SELFHOST_REPLAY_PASS", "checks": checks}, destination="absent")
        snapshot.assert_not_called()
        self.assertEqual(result, checks)

    def test_existing_destination_is_never_overwritten(self):
        with tempfile.TemporaryDirectory() as root_name:
            root = Path(root_name)
            output, result, _ = fixture(root / "ephemeral")
            retained = root / "retained"
            retained.mkdir()
            (retained / "sentinel").write_bytes(b"original evidence")
            report = evidence.cold_failure_evidence(output, result, destination=retained)
            self.assertEqual(report["retention"]["state"], "failed")
            self.assertEqual(report["status"], "FAIL")
            self.assertEqual(list(retained.iterdir()), [retained / "sentinel"])
            self.assertEqual((retained / "sentinel").read_bytes(), b"original evidence")

    def test_exact_index_limit_and_over_limit_are_distinguished(self):
        with tempfile.TemporaryDirectory() as root_name:
            output, result, _ = fixture(Path(root_name))
            path = output.with_suffix(".cold") / "qualification.evidence/phase-index.json"
            raw = b'{"padding":"' + b"a" * (evidence.INDEX_BYTES - 14) + b'"}'
            self.assertEqual(len(raw), evidence.INDEX_BYTES)
            for extra in (b"", b" "):
                with self.subTest(extra=len(extra)):
                    path.write_bytes(raw + extra)
                    report = evidence.cold_failure_evidence(output, result)
                    row = report["files"]["qualification.evidence/phase-index.json"]
                    self.assertEqual(row["captured_bytes"], evidence.INDEX_BYTES)
                    self.assertEqual(row["complete_file"], not extra)
                    self.assertEqual(row["truncated"], bool(extra))
                    if extra:
                        self.assertIsNone(report["phase_index_document"])
                        self.assertNotIn("source_sha256", row)
                    self.assertEqual(path.read_bytes(), raw + extra)

    def test_total_capture_budget_cannot_be_exceeded(self):
        with tempfile.TemporaryDirectory() as root_name:
            output, result, _ = fixture(Path(root_name))
            with patch.object(evidence, "TOTAL_BYTES", 100):
                report = evidence.cold_failure_evidence(output, result)
            self.assertEqual(report["captured_bytes"], 100)
            self.assertEqual(report["read_budget_charged_bytes"], 100)
            self.assertIsNone(report["phase_index_document"])
            self.assertTrue(report["missing_or_truncated_are_not_results"])

    def test_realistic_large_reference_has_a_separate_bounded_capacity(self):
        with tempfile.TemporaryDirectory() as root_name:
            output, result, _ = fixture(Path(root_name))
            name = "qualification.evidence/reference-names.worker.json"
            path = output.with_suffix(".cold") / name
            write_json(path, {"family": "names", "reference": "x" * (evidence.FILE_BYTES + 1),
                              "reference_sha256": "6" * 64, "wall_elapsed_ns": 987})
            report = evidence.cold_failure_evidence(output, result)
            row = report["files"][name]
            self.assertGreater(row["source_bytes"], evidence.FILE_BYTES)
            self.assertLessEqual(row["captured_bytes"], evidence.REFERENCE_BYTES)
            self.assertTrue(row["complete_file"])
            reference = next(item["recorded_reference"] for item in report["reference_observations"]
                             if item["family"] == "names")
            self.assertEqual(reference["reference_sha256"], "6" * 64)
            self.assertEqual(reference["wall_elapsed_ns"], 987)

    def test_seed_identity_is_captured_before_reference_budget_exhaustion(self):
        with tempfile.TemporaryDirectory() as root_name:
            output, result, _ = fixture(Path(root_name))
            for family in ("exports", "names"):
                write_json(output.with_suffix(".cold") / ("qualification.evidence/reference-" + family + ".worker.json"),
                           {"family": family, "reference": "x" * 700000})
            with patch.object(evidence, "TOTAL_BYTES", evidence.FILE_BYTES):
                report = evidence.cold_failure_evidence(output, result)
            self.assertEqual(report["captured_bytes"], evidence.FILE_BYTES)
            self.assertEqual(report["generation_observations"][0]["recorded_identity"]["artifact_sha256"], "5" * 64)
            self.assertTrue(report["files"]["qualification.evidence/reference-names.worker.json"]["truncated"])

    def test_reference_exact_and_exceeded_capacity_remain_distinct(self):
        with tempfile.TemporaryDirectory() as root_name:
            output, result, _ = fixture(Path(root_name))
            name = "qualification.evidence/reference-names.worker.json"
            path = output.with_suffix(".cold") / name
            prefix = b'{"family":"names","reference":"'
            suffix = b'","reference_sha256":"' + b"7" * 64 + b'"}'
            raw = prefix + b"x" * (evidence.REFERENCE_BYTES - len(prefix) - len(suffix)) + suffix
            self.assertEqual(len(raw), evidence.REFERENCE_BYTES)
            for extra in (b"", b" "):
                with self.subTest(extra=len(extra)):
                    path.write_bytes(raw + extra)
                    report = evidence.cold_failure_evidence(output, result)
                    row = report["files"][name]
                    reference = next(item["recorded_reference"] for item in report["reference_observations"]
                                     if item["family"] == "names")
                    self.assertEqual(row["complete_file"], not extra)
                    self.assertEqual(row["captured_bytes"], evidence.REFERENCE_BYTES)
                    if extra:
                        self.assertIsNone(reference)
                        self.assertNotIn("source_sha256", row)
                    else:
                        self.assertEqual(reference["reference_sha256"], "7" * 64)

    def test_log_tail_is_explicitly_a_slice(self):
        with tempfile.TemporaryDirectory() as root_name:
            output, result, _ = fixture(Path(root_name))
            raw = b"first" * 1000 + b"last"
            (output.with_suffix(".cold") / "stdout.log").write_bytes(raw)
            report = evidence.cold_failure_evidence(output, result)
            row = report["files"]["stdout.log"]
            self.assertEqual(row["slice_offset"], len(raw) - evidence.LOG_BYTES)
            self.assertEqual(row["captured_sha256"], sha256(raw[-evidence.LOG_BYTES:]).hexdigest())
            self.assertTrue(row["truncated"])
            self.assertNotIn("source_sha256", row)

    def test_malformed_or_missing_index_is_retained_without_fabricated_results(self):
        with tempfile.TemporaryDirectory() as root_name:
            output, result, _ = fixture(Path(root_name))
            path = output.with_suffix(".cold") / "qualification.evidence/phase-index.json"
            path.write_bytes(b'{"phases":')
            malformed = evidence.cold_failure_evidence(output, result)
            self.assertIsNone(malformed["phase_index_document"])
            self.assertIn("json_error", malformed["files"]["qualification.evidence/phase-index.json"])
            path.unlink()
            missing = evidence.cold_failure_evidence(output, result)
            self.assertIsNone(missing["phase_index_document"])
            self.assertEqual(missing["files"]["qualification.evidence/phase-index.json"]["state"], "missing")
            self.assertIsNone(missing["phase_observations"][2]["recorded_worker"])

    def test_child_report_paths_are_not_followed(self):
        with tempfile.TemporaryDirectory() as root_name:
            root = Path(root_name)
            output, result, index = fixture(root / "ephemeral")
            witness = root / "must-not-read"
            witness.write_bytes(b"outside witness payload")
            index["phases"][2]["process_receipt"] = str(witness)
            write_json(output.with_suffix(".cold") / "qualification.evidence/phase-index.json", index)
            report = evidence.cold_failure_evidence(output, result)
            self.assertIsNone(report["phase_observations"][2]["recorded_worker"])
            self.assertNotIn(str(witness), [row["source"] for row in report["files"].values()])

    def test_symlink_and_fifo_are_not_read(self):
        with tempfile.TemporaryDirectory() as root_name:
            root = Path(root_name)
            output, result, _ = fixture(root / "ephemeral")
            path = output.with_suffix(".cold") / "qualification.evidence/phase-index.json"
            path.unlink()
            witness = root / "witness"
            witness.write_text("do not follow")
            path.symlink_to(witness)
            report = evidence.cold_failure_evidence(output, result)
            self.assertEqual(report["files"]["qualification.evidence/phase-index.json"]["state"], "unavailable")
            path.unlink()
            os.mkfifo(path)
            report = evidence.cold_failure_evidence(output, result)
            self.assertEqual(report["files"]["qualification.evidence/phase-index.json"]["state"], "unavailable")

    def test_destination_must_be_explicit_and_outlive_temporary_output(self):
        with tempfile.TemporaryDirectory() as root_name:
            output, result, _ = fixture(Path(root_name))
            for destination in (Path("relative-output"), output.parent / "will-be-deleted"):
                with self.subTest(destination=str(destination)):
                    report = evidence.cold_failure_evidence(output, result, destination=destination)
                    self.assertEqual(report["retention"]["state"], "failed")
                    self.assertEqual(report["status"], "FAIL")
                    self.assertFalse(destination.exists())


if __name__ == "__main__":
    unittest.main()
