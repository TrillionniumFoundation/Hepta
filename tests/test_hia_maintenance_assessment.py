"""NEW pure reconstruction controls; no original study or ParentAdmission.

Neutral rows below exercise arithmetic and report routing only. They do not
authenticate a task, create native images or establish a physical readback.
"""
from copy import deepcopy
from fractions import Fraction
from hashlib import sha256
from pathlib import Path
from types import SimpleNamespace
import os
import tempfile
import time
import unittest
from unittest.mock import patch

from tools import hia_maintenance_assessment as a
from tools import hia_maintenance_judge as judge


def h(value):
    return sha256(value.encode()).hexdigest()


def plan():
    cells = []
    for task in range(10):
        ref = {"path": "/neutral/public." + str(task), "bytes": 1,
               "sha256": h("neutral-public-" + str(task)), "mode": 0o400}
        for arm in a.ARMS:
            cells.append({"id": "unit." + str(task) + "." + arm, "arm": arm,
                "phase": "calibration" if task < 2 else "heldout", "public": ref})
    return {"schema": a.runner.PLAN_SCHEMA, "budget": deepcopy(a.runner.BUDGET), "cells": cells}


def empty_cost_cap():
    # Only used for negative capability checks or explicitly mocked routing.
    return object.__new__(a.physical.TaskCostReadback)


def record(*, closed=True):
    p = plan()
    learners = {}
    for row in p["cells"][:4]:
        arm = row["arm"]
        learners[arm] = {"cell_id": row["id"], "arm": arm, "cohort": "calibration",
            "original_request_sha256": h("original-request-" + arm), "closed": closed,
            "status": "failed" if closed else "unknown",
            "original_costs": {"complete_original_runner_wall_ns": 123} if closed else None,
            "usage": a.usage([], complete=closed, known_expected=0 if closed else None),
            "known_phase_wall_ns": None if closed else 57,
            "closed_original_sha256": h("original-closed-" + arm) if closed else None,
            "original_runner_reference": None, "raw_original": None,
            "retained_prefixes": [] if closed else [{"neutral_prefix": arm}]}
    return {"plan_sha256": judge.digest(p), "task_id": "neutral.0", "public_sha256": p["cells"][0]["public"]["sha256"],
        "cohort": "calibration", "learners": learners, "intervals": [], "preparation": None,
        "original_costs": {"audit": {"complete_original_runner_wall_ns": 101}},
        "missing_obligations": [], "retained_readbacks": []}


def span(name, start, end, allocation="shared", owner=None, boot="boot"):
    return a.interval(name, {"kind": "linux-monotonic-ns", "host_sha256": h("host"), "boot_sha256": h(boot)},
        start, end, allocation, None if allocation == "shared" else h(owner or name), h("receipt-" + name), "neutral")


class PureUsageControls(unittest.TestCase):
    def turn(self, usage):
        charge = judge.model_usage_tokens(usage)
        receipt = {"provider_process_and_usage_settled": True, "usage": usage,
                   "charged_model_tokens": charge, "request_sha256": h("request"), "status": "failed"}
        return {"index": 1, "receipt": receipt, "receipt_sha256": judge.digest(receipt),
                "request_sha256": h("request"), "charged_model_tokens": charge}

    def test_original_inclusive_totals_do_not_charge_cache_or_reasoning_twice(self):
        counters = dict(input_tokens=100, cached_input_tokens=40, cache_write_input_tokens=60,
                        output_tokens=10, reasoning_output_tokens=5)
        result = a.usage([self.turn(counters)], complete=True, known_expected=110)
        self.assertEqual(result["model_tokens"], 110)
        self.assertEqual(result["complete_counters"], counters)

    def test_unknown_empty_prefix_is_not_known_zero(self):
        result = a.usage([], complete=False, known_expected=None)
        self.assertIsNone(result["known_model_tokens"])
        self.assertIsNone(result["model_tokens"])
        self.assertIsNone(result["known_counters"])
        self.assertEqual(a.usage([], complete=True, known_expected=0)["model_tokens"], 0)

    def test_attempted_default_zero_usage_cannot_fund_a_known_prefix(self):
        row = self.turn({name: 0 for name in judge.USAGE_FIELDS})
        with self.assertRaises(a.UnsettledAssessment):
            a.usage([row], complete=False, known_expected=0)

    def test_failed_settled_prefix_retains_usage_without_claiming_complete_usage(self):
        counters = dict(input_tokens=12, cached_input_tokens=3, cache_write_input_tokens=4,
                        output_tokens=5, reasoning_output_tokens=1)
        result = a.usage([self.turn(counters)], complete=False, known_expected=17)
        self.assertEqual(result["known_model_tokens"], 17)
        self.assertIsNone(result["model_tokens"])
        self.assertEqual(result["known_counters"], counters)

    def test_false_settled_flag_and_charge_conflicts_are_rejected(self):
        counters = dict(input_tokens=12, cached_input_tokens=3, cache_write_input_tokens=4,
                        output_tokens=5, reasoning_output_tokens=1)
        row = self.turn(counters)
        row["charged_model_tokens"] = 22
        with self.assertRaises(a.UnsettledAssessment):
            a.usage([row], complete=False, known_expected=22)
        row = self.turn(counters)
        row["receipt"]["provider_process_and_usage_settled"] = False
        row["receipt_sha256"] = judge.digest(row["receipt"])
        with self.assertRaises(a.UnsettledAssessment):
            a.usage([row], complete=False, known_expected=17)


class PureIntervalControls(unittest.TestCase):
    def test_nested_audit_publisher_and_reader_have_one_exact_union(self):
        rows = [span("cell", 0, 100, "fixed"), span("audit", 100, 201),
                span("publisher", 150, 250), span("reader", 240, 271)]
        value = a.union_intervals(rows)[0]
        self.assertEqual(value["observed_wall_ns"], 271)
        self.assertEqual(value["allocated_observed_wall_ns"]["fixed"], judge.fraction(Fraction(571, 4)))
        for arm in a.ARMS[1:]:
            self.assertEqual(value["allocated_observed_wall_ns"][arm], judge.fraction(Fraction(171, 4)))

    def test_same_owner_prefix_and_terminal_are_not_double_counted(self):
        value = a.union_intervals([span("prefix", 0, 50, "fixed", "same"),
                                   span("terminal", 0, 100, "fixed", "same")])[0]
        self.assertEqual(value["observed_wall_ns"], 100)

    def test_distinct_original_owners_overlapping_are_unsettled(self):
        for arm in ("fixed", "ordinary"):
            with self.subTest(arm=arm), self.assertRaises(a.UnsettledAssessment):
                a.union_intervals([span("one", 0, 50, "fixed"), span("two", 40, 60, arm)])

    def test_different_boots_are_never_merged(self):
        self.assertEqual(len(a.union_intervals([span("one", 0, 50), span("two", 0, 50, boot="other")])), 2)


