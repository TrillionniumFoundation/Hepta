"""Narrow public-coordination controls, with no original caller dispatch.

All plans below contain only neutral nonexistent metadata references. No public
maintenance specification, hidden task, parent capability, provider or native
result is created. Pure closure dictionaries test consistency checks and never
mint a TerminalCallerMeasurement, TaskCostReadback or Coordinator. Filesystem
controls use only temporary lock files; no child process is started.
"""
from __future__ import annotations

from copy import deepcopy
from hashlib import sha256
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from tools import hia_maintenance_coordinator as coordinator
from tools import hia_maintenance_runner as runner


def ref(path, label):
    raw = ("neutral-metadata:" + label).encode()
    return {"path": path, "bytes": len(raw), "sha256": sha256(raw).hexdigest(), "mode": 0o600}


def plan():
    """Metadata only; intentionally cannot satisfy any actual admission."""
    root = "/neutral-coordinator-fixture"
    public = [ref(root + "/public/" + str(index), "document-" + str(index)) for index in range(10)]
    support = ref(root + "/support/SUPPORT.json", "unqualified-support")
    support["mode"] = 0o400
    return {"schema": runner.PLAN_SCHEMA, "audit_commitment_sha256": "e" * 64,
        "study": {"root": root + "/source", "commit": "a" * 40, "tree": "b" * 40,
                  "inventory": ref(root + "/study-inventory", "no-source-inventory")},
        "parent": {"runtime_source": root + "/runtime", "hepta_source": root + "/hepta",
                   "campaign": root + "/campaign", "outer_sha256": "c" * 64, "binding_sha256": "d" * 64},
        "provider": {"binary": ref(root + "/nonexistent-provider", "not-an-executable"),
                     "model": "fixture", "version_observation": ref(root + "/no-version", "no-version")},
        "grammar": ref(root + "/grammar", "neutral-grammar-reference"),
        "support": {"output": root + "/support", "manifest": support, "binding_sha256": support["sha256"]},
        "cells": [{"id": "neutral." + str(index) + "." + arm, "arm": arm,
            "phase": "calibration" if index < 2 else "heldout", "public": deepcopy(public[index]),
            "calibration": [] if index < 2 else ["neutral.0." + arm, "neutral.1." + arm]}
            for index in range(10) for arm in runner.ARMS],
        "budget": deepcopy(runner.BUDGET), "output_root": root + "/cell-outputs",
        "shared_preparation": ref(root + "/preparation", "unknown-costs")}


def schedule(value=None):
    value = plan() if value is None else value
    raw = runner.encoded(value)
    return coordinator.canonical_schedule(raw, sha256(raw).hexdigest())


def reported_closure():
    """Explicit neutral data, not a successful physical study or capability."""
    selected_plan = plan()
    row = schedule(selected_plan)["cells"][0]
    plan_reference = ref("/neutral-coordinator-fixture/plan", "reported-plan-only")
    clock = {"kind": "linux-monotonic-ns", "host_sha256": "1" * 64, "boot_sha256": "2" * 64}
    request_sha256, owner_sha256 = "3" * 64, "4" * 64
    terminal = {"request_sha256": request_sha256, "waitpid": {"returncode": 0},
                "interval": {"start_ns": 10, "end_ns": 20, "observed_wall_ns": 10}}
    binding = {"role": "learner", "arm": row["arm"], "cell_id": row["cell_id"], "cohort": row["phase"],
        "public_sha256": row["public"]["sha256"], "plan": plan_reference, "clock": clock,
        "source": {"study": selected_plan["study"]},
        "measurement_request": {"sha256": request_sha256}, "original_owner_request_sha256": owner_sha256}
    joined = {"binding": binding, "original_measurement_document": terminal,
        "original_caller_terminal_observed": True, "caller_final_serialization_closed": True,
        "relation": {"original_descendant_owner_closed": True}}
    arm = {"closed": True, "model_usage_complete": True, "cell_id": row["cell_id"],
        "arm": row["arm"], "phase": row["phase"], "original_request_sha256": owner_sha256,
        "original": {"status": "completed", "cell": {"status": "completed",
            "native_outcomes_complete": True, "original_pending_mcp_request": None,
            "costs": {"model_usage_complete": True, "pending_phase": None}}}}
    return [row, plan_reference, selected_plan["study"], clock, request_sha256, terminal, joined, arm]


