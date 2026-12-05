"""Current schedule controls plus a real Git-tracked DRAFT owner refusal.

Plans and tasks remain neutral development records. No current coordinator is
admitted, no model/provider is invoked, and no positive F/D/R result is created.
The one real audit launcher passes its actual small Git source freeze and then
must fail the unchanged DRAFT gate under the original 180+3 supervisor.
"""
from copy import deepcopy
from hashlib import sha1, sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from tools import hia_maintenance_current_coordinator as current
from tools import hia_maintenance_current_runner as runner
from tools import hia_maintenance_current_audit_runner as launcher
from tools import hia_maintenance_current_audit_readback as physical
from tools import hia_maintenance_current_caller_costs as costs
from tests import test_hia_maintenance_coordinator as original_controls
from tests import test_hia_maintenance_current_audit_chain as original_chain

ROOT = Path(current.__file__).resolve().parents[1]


def plan():
    value = original_controls.plan()
    root = Path(value["study"]["root"]).parent
    value["schema"] = runner.PLAN_SCHEMA
    value["parent"].update(frontend_source=str(root / "frontend"),
        source_selection=original_controls.ref(str(root / "selection"), "neutral-no-parent-selection"),
        release_archive=original_controls.ref(str(root / "release"), "neutral-no-release"))
    value["provider"].update(schema=runner.PROVIDER_SELECTION_SCHEMA, profile=runner.PROVIDER_PROFILE,
        evidence_layout=runner.PROVIDER_EVIDENCE_LAYOUT,
        state_seed=original_controls.ref(str(root / "seed"), "neutral-no-seed"),
        normal_environment=original_controls.ref(str(root / "environment"), "neutral-no-environment"),
        disabled_mcp_servers=[])
    value["provider"]["binary"]["mode"] = 0o500
    value["current_profile"] = original_controls.ref(
        str(Path(value["study"]["root"]) / runner.CURRENT_PROFILE), "neutral-profile-reference")
    value["current_profile"]["mode"] = 0o644
    return value


def schedule(value=None):
    raw = runner.encoded(plan() if value is None else value)
    return current.canonical_schedule(raw, sha256(raw).hexdigest())


