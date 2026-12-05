"""Synthetic provider records on real files; no provider/model or parent claim."""
from copy import deepcopy
from hashlib import sha1, sha256
import json
import os
import subprocess
import sys
from types import SimpleNamespace
from unittest.mock import patch
from pathlib import Path
import tempfile
import time
import unittest

from tools import hia_maintenance_current_submissions as current
from tools import hia_maintenance_current_runner as runner
from tools import hia_maintenance_current_audit as producer
from tools import hia_maintenance_current_audit_runner as launcher
from tools import hia_maintenance_current_audit_readback as physical
from tools import hia_maintenance_current_assessment as assessment
from tools import hia_maintenance_current_caller_costs as costs
from tests import test_hia_maintenance_audit_runner as original_owner_controls
from tests.test_hia_maintenance_app_server_readback import NeutralOriginal


class ProviderObservationIdentityControls(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="hia-current-provider-identity-")
        self.addCleanup(self.temp.cleanup)
        self.fixture = NeutralOriginal(Path(self.temp.name))
        self.deadline = time.monotonic_ns() + 60_000_000_000

    def capture(self):
        cap = self.fixture.read(read_deadline_ns=self.deadline)
        observed = current.Readback(self.deadline)
        observed.retain_provider(cap)
        observed.terminal()
        return cap, observed

    def test_two_actual_file_reads_have_same_original_identity(self):
        first, a = self.capture()
        second, b = self.capture()
        self.assertNotEqual(first.binding["observed_readback_interval"],
                            second.binding["observed_readback_interval"])
        self.assertEqual(a.binding(), b.binding())
        self.assertEqual(a.provider_observations(), [first.binding])
        self.assertEqual(b.provider_observations(), [second.binding])
        original = a.binding()["app_server_capabilities"][0]
        self.assertEqual(original["physical_files"], first.binding["physical_files"])
        self.assertEqual(original["original_invocation_interval"], first.binding["original_invocation_interval"])
        self.assertEqual(original["usage"], first.binding["usage"])
        self.assertNotIn("observed_readback_interval", original)
        self.assertNotIn("complete_bytes_read", original)

    def test_unknown_provider_binding_field_is_not_ignored(self):
        cap = self.fixture.read(read_deadline_ns=self.deadline)
        cap._result["future_unreviewed_evidence"] = {"authority": True}
        observed = current.Readback(self.deadline)
        with self.assertRaises(ValueError):
            observed.retain_provider(cap)

    def test_changed_original_file_invalidates_retained_capability(self):
        cap, observed = self.capture()
        path = self.fixture.output / "native" / "stderr"
        path.chmod(0o600)
        path.write_bytes(b"changed original bytes")
        with self.assertRaises(ValueError):
            observed.terminal()
        with self.assertRaises(ValueError):
            cap.check_files()

    def test_observation_costs_are_complete_copies(self):
        cap, observed = self.capture()
        costs = observed.provider_observations()
        self.assertGreater(costs[0]["complete_bytes_read"], 0)
        costs[0]["observed_readback_interval"]["ended_ns"] = -1
        self.assertEqual(observed.provider_observations(), [cap.binding])
        original = current.provider_original_binding(cap.binding)
        changed = deepcopy(cap.binding)
        changed["usage"]["charged_model_tokens"] += 1
        self.assertNotEqual(current.provider_original_binding(changed), original)

    def test_only_observation_fields_may_differ(self):
        cap, observed = self.capture()
        first = cap.binding
        later = deepcopy(first)
        later["observed_readback_interval"] = {"started_ns": 1, "ended_ns": 2}
        later["complete_bytes_read"] += 7
        self.assertEqual(current.provider_original_binding(first),
                         current.provider_original_binding(later))
        for field in ("schema", "request", "receipt", "sources", "wire", "physical_files"):
            invalid = deepcopy(first)
            del invalid[field]
            with self.subTest(field=field), self.assertRaises(ValueError):
                current.provider_original_binding(invalid)


ROOT = Path(current.__file__).resolve().parents[1]


def observation():
    start = time.monotonic_ns() - 1_000_000
    return {"origin_ns": start, "deadline_ns": start + 180_000_000_000, "boot_id": runner.boot_id()}


