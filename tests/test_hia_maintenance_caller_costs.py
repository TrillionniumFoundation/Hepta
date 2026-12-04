"""Narrow pure-data controls for original caller cost joins.

Neutral dictionaries exercise relations and arithmetic, not authority.
No successful ParentAdmission, TerminalAuditReadback, terminal caller capability,
provider, native candidate or fixture child process is created here.
"""
from copy import deepcopy
from fractions import Fraction
from hashlib import sha256
from types import SimpleNamespace
import os
import time
import unittest
from unittest.mock import patch

from tools import hia_maintenance_caller_costs as c
from tests.test_hia_maintenance_assessment import plan, record, span, empty_cost_cap

a, judge = c.assessment, c.judge


def h(value):
    return sha256(value.encode()).hexdigest()


def ref(name):
    return {"path": "/neutral/" + name, "sha256": h(name), "bytes": 1, "mode": 0o400}


def fixture():
    clock = {"kind": "linux-monotonic-ns", "host_sha256": h("host"), "boot_sha256": h("boot")}
    caller = {"pid": 51, "ppid": 17, "start_ticks": 42}
    request = {"schema": c.boundary.SCHEMA, "episode_id": "neutral.original", "started_ns": 10,
        "plan_reference": ref("plan"), "clock": clock, "observer": {"pid": 17, "ppid": 1, "start_ticks": 4},
        "executable": ref("python"), "implementation": ref("caller_primitive"), "source_references": [],
        "cwd": "/neutral/study", "argv": []}
    binding = {"request": ref("request"), "launch": ref("launch"), "terminal": ref("terminal"),
               "plan_reference": request["plan_reference"], "clock": clock}
    launch = {"schema": c.boundary.SCHEMA, "request_sha256": binding["request"]["sha256"],
              "caller": caller, "spawn_started_ns": 20, "spawn_returned_ns": 21}
    terminal = {"schema": c.boundary.SCHEMA, "request_sha256": binding["request"]["sha256"],
        "episode_id": request["episode_id"], "plan_reference": request["plan_reference"],
        "launch_reference": binding["launch"], "clock": clock, "caller": caller,
        "waitid": {"pid": 51, "si_code": os.CLD_EXITED, "si_status": 0, "observed_ns": 99},
        "waitpid": {"pid": 51, "status": 0, "returncode": 0, "observed_ns": 100},
        "interval": {"start_ns": 10, "end_ns": 100, "observed_wall_ns": 90},
        "measurement_observed_prefix": {"start_ns": 10, "end_ns": 110, "pre_spawn_wall_ns": 10,
                                         "post_caller_observed_wall_ns": 10},
        "raw_streams": {"stdout": ref("stdout.raw"), "stderr": ref("stderr.raw")},
        "all_original_streams_reached_eof": True, "endpoint_is_actual_wait_observation": True,
        "exact_kernel_exit_instant_claimed": False, "caller_final_serialization_precedes_terminal_wait": True,
        "descendant_cleanup_authenticated": False, "whole_study_complete": False,
        "plan_qualification_authenticated": False, "original_cell_budget_extended": False,
        "additional_model_turns_granted": 0}
    study = {"root": "/neutral/study", "commit": "1" * 40, "tree": "2" * 40}
    target = {"role": "learner", "arm": "fixed", "cell_id": "unit.0.fixed", "launcher": caller,
        "launch": {"plan": request["plan_reference"], "study": study, "boot_id": "boot"},
        "creation_ns": 30, "original_owner_request_sha256": h("original owner"), "reported_endpoint_ns": None,
        "owner": {"request": {"parent_pid": 51, "started_ns": 40}, "end_ns": 90,
                  "descendants_closed_by_original_owner": True}}
    return binding, request, launch, terminal, target, study


def projected():
    binding, request, launch, terminal, target, study = fixture()
    observed = c.measurement_projection(binding, request, launch, terminal,
                                        expected_request_sha256=binding["request"]["sha256"])
    return binding, request, observed, target, study


def operation(name, start, end, complete=True):
    return {"operation": name, "start_ns": start, "end_ns": end, "wall_ns": end - start, "complete": complete}