class CurrentScheduleControls(unittest.TestCase):
    def test_historical_schedule_refuses_current_plan_and_current_keeps_all_originals(self):
        value = plan()
        raw = runner.encoded(value)
        with self.assertRaises(ValueError):
            current.shared.canonical_schedule(raw, sha256(raw).hexdigest())
        result = schedule(value)
        self.assertEqual((result["planned_cell_denominator"], result["planned_task_denominator"]), (40, 10))
        self.assertEqual((result["calibration_tasks"], result["heldout_tasks"]), (2, 8))
        self.assertEqual(result["original_budget"], runner.BUDGET)
        self.assertEqual({row["cell_id"] for row in result["cells"]},
                         {row["id"] for row in value["cells"]})
        self.assertFalse(result["dispatch_authority"])
        self.assertFalse(result["whole_study_qualified"])

    def test_same_information_and_rotating_order_survive_input_reordering(self):
        value = plan()
        first = schedule(value)
        value["cells"].reverse()
        second = schedule(value)
        self.assertEqual(first["cells"], second["cells"])
        for index in range(10):
            rows = first["cells"][index*4:index*4+4]
            offset = index % 4
            self.assertEqual(tuple(row["arm"] for row in rows),
                             runner.ARMS[offset:] + runner.ARMS[:offset])
            self.assertTrue(all(row["public"] == rows[0]["public"] for row in rows))
            self.assertEqual({row["phase"] for row in rows}, {"calibration" if index < 2 else "heldout"})

    def test_budget_removed_cell_and_borrowed_calibration_refuse(self):
        bad = []
        value = plan(); value["budget"]["model_tokens"] += 1; bad.append(value)
        value = plan(); value["cells"].pop(); bad.append(value)
        value = plan(); value["cells"][8]["calibration"] = value["cells"][9]["calibration"]; bad.append(value)
        value = plan(); value["cells"][8]["public"]["sha256"] = "f"*64; bad.append(value)
        for value in bad:
            with self.subTest(plan=value["cells"][0]["id"]), self.assertRaises(ValueError):
                schedule(value)

    def test_pending_unknown_and_unjoined_original_cannot_be_skipped_or_replayed(self):
        for state in ("PENDING", "UNKNOWN", "TERMINAL_UNJOINED"):
            rows = current.shared._new_rows(schedule())
            rows[0].update(state=state, dispatch_attempts=1)
            with self.subTest(state=state), self.assertRaises(ValueError):
                current.next_original(rows)
            rows[1].update(state="CLOSED_COMPLETED", dispatch_attempts=1)
            with self.assertRaises(ValueError):
                current.next_original(rows)

    def test_failed_original_stays_in_denominator_with_one_attempt(self):
        rows = current.shared._new_rows(schedule())
        rows[0].update(state="CLOSED_FAILED", dispatch_attempts=1, known_cost_evidence=[{"known": 7}])
        self.assertEqual(current.next_original(rows), 1)
        self.assertEqual(len(rows), 40)
        self.assertEqual(rows[0]["known_cost_evidence"], [{"known": 7}])
        self.assertTrue(rows[0]["retained_in_original_denominator"])
        rows[0]["dispatch_attempts"] = 2
        with self.assertRaises(ValueError):
            current.next_original(rows)

    def test_only_current_cli_is_recognized_by_actual_current_caller_projection(self):
        value = plan()
        ref = original_controls.ref("/neutral-coordinator-fixture/plan", "neutral-plan")
        executable = {"path": str(Path(sys.executable).resolve())}
        cell = value["cells"][0]
        argv = current.learner_argv(executable, value["study"]["root"], ref, cell["id"])
        request = {"argv": argv, "executable": executable, "cwd": value["study"]["root"]}
        self.assertEqual(costs.command_projection(request, arm=cell["arm"], cell_id=cell["id"],
            plan_reference=ref, study_root=value["study"]["root"]), runner.SELF)
        request["argv"][3] = str(Path(value["study"]["root"]) / current.shared.runner.SELF)
        with self.assertRaises(ValueError):
            costs.command_projection(request, arm=cell["arm"], cell_id=cell["id"],
                plan_reference=ref, study_root=value["study"]["root"])

    def test_serialized_historical_and_wrong_current_capabilities_cannot_settle(self):
        coordinator = object.__new__(current.Coordinator)
        values = ({}, None, object.__new__(physical.shared.TaskCostReadback),
                  object.__new__(physical.TerminalAuditReadback))
        for value in values:
            with self.subTest(type=type(value).__name__), self.assertRaises(ValueError):
                coordinator.settle_original(value, expected_request_sha256="a"*64,
                                             observer_interval=original_chain.observation())
        for token in ({}, current.shared._COHORT, None):
            with self.assertRaises(ValueError):
                current.Coordinator(token)

    def test_real_guard_refuses_concurrent_profile_and_keeps_unresolved_marker(self):
        with tempfile.TemporaryDirectory(prefix="hia-current-guard-") as temporary:
            root = Path(temporary) / "shared-guard"
            guard = current.shared._Guard(root, {"neutral_development_lock": True})
            try:
                with self.assertRaises(OSError):
                    current.shared._Guard(root, {"different_profile_is_not_a_bypass": True})
                guard.check()
            finally:
                guard.abandon()
            self.assertTrue((root / "ACTIVE.json").exists())
            with self.assertRaises(ValueError):
                current.shared._Guard(root, {"abandoned_cohort_is_not_replayed": True})

    def test_whole_shared_source_pin_and_original_budget_cohort_match(self):
        raw = Path(current.shared.__file__).read_bytes()
        self.assertEqual(sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest(),
                         current.SHARED_GIT_BLOB)
        self.assertEqual(current.runner.BUDGET, current.shared.runner.BUDGET)
        self.assertEqual(current.runner.ARMS, current.shared.runner.ARMS)


