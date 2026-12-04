"""NEW source reconstruction from published checkpoint cbd37fb.

The earlier local-only implementation was lost. This source has new controls
and hashes; it is not a recovery of the old hashes. Only physical readback
capabilities authorize original evidence. Cost coverage is not judge authority.
"""
from __future__ import annotations

from copy import deepcopy
from fractions import Fraction
from hashlib import sha256
from pathlib import Path
import sys
import time

from tools import hia_maintenance_audit_readback as physical
from tools import hia_maintenance_judge as judge
from tools import hia_maintenance_runner as runner

IMPLEMENTATION_REVISION = "reconstructed-from-cbd37fb-20261204"
BASELINE_COMMIT = "cbd37fb1e55ef567304731ad6efbe789a7e0bdda"
SELF = "tools/hia_maintenance_assessment.py"
SCHEMA = "hepta.hia.maintenance-assessment.v3"
COST_SCHEMA = "hepta.hia.maintenance-study-costs.v3"
ARMS, VARIANTS, CHECKS = judge.ARMS, judge.VARIANTS, judge.CHECKS
REFERENCE = {"path", "bytes", "sha256", "mode"}
_ASSESSMENT = object()


class UnsettledAssessment(ValueError):
    pass


def require(ok, message):
    if not ok:
        raise UnsettledAssessment("E_HIA_MAINTENANCE_ASSESSMENT: " + message)


def same(left, right):
    return judge.encoded(left) == judge.encoded(right)


def integer(value, name, minimum=0):
    return judge.integer(value, name, low=minimum)


def references(value):
    if type(value) is dict:
        if REFERENCE <= set(value) and value.get("present", True) is True:
            yield {key: value[key] for key in REFERENCE}
        for key, item in value.items():
            if key not in {"volatile_snapshots", "volatile_snapshot_inventory"}:
                yield from references(item)
    elif type(value) in (list, tuple):
        for item in value:
            yield from references(item)


class Originals:
    """Only the actual capability authorizes complete original bytes."""
    def __init__(self, cap):
        self.cap, self.receipts = cap, set()
        self.paths = {}
        self.readback = self
        self.root = None
        self.support = None
        self.observer = cap.costs["post_run_readonly_observation"]["interval"]
        self.measurements = []

    def before(self):
        require(time.monotonic_ns() < self.observer["deadline_ns"],
                "original read-only observation interval expired; business time is not renewed")

    def capture_paths(self, *values):
        for value in values:
            for ref in references(value):
                path = ref["path"]
                require(path not in self.paths or same(self.paths[path], ref),
                        "one captured original path has conflicting references")
                self.paths[path] = deepcopy(ref)

    def observed(self, path, *, maximum=runner.LIMIT, mode=None):
        self.before()
        path = str(path)
        ref = self.paths.get(path)
        if ref is None and self.support is not None:
            return self.support.observed(path, maximum=maximum, mode=mode)
        require(ref is not None and ref["bytes"] <= maximum
                and (mode is None or mode == ref["mode"]),
                "only captured original files or exact admitted support members may be read")
        return self.reference(ref), deepcopy(ref)

    def read(self, ref):
        return self.reference(ref)

    def complete_digest(self, key):
        judge.hexadecimal(key, "actual complete receipt")
        found = [ref for ref in self.paths.values() if ref["sha256"] == key]
        return self.reference(found[0]) if found else self.raw(key)

    def reference(self, ref):
        self.before()
        require(type(ref) is dict and set(ref) == REFERENCE, "complete original reference required")
        raw = self.cap.ref_bytes(ref)
        require(type(raw) is bytes and len(raw) == ref["bytes"]
                and sha256(raw).hexdigest() == ref["sha256"], "captured reference changed bytes")
        self.receipts.add(ref["sha256"])
        return raw

    def raw(self, key):
        self.before()
        judge.hexadecimal(key, "complete original object")
        raw = self.cap.object_bytes(key)
        require(type(raw) is bytes and sha256(raw).hexdigest() == key, "complete original object differs")
        self.receipts.add(key)
        return raw

    def document(self, key):
        return judge.canonical(self.raw(key), key, "original complete object")

    def reread(self, *values):
        seen = set()
        for value in values:
            for ref in references(value):
                key = judge.encoded(ref)
                if key not in seen:
                    self.reference(ref)
                    seen.add(key)


class SupportOriginals:
    """Additional data reads restricted by the actual capability's manifest.

    The terminal reader already owns and rechecks this SupportedPackage. Its
    captured manifest grants exact member identities, not permission to adopt
    an arbitrary bridge dictionary or synthesize another capability. Every
    additional byte read is bounded by the same read-only observation deadline.
    """
    def __init__(self, originals):
        cap = originals.cap
        require(type(cap) is physical.TerminalAuditReadback, "actual terminal support authority required")
        plan = judge.canonical(originals.reference(cap.binding["plan"]),
                               cap.binding["plan"]["sha256"], "actual original plan")
        ref = plan["support"]["manifest"]
        self.document = judge.canonical(originals.reference(ref), ref["sha256"], "actual support manifest")
        require(ref["sha256"] == cap.binding["support_binding_sha256"]
                and self.document["parent_binding_sha256"] == cap.binding["parent_binding_sha256"],
                "support manifest does not belong to the actual capability's installed parent")
        self.package_root = Path(self.document["package_root"])
        require(self.package_root == Path(plan["support"]["output"]) / "package", "original support path differs")
        self.originals = originals
        self.audit = physical.parent_reader.PhysicalInputs((self.package_root,))
        self.members = self.document["package_inventory"]
        require(type(self.members) is dict and len(self.members) == self.document["package_physical_inventory"]["files"],
                "actual support inventory summary differs from its complete members")

    def observed(self, path, *, maximum=runner.LIMIT, mode=None):
        original = self.originals
        original.before()
        path = Path(path)
        require(path.is_absolute() and path.is_relative_to(self.package_root), "original support member path required")
        name = str(path.relative_to(self.package_root))
        row = self.members.get(name)
        require(row is not None and row["bytes"] <= maximum
                and (mode is None or row["mode"] == mode), "support member is not in the exact captured inventory")
        started, complete = time.monotonic_ns(), False
        try:
            raw = self.audit.expected(path, row, mode=row["mode"])
            require(same(self.audit.files[str(path)],
                    {**{key: row[key] for key in ("bytes", "sha256", "mode", "physical")}, "single_link": True}),
                    "admitted support bytes or original physical inode changed")
            original.before()
            complete = True
            ref = {"path": str(path), **runner.pin(raw), "mode": row["mode"]}
            original.receipts.add(ref["sha256"])
            return raw, ref
        finally:
            ended = time.monotonic_ns()
            original.measurements.append({"operation": "read_exact_original_support_member", "path": str(path),
                "start_ns": started, "end_ns": ended, "wall_ns": ended - started, "complete": complete})


def source_identity(cap):
    study = cap.binding["study"]
    manifest, unused, unused = runner.study_manifest(study)
    root = Path(study["root"])
    modules = ((SELF, sys.modules[__name__]), (physical.SELF, physical),
               (runner.SELF, runner), ("tools/hia_maintenance_judge.py", judge))
    for name, module in modules:
        require(name in manifest["files"] and Path(module.__file__).resolve(strict=True) == root / name,
                "assessment and reader must execute exact frozen study sources")
        raw, unused = runner.source_bytes(root, name, manifest["files"][name])
        require(Path(module.__file__).read_bytes() == raw, "actual imported source differs")
    return manifest["files"][SELF]["sha256"]


