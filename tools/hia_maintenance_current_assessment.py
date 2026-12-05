"""Assess only complete current physical originals and retain whole-study costs.

The current type/source gates are explicit. The unchanged whole original
assessment and judge supply finite-domain, native, recovery and interval
relations; historical readers still reject every current capability. Unknown
and failed work remains in all forty planned cells. No serialized result,
cost coverage or caller wall observation grants private audit authority.
"""
from __future__ import annotations
from copy import deepcopy
from fractions import Fraction
from hashlib import sha256
from pathlib import Path
import sys
import time

from tools import hia_maintenance_assessment as shared
from tools import hia_maintenance_current_audit_readback as physical
from tools import hia_maintenance_current_runner as runner
from tools import hia_maintenance_judge as judge

SELF = "tools/hia_maintenance_current_assessment.py"
SCHEMA = "hepta.hia.maintenance-current-assessment.v1"
COST_SCHEMA = "hepta.hia.maintenance-current-study-costs.v1"
IMPLEMENTATION_REVISION = "current-F-D-R-app-server-original-physical-consumers-v1"
ARMS, VARIANTS, CHECKS, REFERENCE = shared.ARMS, shared.VARIANTS, shared.CHECKS, shared.REFERENCE
_ASSESSMENT = object()
SHARED_GIT_BLOB = "0f71e47359ac7cc490f827ac0f523dec3152b80a"
require, same, integer = shared.require, shared.same, shared.integer
UnsettledAssessment, Originals = shared.UnsettledAssessment, shared.Originals
references, usage, closed_cost = shared.references, shared.usage, shared.closed_cost
interval, observation_intervals = shared.interval, shared.observation_intervals
union_intervals, merge_cost_records = shared.union_intervals, shared.merge_cost_records
audit_projection, learner_projection = shared.audit_projection, shared.learner_projection


def source_identity(cap):
    study = runner.Study(cap.binding["study"])
    physical.source_admission(study)
    for module, name in ((sys.modules[__name__], SELF), (shared, shared.SELF)):
        require(name in study.files and Path(module.__file__).resolve(strict=True) == study.root / name,
                "current assessment must use its complete frozen study source")
        runner.source_bytes(study.root, name, study.files[name])
    require(study.files[shared.SELF]["git_blob"] == SHARED_GIT_BLOB,
            "whole original assessment algebra changed without a new profile")
    return study.files[SELF]["sha256"]


class SupportOriginals(shared.SupportOriginals):
    def __init__(self, originals):
        cap = originals.cap
        require(type(cap) is physical.TerminalAuditReadback, "actual current terminal support authority required")
        plan = judge.canonical(originals.reference(cap.binding["plan"]),
                               cap.binding["plan"]["sha256"], "actual current plan")
        ref = plan["support"]["manifest"]
        self.document = judge.canonical(originals.reference(ref), ref["sha256"], "actual current support manifest")
        require(self.document["schema"] == physical.support_reader.SCHEMA
                and ref["sha256"] == cap.binding["support_binding_sha256"]
                and self.document["parent_binding_sha256"] == cap.binding["parent_binding_sha256"],
                "current support must belong to this actual complete F/D/R parent")
        self.package_root = Path(self.document["package_root"])
        require(self.package_root == Path(plan["support"]["output"]) / "package", "original current support path differs")
        self.originals = originals
        self.audit = physical.parent_reader.primitives.PhysicalInputs((self.package_root,))
        self.members = self.document["package_inventory"]
        require(type(self.members) is dict and len(self.members) == self.document["package_physical_inventory"]["files"],
                "complete actual current support inventory required")