class NoBusinessControls(unittest.TestCase):
    def setUp(self):
        self.addCleanup(patch.stopall)
        # Any accidental production dispatch is an immediate failing control.
        self.spawn = patch.object(coordinator.boundary, "start_original_caller",
            side_effect=AssertionError("no original caller/provider/native dispatch in controls")).start()
        self.provider = patch.object(coordinator.physical.provider.MaintenanceProvider, "invoke",
            side_effect=AssertionError("no provider turn in controls")).start()

    def tearDown(self):
        self.spawn.assert_not_called()
        self.provider.assert_not_called()


class ScheduleControls(NoBusinessControls):
    def test_original_forty_rows_and_both_cohorts_are_preserved(self):
        value = schedule()
        self.assertEqual((value["planned_cell_denominator"], value["planned_task_denominator"]), (40, 10))
        self.assertEqual([row["phase"] for row in value["cells"]], ["calibration"] * 8 + ["heldout"] * 32)
        for arm in runner.ARMS:
            self.assertEqual(sum(row["arm"] == arm for row in value["cells"]), 10)
        self.assertFalse(value["dispatch_authority"])
        self.assertFalse(value["whole_study_qualified"])

    def test_global_task_index_drives_rotation_without_heldout_reset(self):
        rows = schedule()["cells"]
        for task_index in range(10):
            expected = runner.ARMS[task_index % 4:] + runner.ARMS[:task_index % 4]
            group = rows[task_index * 4:(task_index + 1) * 4]
            self.assertEqual(tuple(row["arm"] for row in group), expected)
            self.assertEqual({row["task_index"] for row in group}, {task_index})
            self.assertEqual([row["within_task_index"] for row in group], list(range(4)))
        self.assertEqual(rows[8]["arm"], "ordinary")

    def test_task_sha_order_is_explicit_and_input_list_order_does_not_select_winner(self):
        original = plan()
        baseline = schedule(original)
        original["cells"].reverse()
        reverse = schedule(original)
        self.assertEqual(baseline["cells"], reverse["cells"])
        self.assertNotEqual(baseline["plan_sha256"], reverse["plan_sha256"])
        for phase in ("calibration", "heldout"):
            task_pins = [row["public"]["sha256"] for row in baseline["cells"]
                         if row["phase"] == phase and row["within_task_index"] == 0]
            self.assertEqual(task_pins, sorted(task_pins))

    def test_every_original_budget_is_unchanged_and_exact(self):
        expected = {"wall_ns": 180000000000, "cleanup_ns": 3000000000,
            "model_tokens": 32768, "native_ns": 10000000000, "native_memory_bytes": 536870912,
            "mcp_wire_calls": 192, "max_provider_turns": 3, "max_candidates": 3}
        self.assertEqual(schedule()["original_budget"], expected)
        for key in expected:
            for value in (expected[key] + 1, True):
                changed = plan()
                changed["budget"][key] = value
                with self.subTest(key=key, value=value), self.assertRaises(ValueError):
                    schedule(changed)

    def test_missing_replaced_or_duplicate_cell_never_shrinks_denominator(self):
        for operation in ("missing", "duplicate", "different-public"):
            value = plan()
            if operation == "missing":
                value["cells"].pop()
            elif operation == "duplicate":
                value["cells"][-1]["id"] = value["cells"][0]["id"]
            else:
                value["cells"][0]["public"] = ref("/neutral/public/replacement", "replacement")
            with self.subTest(operation=operation), self.assertRaises(ValueError):
                schedule(value)

    def test_foreign_calibration_or_hidden_plan_field_refuses(self):
        value = plan()
        value["cells"][-1]["calibration"] = ["neutral.0.fixed", "neutral.1.fixed"]
        with self.assertRaises(ValueError):
            schedule(value)
        value = plan()
        value["private_oracle"] = "not-a-real-secret"
        with self.assertRaises(ValueError):
            schedule(value)

    def test_reserved_audit_name_cannot_become_a_learner(self):
        value = plan()
        value["cells"][0]["id"] = "audits"
        for row in value["cells"]:
            row["calibration"] = ["audits" if key == "neutral.0.fixed" else key for key in row["calibration"]]
            row["calibration"].sort()
        with self.assertRaisesRegex(ValueError, "reserved original audit"):
            schedule(value)

    def test_wrong_complete_plan_pin_refuses(self):
        with self.assertRaises(ValueError):
            coordinator.canonical_schedule(runner.encoded(plan()), "f" * 64)