class CurrentOwnedRefusalControls(unittest.TestCase):
    # Reuse only the original neutral fixture's file-writing helpers. There is
    # deliberately no Git/qualified parent; the actual original owner refuses.
    file = original_owner_controls.Controls.file
    document = original_owner_controls.Controls.document

    def setUp(self):
        retained = os.environ.get("HIA_CURRENT_CONTROL_EVIDENCE")
        if retained:
            self.root = Path(tempfile.mkdtemp(prefix="actual-owned-refusal-", dir=retained)).resolve()
        else:
            temp = tempfile.TemporaryDirectory(prefix="hia-current-owned-refusal-")
            self.addCleanup(temp.cleanup)
            self.root = Path(temp.name).resolve()
        self.counter = 0

    def frozen_refusal_plan(self):
        plan, unused, commitment = original_owner_controls.Controls.frozen_refusal_plan(self)
        study = Path(plan["study"]["root"])
        inventory = json.loads(Path(plan["study"]["inventory"]["path"]).read_bytes())
        names = (launcher.SELF, runner.SELF, launcher.SHARED,
                 launcher.PUBLICATION_OWNER, runner.CURRENT_PROFILE)
        for name in names:
            raw = (ROOT / name).read_bytes()
            self.file(raw, path=study / name, mode=0o644)
            inventory["files"][name] = {**runner.pin(raw), "mode": 0o644,
                "git_blob": sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()}
        plan["schema"] = runner.PLAN_SCHEMA
        plan["study"]["inventory"] = self.document(inventory)
        plan["parent"].update(frontend_source=str(self.root / "frontend"),
            source_selection=self.document({"neutral_source_selection_not_qualified": True}),
            release_archive=self.file(b"neutral-not-an-installed-release"))
        plan["provider"].update(schema=runner.PROVIDER_SELECTION_SCHEMA, profile=runner.PROVIDER_PROFILE,
            evidence_layout=runner.PROVIDER_EVIDENCE_LAYOUT, state_seed=self.document({}),
            normal_environment=self.document({}), disabled_mcp_servers=[])
        profile_raw = (study / runner.CURRENT_PROFILE).read_bytes()
        plan["current_profile"] = {"path": str(study / runner.CURRENT_PROFILE),
                                  **runner.pin(profile_raw), "mode": 0o644}
        reference = self.document(plan)
        return plan, reference, commitment

    def test_actual_current_owner_refuses_before_private_and_consumes_original_attempt(self):
        plan, reference, commitment = self.frozen_refusal_plan()
        task_id = "neutral-refusal-fixture.2"
        script = str(Path(plan["study"]["root"]) / launcher.SELF)
        argv = [sys.executable, "-I", "-B", script, "launch", "--plan", reference["path"],
            "--plan-sha256", reference["sha256"], "--task-id", task_id,
            "--commitment-reference", commitment["path"]]
        actual = subprocess.run(argv, capture_output=True, env=runner.ENVIRONMENT, timeout=10)
        self.assertEqual(actual.returncode, 1, (actual.stdout, actual.stderr))
        summary = json.loads(actual.stdout)
        self.assertEqual(summary["schema"], launcher.SCHEMA)
        self.assertEqual(summary["status"], "refused", (actual.stdout, actual.stderr))
        output = Path(plan["output_root"]) / "audits" / task_id
        result = json.loads((output / "AUDIT-RUNNER-RESULT.json").read_bytes())
        child = json.loads((output / "CHILD-RESULT.json").read_bytes())
        request_raw = (output / "owner.json.request.json").read_bytes()
        owner_raw = (output / "owner.json").read_bytes()
        request, owner = json.loads(request_raw), json.loads(owner_raw)
        self.assertTrue(runner.complete_owner(owner, request_raw))
        self.assertEqual((request["qualification_seconds"], request["cleanup_seconds"]), (180, 3))
        self.assertEqual(request["deadline_ns"] - request["started_ns"], 180_000_000_000)
        self.assertFalse(child["audit_entered"])
        self.assertEqual(child["actual_model_calls"], 0)
        self.assertFalse((output / "private/INPUT.json").exists())
        self.assertFalse((output / "audit").exists())
        self.assertFalse(result["whole_study_qualified"])
        inventory = json.loads(Path(plan["study"]["inventory"]["path"]).read_bytes())
        study = SimpleNamespace(root=Path(plan["study"]["root"]), files=inventory["files"])
        observer = observation()
        original_read = current.Readback(observer["deadline_ns"])
        original = physical.original_audit(output, plan, reference, result["launch_sha256"],
            study, original_read, observer)
        self.assertEqual(original["result"]["status"], "refused")
        self.assertEqual(original["owner"], owner)
        self.assertGreater(original["costs"]["original_owner_wall_ns"], 0)
        original_read.terminal()
        rb = current.Readback(time.monotonic_ns() + 60_000_000_000)
        pid, owner_ref = physical.prefix_provider_parent(output, request_raw, rb)
        self.assertEqual(pid, owner["qualification_pid"])
        self.assertEqual(owner_ref["sha256"], sha256(owner_raw).hexdigest())
        with self.assertRaises(ValueError):
            physical.prefix_provider_parent(output, request_raw + b" ", rb)
        repeated = subprocess.run(argv, capture_output=True, env=runner.ENVIRONMENT, timeout=10)
        self.assertNotEqual(repeated.returncode, 0)
        self.assertIn(b"FileExistsError", repeated.stderr)
        self.assertEqual((output / "owner.json").read_bytes(), owner_raw)
        publish = [sys.executable, "-I", "-B", script, "publish", "--plan", reference["path"],
            "--plan-sha256", reference["sha256"], "--task-id", task_id,
            "--launch-sha256", result["launch_sha256"]]
        read_fd, write_fd = os.pipe()
        private = b"neutral-unread-input-no-private-task"
        os.write(write_fd, private); os.close(write_fd)
        try:
            refused = subprocess.run(publish, stdin=read_fd, capture_output=True,
                                     env=runner.ENVIRONMENT, timeout=10)
            self.assertNotEqual(refused.returncode, 0)
            self.assertEqual(os.read(read_fd, len(private) + 1), private)
        finally:
            os.close(read_fd)
        self.assertFalse((output / "private/INPUT.json").exists())
        self.assertFalse((output / "PUBLISHER-ATTEMPT.json").exists())
        (self.root / "CONTROL-OBSERVATION.json").write_text(json.dumps({
            "actual_process_control": True, "qualified_parent": False, "private_task_executed": False,
            "model_calls": 0, "returncodes": [actual.returncode, repeated.returncode, refused.returncode],
            "original_owner_request": runner.pin(request_raw), "original_owner": runner.pin(owner_raw),
            "unread_stdin_verified": True, "original_budget": runner.BUDGET}, sort_keys=True) + "\n")

    def test_empty_whole_study_costs_preserve_original_forty_cells_and_unknowns(self):
        plan, ref, unused = self.frozen_refusal_plan()
        raw = Path(ref["path"]).read_bytes()
        report = costs.aggregate_with_callers(raw, plan_sha256=ref["sha256"])
        self.assertEqual(report["schema"], assessment.COST_SCHEMA)
        self.assertEqual((report["planned_cell_denominator"], report["planned_task_denominator"]), (40, 10))
        self.assertEqual(report["scopes"]["heldout_only"]["planned_cell_denominator"], 32)
        for arm in runner.ARMS:
            self.assertEqual(report["scopes"]["calibration_inclusive"]["arms"][arm]["missing_original_cells"], 10)
            self.assertIsNone(report["scopes"]["calibration_inclusive"]["arms"][arm]["known_model_tokens"])
        self.assertIsNone(report["complete_economic_wall_ns"])
        self.assertFalse(report["whole_study_qualified"])
        self.assertFalse(report["unknown_costs_changed_to_zero"])
        altered = deepcopy(plan); altered["budget"]["model_tokens"] += 1
        raw = runner.encoded(altered)
        with self.assertRaises(ValueError):
            costs.aggregate_with_callers(raw, plan_sha256=sha256(raw).hexdigest())
        for invalid in ({"qualified": True}, object.__new__(assessment.shared.TaskAssessment)):
            with self.assertRaises(ValueError):
                assessment.aggregate_study(Path(ref["path"]).read_bytes(), plan_sha256=ref["sha256"],
                                           assessments=[invalid])