def planned_cells(plan):
    require(type(plan) is dict and plan.get("schema") == runner.PLAN_SCHEMA
            and same(plan.get("budget"), runner.BUDGET), "original unchanged study plan and budgets required")
    require(type(plan.get("cells")) is list and len(plan["cells"]) == 40, "fixed forty-cell denominator required")
    runner.validate_plan(judge.encoded(plan), judge.digest(plan))
    cells, ids, groups = [], set(), {}
    for row in plan["cells"]:
        require(type(row) is dict, "original planned cell")
        name = judge.identifier(row.get("id"), "original cell")
        arm, cohort, ref = row.get("arm"), row.get("phase"), row.get("public")
        require(name not in ids and arm in ARMS and cohort in {"calibration", "heldout"}, "unique original cell identity")
        ids.add(name)
        require(type(ref) is dict and REFERENCE <= set(ref), "full original public task reference")
        key = judge.hexadecimal(ref["sha256"], "original public task")
        integer(ref["bytes"], "public task extent", 1)
        group = groups.setdefault(key, {"cohort": cohort, "reference": ref, "arms": set()})
        require(group["cohort"] == cohort and same(group["reference"], ref) and arm not in group["arms"],
                "original task has a replaced phase, public reference or arm")
        group["arms"].add(arm)
        cells.append({"cell_id": name, "arm": arm, "cohort": cohort, "public_sha256": key})
    require(len(groups) == 10 and all(row["arms"] == set(ARMS) for row in groups.values())
            and sum(row["cohort"] == "calibration" for row in groups.values()) == 2
            and sum(row["cohort"] == "heldout" for row in groups.values()) == 8,
            "exactly two calibration plus eight heldout tasks, each with all four arms")
    return cells


def unknown_cost(row, originals):
    require(row["closed"] is False and row["original"] is None and row["model_usage_complete"] is False,
            "unknown cost prefix cannot become a closed original")
    key = row["original_request_sha256"]
    if key is not None:
        judge.hexadecimal(key, "original pending owner request")
    known = usage(row["known_completed_turns"], complete=False,
                  known_expected=row["known_model_tokens"], originals=originals)
    snapshots = []
    for captured in (row["captured_prefix"] or {}).get("volatile_snapshots", []):
        if captured.get("captured") is not True:
            snapshots.append(deepcopy(captured))
            continue
        require(type(originals.cap) is physical.TaskCostReadback
                and captured.get("process_eof_or_settlement_established") is False
                and captured.get("mutable_after_observation") is True
                and captured.get("cost_authentication_granted") is False,
                "nonterminal snapshots must remain outside immutable receipt authority")
        ref = captured["reference"]
        raw = originals.cap.snapshot_bytes(ref)
        require(type(raw) is bytes and len(raw) == ref["bytes"] and sha256(raw).hexdigest() == ref["sha256"],
                "complete captured nonterminal bytes differ")
        snapshots.append({**deepcopy(captured), "complete_captured_bytes_read": True})
    return {"cell_id": row["cell_id"], "arm": row["arm"], "cohort": row["phase"],
        "original_request_sha256": key, "closed": False, "status": "unknown",
        "original_costs": None, "usage": known, "known_phase_wall_ns": row["costs"].get("known_phase_wall_ns"),
        "closed_original_sha256": None, "original_runner_reference": None,
        "retained_prefixes": [{"captured_prefix": deepcopy(row["captured_prefix"]),
            "missing_obligations": deepcopy(row["missing_obligations"]), "reported_costs": deepcopy(row["costs"]),
            "captured_nonterminal_snapshots": snapshots}],
        "raw_original": None}