class StudyAndMergeControls(unittest.TestCase):
    def aggregate(self, p=None, rows=()):
        raw = judge.encoded(plan() if p is None else p)
        if not rows:
            return a.aggregate_study(raw, plan_sha256=sha256(raw).hexdigest())
        with patch.object(a, "cost_record", side_effect=list(rows)):
            return a.aggregate_study(raw, plan_sha256=sha256(raw).hexdigest(),
                                     cost_readbacks=[empty_cost_cap() for unused in rows])

    def test_fixed_forty_and_thirty_two_denominators_survive_all_missing(self):
        result = self.aggregate()
        self.assertEqual(len(result["cells"]), 40)
        self.assertEqual(result["scopes"]["calibration_inclusive"]["planned_cell_denominator"], 40)
        self.assertEqual(result["scopes"]["heldout_only"]["planned_cell_denominator"], 32)
        self.assertIsNone(result["complete_economic_wall_ns"])
        self.assertEqual(result["economic_status"], "UNSETTLED")
        self.assertFalse(result["unknown_costs_changed_to_zero"])

    def test_three_closed_original_costs_and_one_unknown_prefix_survive_in_same_task(self):
        row = record()
        row["learners"]["ndu"] = record(closed=False)["learners"]["ndu"]
        result = self.aggregate(rows=[row])
        self.assertEqual(len(result["cells"]), 40)
        arms = result["scopes"]["calibration_inclusive"]["arms"]
        self.assertEqual(arms["fixed"]["closed_original_cells"], 1)
        self.assertEqual(arms["ndu"]["unknown_original_cells"], 1)
        self.assertEqual(arms["ndu"]["known_unsettled_phase_wall_ns"], 57)
        self.assertIsNone(arms["ndu"]["known_model_tokens"])
        self.assertEqual(result["cells"][0]["reported_audit_wall_share_ns"], judge.fraction(Fraction(101, 4)))

    def test_conflicting_owner_intervals_do_not_erase_original_costs_or_denominator(self):
        row = record()
        row["intervals"] = [span("one", 0, 50, "fixed"), span("two", 40, 60, "ordinary")]
        result = self.aggregate(rows=[row])
        self.assertEqual(len(result["cells"]), 40)
        self.assertEqual(result["cells"][0]["original"]["original_costs"]["complete_original_runner_wall_ns"], 123)
        self.assertIsNone(result["observed_clock_interval_unions"])
        self.assertTrue(result["observed_interval_union_failures"])

    def test_original_owner_replacement_and_terminal_conflicts_are_not_latest_wins(self):
        first, second = record(closed=False), record()
        second["learners"]["fixed"]["original_request_sha256"] = h("replacement")
        with self.assertRaises(a.UnsettledAssessment):
            a.merge_cost_records(first, second)
        first, second = record(), record()
        second["learners"]["fixed"]["original_costs"]["complete_original_runner_wall_ns"] += 1
        with self.assertRaises(a.UnsettledAssessment):
            a.merge_cost_records(first, second)

    def test_terminal_closure_retains_the_original_unknown_prefix(self):
        result = a.merge_cost_records(record(closed=False), record())
        self.assertTrue(result["learners"]["ndu"]["closed"])
        self.assertEqual(result["learners"]["ndu"]["retained_prefixes"], [{"neutral_prefix": "ndu"}])

    def test_every_original_budget_and_cell_count_is_unchanged(self):
        for name in a.runner.BUDGET:
            p = plan()
            p["budget"][name] += 1
            with self.subTest(name=name), self.assertRaises(a.UnsettledAssessment):
                self.aggregate(p)
        p = plan()
        p["cells"].pop()
        with self.assertRaises(a.UnsettledAssessment):
            self.aggregate(p)

    def test_cost_only_or_serialized_objects_cannot_enter_actual_task_assessment(self):
        for value in (empty_cost_cap(), {"authenticated": True}, None):
            with self.subTest(value=type(value)), self.assertRaises(a.UnsettledAssessment):
                a.assess_task(value)
        raw = judge.encoded(plan())
        with self.assertRaises(a.UnsettledAssessment):
            a.aggregate_study(raw, plan_sha256=sha256(raw).hexdigest(), cost_readbacks=[{"closed": True}])

    def test_volatile_snapshots_are_not_immutable_reference_authority(self):
        ref = {"path": "/neutral/active-stream", "bytes": 1, "sha256": h("stream"), "mode": 0o600}
        self.assertEqual(list(a.references({"volatile_snapshots": [ref]})), [])
        self.assertEqual(list(a.references({"volatile_snapshot_inventory": [ref]})), [])
        self.assertEqual(list(a.references({"original": ref})), [ref])


class DataBytes:
    """Neutral bytes only. This is deliberately not a physical capability."""
    def __init__(self):
        self.items, self.reads = {}, []

    def put(self, value):
        raw = value if type(value) is bytes else judge.encoded(value)
        key = sha256(raw).hexdigest()
        self.items[key] = raw
        return key

    def raw(self, key):
        self.reads.append(key)
        return self.items[key]

    def document(self, key):
        return judge.canonical(self.raw(key), key, "neutral unit document")

    def retained(self, raw):
        return {"original_raw_sha256": self.put(raw), "bytes": len(raw)}


def oracle_fixture(mismatch=False):
    cases = [{"expected": {"values": [7]}}]
    value = 8 if mismatch else 7
    row = {"start_ns": 10, "end_ns": 20, "wall_ns": 10, "native_calls": 1,
        "expected_native_calls": 1, "repetitions": 1, "completed_cases": 1, "hashed_results": 1,
        "inflight_call_outcome_unknown": False, "full_workload_completed": True,
        "status": "refused" if mismatch else "passed",
        "output_sequence_sha256": sha256(value.to_bytes(4, "little")).hexdigest(),
        "mismatch_examples": [{"repetition": 0, "case": 0, "observed": 8, "expected": 7}] if mismatch else []}
    return row, cases


def scalar_fixture(tie=False, only_baseline=False):
    request = {"schema": "hepta.hia.ndu-request.v1", "objective_sha256": h("neutral-objective"),
        "generation": 1, "resource_cap_q32": 100, "candidates": [
            {"id": "abstain", "cost_q32": 5, "uncertainty_q32": 0, "resource_q32": 3,
             "hard_violation": False, "support_sha256": h("neutral-original-support")},
            {"id": "candidate.1", "cost_q32": 5 if tie else 3, "uncertainty_q32": 0, "resource_q32": 4,
             "hard_violation": only_baseline, "support_sha256": h("neutral-proposal-support")} ]}
    frontier = ["abstain"] if only_baseline else ["abstain", "candidate.1"] if tie else ["candidate.1"]
    disposition = "InfeasibleExplicitAbstain" if only_baseline else "ParetoSetRequiresSlowPath" if tie else "UniqueParetoRecommendation"
    recommendation = "abstain" if only_baseline else None if tie else "candidate.1"
    response = {"schema": "hepta.hia.ndu-native-response.v1", "request_sha256": judge.digest(request),
        "objective_sha256": request["objective_sha256"], "generation": 1,
        "pareto_frontier": frontier, "rejected": [{"id": "candidate.1", "reasons": "neutral hard violation"}] if only_baseline else [],
        "disposition": disposition, "advisory_recommendation": recommendation}
    source = "native_explicit_abstain" if only_baseline else "caller_pareto_tie_policy" if tie else "native_unique_pareto"
    resolution = {"schema": "hepta.hia.ndu-scalar-selection.v1", "profile": "hia-total-cost-ms-v1",
        "request_sha256": judge.digest(request), "native_response_sha256": judge.digest(response),
        "native_disposition": disposition, "native_recommendation": recommendation,
        "validated_pareto_frontier": frontier, "selected_id": "abstain" if tie or only_baseline else "candidate.1",
        "selection_source": source, "caller_tie_policy": "incumbent-if-on-frontier-else-lexicographic-id.v1",
        "caller_tie_policy_applied": tie and not only_baseline,
        "scope": "fixed scalar supplied-cost profile and caller tie policy only",
        "assumptions": ["caller already admitted the unchanged native bridge source and executable",
            "request uses hia-total-cost-ms-v1 with zero Pareto tolerance and no scalarization"],
        "native_identity_validated_here": False, "authority": "ADVISORY_ONLY",
        "proves_program_safety": False, "forecast_is_observed_benefit": False,
        "incremental_ndu_advantage_established": False}
    return request, response, resolution