class OriginalTerminalRelationControls(unittest.TestCase):
    def test_original_direct_child_wait_and_request_define_endpoint(self):
        binding, request, observed, target, study = projected()
        relation = c.join_projection(observed, target, clock=request["clock"],
                                    plan_reference=binding["plan_reference"], study=study)
        self.assertEqual((observed["start_ns"], observed["end_ns"]), (10, 100))
        self.assertEqual(relation["owner_request_sha256"], target["original_owner_request_sha256"])
        self.assertTrue(relation["original_descendant_owner_closed"])
        self.assertTrue(relation["direct_caller_does_not_grant_descendant_authority"])

    def test_failed_or_signalled_caller_retains_actual_observed_cost(self):
        for code, status, si_code, si_status in ((7, 7 << 8, os.CLD_EXITED, 7), (-9, 9, os.CLD_KILLED, 9)):
            with self.subTest(code=code):
                binding, request, launch, terminal, unused, unused = fixture()
                terminal["waitpid"].update(returncode=code, status=status)
                terminal["waitid"].update(si_code=si_code, si_status=si_status)
                value = c.measurement_projection(binding, request, launch, terminal,
                                                expected_request_sha256=binding["request"]["sha256"])
                self.assertEqual(value["returncode"], code)
                self.assertEqual(value["end_ns"] - value["start_ns"], 90)

    def test_declared_deadline_or_proc_absence_cannot_replace_actual_wait(self):
        for change in ("interval", "no_wait", "exact_kernel", "wait_mismatch"):
            binding, request, launch, terminal, unused, unused = fixture()
            if change == "interval":
                terminal["interval"].update(end_ns=500, observed_wall_ns=490)
            elif change == "no_wait":
                terminal["waitpid"] = None
                terminal["outer_launcher_absence_observed_ns"] = 100
            elif change == "exact_kernel":
                terminal["exact_kernel_exit_instant_claimed"] = True
            else:
                terminal["waitid"]["si_status"] = 7
            with self.subTest(change=change), self.assertRaises((ValueError, TypeError)):
                c.measurement_projection(binding, request, launch, terminal,
                                         expected_request_sha256=binding["request"]["sha256"])

    def test_request_and_original_parent_identity_cannot_be_rebound(self):
        for change in ("request", "parent", "launch_process"):
            binding, request, launch, terminal, unused, unused = fixture()
            if change == "request":
                launch["request_sha256"] = h("replacement")
            elif change == "parent":
                request["observer"]["pid"] = 99
            else:
                launch["caller"] = {**launch["caller"], "start_ticks": 43}
            with self.subTest(change=change), self.assertRaises(c.CallerCostUnsettled):
                c.measurement_projection(binding, request, launch, terminal,
                                         expected_request_sha256=binding["request"]["sha256"])

    def test_same_pid_new_start_ticks_or_parent_does_not_join(self):
        for change in ("start_ticks", "ppid"):
            binding, request, observed, target, study = projected()
            target["launcher"] = {**target["launcher"], change: 999}
            with self.subTest(change=change), self.assertRaises(c.CallerCostUnsettled):
                c.join_projection(observed, target, clock=request["clock"],
                                  plan_reference=binding["plan_reference"], study=study)

    def test_original_plan_source_host_and_boot_are_all_required(self):
        for change in ("plan", "study", "host", "boot", "launch_boot"):
            binding, request, observed, target, study = projected()
            clock = deepcopy(request["clock"])
            if change == "plan":
                target["launch"]["plan"] = ref("another plan")
            elif change == "study":
                target["launch"]["study"] = {**study, "tree": "3" * 40}
            elif change == "launch_boot":
                target["launch"]["boot_id"] = "other boot"
            else:
                clock[change + "_sha256"] = h("other " + change)
            with self.subTest(change=change), self.assertRaises(c.CallerCostUnsettled):
                c.join_projection(observed, target, clock=clock,
                                  plan_reference=binding["plan_reference"], study=study)

    def test_caller_exit_does_not_finish_unknown_descendants_or_invent_owner_request(self):
        binding, request, observed, target, study = projected()
        target["owner"], target["original_owner_request_sha256"] = None, None
        relation = c.join_projection(observed, target, clock=request["clock"],
                                    plan_reference=binding["plan_reference"], study=study)
        self.assertFalse(relation["original_descendant_owner_closed"])
        self.assertIsNone(target["original_owner_request_sha256"])
        self.assertTrue(relation["allocation_uses_measured_caller_request_because_original_owner_is_missing"])
        self.assertEqual(relation["owner_request_sha256"], observed["request_sha256"])

    def test_owner_or_reported_prefix_after_wait_cannot_be_closed_by_that_caller(self):
        for change in ("owner_parent", "owner_end", "reported_end", "creation"):
            binding, request, observed, target, study = projected()
            if change == "owner_parent":
                target["owner"]["request"]["parent_pid"] = 99
            elif change == "owner_end":
                target["owner"]["end_ns"] = 101
            elif change == "reported_end":
                target["reported_endpoint_ns"] = 101
            else:
                target["creation_ns"] = 101
            with self.subTest(change=change), self.assertRaises(c.CallerCostUnsettled):
                c.join_projection(observed, target, clock=request["clock"],
                                  plan_reference=binding["plan_reference"], study=study)