def usage(turns, *, complete, known_expected, originals=None):
    require(type(turns) is list and len(turns) <= 3 and type(complete) is bool,
            "original three-turn inventory required")
    counters, known, identities = {name: 0 for name in judge.USAGE_FIELDS}, 0, []
    for index, turn in enumerate(turns, 1):
        require(type(turn) is dict and turn.get("index") == index, "original contiguous provider prefix required")
        receipt = turn["receipt"]
        key = judge.hexadecimal(turn["receipt_sha256"], "original provider receipt")
        require(judge.digest(receipt) == key, "provider receipt identity differs")
        if originals is not None:
            require(originals.document(key) == receipt, "complete provider receipt changed")
        require(receipt.get("provider_process_and_usage_settled") is True,
                "unknown provider stream cannot authorize known usage")
        charge = judge.model_usage_tokens(receipt.get("usage"))
        require(charge > 0 and charge == receipt.get("charged_model_tokens") == turn.get("charged_model_tokens"),
                "original inclusive provider charge differs or is ambiguous zero")
        require(turn.get("request_sha256") == receipt.get("request_sha256"), "original provider request differs")
        known += charge
        for name in counters:
            counters[name] += receipt["usage"][name]
        identities.append({"index": index, "request_sha256": turn["request_sha256"],
            "receipt_sha256": key, "charged_model_tokens": charge, "receipt": deepcopy(receipt)})
    observed = known if turns or complete else None
    require(known_expected == observed, "reported known usage differs from the settled inventory")
    return {"complete": complete, "known_model_tokens": observed, "model_tokens": known if complete else None,
            "known_counters": counters if turns or complete else None,
            "complete_counters": counters if complete else None, "turn_identities": identities}


def interval(name, clock, start, end, allocation, owner_request, receipt, scope):
    return {"id": name, "clock": deepcopy(clock), "start_ns": start, "end_ns": end,
            "allocation": allocation, "owner_request_sha256": owner_request,
            "receipt_sha256": receipt, "scope": scope}


def observation_intervals(operations, clock, binding, scope):
    """Only actual internal samples are observed work, never a declared window."""
    require(type(operations) is list, "actual read-only operation inventory required")
    result = {}
    for operation in operations:
        require(type(operation) is dict and type(operation.get("operation")) is str
                and type(operation.get("complete")) is bool, "actual typed read-only operation")
        start = integer(operation["start_ns"], "actual read-only operation start")
        end = integer(operation["end_ns"], "actual read-only operation end", start)
        require(type(operation["wall_ns"]) is int and operation["wall_ns"] == end - start,
                "actual read-only operation extent differs")
        key = judge.digest({"binding": binding, "scope": scope, "operation": operation})
        row = interval("observation." + key, clock, start, end, "shared", None,
                       binding["plan"]["sha256"], scope)
        require(row["id"] not in result or same(result[row["id"]], row), "one original observation changed endpoints")
        result[row["id"]] = row
    return list(result.values())


def union_intervals(rows):
    """Pure observed coverage arithmetic; no input authentication is granted."""
    require(type(rows) in (tuple, list), "original interval list")
    groups, seen = {}, set()
    for row in rows:
        judge.shape(row, {"id", "clock", "start_ns", "end_ns", "allocation",
                         "owner_request_sha256", "receipt_sha256", "scope"}, "observed cost interval")
        name = judge.identifier(row["id"], "original interval")
        require(name not in seen, "duplicate original interval identity")
        seen.add(name)
        judge.shape(row["clock"], judge.CLOCK_FIELDS, "original cost clock")
        require(row["clock"]["kind"] == "linux-monotonic-ns", "actual monotonic clock required")
        for field in ("host_sha256", "boot_sha256"):
            judge.hexadecimal(row["clock"][field], field)
        require(row["allocation"] in (*ARMS, "shared") and type(row["scope"]) is str, "original allocation")
        if row["allocation"] == "shared":
            require(row["owner_request_sha256"] is None, "shared work does not name one learner owner")
        else:
            judge.hexadecimal(row["owner_request_sha256"], "original learner request")
        judge.hexadecimal(row["receipt_sha256"], "original interval receipt")
        start = integer(row["start_ns"], "actual start")
        integer(row["end_ns"], "actual end", start)
        groups.setdefault(judge.encoded(row["clock"]), []).append(row)
    result = []
    for unused, group in sorted(groups.items()):
        endpoints = sorted({row[field] for row in group for field in ("start_ns", "end_ns")})
        charges, segments = {arm: Fraction(0) for arm in ARMS}, []
        for start, end in zip(endpoints, endpoints[1:]):
            active = [row for row in group if row["start_ns"] <= start < row["end_ns"]]
            if not active:
                continue
            arms = {row["allocation"] for row in active if row["allocation"] != "shared"}
            owners = {row["owner_request_sha256"] for row in active if row["allocation"] != "shared"}
            require(len(arms) <= 1 and len(owners) <= 1, "distinct original learner owners overlap")
            allocation = next(iter(arms)) if arms else "shared"
            for arm in ARMS:
                charges[arm] += (end - start if arm == allocation else 0) if arms else Fraction(end - start, 4)
            if segments and segments[-1]["end_ns"] == start and segments[-1]["allocation"] == allocation:
                segments[-1]["end_ns"] = end
            else:
                segments.append({"start_ns": start, "end_ns": end, "allocation": allocation})
        total = sum(row["end_ns"] - row["start_ns"] for row in segments)
        require(sum(charges.values(), Fraction(0)) == total, "union lost or double-counted observed time")
        result.append({"clock": deepcopy(group[0]["clock"]), "segments": segments, "observed_wall_ns": total,
                       "allocated_observed_wall_ns": {arm: judge.fraction(value) for arm, value in charges.items()}})
    return result


def planned_cells(plan):
    require(type(plan) is dict and plan.get("schema") == runner.PLAN_SCHEMA
            and same(plan.get("budget"), runner.BUDGET), "original unchanged study plan and budgets required")
    require(type(plan.get("cells")) is list and len(plan["cells"]) == 40, "fixed forty-cell denominator required")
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


def closed_cost(row, originals):
    require(row["status"] in {"completed", "failed"}, "closed physical original status required")
    costs = deepcopy(row["costs"])
    original = originals.reference(row["result"]["owner_request"])
    request = runner.strict_json(original)
    require(row["origin"]["origin_ns"] == request["started_ns"]
            and row["origin"]["deadline_ns"] == request["deadline_ns"], "original owner interval differs")
    known = usage(row["provider_receipts"], complete=True,
                  known_expected=costs["known_model_tokens"], originals=originals)
    integer(costs["complete_original_runner_wall_ns"], "original complete reported runner wall")
    return {"cell_id": row["cell_id"], "arm": row["arm"], "cohort": row["phase"],
        "original_request_sha256": sha256(original).hexdigest(), "closed": True, "status": row["status"],
        "original_costs": costs, "usage": known, "known_phase_wall_ns": None,
        "closed_original_sha256": judge.digest(row), "original_runner_reference": row["runner_reference"],
        "retained_prefixes": [], "raw_original": deepcopy(row)}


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