class TrackedDraftOwnerControls(unittest.TestCase):
    file = original_chain.CurrentOwnedRefusalControls.file
    document = original_chain.CurrentOwnedRefusalControls.document
    frozen_refusal_plan = original_chain.CurrentOwnedRefusalControls.frozen_refusal_plan

    def setUp(self):
        retained = os.environ.get("HIA_CURRENT_CONTROL_EVIDENCE")
        if retained:
            self.root = Path(tempfile.mkdtemp(prefix="actual-git-draft-refusal-", dir=retained)).resolve()
        else:
            temporary = tempfile.TemporaryDirectory(prefix="hia-current-git-draft-refusal-")
            self.addCleanup(temporary.cleanup)
            self.root = Path(temporary.name).resolve()
        self.counter = 0

    def test_actual_owned_child_checks_complete_git_freeze_then_refuses_DRAFT(self):
        value, unused, commitment = self.frozen_refusal_plan()
        study = Path(value["study"]["root"])
        inventory = json.loads(Path(value["study"]["inventory"]["path"]).read_bytes())
        name = "tools/hia_maintenance_parent.py"
        raw = (ROOT / name).read_bytes()
        self.file(raw, path=study / name, mode=0o644)
        inventory["files"][name] = {**runner.pin(raw), "mode": 0o644,
            "git_blob": sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()}
        environment = {**runner.ENVIRONMENT, "GIT_CONFIG_NOSYSTEM": "1",
                       "GIT_CONFIG_GLOBAL": "/dev/null"}
        def git(*arguments):
            return subprocess.check_output(["git", "-c", "core.hooksPath=/dev/null",
                "-c", "commit.gpgsign=false", "-c", "user.name=Neutral development fixture",
                "-c", "user.email=neutral-fixture@example.invalid", *arguments],
                cwd=study, env=environment, stderr=subprocess.PIPE, timeout=5).decode().strip()
        git("init", "-q", "--initial-branch=neutral-fixture")
        git("add", "--", ".")
        git("commit", "-q", "-m", "Neutral tracked DRAFT refusal fixture; no qualified parent")
        commit, tree = git("rev-parse", "HEAD"), git("rev-parse", "HEAD^{tree}")
        inventory.update(commit=commit, tree=tree)
        value["study"].update(commit=commit, tree=tree, inventory=self.document(inventory))
        protocol = json.loads((study / runner.PROTOCOL).read_bytes())
        value["provider"]["model"] = protocol["provider"]["requested_model"]
        actual_study = runner.Study(value["study"])
        self.assertEqual(set(actual_study.files), set(inventory["files"]))
        actual_study.check()
        reference = self.document(value)
        task_id = "neutral-refusal-fixture.2"
        argv = [sys.executable, "-I", "-B", str(study / launcher.SELF), "launch",
            "--plan", reference["path"], "--plan-sha256", reference["sha256"],
            "--task-id", task_id, "--commitment-reference", commitment["path"]]
        observed = subprocess.run(argv, capture_output=True, env=runner.ENVIRONMENT, timeout=10)
        self.assertEqual(observed.returncode, 1, (observed.stdout, observed.stderr))
        output = Path(value["output_root"]) / "audits" / task_id
        child_raw = (output / "CHILD-RESULT.json").read_bytes()
        child = json.loads(child_raw)
        self.assertEqual(child["status"], "refused")
        self.assertIn("current profile is still draft", child["error"]["message"])
        self.assertFalse(child["audit_entered"])
        self.assertEqual(child["actual_model_calls"], 0)
        request_raw = (output / "owner.json.request.json").read_bytes()
        owner_raw = (output / "owner.json").read_bytes()
        request, owner = json.loads(request_raw), json.loads(owner_raw)
        self.assertTrue(runner.complete_owner(owner, request_raw))
        self.assertEqual((request["qualification_seconds"], request["cleanup_seconds"]), (180, 3))
        self.assertEqual(request["deadline_ns"] - request["started_ns"], 180_000_000_000)
        self.assertFalse((output / "private/INPUT.json").exists())
        self.assertFalse((output / "audit").exists())
        actual_study.check()
        (self.root / "CONTROL-OBSERVATION.json").write_text(json.dumps({
            "schema": "hepta.hia.current-tracked-draft-refusal-control.v1",
            "actual_git_source_freeze": value["study"], "tracked_files": len(inventory["files"]),
            "actual_refusal": child["error"], "actual_returncode": observed.returncode,
            "original_owner_request": runner.pin(request_raw), "original_owner": runner.pin(owner_raw),
            "original_child": runner.pin(child_raw), "original_budget": runner.BUDGET,
            "qualified_F_D_R_parent": False, "successful_private_audit": False,
            "actual_study": False, "model_calls": 0}, sort_keys=True, indent=2) + "\n")


if __name__ == "__main__":
    unittest.main()