def pump_fixture():
    data = DataBytes()
    request, response, unused = scalar_fixture()
    identity = {"neutral_original_identity": h("native-image-name-only")}
    row = {"schema": "hepta.hia.ndu-native-observation.v1", "stdin": data.retained(judge.encoded(request)),
        "native_identity": identity, "response_admitted": True, "error": None,
        "pump": {"schema": "hepta.hia.bounded-shadow-observation.v1", "started": True, "pid": 123,
            "stdout": data.retained(judge.encoded(response) + b"\n"), "stderr": data.retained(b""),
            "eof": {"stdout": True, "stderr": True}, "streams_complete": True, "cleanup_confirmed": True,
            "returncode": 0, "wall_ns": 1234, "error": None}}
    return data, row, request, response, identity


class ActualBytesProjectionControls(unittest.TestCase):
    def test_captured_path_adapter_never_opens_an_unregistered_path(self):
        interval = {"origin_ns": 0, "deadline_ns": time.monotonic_ns() + 1_000_000_000, "boot_id": "neutral"}
        fake = SimpleNamespace(costs={"post_run_readonly_observation": {"interval": interval}})
        original = a.Originals(fake)
        with tempfile.NamedTemporaryFile() as path:
            with self.assertRaises(a.UnsettledAssessment):
                original.observed(path.name)

    def test_captured_reference_rejects_same_extent_with_changed_bytes(self):
        ref = {"path": "/neutral/data", "bytes": 3, "sha256": sha256(b"one").hexdigest(), "mode": 0o400}
        fake = SimpleNamespace(costs={"post_run_readonly_observation": {"interval": {"deadline_ns": time.monotonic_ns() + 1_000_000_000}}},
                               ref_bytes=lambda unused: b"two")
        with self.assertRaises(a.UnsettledAssessment):
            a.Originals(fake).reference(ref)

    def test_conflicting_original_path_pins_are_not_latest_wins(self):
        fake = SimpleNamespace(costs={"post_run_readonly_observation": {"interval": {"deadline_ns": time.monotonic_ns() + 1_000_000_000}}})
        original = a.Originals(fake)
        ref = {"path": "/neutral/data", "bytes": 3, "sha256": h("one"), "mode": 0o400}
        with self.assertRaises(a.UnsettledAssessment):
            original.capture_paths(ref, {**ref, "sha256": h("two")})

    def test_support_inventory_is_not_a_serialized_capability(self):
        original = SimpleNamespace(cap={"physical_receipts_complete": True})
        with self.assertRaises(a.UnsettledAssessment):
            a.SupportOriginals(original)

    def support_component(self, directory):
        root = Path(directory)
        path = root / "neutral.txt"
        path.write_bytes(b"original neutral data")
        path.chmod(0o400)
        captured = a.physical.parent_reader.PhysicalInputs((root,))
        captured.read(path, mode=0o400)
        row = {key: captured.files[str(path)][key] for key in ("bytes", "sha256", "mode", "physical")}
        # This isolates the data-read method. No SupportedPackage, original
        # TerminalAuditReadback, parent or authenticated judge result is made.
        support = object.__new__(a.SupportOriginals)
        support.package_root, support.members = root, {"neutral.txt": row}
        support.audit = a.physical.parent_reader.PhysicalInputs((root,))
        support.originals = SimpleNamespace(before=lambda: None, receipts=set(), measurements=[])
        return support, path

    def test_support_component_reads_complete_original_bytes_and_charges_observer(self):
        with tempfile.TemporaryDirectory() as directory:
            support, path = self.support_component(directory)
            raw, ref = support.observed(path, mode=0o400)
            self.assertEqual(raw, b"original neutral data")
            self.assertEqual(ref["sha256"], sha256(raw).hexdigest())
            self.assertTrue(support.originals.measurements[0]["complete"])
            self.assertGreaterEqual(support.originals.measurements[0]["wall_ns"], 0)

    def test_support_component_rejects_new_inode_with_identical_bytes(self):
        with tempfile.TemporaryDirectory() as directory:
            support, path = self.support_component(directory)
            replacement = path.with_name("replacement")
            replacement.write_bytes(path.read_bytes())
            replacement.chmod(0o400)
            os.replace(replacement, path)
            with self.assertRaises(a.UnsettledAssessment):
                support.observed(path, mode=0o400)
            self.assertFalse(support.originals.measurements[0]["complete"])

    def test_support_component_cannot_read_another_file_or_renew_observer(self):
        with tempfile.TemporaryDirectory() as directory:
            support, path = self.support_component(directory)
            other = path.with_name("unregistered")
            other.write_bytes(b"unregistered data")
            with self.assertRaises(a.UnsettledAssessment):
                support.observed(other)
            def expired():
                raise a.UnsettledAssessment("original observer expired")
            support.originals.before = expired
            with self.assertRaises(a.UnsettledAssessment):
                support.observed(path)