def merge_original_phase_prefixes(left, right):
    observed = {}
    terminal_lengths = {len(row["raw_original"]["phase_receipts"]) for row in (left, right)
                        if row["closed"] and row.get("raw_original") is not None}
    require(len(terminal_lengths) <= 1, "original terminal phase inventories have conflicting extents")
    terminal_length = next(iter(terminal_lengths)) if terminal_lengths else None
    for row in (left, right):
        inventories = []
        if row.get("raw_original") is not None:
            inventories.append([{"intent_sha256": event["intent_sha256"], "result": event,
                                 "receipt_sha256": judge.digest(event)}
                                for event in row["raw_original"]["phase_receipts"]])
        for retained in row["retained_prefixes"]:
            prefix = retained.get("captured_prefix")
            if type(prefix) is dict:
                inventories.append(prefix.get("phases", []))
        for phases in inventories:
            require(terminal_length is None or len(phases) <= terminal_length,
                    "original terminal inventory omitted an already observed phase or pending intent")
            for number, phase in enumerate(phases):
                intent = phase["intent_sha256"]
                event = phase["result"]
                receipt = None if event is None else phase["receipt_sha256"]
                require(event is None or judge.digest(event) == receipt, "known phase bytes differ from original prefix receipt")
                prior = observed.get(number)
                require(prior is None or prior[0] == intent and (prior[1] is None or receipt is None or prior[1] == receipt),
                        "same original request has conflicting immutable phase prefixes")
                observed[number] = (intent, receipt if receipt is not None else None if prior is None else prior[1])


def merge_learner_cost(a, b, arm):
    require(type(a) is dict and type(b) is dict and a["cell_id"] == b["cell_id"] and a["arm"] == b["arm"] == arm
            and a["original_request_sha256"] is not None
            and a["original_request_sha256"] == b["original_request_sha256"],
            "cost merge requires the same original cell and owner request")
    merge_original_phase_prefixes(a, b)
    if a["closed"] and b["closed"]:
        require(a["closed_original_sha256"] == b["closed_original_sha256"]
                and same(a["original_costs"], b["original_costs"]) and same(a["usage"], b["usage"]),
                "conflicting terminal originals cannot use latest-wins")
    old, new = a["usage"]["turn_identities"], b["usage"]["turn_identities"]
    shorter, longer = (old, new) if len(old) <= len(new) else (new, old)
    require(same(shorter, longer[:len(shorter)]), "settled provider prefixes conflict")
    chosen = a if a["closed"] else b if b["closed"] else (a if len(old) >= len(new) else b)
    if chosen["closed"]:
        require(same(longer, chosen["usage"]["turn_identities"]),
                "known provider prefix exceeds the original terminal inventory")
    merged = deepcopy(chosen)
    if not merged["closed"]:
        known_walls = [row["known_phase_wall_ns"] for row in (a, b) if row["known_phase_wall_ns"] is not None]
        merged["known_phase_wall_ns"] = max(known_walls) if known_walls else None
    merged["retained_prefixes"] = deepcopy(a["retained_prefixes"])
    for row in b["retained_prefixes"]:
        if not any(same(row, prior) for prior in merged["retained_prefixes"]):
            merged["retained_prefixes"].append(deepcopy(row))
    return merged


def merge_cost_records(left, right, *, preserve_unjoined=False):
    require(all(left[key] == right[key] for key in ("plan_sha256", "task_id", "public_sha256", "cohort")),
            "different original tasks cannot be merged")
    result = deepcopy(left)
    unjoined = deepcopy(left.get("unjoined_learner_readbacks", {}))
    problems = deepcopy(left.get("unjoined_cost_records", [])) + deepcopy(right.get("unjoined_cost_records", []))
    require(preserve_unjoined or not problems, "previously unresolved original costs cannot become a strict merge")
    def retain(kind, error, first, second):
        require(preserve_unjoined, str(error))
        problems.append({"kind": kind, "reason": type(error).__name__ + ": " + str(error),
                         "first_original": deepcopy(first), "second_original": deepcopy(second)})
    for arm in ARMS:
        a, b = left["learners"][arm], right["learners"][arm]
        try:
            require(arm not in unjoined and arm not in right.get("unjoined_learner_readbacks", {}),
                    "original cost records already have an unresolved request/receipt conflict")
            result["learners"][arm] = merge_learner_cost(a, b, arm)
        except (ValueError, KeyError, TypeError) as error:
            retain("learner." + arm, error, a, b)
            rows = unjoined.setdefault(arm, [])
            for original in [a, b, *right.get("unjoined_learner_readbacks", {}).get(arm, [])]:
                if original is not None and not any(same(original, prior) for prior in rows):
                    rows.append(deepcopy(original))
            result["learners"][arm] = None
    intervals = {row["id"]: row for row in result["intervals"]}
    unjoined_intervals = deepcopy(left.get("unjoined_cost_intervals", [])) + deepcopy(right.get("unjoined_cost_intervals", []))
    conflicted = {row["id"] for row in unjoined_intervals}
    for key in set(intervals) & conflicted:
        # Conflicts remain unresolved in either merge order. A later known
        # prefix cannot silently reinstate one of the conflicting endpoints.
        unjoined_intervals.append(intervals.pop(key))
    for row in right["intervals"]:
        if row["id"] in conflicted or row["id"] in intervals and not same(intervals[row["id"]], row):
            previous = intervals.pop(row["id"], None)
            retain("interval", UnsettledAssessment("original interval endpoint conflict"), previous, row)
            conflicted.add(row["id"])
            unjoined_intervals.extend(deepcopy([r for r in (previous, row) if r is not None]))
        else:
            intervals[row["id"]] = deepcopy(row)
    for key, row in list(intervals.items()):
        if row["allocation"] in unjoined:
            unjoined_intervals.append(intervals.pop(key))
    result["intervals"] = list(intervals.values())
    if any(row["kind"] == "preparation" for row in problems) or (left["preparation"] is not None
            and right["preparation"] is not None and not same(left["preparation"], right["preparation"])):
        retain("preparation", UnsettledAssessment("original shared preparation cannot be replaced"), left["preparation"], right["preparation"])
        result["preparation"] = None
    else:
        result["preparation"] = deepcopy(left["preparation"] if left["preparation"] is not None else right["preparation"])
    for field in ("audit", "publisher"):
        a, b = left["original_costs"].get(field), right["original_costs"].get(field)
        if any(row["kind"] == field for row in problems) or (a is not None and b is not None and not same(a, b)):
            retain(field, UnsettledAssessment("original shared audit/publication costs conflict"), a, b)
            result["original_costs"][field] = None
        elif b is not None:
            result["original_costs"][field] = deepcopy(b)
    result["missing_obligations"] = list(dict.fromkeys(left["missing_obligations"] + right["missing_obligations"]))
    result["retained_readbacks"].extend(deepcopy(right["retained_readbacks"]))
    if problems:
        result["missing_obligations"].append("conflicting_or_unidentified_original_cost_records_require_resolution")
        result["unjoined_cost_records"] = problems
        result["unjoined_learner_readbacks"] = unjoined
        result["unjoined_cost_intervals"] = unjoined_intervals
    return result


def aggregate_study(plan_raw, *, plan_sha256, assessments=(), cost_readbacks=()):
    plan = judge.canonical(plan_raw, plan_sha256, "original fixed study plan")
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