class CurrentTerminalBoundaryControls(unittest.TestCase):
    def test_old_or_serialized_parent_refuses_both_readers_before_plan_io(self):
        values = ({}, None, object.__new__(physical.shared.parent_reader.ParentAdmission))
        for value in values:
            for read in (physical.read_audit, physical.read_task_costs):
                with self.subTest(value=type(value).__name__, reader=read.__name__):
                    with patch.object(runner, "physical_path", side_effect=AssertionError("plan opened")) as opened:
                        arguments = dict(admission=value, support=None, observer_interval=observation())
                        with self.assertRaises(ValueError):
                            if read is physical.read_audit:
                                read("/missing-plan", "a"*64, "neutral", "b"*64, **arguments)
                            else:
                                read("/missing-plan", "a"*64, "neutral", **arguments)
                        self.assertEqual(opened.call_count, 0)

    def test_terminal_and_cost_readbacks_cannot_enter_private_or_historical_judge(self):
        for kind in (physical.TerminalAuditReadback, physical.TerminalSubmissionReadback, physical.TaskCostReadback):
            value = object.__new__(kind)
            with self.subTest(kind=kind.__name__), self.assertRaises(ValueError):
                producer._closed(value, observation())
            with self.subTest(kind=kind.__name__), self.assertRaises(ValueError):
                assessment.shared.assess_task(value)
        for value in ({}, object.__new__(physical.shared.TerminalAuditReadback),
                      object.__new__(physical.TaskCostReadback)):
            with self.assertRaises(ValueError):
                assessment.assess_task(value)

    def test_same_deadline_different_current_parent_origin_is_refused(self):
        interval = observation()
        parent = object.__new__(physical.parent_reader.CurrentParentAdmission)
        parent._request = {"owner_interval": {**interval, "origin_ns": interval["origin_ns"]+1}}
        support = object.__new__(physical.support_reader.SupportedPackage)
        with self.assertRaises(ValueError):
            physical.current_observer(parent, support, interval)

    def test_provider_readonly_costs_do_not_renew_original_audit_window(self):
        with tempfile.TemporaryDirectory(prefix="hia-current-observation-cost-") as path:
            f = NeutralOriginal(Path(path))
            cap = f.read()
            original = current.provider_original_binding(cap.binding)
            measured = cap.binding["observed_readback_interval"]
            self.assertEqual(physical.provider_observations([cap.binding], [original],
                origin_ns=measured["started_ns"], endpoint_ns=measured["ended_ns"]), [cap.binding])
            with self.assertRaises(ValueError):
                physical.provider_observations([cap.binding], [original],
                    origin_ns=measured["started_ns"]+1, endpoint_ns=measured["ended_ns"])
            with self.assertRaises(ValueError):
                physical.provider_observations([cap.binding], [],
                    origin_ns=0, endpoint_ns=measured["ended_ns"])

    def test_current_audit_and_publisher_cli_are_exact_and_budget_flags_refuse(self):
        ref = {"path": "/neutral/PLAN.json", "bytes": 1, "sha256": "a"*64, "mode": 0o400}
        for role, mode in (("audit", "launch"), ("publisher", "publish")):
            argv = ["/usr/bin/python3", "-I", "-B", "/neutral/study/"+launcher.SELF,
                    mode, "--plan", ref["path"], "--plan-sha256", ref["sha256"], "--task-id", "neutral"]
            argv += (["--launch-sha256", "b"*64] if role == "publisher"
                     else ["--commitment-reference", "/neutral/COMMITMENT-REFERENCE.json"])
            request = {"argv": argv, "executable": {"path": "/usr/bin/python3"}, "cwd": "/neutral/study"}
            arguments = dict(arm=None, cell_id=None, task_id="neutral", role=role, plan_reference=ref,
                             study_root="/neutral/study", audit_launch_sha256="b"*64)
            self.assertEqual(costs.command_projection(request, **arguments), launcher.SELF)
            for suffix in (["--budget", "360"], ["--task-id", "replacement"]):
                with self.assertRaises(ValueError):
                    costs.command_projection({**request, "argv": argv+suffix}, **arguments)
            old = list(argv); old[3] = "/neutral/study/"+launcher.SHARED
            with self.assertRaises(ValueError):
                costs.command_projection({**request, "argv": old}, **arguments)

    def test_all_current_and_shared_terminal_sources_remain_whole_pinned_inputs(self):
        names = set(current.SHARED_GIT_BLOBS) | set(producer.SHARED_GIT_BLOBS) | set(physical.SHARED_GIT_BLOBS) | {
            current.SELF, producer.SELF, physical.SELF, launcher.SELF, runner.SELF,
            current.parent_reader.SELF, "tools/hia_maintenance_current_sources.py",
            "tools/hia_maintenance_current_support.py", current.provider_reader.SELF,
            "tools/hia_maintenance_app_server_readback.py", "tools/hia_maintenance_audit_loaded.py"}
        rows = {}
        for name in names:
            raw = (ROOT/name).read_bytes()
            rows[name] = {**runner.pin(raw), "mode": (ROOT/name).stat().st_mode & 0o777,
                "git_blob": sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()}
        study = SimpleNamespace(root=ROOT, files=rows)
        physical.source_admission(study)
        study.files = deepcopy(rows)
        study.files[launcher.SHARED]["git_blob"] = "0"*40
        with self.assertRaises(ValueError):
            physical.source_admission(study)