def cost_record(cap, plan_raw, plan_sha256):
    require(type(cap) in (physical.TaskCostReadback, physical.TerminalAuditReadback),
            "actual physical cost capability required")
    binding = cap.binding
    require(binding["plan"]["sha256"] == plan_sha256 and same(cap.check_files(), binding),
            "cost capability changed original plan or files")
    source_identity(cap)
    originals = Originals(cap)
    require(originals.reference(binding["plan"]) == plan_raw, "cost capability selected different complete plan bytes")
    originals.reread(binding, cap.arms, cap.preparation)
    phase, raw_costs = cap.phase, cap.costs
    if type(cap) is physical.TaskCostReadback:
        clock = binding.get("clock")
    elif cap.registration is not None:
        clock = cap.registration["clock"]
    else:
        # A terminal audit may have failed before opening any private input.
        # Retain its original costs without manufacturing a registration.
        environment = physical.producer.timing_environment(cap.public)
        clock = {"kind": "linux-monotonic-ns", **{key: environment[key] for key in ("host_sha256", "boot_sha256")}}
        require(clock["boot_sha256"] == sha256(binding["original_audit_interval"]["boot_id"].encode()).hexdigest(),
                "failed original audit and read-only cost clock differ")
    learners, intervals, missing = {}, [], []
    require(type(cap.arms) is dict and set(cap.arms) == set(ARMS), "original four-arm cost inventory required")
    for arm, row in cap.arms.items():
        require(row["arm"] == arm and row["phase"] == phase, "cost arm or phase changed")
        if type(cap) is physical.TerminalAuditReadback:
            actual = closed_cost(row, originals)
        elif row["closed"]:
            actual = closed_cost(row["original"], originals)
            require(actual["original_request_sha256"] == row["original_request_sha256"]
                    and actual["cell_id"] == row["cell_id"], "cost-only terminal original was replaced")
        else:
            actual = unknown_cost(row, originals)
        learners[arm] = actual
        if actual["closed"]:
            full = actual["raw_original"]
            start = full["origin"]["origin_ns"]
            end = full["owner"]["cleanup"]["started_ns"] + full["owner"]["cleanup"]["elapsed_ns"]
            intervals.append(interval("owner." + actual["original_request_sha256"], clock, start, end,
                arm, actual["original_request_sha256"], full["result"]["owner_receipt"]["sha256"], "original_owner"))
        else:
            prefix = row["captured_prefix"] or {}
            origin = prefix.get("original_owner_interval")
            last = next((p for p in reversed(prefix.get("phases", [])) if p.get("result") is not None), None)
            if origin is not None and last is not None and actual["original_request_sha256"] is not None:
                intervals.append(interval("phaseprefix." + last["receipt_sha256"], clock,
                    origin["origin_ns"], origin["origin_ns"] + last["result"]["end_offset_ns"],
                    arm, actual["original_request_sha256"], last["receipt_sha256"], "known_original_phase_prefix"))
            missing.extend(row["missing_obligations"])
        missing.append(actual["cell_id"] + ":original_outer_caller_final_serialization_and_terminal_endpoint")
    if type(cap) is physical.TerminalAuditReadback:
        start = binding["original_audit_interval"]["origin_ns"]
        wall = integer(raw_costs["audit"]["original_owner_wall_ns"], "actual original audit owner wall")
        intervals.append(interval("audit." + binding["original_audit_runner"]["sha256"], clock, start, start + wall,
            "shared", None, binding["original_audit_runner"]["sha256"], "original_audit_owner"))
        publisher = raw_costs.get("publisher")
        if type(publisher) is dict:
            span = publisher["reported_outer_interval"]
            intervals.append(interval("publisher." + publisher["terminal_reference"]["sha256"], clock,
                span["start_ns"], span["end_ns"], "shared", None,
                publisher["terminal_reference"]["sha256"], "reported_publisher_prefix"))
        missing.extend(["audit_outer_caller_terminal_endpoint", "publisher_outer_final_serialization_and_terminal_endpoint"])
    preparation = deepcopy(cap.preparation)
    if preparation is not None:
        require(originals.reference(binding["shared_preparation"]) == judge.encoded(preparation["document"]),
                "complete original preparation ledger changed")
        originals.reread(preparation)
    require(same(cap.check_files(), binding), "original costs changed during complete readback")
    raw_costs = cap.costs
    observation = raw_costs["post_run_readonly_observation"]
    operations = observation["operations"]
    require(type(operations) is list and operations, "actual read-only observation costs required")
    require(sha256(observation["interval"]["boot_id"].encode()).hexdigest() == clock["boot_sha256"],
            "read-only observer and cost clock boot differ")
    intervals.extend(observation_intervals(operations, clock, binding, "post_run_readonly_operation"))
    boundary = {"declared_observer_origin_ns": observation["interval"]["origin_ns"],
        "first_actual_operation_start_ns": min(row["start_ns"] for row in operations),
        "last_actual_operation_end_ns": max(row["end_ns"] for row in operations),
        "declared_window_is_not_an_observed_cost_interval": True,
        "origin_to_first_operation_and_unrecorded_caller_gaps_are_unmeasured": True,
        "final_serialization_and_original_caller_terminal_endpoint_missing": True}
    missing.extend(["shared_preparation_complete_interval_reconciliation",
                    "declared_observer_origin_to_first_actual_operation_is_unmeasured",
                    "readonly_caller_work_between_recorded_operations_is_unmeasured",
                    "readonly_observer_caller_final_serialization_and_terminal_endpoint"])
    return {"plan_sha256": plan_sha256, "task_id": cap.public["id"], "public_sha256": judge.digest(cap.public), "cohort": phase,
        "learners": learners, "intervals": intervals, "preparation": preparation, "clock": deepcopy(clock),
        "original_costs": raw_costs, "missing_obligations": missing, "readonly_observation_boundary": boundary,
        "retained_readbacks": [{"binding": binding, "costs": deepcopy(raw_costs)}]}