class SemanticProjectionControls(unittest.TestCase):
    def test_complete_finite_return_can_be_projected_without_granting_authentication(self):
        row, cases = oracle_fixture()
        self.assertEqual(a.typed_semantic_outcome(row, cases, 20), "passed")

    def test_actual_typed_counterexample_is_a_refusal(self):
        row, cases = oracle_fixture(True)
        self.assertEqual(a.typed_semantic_outcome(row, cases, 20), "refused")

    def test_generic_known_rejection_is_not_a_counterexample(self):
        with self.assertRaises((a.UnsettledAssessment, a.physical.UnsettledAudit, KeyError)):
            a.typed_semantic_outcome({"status": "refused", "error": {"type": "KnownRejection"}}, [], 20)

    def test_boolean_float_string_or_out_of_u32_mismatch_is_not_semantic_evidence(self):
        for observed in (True, 8.0, "8", -1, 1 << 32):
            row, cases = oracle_fixture(True)
            row["mismatch_examples"][0]["observed"] = observed
            with self.subTest(observed=observed), self.assertRaises(a.UnsettledAssessment):
                a.typed_semantic_outcome(row, cases, 20)

    def test_late_or_partial_output_cannot_be_a_terminal_semantic_refusal(self):
        for field, value in (("end_ns", 21), ("inflight_call_outcome_unknown", True),
                             ("native_calls", 0), ("full_workload_completed", False)):
            row, cases = oracle_fixture(True)
            row[field] = value
            with self.subTest(field=field), self.assertRaises(a.physical.UnsettledAudit):
                a.typed_semantic_outcome(row, cases, 20)

    def test_oracle_pass_requires_all_original_return_hashes(self):
        row, cases = oracle_fixture()
        row["output_sequence_sha256"] = h("different returned value")
        with self.assertRaises(a.physical.UnsettledAudit):
            a.typed_semantic_outcome(row, cases, 20)

    def test_mismatch_must_name_an_actual_completed_original_case(self):
        for change in ({"case": 1}, {"repetition": 1}, {"expected": 9}, {"observed": 7}):
            row, cases = oracle_fixture(True)
            row["mismatch_examples"][0].update(change)
            with self.subTest(change=change), self.assertRaises(a.physical.UnsettledAudit):
                a.typed_semantic_outcome(row, cases, 20)

    def test_not_required_and_unknown_checks_do_not_disguise_pass_receipts(self):
        registration = {"check_sets": {kind: {"sha256": h(kind), "cases": 2} for kind in a.CHECKS}}
        row = a.check_row(registration, "use", "unknown")
        self.assertIsNone(row["completed_cases"])
        self.assertIsNone(row["receipt_sha256"])
        row = a.check_row(registration, "use", "not_required")
        self.assertTrue(all(value is None for key, value in row.items() if key != "status"))
        with self.assertRaises(a.UnsettledAssessment):
            a.check_row(registration, "use", "passed")
        with self.assertRaises(a.UnsettledAssessment):
            a.check_row(registration, "use", "not_required", receipt=h("invented"))


class NativeScalarProjectionControls(unittest.TestCase):
    def test_original_unique_and_explicit_abstain_remain_distinct(self):
        request, response, recorded = scalar_fixture()
        self.assertEqual(a.scalar_resolution(request, response, recorded), "candidate.1")
        request, response, recorded = scalar_fixture(only_baseline=True)
        self.assertEqual(a.scalar_resolution(request, response, recorded), "retain")

    def test_null_native_recommendation_keeps_the_separate_caller_tie_policy(self):
        request, response, recorded = scalar_fixture(tie=True)
        self.assertEqual(a.scalar_resolution(request, response, recorded), "retain")
        self.assertIsNone(response["advisory_recommendation"])
        self.assertTrue(recorded["caller_tie_policy_applied"])

    def test_rewriting_null_to_explicit_abstain_is_rejected(self):
        request, response, recorded = scalar_fixture(tie=True)
        response["advisory_recommendation"] = "abstain"
        with self.assertRaises(a.UnsettledAssessment):
            a.scalar_resolution(request, response, recorded)

    def test_response_and_resolution_must_bind_the_complete_original_request(self):
        for target, field in (("response", "request_sha256"), ("recorded", "native_response_sha256"),
                              ("recorded", "request_sha256")):
            request, response, recorded = scalar_fixture()
            (response if target == "response" else recorded)[field] = h("changed original")
            with self.subTest(target=target, field=field), self.assertRaises(a.UnsettledAssessment):
                a.scalar_resolution(request, response, recorded)

    def test_native_frontier_and_feasibility_partition_cannot_be_replaced(self):
        for field, value in (("pareto_frontier", ["abstain"]), ("rejected", [{"id": "abstain", "reasons": "invented"}])):
            request, response, recorded = scalar_fixture()
            response[field] = value
            with self.subTest(field=field), self.assertRaises(a.UnsettledAssessment):
                a.scalar_resolution(request, response, recorded)

    def test_scalar_bool_or_changed_forecast_scope_is_not_admitted(self):
        request, response, recorded = scalar_fixture()
        request["candidates"][0]["cost_q32"] = True
        with self.assertRaises(judge.EvidenceRejected):
            a.scalar_resolution(request, response, recorded)
        request, response, recorded = scalar_fixture()
        recorded["forecast_is_observed_benefit"] = True
        with self.assertRaises(a.UnsettledAssessment):
            a.scalar_resolution(request, response, recorded)

    def test_scalar_inventory_cannot_grow_beyond_original_four(self):
        request, response, recorded = scalar_fixture()
        request["candidates"] *= 3
        with self.assertRaises(a.UnsettledAssessment):
            a.scalar_resolution(request, response, recorded)


class NativePumpProjectionControls(unittest.TestCase):
    def test_all_three_raw_streams_are_read_without_granting_authority(self):
        data, row, request, response, identity = pump_fixture()
        result = a.native_pump(row, request, response, identity, data)
        self.assertFalse(result["grants_authentication"])
        self.assertEqual(set(data.reads), set(data.items))
        self.assertEqual(result["stderr"]["bytes"], 0)

    def test_prefix_without_both_actual_eofs_cannot_be_native_completion(self):
        for field, value in (("streams_complete", False), ("eof", {"stdout": True, "stderr": False})):
            data, row, request, response, identity = pump_fixture()
            row["pump"][field] = value
            with self.subTest(field=field), self.assertRaises(a.UnsettledAssessment):
                a.native_pump(row, request, response, identity, data)

    def test_native_owner_cleanup_and_actual_pid_cannot_be_assumed(self):
        for field, value in (("cleanup_confirmed", False), ("pid", True), ("returncode", None), ("started", False)):
            data, row, request, response, identity = pump_fixture()
            row["pump"][field] = value
            with self.subTest(field=field), self.assertRaises(a.UnsettledAssessment):
                a.native_pump(row, request, response, identity, data)

    def test_original_native_stdin_is_not_replaced_by_matching_response_summary(self):
        data, row, request, response, identity = pump_fixture()
        row["stdin"] = data.retained(b"different original request")
        with self.assertRaises(a.UnsettledAssessment):
            a.native_pump(row, request, response, identity, data)

    def test_raw_native_response_must_equal_the_complete_selected_response(self):
        data, row, request, response, identity = pump_fixture()
        row["pump"]["stdout"] = data.retained(judge.encoded({"status": "completed"}))
        with self.assertRaises(a.UnsettledAssessment):
            a.native_pump(row, request, response, identity, data)

    def test_retained_raw_extent_or_original_identity_cannot_be_shortened(self):
        data, row, request, response, identity = pump_fixture()
        row["pump"]["stdout"]["bytes"] -= 1
        with self.assertRaises(a.UnsettledAssessment):
            a.native_pump(row, request, response, identity, data)
        data, row, request, response, identity = pump_fixture()
        with self.assertRaises(a.UnsettledAssessment):
            a.native_pump(row, request, response, {"changed": True}, data)

    def test_missing_pump_or_unadmitted_response_is_unsettled(self):
        for field, value in (("pump", None), ("response_admitted", False), ("error", {"type": "KnownRejection"})):
            data, row, request, response, identity = pump_fixture()
            row[field] = value
            with self.subTest(field=field), self.assertRaises(a.UnsettledAssessment):
                a.native_pump(row, request, response, identity, data)

    def test_reported_native_time_cannot_enlarge_the_cumulative_limit(self):
        data, row, request, response, identity = pump_fixture()
        row["pump"]["wall_ns"] = judge.NATIVE_NS + 1
        with self.assertRaises(a.UnsettledAssessment):
            a.native_pump(row, request, response, identity, data)