def check_row(registration, kind, status, image=None, receipt=None, count=None):
    """Project an already checked observation; this helper grants no authority."""
    require(kind in CHECKS and status in judge.CHECK_STATES, "original typed check required")
    if status == "not_required":
        require(receipt is None and count is None, "not-required check cannot carry a success receipt")
        return {"status": status, "artifact_sha256": None, "case_set_sha256": None,
                "completed_cases": None, "receipt_sha256": None}
    complete = status in {"passed", "refused"}
    require(not complete or image is not None and receipt is not None, "actual terminal check needs image and receipt")
    return {"status": status, "artifact_sha256": None if image is None else image["sha256"],
        "case_set_sha256": registration["check_sets"][kind]["sha256"],
        "completed_cases": registration["check_sets"][kind]["cases"] if complete else count,
        "receipt_sha256": receipt}


def typed_semantic_outcome(oracle, cases, deadline_ns):
    """Only actual complete u32 return mismatches are a definite refusal.

    KnownRejection, malformed ABI, an exception, timeout, or missing output
    remain unknown. This finite comparison makes no hardware-refinement claim.
    """
    physical.workload_receipt(oracle, cases, 1, first_ns=oracle["start_ns"],
                              deadline_ns=deadline_ns, complete_required=True)
    if oracle["status"] == "passed":
        return "passed"
    require(oracle["status"] == "refused" and oracle["mismatch_examples"], "complete typed counterexample required")
    for row in oracle["mismatch_examples"]:
        require(type(row["observed"]) is int and 0 <= row["observed"] <= 0xffffffff
                and type(row["expected"]) is int and 0 <= row["expected"] <= 0xffffffff,
                "generic rejection or untyped value cannot certify a semantic refusal")
    return "refused"


def retained_bytes(value, originals):
    require(type(value) is dict and set(value) == {"original_raw_sha256", "bytes"},
            "complete original raw-byte observation required")
    raw = originals.raw(value["original_raw_sha256"])
    require(len(raw) == integer(value["bytes"], "original raw byte extent"), "original raw extent differs")
    return raw


def scalar_resolution(request, response, recorded):
    """Cross-check the recorded caller tie policy after actual native output.

    This checks a relation among retained data, never invokes or substitutes for
    the native evaluator. Its supplied scalar forecasts are not observed gains.
    """
    judge.shape(request, {"schema", "objective_sha256", "generation", "resource_cap_q32", "candidates"}, "scalar request")
    require(request["schema"] == "hepta.hia.ndu-request.v1", "native scalar request schema")
    integer(request["generation"], "native generation", 1)
    cap = integer(request["resource_cap_q32"], "recorded native resource cap")
    require(type(request["candidates"]) is list and 1 <= len(request["candidates"]) <= 4, "actual finite native candidate pool")
    rows = {}
    for row in request["candidates"]:
        judge.shape(row, {"id", "cost_q32", "uncertainty_q32", "resource_q32", "hard_violation", "support_sha256"}, "native scalar row")
        name = row["id"]
        require(name in ("abstain", *VARIANTS[1:]) and name not in rows
                and type(row["hard_violation"]) is bool, "unique actual native scalar row")
        for field in ("cost_q32", "uncertainty_q32", "resource_q32"):
            integer(row[field], "recorded native " + field)
        require(row["uncertainty_q32"] == 0, "fixed native supplied-cost scalar profile required")
        judge.hexadecimal(row["support_sha256"], "actual native support")
        rows[name] = row
    feasible = {name: row for name, row in rows.items() if not row["hard_violation"] and row["resource_q32"] <= cap}
    require("abstain" in feasible, "actual original image must remain feasible")
    frontier = sorted(name for name, row in feasible.items() if row["cost_q32"] == min(r["cost_q32"] for r in feasible.values()))
    require(type(response) is dict and response.get("schema") == "hepta.hia.ndu-native-response.v1"
            and response.get("request_sha256") == judge.digest(request)
            and response.get("objective_sha256") == request["objective_sha256"]
            and type(response.get("generation")) is int and response["generation"] == request["generation"]
            and same(response.get("pareto_frontier"), frontier), "actual native response/request or frontier differs")
    rejected = response.get("rejected")
    require(type(rejected) is list, "complete native rejected inventory")
    for row in rejected:
        judge.shape(row, {"id", "reasons"}, "native rejected row")
        require(type(row["reasons"]) is str and row["reasons"], "actual native rejection reasons")
    require([row["id"] for row in rejected] == sorted(set(rows) - set(feasible)), "actual native feasibility partition differs")
    if len(feasible) == 1:
        disposition, recommendation, selected, source = "InfeasibleExplicitAbstain", "abstain", "abstain", "native_explicit_abstain"
    elif len(frontier) == 1:
        disposition, recommendation, selected, source = "UniqueParetoRecommendation", frontier[0], frontier[0], "native_unique_pareto"
    else:
        disposition, recommendation = "ParetoSetRequiresSlowPath", None
        selected, source = ("abstain" if "abstain" in frontier else frontier[0]), "caller_pareto_tie_policy"
    require(response.get("disposition") == disposition and response.get("advisory_recommendation") == recommendation,
            "native null/tie recommendation must remain distinct from caller selection")
    expected = {"schema": "hepta.hia.ndu-scalar-selection.v1", "profile": "hia-total-cost-ms-v1",
        "request_sha256": judge.digest(request), "native_response_sha256": judge.digest(response),
        "native_disposition": disposition, "native_recommendation": recommendation,
        "validated_pareto_frontier": frontier, "selected_id": selected, "selection_source": source,
        "caller_tie_policy": "incumbent-if-on-frontier-else-lexicographic-id.v1",
        "caller_tie_policy_applied": source == "caller_pareto_tie_policy",
        "scope": "fixed scalar supplied-cost profile and caller tie policy only",
        "assumptions": ["caller already admitted the unchanged native bridge source and executable",
            "request uses hia-total-cost-ms-v1 with zero Pareto tolerance and no scalarization"],
        "native_identity_validated_here": False, "authority": "ADVISORY_ONLY",
        "proves_program_safety": False, "forecast_is_observed_benefit": False,
        "incremental_ndu_advantage_established": False}
    require(same(recorded, expected), "complete original caller resolution differs")
    return "retain" if selected == "abstain" else selected


def native_identity(identity, bridge, support):
    require(type(bridge) is dict and set(bridge) == {"binary", "build_receipt"}
            and bridge == {"binary": str(support.package_root / "hepta/_hia_ndu_evaluator.elf"),
                           "build_receipt": str(support.package_root / "hepta/_hia_ndu_evaluator_build.json")},
            "native bridge must be the original admitted package members")
    raw, unused = support.observed(bridge["build_receipt"], maximum=4 << 20)
    contract = runner.strict_json(raw)
    template, unused = support.observed(support.package_root / "hepta/_data/docs/HIA_NATIVE_NDU_EVALUATOR_BUILD.json")
    binary, unused = support.observed(bridge["binary"], maximum=128 << 20)
    require(raw == template and contract.get("schema") == "hepta.hia.ndu-native-build.v1"
            and len(binary) == contract["binary_bytes"] and sha256(binary).hexdigest() == contract["binary_sha256"]
            and binary.startswith(b"\x7fELF\x02\x01\x01"), "actual native bridge contract or complete ELF differs")
    expected = {"upstream_commit": contract["upstream_commit"], "binary_sha256": contract["binary_sha256"],
        "build_receipt_sha256": sha256(raw).hexdigest(), "build_inputs_sha256": contract["build_inputs_sha256"],
        "source_attestation": "exact_source_owned_hia_native_evaluator", "implementation": "HIA",
        "response_schema": "hepta.hia.ndu-native-response.v1", "entry_point": contract["entry_point"],
        "reference_entry_point": contract["reference_entry_point"]}
    require(same(identity, expected), "actual native identity differs from original complete support bytes")
    contracts = [contract]
    for unused_role, public_name, resource, mode in physical.support_reader.NDU_NAMES:
        data, ref = support.observed(support.package_root / "hepta" / resource, maximum=128 << 20, mode=mode)
        original = support.document["native_members"][public_name]
        require(runner.pin(data) == {key: original[key] for key in ("bytes", "sha256")}, "one of the original eight NDU members differs")
        if resource == "_hia_ndu_rank_build.json":
            contracts.append(runner.strict_json(data))
    for contract in contracts:
        require(type(contract.get("source_files")) is dict and contract["source_files"], "original native source contract required")
        for name, expected in contract["source_files"].items():
            physical.support_reader.relative(name)
            raw, unused = support.observed(support.package_root / "hepta/_data" / name)
            require(sha256(raw).hexdigest() == expected, "complete original native source differs")
    for name in ("hia_ndu_optimizer.py", "hia_rust_crosscheck.py", "hia_ndu_evaluator_native.py",
                 "hia_ndu_native_policy.py", "hia_ndu_scalar_selection.py", "hia_native_admission_io.py"):
        support.observed(support.package_root / "hepta" / name)
    return expected