class StateControls(NoBusinessControls):
    def rows(self):
        return coordinator._new_rows(schedule())

    def test_pending_and_terminal_unjoined_both_block_second_dispatch(self):
        for state in ("PENDING", "TERMINAL_UNJOINED", "UNKNOWN"):
            rows = self.rows()
            rows[0].update(state=state, dispatch_attempts=1)
            with self.subTest(state=state), self.assertRaisesRegex(ValueError, "forbids another dispatch"):
                coordinator.next_original(rows)
            self.assertEqual(len(rows), 40)
            self.assertEqual(sum(row["state"] == "NOT_DISPATCHED" for row in rows), 39)

    def test_known_failed_original_advances_only_to_immediate_next_row(self):
        rows = self.rows()
        rows[0].update(state="CLOSED_FAILED", dispatch_attempts=1, original_status="failed",
                       known_cost_evidence=[{"known_model_tokens": 40000, "fixture_only": True}])
        self.assertEqual(coordinator.next_original(rows), 1)
        self.assertEqual(rows[0]["known_cost_evidence"][0]["known_model_tokens"], 40000)
        self.assertTrue(all(row["retained_in_original_denominator"] for row in rows))

    def test_unknown_prefix_known_cost_is_not_deleted_or_replaced(self):
        rows = self.rows()
        rows[0].update(state="UNKNOWN", dispatch_attempts=1, original_status="unknown",
            caller_request_sha256="1" * 64,
            known_cost_evidence=[{"known_model_tokens": 17, "model_usage_complete": False}])
        original = deepcopy(rows)
        with self.assertRaises(ValueError):
            coordinator.next_original(rows)
        self.assertEqual(rows, original)
        self.assertEqual(rows[0]["caller_request_sha256"], "1" * 64)

    def test_skip_or_second_attempt_or_boolean_attempt_is_rejected(self):
        for change in ("skip", "retry", "boolean"):
            rows = self.rows()
            if change == "skip":
                rows[1].update(state="CLOSED_FAILED", dispatch_attempts=1)
            else:
                rows[0].update(state="PENDING", dispatch_attempts=2 if change == "retry" else True)
            with self.subTest(change=change), self.assertRaises(ValueError):
                coordinator.next_original(rows)

    def test_dispatched_original_cannot_be_returned_to_unattempted_state(self):
        rows = self.rows()
        rows[0]["dispatch_attempts"] = 1
        with self.assertRaises(ValueError):
            coordinator.next_original(rows)

    def test_duplicate_original_or_short_state_inventory_refuses(self):
        rows = self.rows()
        rows[-1]["cell_id"] = rows[0]["cell_id"]
        with self.assertRaises(ValueError):
            coordinator.next_original(rows)
        with self.assertRaises(ValueError):
            coordinator.next_original(self.rows()[:-1])