class OriginalOwnerEndpointControls(unittest.TestCase):
    def fixture(self):
        origin = {"origin_ns": 100, "deadline_ns": 100 + judge.WORK_NS}
        owner = {"status": "OWNED_PROCESS_COMPLETED", "qualification_pid": 123,
            "events": [{"kind": "qualification_exit_observed", "pid": 123, "monotonic_ns": 220}],
            "cleanup": {"complete": True, "observed_echild": True, "leader_reaped": True,
                "remaining_direct_children": [], "errors": [], "deadline_exceeded": False,
                "started_ns": 230, "elapsed_ns": 17}}
        return owner, origin, {"endpoint_ns": 200}

    def test_actual_owner_event_and_cleanup_endpoint_are_used(self):
        owner, origin, child = self.fixture()
        self.assertEqual(a.owner_endpoints(owner, origin, child), (220, 247))
        self.assertNotEqual(220, origin["deadline_ns"])

    def test_missing_or_duplicated_terminal_event_cannot_complete_owner(self):
        for multiplier in (0, 2):
            owner, origin, child = self.fixture()
            owner["events"] *= multiplier
            with self.subTest(multiplier=multiplier), self.assertRaises(a.UnsettledAssessment):
                a.owner_endpoints(owner, origin, child)

    def test_failed_closed_owner_keeps_its_real_cleanup_boundary(self):
        owner, origin, child = self.fixture()
        owner.update(status="QUALIFICATION_FAILED", events=[])
        self.assertEqual(a.owner_endpoints(owner, origin, child), (230, 247))

    def test_incomplete_descendant_cleanup_cannot_be_replaced_by_a_caller_exit(self):
        for field, value in (("observed_echild", False), ("remaining_direct_children", [456]), ("leader_reaped", False)):
            owner, origin, child = self.fixture()
            owner["cleanup"][field] = value
            with self.subTest(field=field), self.assertRaises(a.UnsettledAssessment):
                a.owner_endpoints(owner, origin, child)

    def test_another_process_or_time_before_child_does_not_establish_terminal(self):
        for field, value in (("pid", 456), ("monotonic_ns", 199)):
            owner, origin, child = self.fixture()
            owner["events"][0][field] = value
            with self.subTest(field=field), self.assertRaises(a.UnsettledAssessment):
                a.owner_endpoints(owner, origin, child)

    def test_original_work_and_cleanup_limits_cannot_be_renewed(self):
        owner, origin, child = self.fixture()
        origin["deadline_ns"] += 1
        with self.assertRaises(a.UnsettledAssessment):
            a.owner_endpoints(owner, origin, child)
        owner, origin, child = self.fixture()
        owner["cleanup"]["elapsed_ns"] = judge.CLEANUP_NS + 1
        with self.assertRaises(judge.EvidenceRejected):
            a.owner_endpoints(owner, origin, child)


def recovery_fixture():
    data = DataBytes()
    def receipt(value):
        key = data.put(value)
        return {"sha256": key, "bytes": str(len(data.items[key]))}
    # Symbolic identities exercise a data join only; these are not native ELF
    # images, four-domain receipts, a real parent or a successful experiment.
    baseline = {"sha256": h("neutral-baseline-identity"), "bytes": "1"}
    selected = {"sha256": h("neutral-selected-identity"), "bytes": "1"}
    original_receipt, selected_receipt = receipt({"unit": "original adoption"}), receipt({"unit": "selected adoption"})
    rollback_receipt = receipt({"unit": "rollback"})
    generation = {"generation": "2", "epoch": "2"}
    adopted = {"status": "completed", "result": {"active_artifact": selected, "adoption_receipt": selected_receipt,
                                                 "current": generation}}
    initial = {"status": "completed", "result": {"active_artifact": baseline, "adoption_receipt": original_receipt}}
    rolled = {"status": "completed", "result": {"active_artifact": baseline, "rollback_receipt": rollback_receipt,
        "previous": generation, "past_effects_reversed": False}}
    recovered = {"replayed_adoption": adopted, "rollback": rolled,
        "selected_use_after_restart": {"unit": "selected use"}, "original_use_after_rollback": {"unit": "original use"},
        "rollback_receipt": {"unit": "rollback"}, "terminal_active_artifact": baseline,
        "selected_decision_image_is_preserved_before_registered_rollback": True}
    labels = [("recovery", "close original stdio connection", {"disconnected": True, "pending_original_request": None}),
        ("recovery", "restart exact MCP binary with original config and state", {"connected": True}),
        ("recovery", "observe exact original adoption request", adopted),
        ("downstream_use", "use exact selected image after MCP restart", recovered["selected_use_after_restart"]),
        ("recovery", "rollback to the retained original generation", rolled),
        ("downstream_use", "use retained original after actual rollback", recovered["original_use_after_rollback"])]
    phases = [{"phase": phase, "label": label, "output": deepcopy(value), "status": "completed", "error": None,
               "start_offset_ns": 10 + 10 * index, "end_offset_ns": 20 + 10 * index}
              for index, (phase, label, value) in enumerate(labels)]
    uses = [{"request": {"mcp_adoption_receipt_sha256": ref["sha256"]},
             "result": {"started_ns": start, "ended_ns": start + 1}}
            for ref, start in ((selected_receipt, 104), (selected_receipt, 144), (original_receipt, 164))]
    adoption = {"arguments": {"unit": "adopt original key"}, "response": adopted, "receipt": {"unit": "selected adoption"}}
    arm = {"cell": {"selected_variant_id": "candidate.1", "actual_deployment": adoption, "recovery": recovered},
        "mcp": {"terminal_requests": [
            {"tool": "hia_adopt", "arguments": {"unit": "initial"}, "response": initial},
            {"tool": "hia_adopt", "arguments": adoption["arguments"], "response": deepcopy(adopted)},
            {"tool": "hia_rollback", "arguments": {"unit": "rollback"}, "response": deepcopy(rolled)}]},
        "phase_receipts": phases, "origin": {"origin_ns": 100}}
    builds = {name: {"built": {"emitted": {"native_artifact": value}}}
              for name, value in (("retain", baseline), ("candidate.1", selected))}
    return data, arm, builds, uses