def aggregate_study(plan_raw, *, plan_sha256, assessments=(), cost_readbacks=()):
    plan = runner.validate_plan(plan_raw, plan_sha256)
    planned = planned_cells(plan)
    require(type(assessments) in (tuple, list) and type(cost_readbacks) in (tuple, list), "original capability inventory")
    caps = []
    for assessment in assessments:
        require(type(assessment) is TaskAssessment, "serialized assessment is not cost authority")
        caps.append((assessment._cap, assessment))
    for cap in cost_readbacks:
        require(type(cap) is physical.TaskCostReadback, "partial JSON is not an actual cost-only readback")
        caps.append((cap, None))
    records, failures, judging = {}, [], {}
    for cap, assessment in caps:
        try:
            row = cost_record(cap, plan_raw, plan_sha256)
            if assessment is not None:
                observed = assessment.costs["assessment_readonly_observation"]
                row["original_costs"]["assessment_readonly_observation"] = observed
                row["retained_readbacks"][-1]["assessment_readonly_observation"] = deepcopy(observed)
                row["intervals"].extend(observation_intervals(observed["operations"], row["clock"],
                    assessment.binding, "post_run_readonly_assessment_operation"))
                current = deepcopy(assessment._result)
                if assessment._broken:
                    current = unsettled(row["task_id"], "original_assessment_readback_unsettled")
                previous = judging.get(row["public_sha256"])
                require(previous is None or same(previous, current), "same original task has conflicting authenticated assessments")
                judging[row["public_sha256"]] = current
        except Exception as error:
            failures.append({"task_id": cap.binding.get("task_id"), "reason": type(error).__name__ + ": " + str(error)[:1024],
                             "retained_original_costs": cap.costs if assessment is None else assessment.costs})
            continue
        key = row["public_sha256"]
        if key not in records:
            records[key] = row
        else:
            try:
                records[key] = merge_cost_records(records[key], row, preserve_unjoined=True)
            except (ValueError, KeyError, TypeError) as error:
                # A record without even the same original task identity cannot
                # replace the admitted row. Preserve it verbatim as unresolved.
                records[key].setdefault("unjoined_task_readbacks", []).append({"original": deepcopy(row),
                    "reason": type(error).__name__ + ": " + str(error)})
                records[key]["missing_obligations"].append("conflicting_original_task_cost_record_requires_resolution")
    expected = {row["public_sha256"] for row in planned}
    require(set(records) <= expected, "unplanned or replacement task cannot enter the denominator")
    cells, preparation, preparations = [], None, []
    for task in records.values():
        if task["preparation"] is not None:
            if not any(same(task["preparation"], prior) for prior in preparations):
                preparations.append(deepcopy(task["preparation"]))
    if len(preparations) == 1:
        preparation = preparations[0]
    elif len(preparations) > 1:
        failures.append({"scope": "shared_preparation", "reason": "conflicting original preparation receipts",
                         "unjoined_original_preparations": preparations})
    for row in planned:
        task = records.get(row["public_sha256"])
        actual = None if task is None else task["learners"][row["arm"]]
        unjoined = [] if task is None else task.get("unjoined_learner_readbacks", {}).get(row["arm"], [])
        if actual is not None:
            require(actual["cell_id"] == row["cell_id"] and actual["cohort"] == row["cohort"],
                    "original cell key or cohort was replaced")
        audit = None if task is None else task["original_costs"].get("audit")
        audit_wall = None if audit is None else audit.get("complete_original_runner_wall_ns")
        share = None if audit_wall is None else judge.fraction(Fraction(integer(audit_wall, "actual reported audit wall"), 4))
        judged = judging.get(row["public_sha256"])
        correctness = "UNSETTLED" if judged is None or unjoined else judged.get("arms", {}).get(row["arm"], {}).get("correctness", "UNSETTLED")
        cells.append({**row, "original": deepcopy(actual), "reported_audit_wall_share_ns": share,
                      "unjoined_originals": deepcopy(unjoined), "correctness": correctness, "complete_economic_wall_ns": None,
                      "retained_in_original_denominator": True})
    union_failures = []
    def reported_union(rows, scope):
        try:
            return union_intervals(rows)
        except ValueError as error:
            union_failures.append({"scope": scope, "reason": str(error),
                                   "original_inventory_sha256": judge.digest(rows)})
            return None
    all_intervals = [row for task in records.values() for row in task["intervals"]]
    whole_union = reported_union(all_intervals, "complete_original_inventory")
    scopes = {}
    for name, cohorts in (("calibration_inclusive", {"calibration", "heldout"}), ("heldout_only", {"heldout"})):
        selected = [row for row in cells if row["cohort"] in cohorts]
        arms = {}
        for arm in ARMS:
            rows = [row for row in selected if row["arm"] == arm]
            present = [row for row in rows if row["original"] is not None]
            unjoined_count = sum(bool(row["unjoined_originals"]) for row in rows)
            complete = len(present) == len(rows) and all(row["original"]["usage"]["complete"] for row in present)
            known = [row["original"]["usage"]["known_model_tokens"] for row in present
                     if row["original"]["usage"]["known_model_tokens"] is not None]
            wall, phase_wall, wall_known, phase_known = Fraction(0), 0, False, False
            for row in present:
                actual = row["original"]
                if actual["original_costs"] is not None:
                    wall += actual["original_costs"]["complete_original_runner_wall_ns"]
                    wall_known = True
                if not actual["closed"] and actual["known_phase_wall_ns"] is not None:
                    phase_wall += integer(actual["known_phase_wall_ns"], "known original phase cost")
                    phase_known = True
            # Shared audit work is still charged to every planned arm,
            # including an arm whose own request identity is unresolved.
            for row in rows:
                if row["reported_audit_wall_share_ns"] is not None:
                    f = row["reported_audit_wall_share_ns"]
                    wall += Fraction(f["numerator"], f["denominator"])
                    wall_known = True
            prep = None if preparation is None else preparation["document"]["costs"]
            arms[arm] = {"planned_cell_denominator": len(rows), "observed_original_cells": len(present) + unjoined_count,
                "closed_original_cells": sum(row["original"]["closed"] for row in present),
                "unknown_original_cells": sum(not row["original"]["closed"] for row in present) + unjoined_count,
                "unjoined_original_cells": unjoined_count,
                "missing_original_cells": len(rows) - len(present) - unjoined_count,
                "original_status_counts": {**{status: sum(row["original"]["status"] == status for row in present)
                                          for status in ("completed", "failed", "unknown")}, "unjoined": unjoined_count},
                "correctness_counts": {label: sum(row["correctness"] == label for row in rows)
                                       for label in ("CORRECT", "INCORRECT", "UNSETTLED")},
                "known_reported_cell_plus_quarter_audit_wall_ns": judge.fraction(wall) if wall_known else None,
                "known_unsettled_phase_wall_ns": phase_wall if phase_known else None,
                "known_model_tokens": sum(known) if known else None,
                "complete_model_tokens": sum(known) if complete else None,
                "shared_preparation_wall_share_ns": None if prep is None else judge.fraction(Fraction(prep["measured_wall_ns"], 4)),
                "shared_preparation_known_token_share": None if prep is None or prep["known_model_tokens"] is None
                    else judge.fraction(Fraction(prep["known_model_tokens"], 4)),
                "shared_preparation_usage_complete": False if prep is None else prep["model_usage_complete"],
                "complete_economic_wall_ns": None, "billed_money": None, "cpu_cost": None}
        intervals = [row for task in records.values() if task["cohort"] in cohorts for row in task["intervals"]]
        scopes[name] = {"planned_cell_denominator": len(selected), "arms": arms,
            "observed_clock_interval_unions": reported_union(intervals, name),
            "alternative_scopes_must_not_be_added": True}
    missing = [{"public_sha256": key, "reason": "actual_task_cost_readback_absent"} for key in sorted(expected - set(records))]
    missing.extend({"task_id": row["task_id"], "reason": reason}
                   for row in records.values() for reason in row["missing_obligations"])
    missing.extend({"scope": row["scope"], "reason": "observed_original_interval_union_unsettled"}
                   for row in union_failures)
    missing.append({"reason": "original_external_study_caller_terminal_and_complete_coverage_join"})
    return {"schema": COST_SCHEMA, "implementation_revision": IMPLEMENTATION_REVISION,
        "plan_sha256": plan_sha256, "planned_cell_denominator": 40, "planned_task_denominator": 10,
        "calibration_tasks": 2, "heldout_tasks": 8, "cells": cells, "tasks": records, "task_assessments": judging, "scopes": scopes,
        "shared_preparation": preparation, "physical_readback_failures": failures,
        "observed_clock_interval_unions": whole_union, "observed_interval_union_failures": union_failures,
        "missing_complete_cost_evidence": missing, "economic_status": "UNSETTLED",
        "complete_economic_wall_ns": None, "billed_money": None, "cpu_cost": None,
        "original_budget": deepcopy(runner.BUDGET), "shared_cost_divisor": 4,
        "unknown_costs_changed_to_zero": False, "deadlines_used_as_endpoints": False,
        "additional_model_turns": 0, "whole_study_qualified": False}