def native_pump(observation, request, response, identity, originals):
    require(type(observation) is dict and observation.get("schema") == "hepta.hia.ndu-native-observation.v1"
            and observation.get("response_admitted") is True and observation.get("error") is None
            and retained_bytes(observation["stdin"], originals) == judge.encoded(request)
            and same(observation["native_identity"], identity), "original native request, identity or admission is unsettled")
    pump = observation["pump"]
    require(type(pump) is dict and pump.get("schema") == "hepta.hia.bounded-shadow-observation.v1"
            and pump.get("started") is True and type(pump.get("pid")) is int and pump["pid"] > 0
            and pump.get("streams_complete") is True and same(pump.get("eof"), {"stdout": True, "stderr": True})
            and pump.get("cleanup_confirmed") is True and type(pump.get("returncode")) is int and pump["returncode"] == 0
            and pump.get("error") is None and type(pump.get("wall_ns")) is int and 0 <= pump["wall_ns"] <= judge.NATIVE_NS,
            "original NDU output or actual process cleanup is incomplete")
    stdout = retained_bytes(pump["stdout"], originals)
    stderr = retained_bytes(pump["stderr"], originals)
    require(len(stdout) <= 1 << 20 and len(stderr) <= 1 << 20 and same(runner.strict_json(stdout), response),
            "complete raw NDU response differs from decision")
    return {"stdin": runner.pin(judge.encoded(request)), "stdout": runner.pin(stdout), "stderr": runner.pin(stderr),
            "original_reported_pump_wall_ns": pump["wall_ns"], "grants_authentication": False}


def learner_selection(arm, originals, builds, support, environment):
    outcomes = [row for row in arm["native_receipts"] if row["directory"] == "selection"]
    require(len(outcomes) == 1, "actual unique owned selection required")
    outcome, decision = outcomes[0], arm["cell"]["decision"]
    observed = outcome["observation"]["document"]
    request = outcome["request"]
    raw = originals.reference(outcome["observation"]["reference"])
    require(raw == runner.encoded(observed) + b"\n" and originals.raw(decision["owned_observation_sha256"]) == raw,
            "original full selector observation changed")
    owner = originals.document(decision["owner_receipt_sha256"])
    require(owner.get("receipt_sha256") == outcome["owner_reference"]["sha256"]
            and owner.get("status") == "OWNED_PROCESS_COMPLETED" and type(owner.get("returncode")) is int and owner["returncode"] == 0,
            "native selector's actual owner is not terminal and successful")
    end = outcome["owner"]["cleanup"]["started_ns"] + outcome["owner"]["cleanup"]["elapsed_ns"]
    require(observed.get("schema") == request.get("schema") == "hepta.hia.maintenance-owned-selection.v3"
            and observed.get("status") == "completed" and observed.get("request_sha256") == judge.digest(request)
            and all(same(observed.get(key), request[key]) for key in ("parent_binding_sha256", "original_deadline_ns",
                "native_deadline_ns", "native_allowance_ns", "affinity"))
            and observed.get("boot_id") == request["original_boot_id"]
            and same(request["affinity"], environment["affinity"])
            and outcome["owner_request"]["started_ns"] <= observed["started_ns"] <= observed["ended_ns"] <= end
            and observed["ended_ns"] <= request["native_deadline_ns"] <= arm["origin"]["deadline_ns"]
            and 0 < request["native_deadline_ns"] - observed["started_ns"] <= request["native_allowance_ns"] <= judge.NATIVE_NS
            and observed.get("installation_authenticated_by_this_child") is False
            and observed.get("original_owner_terminal_receipt_required") is True
            and type(observed.get("model_calls")) is int and observed["model_calls"] == 0,
            "original selector source, native interval, parent or complete outcome differs")
    metadata = {"owned_observation_sha256", "owner_receipt_sha256", "observed_outer_wall_ns", "cumulative_native_work_ns"}
    require(type(decision) is dict and metadata <= set(decision)
            and same({k: v for k, v in decision.items() if k not in metadata}, observed["selection"]),
            "cell changed the complete original native selection")
    selected = decision["selected_id"]
    require(decision.get("schema") == "hepta.hia.maintenance-selection.v3"
            and decision.get("arm") == arm["arm"] == request["arm"]
            and same(decision.get("pool"), request["pool"])
            and decision.get("pool_sha256") == judge.digest(request["pool"])
            and decision.get("objective_sha256") == request["objective_sha256"]
            and type(decision.get("generation")) is int and decision["generation"] == request["generation"]
            and decision.get("authority") == "ADVISORY_ONLY"
            and decision.get("budget_exhausted") is False
            and all(decision.get(key) is False for key in ("forecast_is_observed_benefit", "economic_benefit_established",
                                                          "independent_final_quality_established"))
            and selected in builds and decision["decision"] == ("retain" if selected == "retain" else "adopt"),
            "original finite selection or advisory scope differs")
    scalar = decision["identical_scalar_request"]
    require(type(scalar) is dict and scalar.get("objective_sha256") == request["objective_sha256"]
            and type(scalar.get("generation")) is int and scalar["generation"] == request["generation"],
            "complete original scalar request is missing")
    pool = request["pool"]
    require(pool and pool[0]["id"] == "retain"
            and [row["id"] for row in pool] == [name for name in VARIANTS if name in {r["id"] for r in pool}]
            and all(row["id"] in builds for row in pool)
            and len(scalar.get("candidates", [])) == len(pool), "original pool or scalar inventory was shortened")
    for row, scalar_row in zip(pool, scalar["candidates"]):
        built = builds[row["id"]]
        require(row["artifact_sha256"] == built["final"]["sha256"] and row["artifact_bytes"] == built["final"]["bytes"]
                and row["support_sha256"] == built["build_sha256"] == scalar_row["support_sha256"]
                and scalar_row["id"] == ("abstain" if row["id"] == "retain" else row["id"]),
                "native selection rebound an original pool member")
    actual = observed["native_observations"]
    require(type(actual) is list, "actual native observation inventory required")
    if arm["arm"] != "ndu":
        require(not actual and decision["native_ndu_evaluated"] is False
                and all(decision[key] is None for key in ("native_request", "native_response", "native_identity", "selection_resolution")),
                "ordinary arm cannot invent a native NDU invocation")
        return {"arm": arm["arm"], "native_ndu_invoked": False, "original_selection_receipt": decision["owned_observation_sha256"]}
    require(len(actual) == 1 and decision["native_ndu_evaluated"] is True
            and same(decision["native_request"], scalar), "one original NDU invocation over the same scalar request required")
    observation = originals.document(actual[0])
    observed_pump = native_pump(observation, scalar, decision["native_response"], decision["native_identity"], originals)
    native_identity(observation["native_identity"], request["ndu_bridge"], support)
    require(scalar_resolution(scalar, decision["native_response"], decision["selection_resolution"]) == selected,
            "original caller selection changed the native response or its tie policy")
    return {"arm": arm["arm"], "native_ndu_invoked": True, "original_selection_receipt": decision["owned_observation_sha256"],
        "original_native_observation_receipt": actual[0], "native_identity": deepcopy(observation["native_identity"]),
        "original_pump_readback": observed_pump, "native_advantage_or_forecast_accuracy_claimed": False}