class CurrentCapturedHelperControls(unittest.TestCase):
    def test_equal_bytes_replacement_of_shared_helper_breaks_original_capture(self):
        with tempfile.TemporaryDirectory(prefix="hia-current-helper-identity-") as directory:
            root = Path(directory)
            captured = {}
            for name in (launcher.SELF, launcher.RUNNER, launcher.SHARED, launcher.PUBLICATION_OWNER):
                path = root/name;path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes((ROOT/name).read_bytes());path.chmod(0o644)
                captured[name] = launcher.initial_read(path)
            launcher.captured_sources_unchanged(root, captured)
            path = root/launcher.SHARED
            replacement = path.with_suffix(".replacement")
            replacement.write_bytes(path.read_bytes());replacement.chmod(0o644)
            os.replace(replacement, path)
            with self.assertRaises(ValueError):
                launcher.captured_sources_unchanged(root, captured)


class CurrentUsageCostProjectionControls(unittest.TestCase):
    def test_actual_current_receipt_keeps_all_six_counters_in_shared_cost_algebra(self):
        with tempfile.TemporaryDirectory(prefix="hia-current-six-cost-") as directory:
            fixture = NeutralOriginal(Path(directory))
            cap = fixture.read()
            receipt = fixture.receipt
            turn = {"index": 1, "receipt": receipt, "receipt_sha256": sha256(fixture.receipt_raw).hexdigest(),
                    "request_sha256": receipt["request_sha256"],
                    "charged_model_tokens": cap.binding["usage"]["charged_model_tokens"]}
            value = assessment.usage([turn], complete=True, known_expected=turn["charged_model_tokens"])
            self.assertEqual(value["known_counters"], receipt["usage"])
            self.assertEqual(len(value["known_counters"]), 5)
            six = value["turn_identities"][0]["receipt"]["six_cumulative_counters"]
            self.assertEqual(six, cap.binding["usage"]["six_original_counters"])
            self.assertEqual(len(six), 6)
            self.assertEqual(value["model_tokens"], six["totalTokens"])
            self.assertEqual(six["totalTokens"], six["inputTokens"] + six["outputTokens"])
            unknown = assessment.usage([], complete=False, known_expected=None)
            self.assertIsNone(unknown["known_model_tokens"])
            self.assertIsNone(unknown["model_tokens"])
            altered = deepcopy(turn);altered["charged_model_tokens"] += 1
            with self.assertRaises(ValueError):
                assessment.usage([altered], complete=True, known_expected=altered["charged_model_tokens"])
