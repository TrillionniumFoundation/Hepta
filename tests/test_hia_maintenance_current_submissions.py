"""Neutral current-layout consumer controls; no study or parent qualification.

The existing synthetic app-server fixture supplies actual temporary files and
complete protocol bytes. No model, native executable, MCP endpoint, qualified
F/D/R parent, private task or study outcome is created by these controls.
"""
from copy import deepcopy
from hashlib import sha1, sha256
import os
from pathlib import Path
import sys
import tempfile
import time
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from tools import hia_maintenance_current_submissions as subject
from tools import hia_maintenance_current_runner as runner
from tools import hia_maintenance_app_server_readback as provider_readback
from tools import hia_maintenance_provider as prompt
from tools import hia_maintenance_audit as historical_audit
from tests.test_hia_maintenance_app_server_readback import NeutralOriginal, file_ref, put

ROOT = Path(subject.__file__).resolve().parents[1]


class CurrentSubmissionControls(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix="hia-current-submission-neutral-")
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()

    def deadline(self):
        return time.monotonic_ns()+30_000_000_000

    def original(self, *, content_refused=False, late=False):
        public = {key: "neutral-public-only" for key in prompt.PUBLIC_FIELDS}
        public["id"] = "neutral-not-a-registered-task"
        grammar = "neutral grammar only"
        costs = {"original": {"wall_ns": 180_000_000_000, "model_tokens": 32768},
            "observed_known_model_tokens": 0, "model_usage_complete": True,
            "observed_wall_ns": 500_000, "remaining_wall_ns": 179_999_500_000,
            "remaining_tokens": 32768}
        request = prompt.request_document(public, [], costs, grammar, calibration=[])
        original = NeutralOriginal(self.root, output_name="provider.1", request=request,
            prompt=prompt.prompt_bytes(request), content_refused=content_refused)
        if late:
            original.receipt["process"]["wall_ns"] = 180_000_000_000
            original.receipt["total_observed_wall_ns"] = 180_000_000_000
            original.receipt["within_original_remaining_allowance"] = False
            original.receipt["status"] = "failed"
            original.receipt["recoverable_content_rejection"] = False
            original.publish()
        duration = original.receipt["total_observed_wall_ns"]
        endpoint = original.interval["origin_ns"]+1_000_000+duration
        turn = {"index": 1, "receipt": deepcopy(original.receipt),
            "receipt_sha256": sha256(original.receipt_raw).hexdigest(),
            "timing_host_observed_end_ns": endpoint+1}
        public_path = put(self.root/"public.json", runner.encoded(public))
        grammar_path = put(self.root/"grammar.txt", grammar.encode())
        row = {"phase": "calibration", "arm": "ordinary", "calibration": [],
               "public": file_ref(public_path)}
        plan = {"provider": original.selected, "grammar": file_ref(grammar_path)}
        # A failed learner still pays for its settled provider, regardless of
        # whether the provider returned an answer or a known content refusal.
        cell = {"status": "failed", "provider_turns": [turn], "costs": {"known_model_tokens": 17}}
        event = {"phase": "model", "start_offset_ns": 0, "operation_start_offset_ns": 1_000_000,
            "end_offset_ns": 1_000_000+duration, "model_tokens": 17,
            "output": deepcopy(original.receipt), "error": None,
            "status": "failed" if late else "rejected" if content_refused else "completed"}
        study = SimpleNamespace(root=original.source_root, files=original.source_files)
        return original, row, plan, cell, [event], study

    def verify(self, fixture):
        original, row, plan, cell, events, study = fixture
        readback = subject.Readback(self.deadline())
        objects = subject.shared.Objects(self.root, readback)
        turns, calibration = subject._provider_turns(row, plan, cell, events, objects,
            original.interval, original.interval["deadline_ns"]+3_000_000_000,
            study=study, provider_parent_pid=original.parent_pid, interpreter=original.interpreter)
        readback.terminal()
        return turns, calibration, readback

    def test_real_new_layout_readback_preserves_all_six_counters_and_failed_cell_cost(self):
        fixture = self.original()
        with patch("subprocess.Popen", side_effect=AssertionError("read-only consumer cannot launch")):
            turns, calibration, readback = self.verify(fixture)
        self.assertEqual([row["charged_model_tokens"] for row in turns], [17])
        self.assertEqual(calibration, [])
        self.assertEqual(fixture[3]["status"], "failed")
        bindings = readback.binding()["app_server_capabilities"]
        self.assertEqual(len(bindings), 1)
        self.assertEqual(bindings[0]["usage"]["six_original_counters"],
                         dict(zip(provider_readback.protocol.COUNTERS, (17, 11, 3, 2, 6, 4))))
        self.assertFalse(bindings[0]["cell_qualified"])
        self.assertFalse(bindings[0]["private_audit_authorized"])
        self.assertFalse((self.root/"provider.1/transport/PROCESS.json").exists())

    def test_settled_content_refusal_keeps_original_usage(self):
        turns, _, reader = self.verify(self.original(content_refused=True))
        self.assertEqual(turns[0]["charged_model_tokens"], 17)
        self.assertEqual(reader.binding()["app_server_capabilities"][0]["provider_status"], "failed")

    def test_last_settled_over_budget_failure_remains_charged(self):
        turns, _, reader = self.verify(self.original(late=True))
        binding = reader.binding()["app_server_capabilities"][0]
        self.assertEqual(turns[0]["charged_model_tokens"], 17)
        self.assertFalse(binding["within_original_remaining_allowance"])
        self.assertEqual(binding["provider_status"], "failed")

    def test_unknown_private_wire_is_not_replaced_by_summary_usage(self):
        fixture = self.original()
        (self.root/"provider.1/post-configuration-wire.jsonl").unlink()
        with self.assertRaises(provider_readback.UnsettledProvider):
            self.verify(fixture)

    def test_changed_provider_bytes_are_rechecked_after_turn_consumption(self):
        _, _, reader = self.verify(self.original())
        path = self.root/"provider.1/post-configuration-wire.jsonl"
        replacement = put(self.root/"same-bytes", path.read_bytes(), mode=0o600)
        os.replace(replacement, path)
        with self.assertRaises(ValueError):
            reader.terminal()
        with self.assertRaises(ValueError):
            reader.terminal()

    def test_phase_costs_cannot_omit_or_double_charge_original_turn(self):
        fixture = self.original()
        for changed in (True, 0, 18):
            row = deepcopy(fixture[4][0]); row["model_tokens"] = changed
            variant = (*fixture[:4], [row], fixture[5])
            with self.subTest(charge=changed), self.assertRaises(ValueError):
                self.verify(variant)
        with self.assertRaisesRegex(ValueError, "lost its actual provider outcome"):
            self.verify((*fixture[:4], [], fixture[5]))

    def test_delivery_clock_and_prompt_budget_cannot_be_renewed(self):
        fixture = self.original()
        for endpoint in (True, 0, fixture[0].interval["deadline_ns"]+3_000_000_001):
            cell = deepcopy(fixture[3]); cell["provider_turns"][0]["timing_host_observed_end_ns"] = endpoint
            with self.subTest(endpoint=endpoint), self.assertRaises(ValueError):
                self.verify((*fixture[:3], cell, *fixture[4:]))

    def test_provider_capability_requires_same_observation_clock_and_actual_type(self):
        original = self.original()[0]
        reader = subject.Readback(self.deadline())
        cap = original.read(read_deadline_ns=reader.deadline_ns)
        for foreign in (cap.binding, SimpleNamespace(check_files=lambda: cap.binding), None):
            with self.subTest(type=type(foreign).__name__), self.assertRaises(ValueError):
                reader.retain_provider(foreign)
        other = subject.Readback(reader.deadline_ns+1)
        with self.assertRaisesRegex(ValueError, "original read-only deadline"):
            other.retain_provider(cap)
        reader.retain_provider(cap); reader.terminal()
        reader.deadline_ns += 1
        with self.assertRaisesRegex(ValueError, "deadline was replaced"):
            reader.terminal()

    def test_public_entry_refuses_fake_and_historical_parent_before_plan_io(self):
        missing = self.root/"missing-plan"
        for fake in ({"passed": True}, SimpleNamespace(check_parent=lambda: {"passed": True}), None,
                     object.__new__(subject.shared.ParentAdmission)):
            with self.subTest(type=type(fake).__name__), self.assertRaisesRegex(ValueError, "actual current"):
                subject.read_submissions(missing, "a"*64, "neutral", admission=fake,
                    support=None, deadline_ns=self.deadline())
        self.assertFalse(missing.exists())
        with self.assertRaisesRegex(ValueError, "real current four-submission"):
            subject.ClosedSubmissionSet(None)

    def test_current_capability_cannot_enter_historical_private_audit(self):
        current = object.__new__(subject.ClosedSubmissionSet)
        with self.assertRaisesRegex(ValueError, "actual four-submission"):
            historical_audit.read_private(current, {}, {}, {}, interval={}, evidence=None)

    def parent_fixture(self):
        selection = {"schema": subject.parent_reader.sources.SCHEMA,
            **{name: {"commit": str(index)*40, "tree": str(index+3)*40}
               for index, name in enumerate(("runtime", "frontend", "distribution"), 1)},
            "catalog_sha256": "a"*64}
        raw = runner.encoded(selection)
        parent = {name: str(self.root/name) for name in
                  ("runtime_source", "frontend_source", "hepta_source", "campaign")}
        parent.update(outer_sha256="b"*64, source_selection={"sha256": sha256(raw).hexdigest()},
                      release_archive={"path": str(self.root/"release.zip"), "bytes": 1,
                                       "sha256": "c"*64, "mode": 0o400})
        start = time.monotonic_ns()-1_000_000
        interval = {"origin_ns": start, "deadline_ns": start+180_000_000_000,
                    "boot_id": runner.boot_id()}
        request = {name: deepcopy(value) for name, value in parent.items() if name != "source_selection"}
        request.update(source_selection=selection, source_selection_sha256=sha256(raw).hexdigest(),
                       owner_interval=interval)
        return {"parent": parent}, request, raw, interval["deadline_ns"]

    def test_current_parent_binds_all_three_sources_archive_and_original_deadline(self):
        plan, request, raw, deadline = self.parent_fixture()
        subject._parent_request(plan, request, raw, deadline)
        for name in ("runtime_source", "frontend_source", "hepta_source", "campaign", "outer_sha256",
                     "source_selection_sha256", "release_archive"):
            changed = deepcopy(request); changed[name] = "foreign"
            with self.subTest(name=name), self.assertRaises(ValueError):
                subject._parent_request(plan, changed, raw, deadline)
        for invalid in (True, float(deadline), deadline+1):
            with self.subTest(deadline=invalid), self.assertRaises(ValueError):
                subject._parent_request(plan, request, raw, invalid)

    def test_current_source_registration_rejects_aliased_generations_or_noncanonical_bytes(self):
        plan, request, raw, deadline = self.parent_fixture()
        with self.assertRaises(ValueError):
            subject._parent_request(plan, request, raw+b"\n", deadline)
        selected = deepcopy(request["source_selection"])
        selected["distribution"]["commit"] = selected["frontend"]["commit"]
        raw = runner.encoded(selected); plan["parent"]["source_selection"]["sha256"] = sha256(raw).hexdigest()
        request.update(source_selection=selected, source_selection_sha256=sha256(raw).hexdigest())
        with self.assertRaisesRegex(ValueError, "distinct commits"):
            subject._parent_request(plan, request, raw, deadline)

    def test_exact_shared_sources_and_current_modules_are_physically_captured(self):
        names = set(subject.SHARED_GIT_BLOBS) | {
            subject.SELF, runner.SELF, subject.parent_reader.SELF,
            "tools/hia_maintenance_current_sources.py",
            "tools/hia_maintenance_current_support.py", subject.provider_reader.SELF,
            "tools/hia_maintenance_app_server_readback.py"}
        files = {}
        for name in names:
            raw = (ROOT/name).read_bytes()
            files[name] = {**runner.pin(raw), "mode": (ROOT/name).stat().st_mode & 0o777,
                "git_blob": sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()}
        study = SimpleNamespace(root=ROOT, files=files)
        subject._source_admission(study)
        study.files = deepcopy(files); study.files.pop(subject.shared.SELF)
        with self.assertRaises(ValueError):
            subject._source_admission(study)
        for name, blob in subject.SHARED_GIT_BLOBS.items():
            self.assertEqual(files[name]["git_blob"], blob)

    def test_cost_consumer_reads_only_previously_captured_originals(self):
        # Exercise only the physical accessor, without minting a four-arm
        # admission or claiming an actually qualified parent/task.
        readback = subject.Readback(self.deadline())
        path = put(self.root/"known-original.json", b'{"neutral":true}')
        raw, reference = readback.observed(path)
        accessor = object.__new__(subject.ClosedSubmissionSet)
        accessor._readback, accessor._broken = readback, False
        self.assertEqual(accessor.ref_bytes(reference), raw)
        foreign = put(self.root/"unobserved.json", raw)
        with self.assertRaisesRegex(ValueError, "outside the complete original"):
            accessor.ref_bytes(file_ref(foreign))
        self.assertTrue(accessor._broken)
        with self.assertRaises(ValueError):
            accessor.ref_bytes(reference)

    def test_cost_consumer_cannot_rebind_equal_original_bytes(self):
        readback = subject.Readback(self.deadline())
        path = put(self.root/"known-original.json", b'{"neutral":true}')
        raw, reference = readback.observed(path)
        accessor = object.__new__(subject.ClosedSubmissionSet)
        accessor._readback, accessor._broken = readback, False
        replacement = put(self.root/"replacement", raw)
        os.replace(replacement, path)
        with self.assertRaisesRegex(ValueError, "rebound"):
            accessor.ref_bytes(reference)
        self.assertTrue(accessor._broken)

    def test_original_empty_stream_remains_captured_and_missing_is_not_zero(self):
        readback = subject.Readback(self.deadline())
        path = put(self.root/"original.stderr", b"", mode=0o600)
        raw, reference = readback.observed(path, maximum=0, mode=0o600)
        accessor = object.__new__(subject.ClosedSubmissionSet)
        accessor._readback, accessor._broken = readback, False
        self.assertEqual(accessor.ref_bytes(reference), raw)
        self.assertEqual(raw, b"")
        path.unlink()
        with self.assertRaises(ValueError):
            accessor.ref_bytes(reference)
        self.assertTrue(accessor._broken)


if __name__ == "__main__":
    unittest.main()