def owner_endpoints(owner, origin, child):
    """Use recorded actual owner events; no deadline or absence inference."""
    cleanup = owner["cleanup"]
    require(cleanup.get("complete") is True and cleanup.get("observed_echild") is True
            and cleanup.get("leader_reaped") is True and cleanup.get("remaining_direct_children") == []
            and cleanup.get("errors") == [] and cleanup.get("deadline_exceeded") is False,
            "original complete owner/ECHILD chain required")
    start = integer(origin["origin_ns"], "original owner start")
    require(type(origin["deadline_ns"]) is int and origin["deadline_ns"] == start + judge.WORK_NS,
            "original 180 second owner interval required")
    cleanup_start = integer(cleanup["started_ns"], "actual cleanup start", start)
    cleanup_wall = judge.integer(cleanup["elapsed_ns"], "actual cleanup duration", 0, judge.CLEANUP_NS)
    ended = cleanup_start + cleanup_wall
    actual = [row for row in owner["events"] if row.get("kind") == "qualification_exit_observed"]
    require(len(actual) <= 1 and (actual or owner["status"] != "OWNED_PROCESS_COMPLETED"),
            "successful owner needs its unique original terminal observation")
    if actual:
        event = actual[0]
        require(event.get("pid") == owner["qualification_pid"], "terminal event named another process")
        work = integer(event["monotonic_ns"], "actual observed process endpoint", start)
    else:
        # A failed, already closed owner still has real cleanup-start evidence.
        # This is a conservative observed boundary, not an invented exit time.
        work = cleanup_start
    require(integer(child["endpoint_ns"], "actual child endpoint", start) <= work <= cleanup_start,
            "original owner endpoint precedes its child or follows cleanup")
    return work, ended


def learner_scalars(arm, originals, builds, support, environment):
    original_root = originals.root
    originals.root = Path(arm["runner_reference"]["path"]).parent / "cell"
    expected = ("loaded.1", "loaded.2", "loaded.3")
    found = {row["directory"]: row for row in arm["native_receipts"] if row["directory"].startswith("loaded.")}
    require(set(found) == set(expected), "three distinct original use/restart/rollback observations required")
    selected = arm["cell"]["selected_variant_id"]
    values = [arm["cell"]["actual_selected_use"], arm["cell"]["recovery"]["selected_use_after_restart"],
              arm["cell"]["recovery"]["original_use_after_rollback"]]
    rows = []
    try:
        for name, variant, value in zip(expected, (selected, selected, "retain"), values):
            outcome = found[name]
            require(outcome["owner_request"]["command"][6] == str(support.package_root),
                    "actual learner observer used another support package")
            observed = outcome["observation"]["document"]
            require(type(value) is dict and same(value.get("observation"), observed), "actual selected use lost its complete observer result")
            raw = originals.reference(outcome["observation"]["reference"])
            require(raw == runner.encoded(observed) + b"\n" and originals.raw(value["observation_sha256"]) == raw,
                    "retained selected-use report differs from its original physical output")
            owned = originals.document(value["owner_receipt_sha256"])
            require(owned.get("receipt_sha256") == outcome["owner_reference"]["sha256"]
                    and outcome["owner"]["status"] == "OWNED_PROCESS_COMPLETED"
                    and type(outcome["owner"]["returncode"]) is int and outcome["owner"]["returncode"] == 0,
                    "selected use has no actual successful original owner")
            adapted = {**deepcopy(outcome), "observation": observed,
                "owner_cleanup_end_ns": outcome["owner"]["cleanup"]["started_ns"] + outcome["owner"]["cleanup"]["elapsed_ns"]}
            checked = physical.scalar_readback(adapted, originals, originals.cap.public, builds, support, environment, complete=True)
            require(checked["variant_id"] == variant, "restart or rollback used a different registered image")
            rows.append({**checked, "original_report_sha256": value["observation_sha256"]})
    finally:
        originals.root = original_root
    require(all(a["result"]["ended_ns"] <= b["result"]["started_ns"] for a, b in zip(rows, rows[1:])),
            "original three uses overlap or changed chronological order")
    return rows


def recovery_phase_sequence(events, recovery, selected_use, original_use, origin_ns, initial_use=None):
    """The five registered recovery operations must have their original phases."""
    replay_label = "observe exact original adoption request"
    found = [index for index, event in enumerate(events) if event["phase"] == "recovery"
             and event["label"] == replay_label and same(event["output"], recovery["replayed_adoption"])]
    require(len(found) == 1 and found[0] >= 2 and found[0] + 3 < len(events), "one complete original restart/replay sequence required")
    index = found[0]
    sequence = events[index - 2:index + 4]
    expected = [("recovery", "close original stdio connection"),
        ("recovery", "restart exact MCP binary with original config and state"), ("recovery", replay_label),
        ("downstream_use", "use exact selected image after MCP restart"),
        ("recovery", "rollback to the retained original generation"),
        ("downstream_use", "use retained original after actual rollback")]
    require([(row["phase"], row["label"]) for row in sequence] == expected
            and all(row["status"] == "completed" and row["error"] is None for row in sequence)
            and sequence[0]["output"] == {"disconnected": True, "pending_original_request": None}
            and sequence[1]["output"].get("connected") is True
            and same(sequence[3]["output"], recovery["selected_use_after_restart"])
            and same(sequence[4]["output"], recovery["rollback"])
            and same(sequence[5]["output"], recovery["original_use_after_rollback"]),
            "actual recovery omitted restart, original replay, selected use or conditional rollback")
    for phase, use in ((sequence[3], selected_use), (sequence[5], original_use)):
        require(origin_ns + phase["start_offset_ns"] <= use["result"]["started_ns"]
                <= use["result"]["ended_ns"] <= origin_ns + phase["end_offset_ns"],
                "actual selected/recovered use is outside its original phase")
    if initial_use is not None:
        require(initial_use["result"]["ended_ns"] <= origin_ns + sequence[0]["start_offset_ns"],
                "initial selected-image use happened after original recovery began")
    return [judge.digest(row) for row in sequence]