def unsettled(task_id, reason):
    return {"schema": judge.RESULT_SCHEMA, "task_id": task_id, "task_label": "UNSETTLED",
        "reported_label": "UNSETTLED", "qualified": False, "evidence_authenticated": False,
        "authority": "REPORTED_ONLY", "planned_arm_denominator": 4, "registered_domain_size": 4,
        "arms": {arm: {"correctness": "UNSETTLED", "task_automated_wall_ns": None} for arm in ARMS},
        "unsettled_reasons": [reason], "implementation_revision": IMPLEMENTATION_REVISION}


def converted(capability, expected_binding):
    """Rebuild judge inputs solely from a current, complete physical capability."""
    require(type(capability) is physical.TerminalAuditReadback,
            "cost-only or serialized data cannot enter the private judge projection")
    require(same(capability.check_files(), expected_binding), "original terminal binding changed")
    verifier_sha = source_identity(capability)
    originals = Originals(capability)
    originals.capture_paths(capability.binding, capability.arms, capability.native, capability.transitions,
                             capability.costs, capability.preparation)
    registration = capability.registration
    require(type(registration) is dict and registration.get("schema") == judge.REGISTRATION_SCHEMA,
            "actual complete committed registration required")
    require(originals.document(capability.audit["registration_sha256"]) == registration,
            "complete original registration differs")
    require(same(registration["domain"], capability.public["admissible_edit_domain"]["variants"])
            and registration["task_id"] == capability.public["id"] == expected_binding["task_id"]
            and registration["cohort"] == capability.phase == expected_binding["phase"],
            "original complete registered domain, task or cohort differs")
    judge._Judge(registration, {}).registration()
    builds = {name: physical.submissions.shared._build(key, originals, capability.public)
              for name, key in capability.audit.get("builds", {}).items()}
    require(set(builds) == set(VARIANTS) and all(name == row["variant_id"] for name, row in builds.items())
            and builds["retain"]["final"] == registration["original_artifact"],
            "actual four distinct registered builds are required; no replacement images are created")
    originals.reread(capability.binding, capability.arms, capability.native, capability.transitions)
    support = SupportOriginals(originals)
    originals.support = support
    audit, checks = audit_projection(capability, originals, registration, builds)
    require(type(capability.arms) is dict and set(capability.arms) == set(ARMS), "all four actual original submissions required")
    cells, details = [], {}
    for arm in ARMS:
        require(capability.arms[arm]["arm"] == arm, "original learner arm was replaced")
        row, detail = learner_projection(capability.arms[arm], originals, registration, builds, checks, support)
        cells.append(row)
        details[arm] = detail
    registration_raw = judge.encoded(registration)
    evidence = {"schema": judge.EVIDENCE_SCHEMA, "registration_sha256": sha256(registration_raw).hexdigest(),
        "cells": cells, "audit": audit, "nested_costs_charged_separately": False, "same_pool_ablation": None}
    evidence_raw = judge.encoded(evidence)
    evaluator = judge._Judge(registration, evidence)
    evaluator.evaluate()
    inventory = tuple(sorted(evaluator.receipts))
    for key in inventory:
        originals.complete_digest(key)
    support.audit.terminal()
    originals.before()
    require(same(capability.check_files(), expected_binding) and source_identity(capability) == verifier_sha
            and capability.physical_receipts_complete is True,
            "original parent/source/owner/publisher/domain readback is not completely closed")
    limits = deepcopy(capability.native["batch"]["variants"][0]["validation"]["unproved_obligations"])
    return {"registration_raw": registration_raw, "evidence_raw": evidence_raw,
        "registration_sha256": sha256(registration_raw).hexdigest(), "evidence_sha256": sha256(evidence_raw).hexdigest(),
        "receipt_sha256": inventory, "receipt_inventory_sha256": judge.digest(list(inventory)),
        "verifier_source_sha256": verifier_sha, "builds": builds, "learner_readback": details,
        "captured_original_receipts": sorted(originals.receipts), "safe_core_original_obligations": limits,
        "complete_hardware_refinement_claimed": False, "whole_language_refinement_claimed": False,
        "complete_economic_cost_authenticated": False}, originals.measurements