class RecoveryProjectionControls(unittest.TestCase):
    def test_all_five_recovery_operations_have_original_chronological_phase_evidence(self):
        unused, arm, unused, uses = recovery_fixture()
        keys = a.recovery_phase_sequence(arm["phase_receipts"], arm["cell"]["recovery"], uses[1], uses[2], 100, uses[0])
        self.assertEqual(len(keys), 6)
        self.assertEqual(keys, [judge.digest(row) for row in arm["phase_receipts"]])

    def test_restart_phase_is_required_even_when_replay_json_is_equal(self):
        unused, arm, unused, uses = recovery_fixture()
        del arm["phase_receipts"][1]
        with self.assertRaises(a.UnsettledAssessment):
            a.recovery_phase_sequence(arm["phase_receipts"], arm["cell"]["recovery"], uses[1], uses[2], 100)

    def test_failed_disconnect_or_pending_request_cannot_certify_recovery(self):
        for update in ({"status": "failed"}, {"output": {"disconnected": True, "pending_original_request": "unknown"}}):
            unused, arm, unused, uses = recovery_fixture()
            arm["phase_receipts"][0].update(update)
            with self.subTest(update=update), self.assertRaises(a.UnsettledAssessment):
                a.recovery_phase_sequence(arm["phase_receipts"], arm["cell"]["recovery"], uses[1], uses[2], 100)

    def test_selected_use_and_rollback_must_keep_the_original_order(self):
        unused, arm, unused, uses = recovery_fixture()
        arm["phase_receipts"][3], arm["phase_receipts"][4] = arm["phase_receipts"][4], arm["phase_receipts"][3]
        with self.assertRaises(a.UnsettledAssessment):
            a.recovery_phase_sequence(arm["phase_receipts"], arm["cell"]["recovery"], uses[1], uses[2], 100)

    def test_actual_use_cannot_be_outside_original_phase_or_after_rollback(self):
        for index, endpoint in ((0, 120), (1, 170), (2, 180)):
            unused, arm, unused, uses = recovery_fixture()
            uses[index]["result"]["ended_ns"] = endpoint
            with self.subTest(index=index), self.assertRaises(a.UnsettledAssessment):
                a.recovery_phase_sequence(arm["phase_receipts"], arm["cell"]["recovery"], uses[1], uses[2], 100, uses[0])

    def test_deployment_replay_and_rollback_join_original_receipt_bytes(self):
        data, arm, builds, uses = recovery_fixture()
        adopted, rolled = a.learner_deployment_recovery(arm, data, builds, uses)
        self.assertEqual(adopted, arm["cell"]["actual_deployment"]["response"]["result"]["adoption_receipt"]["sha256"])
        self.assertEqual(rolled, arm["cell"]["recovery"]["rollback"]["result"]["rollback_receipt"]["sha256"])
        self.assertIn(adopted, data.reads)
        self.assertIn(rolled, data.reads)

    def test_deployment_cannot_bind_only_a_response_without_actual_journal_arguments(self):
        data, arm, builds, uses = recovery_fixture()
        arm["mcp"]["terminal_requests"][1]["arguments"] = {"unit": "another key"}
        with self.assertRaises(a.UnsettledAssessment):
            a.learner_deployment_recovery(arm, data, builds, uses)

    def test_three_loaded_uses_cannot_rebind_the_selected_or_initial_adoption(self):
        for index in range(3):
            data, arm, builds, uses = recovery_fixture()
            uses[index]["request"]["mcp_adoption_receipt_sha256"] = h("different original adoption")
            with self.subTest(index=index), self.assertRaises(a.UnsettledAssessment):
                a.learner_deployment_recovery(arm, data, builds, uses)

    def test_rollback_previous_generation_and_original_bytes_are_required(self):
        for field, value in (("previous", {"generation": "99", "epoch": "99"}),
                             ("active_artifact", {"sha256": h("other image"), "bytes": "1"}),
                             ("past_effects_reversed", True)):
            data, arm, builds, uses = recovery_fixture()
            arm["cell"]["recovery"]["rollback"]["result"][field] = value
            with self.subTest(field=field), self.assertRaises(a.UnsettledAssessment):
                a.learner_deployment_recovery(arm, data, builds, uses)

    def test_matching_receipt_names_do_not_substitute_for_complete_original_bytes(self):
        data, arm, builds, uses = recovery_fixture()
        arm["cell"]["actual_deployment"]["receipt"] = {"unit": "changed adoption"}
        with self.assertRaises(a.UnsettledAssessment):
            a.learner_deployment_recovery(arm, data, builds, uses)


