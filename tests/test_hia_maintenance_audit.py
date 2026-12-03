"""Private-input and cost-boundary controls, not a maintenance experiment.

Only existing neutral Core and judge boundary fixtures are reused. No provider,
MCP endpoint, qualified parent, hidden maintenance task or native qualification
is fabricated. Physical files below test complete readback and refusal only.
"""
from copy import deepcopy
from hashlib import sha256
import importlib.util
import json
import os
from pathlib import Path
import tempfile
import time
import unittest
from unittest.mock import patch
from types import SimpleNamespace

from tools import hia_maintenance_audit as audit
from tools.hia_maintenance_evidence import Evidence, encoded


def module(name):
    path = Path(__file__).with_name(name + ".py")
    spec = importlib.util.spec_from_file_location("audit_boundary_" + name, path)
    result = importlib.util.module_from_spec(spec)
    exec(compile(path.read_bytes(), str(path), "exec"), result.__dict__)
    return result


cell_fixture = module("test_hia_maintenance_cell")
judge_fixture = module("test_hia_maintenance_judge")


def h(label):
    return sha256(("AUDIT_INPUT_CONTROL_ONLY:" + label).encode()).hexdigest()


def fixtures():
    public = cell_fixture.task()
    registration, unused = judge_fixture.fixture()
    registration.update(task_id=public["id"], domain=deepcopy(public["admissible_edit_domain"]["variants"]))
    cases = deepcopy(public["public_workload"]["cases"])
    sets = audit.check_sets(public, cases)
    registration["check_sets"] = {name: {"sha256": sha256(encoded(rows)).hexdigest(), "cases": len(rows)}
                                  for name, rows in sets.items()}
    private = {"schema": audit.PRIVATE_SCHEMA, "task_id": public["id"], "phase": "heldout",
               "public_sha256": sha256(encoded(public)).hexdigest(), "registration": registration,
               "oracle_cases": cases}
    selected = {key: private[key] for key in ("task_id", "phase", "public_sha256")}
    selected["private_bundle"] = audit.pin(encoded(private))
    rows = [selected]
    for n in range(1, 10):
        rows.append({"task_id": "unexecuted-byte-fixture." + str(n),
                     "phase": "calibration" if n < 3 else "heldout",
                     "public_sha256": h("public." + str(n)), "private_bundle": {"bytes": 1, "sha256": h(str(n))}})
    commitment = {"schema": audit.COMMITMENT_SCHEMA, "protocol_sha256": registration["protocol_sha256"], "tasks": rows}
    plan = {"cells": [{"phase": row["phase"], "public": {"sha256": row["public_sha256"]}}
                      for row in rows for unused in range(4)],
            "audit_commitment_sha256": sha256(encoded(commitment)).hexdigest()}
    return public, private, selected, commitment, plan