def learner_deployment_recovery(arm, originals, builds, uses):
    """Join all three uses to the original adopt/replay/rollback journal."""
    cell, terminal = arm["cell"], arm["mcp"]["terminal_requests"]
    selected = cell["selected_variant_id"]
    adoption, recovery = cell["actual_deployment"], cell["recovery"]
    judge.shape(adoption, {"arguments", "response", "receipt"}, "actual original adoption")
    response = adoption["response"]
    matches = [row for row in terminal if row["tool"] == "hia_adopt" and same(row["arguments"], adoption["arguments"])
               and same(row["response"], response)]
    require(matches and same(response["result"]["active_artifact"], builds[selected]["built"]["emitted"]["native_artifact"]),
            "actual same-image adoption is absent from its full original MCP journal")
    raw = physical.submissions._artifact(response["result"]["adoption_receipt"], originals)
    require(same(runner.strict_json(raw), adoption["receipt"]), "complete original adoption receipt differs")
    adoption_key = response["result"]["adoption_receipt"]["sha256"]
    require(all(use["request"]["mcp_adoption_receipt_sha256"] == adoption_key for use in uses[:2]),
            "selected and restarted use do not bind the original adoption")
    require(same(recovery["replayed_adoption"], response)
            and recovery.get("selected_decision_image_is_preserved_before_registered_rollback") is True,
            "original restarted adoption was replaced or selected-image use omitted")
    rolled = recovery["rollback"]
    require(any(row["tool"] == "hia_rollback" and same(row["response"], rolled) for row in terminal)
            and same(rolled["result"]["active_artifact"], builds["retain"]["built"]["emitted"]["native_artifact"])
            and same(rolled["result"]["previous"], response["result"]["current"])
            and same(recovery["terminal_active_artifact"], rolled["result"]["active_artifact"])
            and rolled["result"].get("past_effects_reversed") is False,
            "actual rollback did not restore the same original generation and complete image")
    raw = physical.submissions._artifact(rolled["result"]["rollback_receipt"], originals)
    require(same(runner.strict_json(raw), recovery["rollback_receipt"]), "complete original rollback receipt differs")
    initial = uses[2]["request"]["mcp_adoption_receipt_sha256"]
    require(any(row["tool"] == "hia_adopt"
        and row["response"].get("result", {}).get("adoption_receipt", {}).get("sha256") == initial
        and same(row["response"]["result"].get("active_artifact"), builds["retain"]["built"]["emitted"]["native_artifact"])
        for row in terminal), "rollback use lost the actual initial original-image adoption")
    recovery_phase_sequence(arm["phase_receipts"], recovery, uses[1], uses[2], arm["origin"]["origin_ns"], uses[0])
    return adoption_key, rolled["result"]["rollback_receipt"]["sha256"]


def learner_projection(arm, originals, registration, audit_builds, audit_checks, support):
    require(arm["status"] in {"completed", "failed"}, "only actual closed submissions enter private judging")
    origin = arm["origin"]
    require(sha256(origin["boot_id"].encode()).hexdigest() == registration["clock"]["boot_sha256"],
            "learner endpoint uses another original monotonic boot")
    work, end = owner_endpoints(arm["owner"], origin, arm["child"])
    usage(arm["provider_receipts"], complete=True, known_expected=arm["costs"]["known_model_tokens"], originals=originals)
    turns = []
    for turn in arm["provider_receipts"]:
        value = turn["receipt"]
        require(value["status"] in {"completed", "failed"}, "actual settled provider status required")
        turns.append({"status": value["status"], "end_ns": turn["timing_host_observed_end_ns"],
            "clock": deepcopy(registration["clock"]), "endpoint_observation": "timing_host_process_terminal",
            "usage": deepcopy(value["usage"]), "receipt_sha256": turn["receipt_sha256"]})
    builds = {}
    for name, reported in arm["variant_receipts"].items():
        found = physical.submissions._build(reported["build_sha256"], originals, originals.cap.public)
        require(name == found["variant_id"] and same(found, reported)
                and all(same(found[key], audit_builds[name][key]) for key in ("program", "object", "final")),
                "actual learner and independent audit did not observe identical whole images")
        builds[name] = found
    cell = arm["cell"]
    selected = cell.get("selected_variant_id")
    image = None if selected not in builds else builds[selected]["final"]
    checks = {kind: check_row(registration, kind, "unknown", image) for kind in CHECKS}
    decision, extra = "unsettled", {"status": "known_terminal_failure", "native_receipts_preserved": True}
    if arm["status"] == "completed":
        require(selected in builds and same(cell["selected_artifact"], image), "completed cell lacks its exact selected image")
        extra = learner_selection(arm, originals, builds, support, registration["environment"])
        require(cell["decision"]["selected_id"] == selected, "original selection differs from actual deployment")
        uses = learner_scalars(arm, originals, builds, support, registration["environment"])
        adoption, rollback = learner_deployment_recovery(arm, originals, builds, uses)
        decision = "retain" if selected == "retain" else "adopt"
        # Hidden semantics concern the identical complete image, independently
        # observed after all four cells closed. Actual learner ABI/use/recovery
        # come from that learner's own three original loaded children.
        checks["semantic"] = deepcopy(audit_checks[selected]["semantic"])
        for kind in ("abi", "load_check", "use"):
            checks[kind] = check_row(registration, kind, "passed", image, uses[0]["original_report_sha256"])
        checks["deployment"] = check_row(registration, "deployment", "passed", image, adoption)
        checks["recovery"] = check_row(registration, "recovery", "passed", image, rollback)
        extra["loaded_uses"] = uses
        native_outcomes = [{**row, "owner_cleanup_end_ns": row["owner"]["cleanup"]["started_ns"]
                           + row["owner"]["cleanup"]["elapsed_ns"]} for row in arm["native_receipts"]]
        extra["cumulative_native_cost_readback"] = physical.native_costs(cell, arm["phase_receipts"], originals, native_outcomes)
    elif image is not None:
        checks["semantic"] = deepcopy(audit_checks[selected]["semantic"])
    return {"arm": arm["arm"], "status": arm["status"], "clock": deepcopy(registration["clock"]),
        "start_ns": origin["origin_ns"], "work_end_ns": work, "end_ns": end, "deadline_ns": origin["deadline_ns"],
        "wire_calls": arm["mcp"]["wire_calls"], "cleanup_complete": True, "provider_turns": turns,
        "decision": decision, "selected_id": selected if selected in builds else None, "artifact": deepcopy(image),
        "checks": checks, "receipt_sha256": arm["runner_reference"]["sha256"]}, extra


def event_row(registration, name, kind, variant, image, start, end, receipt):
    integer(start, "actual cost-event start")
    integer(end, "actual cost-event end", start + 1)
    judge.hexadecimal(receipt, "actual cost-event receipt")
    return {"id": name, "kind": kind, "clock": deepcopy(registration["clock"]), "variant_id": variant,
        "artifact_sha256": image["sha256"], "start_ns": start, "end_ns": end, "status": "completed",
        "environment": deepcopy(registration["environment"]), "receipt_sha256": receipt}