class PrefixGrowthAndAggregationControls(unittest.TestCase):
    aggregate = StudyAndMergeControls.aggregate

    def test_missing_request_identity_keeps_three_known_arms_and_all_unjoined_originals(self):
        first, second = record(), record()
        for value in (first, second):
            value["learners"]["ndu"] = record(closed=False)["learners"]["ndu"]
            value["learners"]["ndu"]["original_request_sha256"] = None
        second["learners"]["ndu"]["known_phase_wall_ns"] = 77
        report = self.aggregate(rows=[first, second])
        self.assertEqual(len(report["cells"]), 40)
        for arm in ("fixed", "greedy", "ordinary"):
            self.assertEqual(report["scopes"]["calibration_inclusive"]["arms"][arm]["closed_original_cells"], 1)
        row = report["cells"][3]
        self.assertIsNone(row["original"])
        self.assertEqual(len(row["unjoined_originals"]), 2)
        self.assertEqual([r["known_phase_wall_ns"] for r in row["unjoined_originals"]], [57, 77])
        self.assertEqual(report["economic_status"], "UNSETTLED")

    def test_same_cell_name_and_request_do_not_allow_another_original_plan(self):
        first, second = record(), record()
        second["plan_sha256"] = h("replacement plan")
        with self.assertRaises(a.UnsettledAssessment):
            a.merge_cost_records(first, second)

    def test_known_phase_after_claimed_terminal_inventory_cannot_be_erased(self):
        left, right = record(closed=False), record()
        events = [{"id": "event.000" + str(index), "intent_sha256": h("original intent " + str(index)),
                   "end_offset_ns": 20 + 20 * index} for index in range(2)]
        left["learners"]["ndu"]["retained_prefixes"] = [{"captured_prefix": {"phases": [
            {"intent_sha256": event["intent_sha256"], "result": event, "receipt_sha256": judge.digest(event)}
            for event in events]}}]
        right["learners"]["ndu"]["raw_original"] = {"phase_receipts": events[:1]}
        with self.assertRaises(a.UnsettledAssessment):
            a.merge_cost_records(left, right)
    def prefix(self, *, end=50, pending=False, intent=None, marker="original"):
        event = {"id": "event.0000", "end_offset_ns": end, "unit": marker}
        phase = {"intent_sha256": intent or h("same original phase intent"),
                 "result": None if pending else event}
        if not pending:
            phase["receipt_sha256"] = judge.digest(event)
        return {"captured_prefix": {"phases": [phase]}}

    def test_same_request_changed_immutable_phase_result_is_not_latest_wins(self):
        left, right = record(closed=False), record(closed=False)
        left["learners"]["fixed"]["retained_prefixes"] = [self.prefix()]
        right["learners"]["fixed"]["retained_prefixes"] = [self.prefix(marker="replacement")]
        with self.assertRaises(a.UnsettledAssessment):
            a.merge_cost_records(left, right)

    def test_same_request_changed_original_phase_intent_is_rejected(self):
        left, right = record(closed=False), record(closed=False)
        left["learners"]["fixed"]["retained_prefixes"] = [self.prefix(pending=True)]
        right["learners"]["fixed"]["retained_prefixes"] = [self.prefix(intent=h("replacement intent"))]
        with self.assertRaises(a.UnsettledAssessment):
            a.merge_cost_records(left, right)

    def test_pending_phase_may_finish_under_same_original_identity_without_new_model_tokens(self):
        left, right = record(closed=False), record(closed=False)
        left["learners"]["ndu"].update(retained_prefixes=[self.prefix(pending=True)], known_phase_wall_ns=None)
        right["learners"]["ndu"].update(retained_prefixes=[self.prefix(end=77)], known_phase_wall_ns=77)
        merged = a.merge_cost_records(left, right)["learners"]["ndu"]
        self.assertEqual(merged["known_phase_wall_ns"], 77)
        self.assertFalse(merged["closed"])
        self.assertIsNone(merged["usage"]["known_model_tokens"])
        self.assertEqual(len(merged["retained_prefixes"]), 2)

    def test_shared_preparation_is_quartered_once_in_each_alternative_scope(self):
        left, right = record(), record()
        right.update(task_id="neutral.1", public_sha256=plan()["cells"][4]["public"]["sha256"])
        for row in plan()["cells"][4:8]:
            right["learners"][row["arm"]]["cell_id"] = row["id"]
        preparation = {"document": {"costs": {"measured_wall_ns": 101, "known_model_tokens": None,
            "model_usage_complete": False, "billed_cost": None}}, "independent_cost_reconciliation_required": True}
        left["preparation"] = deepcopy(preparation)
        right["preparation"] = deepcopy(preparation)
        report = self.aggregate(rows=[left, right])
        for scope in report["scopes"].values():
            self.assertTrue(scope["alternative_scopes_must_not_be_added"])
            for arm in scope["arms"].values():
                self.assertEqual(arm["shared_preparation_wall_share_ns"], judge.fraction(Fraction(101, 4)))
                self.assertIsNone(arm["shared_preparation_known_token_share"])
                self.assertFalse(arm["shared_preparation_usage_complete"])

    def test_all_missing_originals_do_not_become_known_zero_cost_or_correctness(self):
        report = self.aggregate()
        for arm in report["scopes"]["calibration_inclusive"]["arms"].values():
            self.assertIsNone(arm["known_reported_cell_plus_quarter_audit_wall_ns"])
            self.assertIsNone(arm["known_unsettled_phase_wall_ns"])
            self.assertIsNone(arm["known_model_tokens"])
            self.assertEqual(arm["correctness_counts"], {"CORRECT": 0, "INCORRECT": 0, "UNSETTLED": 10})

    def test_known_settled_turn_prefix_conflict_rejects_replacement(self):
        first, second = record(closed=False), record(closed=False)
        first["learners"]["fixed"]["usage"]["turn_identities"] = [{"index": 1, "receipt_sha256": h("original turn")}]
        second["learners"]["fixed"]["usage"]["turn_identities"] = [{"index": 1, "receipt_sha256": h("replacement turn")}]
        with self.assertRaises(a.UnsettledAssessment):
            a.merge_cost_records(first, second)

    def test_unknown_snapshot_bytes_remain_cost_only_when_current_stream_grows(self):
        raw = b"neutral captured prefix"
        ref = {"path": "/neutral/growing-stream", **a.runner.pin(raw), "mode": 0o600}
        snapshot = {"reference": ref, "captured": True, "observed_ns": 5,
            "process_eof_or_settlement_established": False, "mutable_after_observation": True, "cost_authentication_granted": False}
        row = {"cell_id": "neutral.ndu", "arm": "ndu", "phase": "heldout", "closed": False,
            "original": None, "model_usage_complete": False, "original_request_sha256": h("same original request"),
            "known_completed_turns": [], "known_model_tokens": None,
            "captured_prefix": {"volatile_snapshots": [snapshot]}, "missing_obligations": ["original stream may still grow"],
            "costs": {"known_phase_wall_ns": None}}
        cap = empty_cost_cap()
        with patch.object(a.physical.TaskCostReadback, "snapshot_bytes", return_value=raw) as captured:
            projected = a.unknown_cost(row, SimpleNamespace(cap=cap))
        captured.assert_called_once_with(ref)
        self.assertIsNone(projected["usage"]["known_model_tokens"])
        self.assertFalse(projected["closed"])
        retained = projected["retained_prefixes"][0]["captured_nonterminal_snapshots"][0]
        self.assertTrue(retained["complete_captured_bytes_read"])
        self.assertFalse(retained["cost_authentication_granted"])
        self.assertFalse(retained["process_eof_or_settlement_established"])


class AuthenticationBoundaryControls(unittest.TestCase):
    def test_conversion_rejects_a_serialized_success_or_cost_only_type(self):
        for value in ({"physical_receipts_complete": True}, empty_cost_cap(), DataBytes()):
            with self.subTest(type=type(value)), self.assertRaises(a.UnsettledAssessment):
                a.converted(value, {})

    def test_a_terminal_reader_subclass_does_not_gain_exact_capability_authority(self):
        class MerelyNamed(a.physical.TerminalAuditReadback):
            pass
        value = object.__new__(MerelyNamed)
        with self.assertRaises(a.UnsettledAssessment):
            a.assess_task(value)

    def test_authentication_callback_cannot_return_authority_from_boolean_request(self):
        value = object.__new__(a.TaskAssessment)
        value._broken, value._documents, value._measurements = False, None, []
        with self.assertRaises(a.UnsettledAssessment):
            value.authenticate({"qualified_parent": True, "complete_physical_readback": True})
        self.assertTrue(value._broken)
        self.assertFalse(value._measurements[-1]["complete"])

    def test_cost_only_capability_cannot_enter_the_authentication_callback(self):
        value = object.__new__(a.TaskAssessment)
        value._broken, value._documents, value._measurements = False, {}, []
        value._cap, value._binding = empty_cost_cap(), {}
        request = judge.AuthenticationRequest(b"{}", b"{}", h("registration"), h("evidence"), (), judge.digest([]))
        with self.assertRaises(a.UnsettledAssessment):
            value.authenticate(request)
        self.assertTrue(value._broken)