class TaskAssessment:
    """Live capability-backed judging; snapshots alone do not mint authority."""
    def __init__(self, token, cap):
        require(token is _ASSESSMENT and type(cap) is physical.TerminalAuditReadback,
                "actual terminal audit capability required")
        self._cap, self._binding = cap, cap.binding
        self._documents, self._broken = None, False
        self._measurements = []
        self._result = unsettled(self._binding.get("task_id"), "complete_projection_not_yet_observed")

    @property
    def binding(self): return deepcopy(self._binding)
    @property
    def costs(self):
        value = self._cap.costs
        value["assessment_readonly_observation"] = {"operations": deepcopy(self._measurements),
            "new_business_work": False, "original_business_allowance_renewed": False,
            "final_external_caller_serialization_and_terminal_endpoint_included": False}
        return value
    @property
    def documents(self): return deepcopy(self._documents)
    @property
    def result(self):
        if not self._broken and self._documents is not None:
            try:
                self.check_files()
            except Exception as error:
                self._result = unsettled(self._binding.get("task_id"), type(error).__name__ + ": " + str(error)[:1024])
        return deepcopy(self._result)

    def check_files(self):
        require(not self._broken, "assessment already became unsettled")
        try:
            require(type(self._cap) is physical.TerminalAuditReadback
                    and same(self._cap.check_files(), self._binding), "actual terminal capability binding changed")
            if self._documents is not None:
                require(source_identity(self._cap) == self._documents["verifier_source_sha256"], "actual assessment source changed")
            return self.binding
        except BaseException:
            self._broken = True
            raise

    def authenticate(self, request):
        started, complete = time.monotonic_ns(), False
        try:
            require(type(request) is judge.AuthenticationRequest and not self._broken
                    and self._documents is not None, "actual bound judge request and prior physical conversion required")
            fresh, measurements = converted(self._cap, self._binding)
            self._measurements.extend(measurements)
            for field in ("registration_raw", "evidence_raw", "registration_sha256", "evidence_sha256",
                          "receipt_sha256", "receipt_inventory_sha256"):
                require(getattr(request, field) == fresh[field] == self._documents[field],
                        "judge request differs from complete current original physical conversion: " + field)
            require(fresh["verifier_source_sha256"] == self._documents["verifier_source_sha256"],
                    "original verifier source changed")
            complete = True
            # These are the result of the exact-type reader, original source
            # and physical byte checks above, never fields from submitted JSON.
            return judge.ReadbackAuthentication(fresh["registration_sha256"], fresh["evidence_sha256"],
                fresh["receipt_inventory_sha256"], fresh["verifier_source_sha256"],
                True, True, True, True, True, True)
        except BaseException:
            self._broken = True
            raise
        finally:
            ended = time.monotonic_ns()
            self._measurements.append({"operation": "complete_assessment_authentication", "start_ns": started,
                "end_ns": ended, "wall_ns": ended - started, "complete": complete})


def assess_task(capability):
    require(type(capability) is physical.TerminalAuditReadback,
            "only an actual TerminalAuditReadback may enter the judge; cost-only or JSON cannot")
    assessment = TaskAssessment(_ASSESSMENT, capability)
    started, complete = time.monotonic_ns(), False
    try:
        documents, measurements = converted(capability, assessment.binding)
        assessment._documents = documents
        assessment._measurements.extend(measurements)
        assessment._result = judge.judge_task(documents["registration_raw"], documents["evidence_raw"],
            registration_sha256=documents["registration_sha256"], evidence_sha256=documents["evidence_sha256"],
            authenticate=assessment.authenticate)
        complete = assessment._result.get("evidence_authenticated") is True
    except Exception as error:
        assessment._broken = True
        assessment._result = unsettled(assessment.binding.get("task_id"), type(error).__name__ + ": " + str(error)[:1024])
    finally:
        ended = time.monotonic_ns()
        assessment._measurements.append({"operation": "actual_capability_to_judge", "start_ns": started,
            "end_ns": ended, "wall_ns": ended - started, "complete": complete})
    return assessment