class SourceCommandAndReadControls(unittest.TestCase):
    def command(self):
        binding, request, unused, target, study = projected()
        request["argv"] = [request["executable"]["path"], "-I", "-B", study["root"] + "/" + c.runner.SELF,
                           "--plan", binding["plan_reference"]["path"], "--plan-sha256", binding["plan_reference"]["sha256"],
                           "--cell-id", target["cell_id"]]
        return binding, request, target, study

    def test_actual_frozen_cli_and_complete_original_arguments_are_required(self):
        binding, request, target, study = self.command()
        self.assertEqual(c.command_projection(request, role="learner", arm="fixed", cell_id=target["cell_id"],
            task_id="neutral.0", plan_reference=binding["plan_reference"], study_root=study["root"]), c.runner.SELF)
        for change in ("script", "request", "cell", "duplicate", "inline", "cwd"):
            other = deepcopy(request)
            if change == "script": other["argv"][3] = "/neutral/replacement.py"
            elif change == "request": other["argv"][7] = h("different original plan")
            elif change == "cell": other["argv"][-1] = "unit.0.ndu"
            elif change == "duplicate": other["argv"] += ["--cell-id", target["cell_id"]]
            elif change == "inline": other["argv"][3:4] = ["-c", "print('unfrozen')"]
            else: other["cwd"] = "/neutral/replacement"
            with self.subTest(change=change), self.assertRaises(c.CallerCostUnsettled):
                c.command_projection(other, role="learner", arm="fixed", cell_id=target["cell_id"],
                    task_id="neutral.0", plan_reference=binding["plan_reference"], study_root=study["root"])

    def test_publisher_argument_must_name_the_original_audit_launch(self):
        binding, request, unused, study = self.command()
        request["argv"] = [request["executable"]["path"], "-I", "-B", study["root"] + "/" + c.physical.audit_runner.SELF,
            "publish", "--plan", binding["plan_reference"]["path"], "--plan-sha256", binding["plan_reference"]["sha256"],
            "--task-id", "neutral.0", "--launch-sha256", h("original audit launch")]
        self.assertEqual(c.command_projection(request, role="publisher", arm=None, cell_id=None, task_id="neutral.0",
            plan_reference=binding["plan_reference"], study_root=study["root"], audit_launch_sha256=h("original audit launch")),
            c.physical.audit_runner.SELF)
        with self.assertRaises(c.CallerCostUnsettled):
            c.command_projection(request, role="publisher", arm=None, cell_id=None, task_id="neutral.0",
                plan_reference=binding["plan_reference"], study_root=study["root"], audit_launch_sha256=h("different launch"))

    def test_complete_bytes_are_checked_and_expired_observer_does_not_read(self):
        now = time.monotonic_ns()
        reader = c._Read({"origin_ns": now, "deadline_ns": now + 2_000_000_000, "boot_id": c.runner.boot_id()})
        raw = b"neutral complete original bytes"
        reference = {"path": "/neutral/original", **c.runner.pin(raw), "mode": 0o400}
        self.assertEqual(reader.raw(SimpleNamespace(ref_bytes=lambda unused: raw), reference), raw)
        with self.assertRaises(c.CallerCostUnsettled):
            reader.raw(SimpleNamespace(ref_bytes=lambda unused: raw[:-1] + b"X"), reference)
        expired = c._Read({"origin_ns": now - 10, "deadline_ns": now, "boot_id": c.runner.boot_id()})
        def must_not_read(unused): raise AssertionError("expired observation cannot read")
        with self.assertRaises(c.CallerCostUnsettled):
            expired.raw(SimpleNamespace(ref_bytes=must_not_read), reference)


class CapabilityBoundaryControls(unittest.TestCase):
    def test_json_endpoint_and_subclass_cannot_enter_the_live_join(self):
        class NamedTerminal(c.boundary.TerminalCallerMeasurement):
            pass
        for value in ({"waitpid": {"returncode": 0}}, True, object.__new__(NamedTerminal)):
            with self.subTest(value_type=type(value)), self.assertRaises(c.CallerCostUnsettled):
                c.read_caller_cost(value, {}, expected_request_sha256=h("request"), role="learner", arm="fixed", observer_interval={})

    def test_cost_join_capability_cannot_enter_private_assessment(self):
        value = object.__new__(c.CallerCostReadback)
        with self.assertRaises(a.UnsettledAssessment):
            a.assess_task(value)
        with self.assertRaises(a.UnsettledAssessment):
            a.converted(value, {})
        with self.assertRaises(c.CallerCostUnsettled):
            c.CallerCostReadback(object(), {}, {}, h("request"), "learner", "fixed", {})

    def test_aggregate_rejects_a_serialized_caller_join(self):
        raw = judge.encoded(plan())
        with self.assertRaises(c.CallerCostUnsettled):
            c.aggregate_with_callers(raw, plan_sha256=sha256(raw).hexdigest(), caller_readbacks=[{"original_caller_terminal_observed": True}])