class ObservationCostBoundaryControls(unittest.TestCase):
    def operation(self, name, start, end, complete=True):
        return {"operation": name, "start_ns": start, "end_ns": end,
                "wall_ns": end - start, "complete": complete}

    def test_nested_reader_and_conversion_spans_have_one_union_and_keep_real_gaps(self):
        clock = span("neutral", 0, 1)["clock"]
        binding = {"plan": {"sha256": h("original plan")}}
        reader = [self.operation("physical_read", 110, 120), self.operation("physical_recheck", 140, 150)]
        converted = [self.operation("actual_capability_to_judge", 100, 160),
                     self.operation("complete_assessment_authentication", 130, 155),
                     self.operation("failed_original_read", 200, 210, False)]
        rows = a.observation_intervals(reader, clock, binding, "post_run_readonly_operation")
        rows += a.observation_intervals(converted, clock, binding, "post_run_readonly_assessment_operation")
        self.assertEqual(len(rows), 5)
        union = a.union_intervals(rows)[0]
        self.assertEqual(union["observed_wall_ns"], 70)
        self.assertEqual(union["segments"], [{"start_ns": 100, "end_ns": 160, "allocation": "shared"},
                                              {"start_ns": 200, "end_ns": 210, "allocation": "shared"}])
        for arm in a.ARMS:
            self.assertEqual(union["allocated_observed_wall_ns"][arm], judge.fraction(Fraction(70, 4)))

    def test_aggregate_includes_assessment_samples_without_claiming_private_authority(self):
        # Only aggregate routing is under test. This deliberately broken
        # assessment contains a cost-only dummy; it never authenticates.
        raw = judge.encoded(plan())
        value = object.__new__(a.TaskAssessment)
        value._cap = empty_cost_cap()
        value._cap._document = {"costs": {}}
        value._cap._observer = {"origin_ns": 0, "deadline_ns": 1000, "boot_id": "neutral"}
        value._cap._measurements = []
        value._binding = {"plan": {"sha256": sha256(raw).hexdigest()}}
        value._measurements = [self.operation("actual_capability_to_judge", 100, 160, False),
                               self.operation("complete_assessment_authentication", 120, 150, False)]
        value._broken, value._documents = True, None
        value._result = a.unsettled("neutral.0", "explicitly mocked arithmetic routing")
        original = record()
        original["clock"] = span("neutral", 0, 1)["clock"]
        original["retained_readbacks"] = [{"binding": value.binding, "costs": {}}]
        original["intervals"] = [span("nested.physical.read", 130, 140)]
        with patch.object(a, "cost_record", return_value=original):
            report = a.aggregate_study(raw, plan_sha256=sha256(raw).hexdigest(), assessments=[value])
        self.assertEqual(report["observed_clock_interval_unions"][0]["observed_wall_ns"], 60)
        task = report["tasks"][original["public_sha256"]]
        self.assertEqual(task["original_costs"]["assessment_readonly_observation"]["operations"], value._measurements)
        self.assertEqual(len(task["intervals"]), 3)
        self.assertFalse(report["task_assessments"][original["public_sha256"]]["evidence_authenticated"])
        self.assertEqual(report["economic_status"], "UNSETTLED")

    def test_declared_observer_origin_and_gaps_are_not_actual_operation_cost(self):
        # Arithmetic isolation only: source and capability checks are explicitly
        # mocked, and this cost-only dummy never enters private judging.
        raw = judge.encoded(plan())
        binding = {"plan": {"path": "/neutral/plan", **a.runner.pin(raw), "mode": 0o400},
            "clock": {"kind": "linux-monotonic-ns", "host_sha256": h("neutral-host"),
                      "boot_sha256": sha256(b"neutral-boot").hexdigest()}}
        arms = {arm: {"cell_id": "unit.0." + arm, "arm": arm, "phase": "calibration",
            "closed": False, "original": None, "original_request_sha256": h("original request " + arm),
            "known_completed_turns": [], "known_model_tokens": None, "model_usage_complete": False,
            "captured_prefix": {}, "missing_obligations": ["original incomplete"],
            "costs": {"known_phase_wall_ns": None}} for arm in a.ARMS}
        cap = empty_cost_cap()
        cap._document = {"binding": binding, "phase": "calibration", "public": {"id": "neutral.0"},
                         "arms": arms, "preparation": None, "costs": {}}
        cap._observer = {"origin_ns": 50, "deadline_ns": 500, "boot_id": "neutral-boot"}
        cap._measurements = [{"operation": "neutral_read", "start_ns": start, "end_ns": start + 10,
                             "wall_ns": 10, "complete": True} for start in (100, 150)]
        originals = SimpleNamespace(reference=lambda unused: raw, reread=lambda *unused: None)
        with patch.object(a, "source_identity", return_value=h("neutral source")), \
                patch.object(a, "Originals", return_value=originals), \
                patch.object(a.physical.TaskCostReadback, "check_files", return_value=binding):
            record = a.cost_record(cap, raw, sha256(raw).hexdigest())
        intervals = [row for row in record["intervals"] if row["scope"].startswith("post_run_readonly")]
        self.assertEqual(a.union_intervals(intervals)[0]["observed_wall_ns"], 20)


class UnjoinedOriginalCostControls(unittest.TestCase):
    aggregate = StudyAndMergeControls.aggregate

    def test_third_readback_cannot_supply_a_replacement_for_two_unidentified_requests(self):
        rows = [record(), record(), record()]
        for index, row in enumerate(rows):
            row["learners"]["ndu"] = record(closed=False)["learners"]["ndu"]
            row["learners"]["ndu"]["known_phase_wall_ns"] = 57 + index
            if index < 2:
                row["learners"]["ndu"]["original_request_sha256"] = None
        report = self.aggregate(rows=rows)
        cell = report["cells"][3]
        self.assertIsNone(cell["original"])
        self.assertEqual(len(cell["unjoined_originals"]), 3)
        self.assertEqual([r["known_phase_wall_ns"] for r in cell["unjoined_originals"]], [57, 58, 59])
        arm = report["scopes"]["calibration_inclusive"]["arms"]["ndu"]
        self.assertEqual(arm["unjoined_original_cells"], 1)
        self.assertEqual(arm["missing_original_cells"], 9)
        self.assertIsNone(arm["known_model_tokens"])
        self.assertEqual(arm["known_reported_cell_plus_quarter_audit_wall_ns"], judge.fraction(Fraction(101, 4)))
        for name in ("fixed", "greedy", "ordinary"):
            self.assertEqual(report["scopes"]["calibration_inclusive"]["arms"][name]["closed_original_cells"], 1)

    def test_replaced_request_is_retained_unjoined_and_does_not_erase_other_arms(self):
        left, right = record(), record()
        right["learners"]["ndu"]["original_request_sha256"] = h("different original request")
        with self.assertRaises(a.UnsettledAssessment):
            a.merge_cost_records(left, right)
        report = self.aggregate(rows=[left, right])
        self.assertEqual(report["cells"][3]["unjoined_originals"], [left["learners"]["ndu"], right["learners"]["ndu"]])
        self.assertEqual(report["cells"][3]["correctness"], "UNSETTLED")
        self.assertEqual(report["cells"][0]["original"], left["learners"]["fixed"])

    def test_unjoined_interval_stays_unjoined_when_record_order_is_reversed(self):
        left, right = record(), record()
        left["intervals"] = [span("same.original.interval", 100, 120)]
        right["intervals"] = [span("same.original.interval", 100, 140)]
        unresolved = a.merge_cost_records(left, right, preserve_unjoined=True)
        for first, second in ((unresolved, left), (left, unresolved)):
            with self.subTest(unresolved_is_first=first is unresolved):
                merged = a.merge_cost_records(first, second, preserve_unjoined=True)
                self.assertEqual(merged["intervals"], [])
                self.assertTrue(merged["unjoined_cost_intervals"])
                self.assertEqual(merged["learners"]["fixed"], left["learners"]["fixed"])

    def test_shared_receipt_conflicts_remain_unjoined_across_a_third_readback(self):
        for field in ("preparation", "audit", "publisher"):
            with self.subTest(field=field):
                left, right = record(), record()
                if field == "preparation":
                    left[field], right[field] = {"original": 1}, {"original": 2}
                else:
                    left["original_costs"][field], right["original_costs"][field] = {"original": 1}, {"original": 2}
                unresolved = a.merge_cost_records(left, right, preserve_unjoined=True)
                merged = a.merge_cost_records(unresolved, left, preserve_unjoined=True)
                self.assertIsNone(merged[field] if field == "preparation" else merged["original_costs"][field])
                retained = [p for p in merged["unjoined_cost_records"] if p["kind"] == field]
                self.assertTrue(any(p["first_original"] == {"original": 1} and p["second_original"] == {"original": 2}
                                    for p in retained))


if __name__ == "__main__":
    unittest.main()