class AuditPrivateBoundaryControls(unittest.TestCase):
    def test_complete_manifest_is_bound_to_all_original_public_identities(self):
        public, private, selected, commitment, plan = fixtures()
        self.assertEqual(audit.checked_commitment(encoded(commitment), plan["audit_commitment_sha256"], plan), commitment)
        result, sets = audit.checked_private(encoded(private), selected, commitment, public)
        self.assertEqual(result, private)
        self.assertEqual(set(sets), set(audit.judge.CHECKS))

    def test_manifest_omission_duplication_phase_and_private_path_cannot_hide(self):
        changes = (lambda x: x["tasks"].pop(), lambda x: x["tasks"].append(deepcopy(x["tasks"][0])),
                   lambda x: x["tasks"][1].update(public_sha256=x["tasks"][0]["public_sha256"], phase="heldout"),
                   lambda x: x["tasks"][0].update(phase="calibration"),
                   lambda x: x["tasks"][0]["private_bundle"].update(path="/private/oracle"),
                   lambda x: x["tasks"][0]["private_bundle"].update(bytes=True))
        for change in changes:
            unused, private, selected, commitment, plan = fixtures()
            change(commitment)
            with self.subTest(change=change), self.assertRaises(ValueError):
                audit.checked_commitment(encoded(commitment), sha256(encoded(commitment)).hexdigest(), plan)

    def test_future_private_replacement_cannot_keep_original_learner_commitment(self):
        public, private, selected, commitment, plan = fixtures()
        private["oracle_cases"][0]["expected"]["values"][0] = 4
        with self.assertRaisesRegex(ValueError, "original learner-plan commitment"):
            audit.checked_private(encoded(private), selected, commitment, public)
        commitment["tasks"][0]["private_bundle"] = audit.pin(encoded(private))
        with self.assertRaises(ValueError):
            audit.checked_commitment(encoded(commitment), plan["audit_commitment_sha256"], plan)

    def test_self_consistent_rewritten_domain_or_check_subset_is_refused(self):
        changes = (lambda p: p["registration"]["domain"].reverse(),
                   lambda p: p["registration"]["check_sets"]["recovery"].update(cases=1),
                   lambda p: p["registration"]["check_sets"]["semantic"].update(sha256=h("other")),
                   lambda p: p["registration"].update(cohort="calibration"),
                   lambda p: p.update(public_sha256=h("different public")))
        for change in changes:
            public, private, selected, commitment, unused = fixtures()
            change(private); selected["private_bundle"] = audit.pin(encoded(private))
            with self.subTest(change=change), self.assertRaises(ValueError):
                audit.checked_private(encoded(private), selected, commitment, public)

    def test_unknown_submission_or_plain_dict_cannot_open_even_the_private_manifest(self):
        with patch.object(audit.runner, "read_reference", side_effect=AssertionError("private input opened")) as reader:
            with self.assertRaisesRegex(ValueError, "readback capability"):
                audit.read_private({"all_four_original_submissions_closed": True}, {}, {}, {},
                                   interval={"deadline_ns": 1}, evidence=None)
            self.assertEqual(reader.call_count, 0)

    def test_expired_actual_capability_refuses_before_private_file_open(self):
        # A deliberately broken capability exercises only the read gate. It
        # has no arm outputs and cannot authenticate any real observation.
        capability = object.__new__(audit.submissions.ClosedSubmissionSet)
        capability._binding = {"audit_deadline_ns": 10}
        capability._broken = True
        with patch.object(audit.runner, "read_reference", side_effect=AssertionError("private input opened")) as reader:
            with self.assertRaises(audit.submissions.UnsettledSubmissions):
                audit.read_private(capability, {}, {}, {}, interval={"deadline_ns": 10}, evidence=None)
            self.assertEqual(reader.call_count, 0)

    def test_unresolved_parent_cannot_be_relabelled_as_qualified(self):
        with patch.object(audit.runner, "read_regular", side_effect=AssertionError("parent file opened")) as reader:
            with self.assertRaisesRegex(ValueError, "actual parent reader"):
                audit.parent_registration(SimpleNamespace(check_parent=lambda: {"status": "PASS"}))
            self.assertEqual(reader.call_count, 0)

    def test_already_present_hidden_bytes_and_symlinks_refuse_without_reading(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = root / "private.json"
            raw = b"this is a physical input gate fixture only"
            path.write_bytes(raw); path.chmod(0o400)
            reference = {"path": str(path), **audit.pin(raw), "mode": 0o400}
            with patch.object(audit.runner, "read_reference", side_effect=AssertionError("private bytes read")):
                with self.assertRaisesRegex(ValueError, "already existed"):
                    audit.private_input_absent(reference)
                path.unlink(); path.symlink_to(root / "missing")
                with self.assertRaisesRegex(ValueError, "already existed"):
                    audit.private_input_absent(reference)

    def test_absent_private_input_preserves_its_original_reference_and_directory(self):
        with tempfile.TemporaryDirectory() as tmp:
            reference = {"path": str(Path(tmp) / "private.json"), "bytes": 1, "sha256": h("committed"), "mode": 0o400}
            absent = audit.private_input_absent(reference)
            reference["sha256"] = h("replacement")
            self.assertNotEqual(absent.reference, reference)
            self.assertFalse(absent.received)
            self.assertEqual(absent.parent_physical[3], os.geteuid())

    def test_original_absence_cannot_be_received_through_an_unclosed_dict(self):
        with tempfile.TemporaryDirectory() as tmp:
            reference = {"path": str(Path(tmp) / "private.json"), "bytes": 1, "sha256": h("committed"), "mode": 0o400}
            absent = audit.private_input_absent(reference)
            with patch.object(audit.runner, "read_reference", side_effect=AssertionError("private bytes read")) as reader:
                with self.assertRaisesRegex(ValueError, "actual closed submissions"):
                    audit.receive_private(absent, {"closed": True}, interval={"deadline_ns": 1}, evidence=None)
                self.assertEqual(reader.call_count, 0)


class AuditOriginalClockAndCostControls(unittest.TestCase):
    def test_original_owner_interval_cannot_be_reset_extended_or_rebooted(self):
        now, boot = 1_000_000_000, audit.runner.boot_id()
        original = {"origin_ns": now, "deadline_ns": now + audit.WORK_NS, "boot_id": boot}
        with patch.object(audit.time, "monotonic_ns", return_value=now + 1):
            self.assertEqual(audit.original_interval(original), original)
            for changes in ({"origin_ns": now + 2}, {"deadline_ns": now + audit.WORK_NS + 1},
                            {"origin_ns": True}, {"boot_id": "another-boot"}, {"extra_allowance": 1}):
                with self.subTest(changes=changes), self.assertRaises(ValueError):
                    audit.original_interval({**original, **changes})

    def test_native_check_sets_keep_complete_workload_product_and_recovery(self):
        public, private, unused, commitment, plan = fixtures()
        public["public_workload"]["repetitions"] = 3
        public["objective"]["future_workload_batches"] = 7
        rows = audit.check_sets(public, private["oracle_cases"])
        self.assertEqual(rows["use"][0]["repetitions"], 21)
        self.assertEqual(rows["use"][0]["cases"], public["public_workload"]["cases"])
        self.assertEqual(len(rows["recovery"]), 5)

    def test_actual_transition_failure_keeps_its_elapsed_time_and_original_unknown(self):
        with tempfile.TemporaryDirectory() as tmp:
            evidence = Evidence(Path(tmp) / "evidence")
            backend = SimpleNamespace(evidence=evidence, journal=SimpleNamespace(deadline_ns=500))
            report = {"transition_events": []}
            def fail():
                raise audit.PendingOutcome("original adoption pending")
            with patch.object(audit.time, "monotonic_ns", side_effect=(100, 200)):
                with self.assertRaises(audit.PendingOutcome):
                    audit.measured_action(backend, "deployment", "candidate.1", {"final_sha256": h("image")}, fail, report)
            self.assertEqual(len(report["transition_events"]), 1)
            row = report["transition_events"][0]
            self.assertEqual((row["start_ns"], row["end_ns"], row["status"]), (100, 200, "unknown"))
            self.assertIsNone(row["receipt_sha256"])

    def test_late_success_does_not_purchase_a_new_transition_interval(self):
        with tempfile.TemporaryDirectory() as tmp:
            evidence = Evidence(Path(tmp) / "evidence")
            backend = SimpleNamespace(evidence=evidence, journal=SimpleNamespace(deadline_ns=199))
            report = {"transition_events": []}
            with patch.object(audit.time, "monotonic_ns", side_effect=(100, 200, 201)):
                with self.assertRaisesRegex(ValueError, "original audit deadline"):
                    audit.measured_action(backend, "recovery", "candidate.2", {"final_sha256": h("image")},
                                          lambda: {"fixture_only": True}, report)
            self.assertEqual(report["transition_events"][0]["status"], "unknown")
            self.assertEqual(report["transition_events"][0]["end_ns"], 201)
            actual = report["transition_events"][0]["actual_return_receipt_sha256"]
            self.assertEqual(evidence.get(actual), encoded({"fixture_only": True}))

    def test_full_native_bundle_retains_original_failure_outputs_and_refuses_links(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); source = root / "original"; source.mkdir()
            (source / "stderr").write_bytes(b"original failure\n")
            (source / "stdout").write_bytes(b"")
            evidence = Evidence(root / "evidence")
            rows = audit.retain_bundle(evidence, source)
            self.assertEqual(len(rows), 2)
            self.assertEqual({row["sha256"] for row in rows}, {sha256(b"").hexdigest(), sha256(b"original failure\n").hexdigest()})
            (source / "redirect").symlink_to(source / "stderr")
            with self.assertRaises((ValueError, OSError)):
                audit.retain_bundle(evidence, source)

    def test_native_bundle_detects_same_path_replacement_after_content_address_capture(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); source = root / "original"; source.mkdir()
            (source / "stdout").write_bytes(b"first")
            evidence = Evidence(root / "evidence")
            rows = audit.retain_bundle(evidence, source)
            object_path = evidence.root / "objects" / rows[0]["sha256"]
            object_path.chmod(0o600); object_path.write_bytes(b"other"); object_path.chmod(0o400)
            with self.assertRaises(ValueError):
                audit.retain_bundle(evidence, source)


if __name__ == "__main__":
    unittest.main()