class PureCallerAggregationControls(unittest.TestCase):
    def rows(self):
        raw = judge.encoded(plan())
        base = record()
        base["learners"]["ndu"] = record(closed=False)["learners"]["ndu"]
        # Explicit cost-only mocked arithmetic routing, never private authority.
        with patch.object(a, "cost_record", return_value=deepcopy(base)):
            report = a.aggregate_study(raw, plan_sha256=sha256(raw).hexdigest(), cost_readbacks=[empty_cost_cap()])
        original, request, observed, target, study = projected()
        relation = c.join_projection(observed, target, clock=request["clock"],
                                     plan_reference=original["plan_reference"], study=study)
        binding = {"plan": {"path": "/neutral/plan", **c.runner.pin(raw), "mode": 0o400}, "clock": request["clock"],
            "measurement_request": original["request"], "measurement_terminal": original["terminal"],
            "public_sha256": base["public_sha256"], "task_id": base["task_id"], "cohort": "calibration", "role": "learner", "arm": "fixed"}
        row = {"document": {"binding": binding, "measurement": observed, "relation": relation,
                           "resolved_original_obligation": "unit.0.fixed:original_outer_caller_final_serialization_and_terminal_endpoint"},
            "costs": {"caller_measurement_observation": {"operations": [operation("observe_original_direct_child", 95, 120)]},
                      "caller_join_observation": {"operations": [operation("complete_original_caller_cost_join", 130, 140)]}}}
        report["tasks"][base["public_sha256"]]["intervals"] = [a.interval("owner.original", request["clock"], 20, 80,
            "fixed", target["original_owner_request_sha256"], h("original owner receipt"), "original_owner")]
        return report, row

    def test_actual_caller_union_extends_coverage_without_double_counting_owner(self):
        base, row = self.rows()
        result = c.augment_cost_report(base, [row])
        union = result["observed_clock_interval_unions"][0]
        self.assertEqual(union["observed_wall_ns"], 120)
        self.assertEqual(union["allocated_observed_wall_ns"]["fixed"], judge.fraction(Fraction(390, 4)))
        self.assertEqual(len(result["cells"]), 40)
        self.assertEqual(result["scopes"]["heldout_only"]["planned_cell_denominator"], 32)
        self.assertEqual(result["cells"], base["cells"])
        self.assertEqual(result["economic_status"], "UNSETTLED")
        self.assertIsNone(result["complete_economic_wall_ns"])
        self.assertIsNone(result["billed_money"])

    def test_repeated_same_episode_does_not_double_count_measurement_and_readback(self):
        base, row = self.rows()
        result = c.augment_cost_report(base, [row, deepcopy(row)])
        self.assertEqual(result["observed_clock_interval_unions"][0]["observed_wall_ns"], 120)
        self.assertEqual(len(result["original_caller_readbacks"]), 2)

    def test_conflicting_episode_retains_both_originals_and_neither_join_wins(self):
        base, first = self.rows()
        second = deepcopy(first)
        second["document"]["measurement"]["end_ns"] = 105
        result = c.augment_cost_report(base, [first, second])
        self.assertEqual(result["original_caller_readbacks"], [])
        self.assertEqual(result["resolved_original_caller_obligations"], [])
        self.assertEqual(result["observed_clock_interval_unions"][0]["observed_wall_ns"], 60)
        self.assertEqual(result["unsettled_caller_readbacks"][0]["retained_original_readbacks"], [first, second])
        self.assertEqual(result["cells"], base["cells"])

    def test_unplanned_or_replaced_plan_caller_cannot_enter_original_denominator(self):
        for change in ("task", "plan"):
            base, row = self.rows()
            row["document"]["binding"]["public_sha256" if change == "task" else "plan"] = (
                h("unplanned") if change == "task" else {"sha256": h("replacement")})
            with self.subTest(change=change):
                result = c.augment_cost_report(base, [row])
                self.assertEqual(len(result["cells"]), 40)
                self.assertEqual(result["original_caller_readbacks"], [])
                self.assertTrue(result["unsettled_caller_readbacks"])

    def test_changed_interval_endpoints_stay_unjoined_after_a_third_observation(self):
        original = span("original", 10, 20)
        changed = {**original, "end_ns": 30}
        rows, unjoined = c.merge_intervals([original, changed, original])
        self.assertEqual(rows, [])
        self.assertEqual(unjoined, [original, changed])

    def test_missing_original_caller_does_not_close_complete_costs(self):
        raw = judge.encoded(plan())
        report = c.aggregate_with_callers(raw, plan_sha256=sha256(raw).hexdigest())
        self.assertEqual(report["planned_cell_denominator"], 40)
        self.assertEqual(report["original_caller_readbacks"], [])
        self.assertEqual(report["economic_status"], "UNSETTLED")
        self.assertIsNone(report["complete_economic_wall_ns"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