def audit_projection(cap, originals, registration, builds):
    audit, batch = cap.audit, cap.native["batch"]
    require(audit["status"] == "completed" and type(batch) is dict and batch["complete_domain_observed"] is True,
            "original complete independent four-image domain is required")
    request, result = batch["request"], batch["result"]
    require(same(result, audit["native_observation"]["result"])
            and originals.raw(audit["native_observation"]["result_sha256"]) == runner.encoded(result) + b"\n"
            and same(request["oracle_cases"], cap.check_sets["semantic"]), "original independent native report or oracle changed")
    require([row["id"] for row in batch["variants"]] == list(VARIANTS)
            and [row["id"] for row in result["variants"]] == list(VARIANTS), "actual domain was omitted or replaced")
    check_sets = cap.check_sets
    require(type(check_sets) is dict and set(check_sets) == set(CHECKS)
            and same(check_sets, physical.producer.check_sets(cap.public, check_sets["semantic"])),
            "original exact semantic/ABI/deployment/load/use/recovery sets required")
    for kind, cases in check_sets.items():
        expected = registration["check_sets"][kind]
        require(expected == {"sha256": judge.digest(cases), "cases": len(cases)}
                and originals.document(expected["sha256"]) == cases, "one complete independent check set differs")
    checks, events, alternatives = {}, [], []
    transitions = {(row["variant_id"], row["kind"]): row for row in cap.transitions}
    require(len(transitions) == len(cap.transitions), "original transition was duplicated")
    completed_uses = {row["result"]["request_sha256"]: row for row in cap.native["uses"]}
    require(len(completed_uses) == len(cap.native["uses"]), "original independent scalar use was reused")
    phases = [originals.document(row["receipt_sha256"]) for row in audit["costs"]["entries"]]
    for observed, raw in zip(batch["variants"], result["variants"]):
        name, image = observed["id"], builds[observed["id"]]["final"]
        require(observed["status"] in {"passed", "refused"} and observed["status"] == raw["status"]
                and same(observed["loaded_before"], observed["loaded_after"])
                and originals.document(raw["validation_sha256"]) == observed["validation"]
                and originals.document(raw["oracle_sha256"]) == observed["oracle"],
                "original finite oracle/checker/live image is incomplete")
        semantic = typed_semantic_outcome(observed["oracle"], check_sets["semantic"], request["native_deadline_ns"])
        require(semantic == observed["status"], "typed original oracle status differs")
        rows = {"semantic": check_row(registration, "semantic", semantic, image, raw["oracle_sha256"]),
            "abi": check_row(registration, "abi", "passed", image, raw["validation_sha256"]),
            "load_check": check_row(registration, "load_check", "passed", image, raw["validation_sha256"])}
        if semantic == "refused":
            require(name != "retain" and not any(key[0] == name for key in transitions)
                    and not any(block["alternative_id"] == name for block in batch["blocks"]),
                    "definite semantic refusal cannot also claim later independent work")
            rows.update({kind: check_row(registration, kind, "not_required") for kind in ("deployment", "use", "recovery")})
            checks[name] = rows
            alternatives.append({"variant_id": name, "artifact": image, "checks": rows, "transition_event_ids": [], "blocks": []})
            continue
        recovery = transitions[(name, "recovery")]
        require(recovery["status"] == "completed" and originals.document(recovery["receipt_sha256"]) == recovery["original_value"],
                "original independent recovery receipt differs")
        value = recovery["original_value"]["selected_use_after_restart"]
        use = completed_uses[value["observation"]["request_sha256"]]
        require(use["variant_id"] == name and same(use["result"], value["observation"])
                and originals.raw(value["observation_sha256"]) == runner.encoded(use["result"]) + b"\n",
                "independent recovery did not actually use the selected image")
        original_value = recovery["original_value"]["original_use_after_rollback"]
        original_use = completed_uses[original_value["observation"]["request_sha256"]]
        recovery_phase_sequence(phases, recovery["original_value"], use, original_use,
                                cap.binding["original_audit_interval"]["origin_ns"])
        rows["use"] = check_row(registration, "use", "passed", image, value["observation_sha256"])
        rows["recovery"] = check_row(registration, "recovery", "passed", image, recovery["receipt_sha256"])
        if name == "retain":
            rows["deployment"] = check_row(registration, "deployment", "not_required")
            checks[name] = rows
            continue
        deployment = transitions[(name, "deployment")]
        require(deployment["status"] == "completed" and originals.document(deployment["receipt_sha256"]) == deployment["original_value"],
                "original independent deployment receipt differs")
        rows["deployment"] = check_row(registration, "deployment", "passed", image, deployment["receipt_sha256"])
        checks[name] = rows
        transition_ids = [name + ".deployment", name + ".load_check", name + ".recovery"]
        events.append(event_row(registration, transition_ids[0], "deployment", name, image,
            deployment["start_ns"], deployment["end_ns"], deployment["receipt_sha256"]))
        # Full actual load/check/oracle interval is conservative. The selected
        # restart/rollback validation is already inside the recovery interval.
        events.append(event_row(registration, transition_ids[1], "load_check", name, image,
            raw["load_start_ns"], raw["load_end_ns"], audit["native_observation"]["result_sha256"]))
        events.append(event_row(registration, transition_ids[2], "recovery", name, image,
            recovery["start_ns"], recovery["end_ns"], recovery["receipt_sha256"]))
        blocks = [block for block in batch["blocks"] if block["alternative_id"] == name]
        require([row["index"] for row in blocks] == list(range(4)), "exact four chronological original ABBA blocks required")
        block_ids = []
        for block in blocks:
            require(len(block["calls"]) == 4, "original ABBA block lost a returned call")
            identities = []
            for position, call in enumerate(block["calls"]):
                actual = call["event"]
                variant = "retain" if position in (0, 3) else name
                identity = name + ".block." + str(block["index"]) + ".call." + str(position)
                require(actual["id"] == identity and actual["variant_id"] == variant
                        and actual["final_sha256"] == builds[variant]["final"]["sha256"]
                        and actual["status"] == "passed" and call["semantic_outcome"] == "passed"
                        and call["partial_or_late_receipt_preserved"] is False,
                        "actual ABBA order, image or completed output differs")
                key = judge.digest(actual)
                require(originals.document(key) == actual, "complete original mapped ABBA event is absent")
                physical.workload_receipt(actual, request["workload_cases"], request["repetitions"],
                    first_ns=actual["start_ns"], deadline_ns=request["native_deadline_ns"], complete_required=True)
                events.append(event_row(registration, identity, "workload", variant, builds[variant]["final"],
                    actual["start_ns"], actual["end_ns"], key))
                identities.append(identity)
            block_ids.append(identities)
        alternatives.append({"variant_id": name, "artifact": image, "checks": rows,
                             "transition_event_ids": transition_ids, "blocks": block_ids})
    ordered = sorted(events, key=lambda row: (row["start_ns"], row["end_ns"], row["id"]))
    require(all(left["end_ns"] <= right["start_ns"] for left, right in zip(ordered, ordered[1:])),
            "original three transition types and ABBA intervals overlap or double-count nested recovery")
    original_runner = runner.strict_json(originals.reference(cap.binding["original_audit_runner"]))
    snapshots = original_runner["originals"]
    def original(name):
        ref = {key: snapshots[name][key] for key in REFERENCE}
        return runner.strict_json(originals.reference(ref))
    owner, child = original("owner.json"), original("CHILD-RESULT.json")
    work, end = owner_endpoints(owner, cap.binding["original_audit_interval"], child)
    return {"status": "completed", "clock": deepcopy(registration["clock"]),
        "start_ns": cap.binding["original_audit_interval"]["origin_ns"], "work_end_ns": work, "end_ns": end,
        "deadline_ns": cap.binding["original_audit_interval"]["deadline_ns"],
        "wire_calls": audit["original_mcp_wire_calls"], "cleanup_complete": True,
        "baseline": {"artifact": builds["retain"]["final"], "checks": checks["retain"]},
        "alternatives": alternatives, "cost_events": events,
        "receipt_sha256": cap.binding["original_audit_runner"]["sha256"]}, checks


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
    builds = {name: physical.submissions._build(key, originals, capability.public)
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