class ClosureControls(NoBusinessControls):
    def test_serialized_cost_or_terminal_flag_is_not_capability(self):
        for value in (True, {}, {"closed": True, "original_caller_terminal_observed": True},
                      {"schema": "hepta.hia.maintenance-task-cost-readback.v3"}):
            with self.subTest(value=value), self.assertRaisesRegex(ValueError, "cannot settle"):
                coordinator._live_cost_readback(value)

    def test_serialized_journal_cannot_construct_coordinator(self):
        for value in (True, None, {}, {"all_planned_learners_closed": True}):
            with self.subTest(value=value), self.assertRaisesRegex(ValueError, "cannot recreate live handles"):
                coordinator.Coordinator(value)

    def test_neutral_report_projection_never_grants_private_or_budget_authority(self):
        args = reported_closure()
        reported = coordinator._closed_projection(*args)
        self.assertEqual(reported["state"], "CLOSED_COMPLETED")
        self.assertFalse(reported["private_or_judge_authority_granted"])
        self.assertFalse(reported["cell_budget_extended"])
        # A pure dictionary remains forbidden at the actual runtime boundary.
        with self.assertRaises(ValueError):
            coordinator._live_cost_readback(reported)

    def test_known_failed_cli_exit_is_retained_in_report_projection(self):
        args = reported_closure()
        args[5]["waitpid"]["returncode"] = 2
        args[7]["original"]["status"] = "failed"
        args[7]["original"]["cell"]["status"] = "failed"
        result = coordinator._closed_projection(*args)
        self.assertEqual((result["state"], result["original_status"]), ("CLOSED_FAILED", "failed"))

    def test_plan_source_public_cell_role_and_clock_mismatches_refuse(self):
        changes = (("role", "audit"), ("arm", "ndu"), ("cell_id", "replacement"),
                   ("cohort", "heldout"), ("public_sha256", "f" * 64),
                   ("plan", ref("/different/plan", "different")),
                   ("clock", {"kind": "linux-monotonic-ns", "host_sha256": "9" * 64, "boot_sha256": "2" * 64}),
                   ("source", {"study": {"commit": "9" * 40}}))
        for key, value in changes:
            args = reported_closure()
            args[6]["binding"][key] = value
            with self.subTest(key=key), self.assertRaises(ValueError):
                coordinator._closed_projection(*args)

    def test_same_id_and_full_original_measurement_document_are_required(self):
        for kind in ("request", "measurement"):
            args = reported_closure()
            if kind == "request":
                args[6]["binding"]["measurement_request"]["sha256"] = "9" * 64
            else:
                args[6]["original_measurement_document"] = {**args[5], "changed": True}
            with self.subTest(kind=kind), self.assertRaises(ValueError):
                coordinator._closed_projection(*args)

    def test_direct_wait_without_original_descendant_owner_cannot_advance(self):
        args = reported_closure()
        args[6]["relation"]["original_descendant_owner_closed"] = False
        with self.assertRaisesRegex(ValueError, "not complete original owner"):
            coordinator._closed_projection(*args)

    def test_unknown_usage_pending_effect_or_false_native_completion_blocks(self):
        for change in ("closed", "usage", "pending", "native", "owner"):
            args = reported_closure()
            if change == "closed":
                args[7]["closed"] = False
            elif change == "usage":
                args[7]["original"]["cell"]["costs"]["model_usage_complete"] = False
            elif change == "pending":
                args[7]["original"]["cell"]["original_pending_mcp_request"] = {"original": True}
            elif change == "native":
                args[7]["original"]["cell"]["native_outcomes_complete"] = False
            else:
                args[7]["original_request_sha256"] = None
            with self.subTest(change=change), self.assertRaises(ValueError):
                coordinator._closed_projection(*args)

    def test_cli_exit_and_endpoint_cannot_be_faked_by_boolean_or_deadline(self):
        for code in (True, 2, None, -9):
            args = reported_closure()
            args[5]["waitpid"]["returncode"] = code
            with self.subTest(code=code), self.assertRaises(ValueError):
                coordinator._closed_projection(*args)
        args = reported_closure()
        args[5]["interval"]["end_ns"] = None
        with self.assertRaises(ValueError):
            coordinator._closed_projection(*args)


class CooperativeGuardControls(NoBusinessControls):
    def setUp(self):
        super().setUp()
        self.temp = tempfile.TemporaryDirectory(prefix="hia-coordinator-neutral-lock-")
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name) / "guard"
        self.marker = {"fixture_only": True, "not_a_study": True}
        self.guard = coordinator._Guard(self.root, self.marker)
        self.addCleanup(self.guard.abandon)

    def test_two_cooperators_cannot_hold_same_original_guard(self):
        self.guard.check()
        with self.assertRaises((BlockingIOError, ValueError)):
            coordinator._Guard(self.root, {"fixture_only": "another"})

    def test_lost_handle_keeps_marker_and_cannot_create_replacement(self):
        original = (self.root / "ACTIVE.json").read_bytes()
        self.guard.abandon()
        with self.assertRaisesRegex(ValueError, "remains unresolved"):
            coordinator._Guard(self.root, {"fixture_only": "replacement"})
        self.assertEqual((self.root / "ACTIVE.json").read_bytes(), original)

    def test_equal_bytes_new_marker_inode_does_not_recreate_original_custody(self):
        path = self.root / "ACTIVE.json"
        raw = path.read_bytes()
        path.unlink()
        path.write_bytes(raw)
        path.chmod(0o600)
        with self.assertRaises(ValueError):
            self.guard.check()

    def test_equal_bytes_new_lock_inode_does_not_replace_original_descriptor(self):
        path = self.root / "LOCK"
        path.unlink()
        path.write_bytes(b"")
        path.chmod(0o600)
        with self.assertRaises(ValueError):
            self.guard.check()

    def test_completed_low_level_guard_can_release_without_erasing_original_other_files(self):
        # This tests a temporary lock primitive only, not forty real closures.
        retained = self.root / "original-evidence.txt"
        retained.write_text("neutral original evidence")
        self.guard.release_completed()
        self.assertFalse((self.root / "ACTIVE.json").exists())
        self.assertEqual(retained.read_text(), "neutral original evidence")
        following = coordinator._Guard(self.root, {"fixture_only": "later independent lock"})
        following.abandon()


if __name__ == "__main__":
    unittest.main()
