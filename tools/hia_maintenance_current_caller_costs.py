"""Read-only actual caller costs for closed current-profile learners.

This adapter accepts the real current four-submission capability and an actual
live direct-child terminal measurement. It shares unchanged measurement and
cross-receipt relations, with explicit current plan, CLI and source admission.
It starts no process and grants no private-audit or complete economic result.

Only settled learner callers are supported here. Unknown learner prefixes,
audit/publisher terminals, preparation and downstream assessment costs remain
explicit obligations; a missing cost is never replaced by zero or discarded.
"""
from __future__ import annotations

from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import sys
import time

from tools import hia_maintenance_caller_costs as shared
from tools import hia_maintenance_caller_boundary as boundary
from tools import hia_maintenance_current_runner as runner
from tools import hia_maintenance_current_submissions as submissions

SCHEMA = "hepta.hia.maintenance-current-caller-cost-readback.v1"
SELF = "tools/hia_maintenance_current_caller_costs.py"
BOUNDARY = "tools/hia_maintenance_caller_boundary.py"
SHARED_GIT_BLOBS = {
    "tools/hia_maintenance_caller_costs.py": "65ed70ad09b80aec4d98b817376113199c57e685",
    BOUNDARY: "30c2ae6e2876fbe380d76c2f9cf51c695a2c6ba3",
}
_JOINED = object()
require, same, integer = shared.require, shared.same, shared.integer
CallerCostUnsettled = shared.CallerCostUnsettled


def reference(value):
    """Original streams may be empty; their exact physical identity is required."""
    require(type(value) is dict and shared.REFERENCE <= set(value), "complete original file reference required")
    result = {key: value[key] for key in shared.REFERENCE}
    runner.physical_path(result["path"], "original current cost input")
    require(type(result["bytes"]) is int and 0 <= result["bytes"] <= 512 << 20
            and type(result["mode"]) is int and result["mode"] in {0o400, 0o500, 0o600, 0o644, 0o700, 0o755},
            "bounded complete original file extent and mode")
    runner.digest(result["sha256"], "complete original cost file")
    return result


class _Read(shared._Read):
    def raw(self, capability, value):
        self.before()
        ref = reference(value)
        raw = capability.ref_bytes(ref)
        require(type(raw) is bytes and len(raw) == ref["bytes"] and sha256(raw).hexdigest() == ref["sha256"],
                "actual complete original bytes differ")
        self.before()
        old = self.inventory.get(ref["path"])
        require(old is None or same(old, ref), "same original path has conflicting references")
        self.inventory[ref["path"]] = ref
        return raw


def _target_capability(value):
    require(type(value) is submissions.ClosedSubmissionSet,
            "actual current four-submission capability required for settled learner costs")
    return value


def command_projection(request, *, arm, cell_id, plan_reference, study_root):
    """Recognize the exact existing current learner CLI; never execute argv."""
    require(arm in runner.ARMS and type(cell_id) is str, "original current learner arm and cell required")
    path = str(Path(study_root) / runner.SELF)
    argv = request.get("argv")
    require(type(argv) is list and all(type(part) is str for part in argv), "complete original argv")
    prefixes = ([request["executable"]["path"], "-I", "-B", path],
                [request["executable"]["path"], "-I", "-S", "-B", path])
    chosen = next((prefix for prefix in prefixes if argv[:len(prefix)] == prefix), None)
    require(chosen is not None and request.get("cwd") == study_root,
            "caller is not the actual frozen current isolated CLI source")
    arguments = argv[len(chosen):]
    require(len(arguments) % 2 == 0, "complete original named CLI arguments")
    pairs = list(zip(arguments[::2], arguments[1::2]))
    values = dict(pairs)
    expected = {"--plan": plan_reference["path"], "--plan-sha256": plan_reference["sha256"],
                "--cell-id": cell_id}
    require(len(values) == len(pairs) and values == expected,
            "original current caller changed plan, cell, arguments or budget")
    return runner.SELF


def _source_admission(study):
    submissions._source_admission(study)
    for module, name in ((sys.modules[__name__], SELF), (shared, shared.SELF), (boundary, BOUNDARY)):
        require(name in study.files and Path(module.__file__).resolve(strict=True) == study.root/name,
                "current caller cost reader must use its frozen complete study source")
        runner.source_bytes(study.root, name, study.files[name])
        if name in SHARED_GIT_BLOBS:
            require(study.files[name]["git_blob"] == SHARED_GIT_BLOBS[name],
                    "original caller primitives changed without an explicit current profile")


def source_join(request, plan, study, read):
    _source_admission(study)
    require(request["implementation"]["path"] == str(study.root / BOUNDARY),
            "actual measurement primitive source path differs")
    sources = [request["implementation"], *request["source_references"]]
    paths = set()
    for ref in sources:
        read.before()
        path = Path(ref["path"])
        require(path.is_absolute() and path.is_relative_to(study.root),
                "caller source is outside the frozen current study")
        name = path.relative_to(study.root).as_posix()
        require(name in study.files, "caller source is outside the complete current inventory")
        row = study.files[name]
        require(all(ref[key] == row[key] for key in ("bytes", "sha256", "mode")),
                "complete current caller source pin differs")
        runner.source_bytes(study.root, name, row)
        paths.add(name)
    require(runner.SELF in paths, "current CLI source was not captured before the original spawn")
    read.before()
    return {"study": deepcopy(plan["study"]),
            "join_source_sha256": study.files[SELF]["sha256"],
            "primitive_source_sha256": study.files[BOUNDARY]["sha256"],
            "original_caller_source_references": deepcopy(sources)}


def target_projection(cap, read, arm):
    """Read only already-captured launch and original complete owner bytes."""
    _target_capability(cap)
    require(arm in runner.ARMS, "fixed current learner arm required")
    original = cap.arms[arm]
    owner = shared._owner(read, cap, original["result"]["owner_request"],
                          original["result"]["owner_receipt"], original["owner"])
    launch_ref = original["launch_reference"]
    launch = read.document(cap, launch_ref, canonical=True)
    require(launch["schema"] == runner.SCHEMA and launch["cell_id"] == original["cell_id"]
            and launch["arm"] == arm and launch["phase"] == cap.phase,
            "original current caller selected another source, learner or cohort")
    return {"role": "learner", "arm": arm, "cell_id": original["cell_id"],
            "launcher": launch["launcher"], "launch": launch, "launch_reference": launch_ref,
            "creation_ns": launch["created_ns"], "owner": owner,
            "original_owner_request_sha256": owner["request_sha256"], "reported_endpoint_ns": None,
            "resolved_obligation": original["cell_id"] + ":original_outer_caller_final_serialization_and_terminal_endpoint",
            "missing_obligations": []}


class CallerCostReadback:
    """Live current cost-only join, without private or economic authority."""
    def __init__(self, token, measurement, target, request_sha256, arm, observer):
        require(token is _JOINED and type(measurement) is boundary.TerminalCallerMeasurement,
                "actual original caller terminal measurement required")
        self._measurement, self._target = measurement, _target_capability(target)
        self._request_sha256, self._arm = request_sha256, arm
        self._observer = deepcopy(observer)
        self._operations, self._broken, self._binding, self._document = [], False, None, None

    @property
    def binding(self):
        return deepcopy(self._binding)

    @property
    def document(self):
        return deepcopy(self._document)

    @property
    def costs(self):
        return {"caller_measurement_observation": self._measurement.observation_costs,
                "caller_join_observation": {"operations": deepcopy(self._operations),
                    "declared_interval": deepcopy(self._observer), "declared_origin_is_not_cost": True,
                    "new_business_work": False, "original_business_allowance_renewed": False},
                "all_four_original_learner_costs": self._target.costs,
                "final_serialization_and_external_caller_terminal_tail_missing": True,
                "complete_economic_wall_ns": None}

    def check_files(self):
        require(not self._broken, "current caller cost join is already unsettled")
        started, complete = time.monotonic_ns(), False
        try:
            binding, document = self._read()
            require(self._binding is None or same(binding, self._binding), "original current caller join identity changed")
            require(self._document is None or same(document, self._document), "original current caller evidence changed")
            self._binding, self._document = binding, document
            complete = True
            return self.binding
        except BaseException:
            self._broken = True
            raise
        finally:
            ended = time.monotonic_ns()
            self._operations.append({"operation": "complete_current_caller_cost_join", "start_ns": started,
                "end_ns": ended, "wall_ns": ended-started, "complete": complete})

    def _read(self):
        read = _Read(self._observer)
        read.before()
        target_binding = self._target.binding
        require(target_binding["audit_deadline_ns"] == self._observer["deadline_ns"],
                "current cost join cannot renew the original submission observation deadline")
        require(same(self._target.check_files(), target_binding), "actual current submissions changed")
        terminal = boundary.reread_terminal(self._measurement, expected_request_sha256=self._request_sha256)
        original = self._measurement.binding
        request = read.document(self._measurement, original["request"], canonical=True)
        launch = read.document(self._measurement, original["launch"], canonical=True)
        require(same(read.document(self._measurement, original["terminal"], canonical=True), terminal),
                "terminal bytes differ from the actual live caller measurement")
        observed = shared.measurement_projection(original, request, launch, terminal,
            expected_request_sha256=self._request_sha256)
        require(same(original["plan_reference"], target_binding["plan"]),
                "caller and current submission original plan references differ")
        plan_raw = read.raw(self._measurement, original["plan_reference"])
        require(read.raw(self._target, target_binding["plan"]) == plan_raw,
                "complete original current plan bytes differ")
        plan = runner.validate_plan(plan_raw, target_binding["plan"]["sha256"])
        require(same(plan["study"], target_binding["study"]), "current source inventory differs from original plan")
        study = runner.Study(plan["study"])
        _source_admission(study)
        profile = runner.protocol_admission(study, plan, submissions.parent_reader)
        require(same(profile, target_binding["current_profile"]), "original frozen current profile differs")
        target = target_projection(self._target, read, self._arm)
        clock = boundary._clock()
        require(clock["boot_sha256"] == sha256(target_binding["timing_boot_id"].encode()).hexdigest(),
                "current learner and actual caller use different original boots")
        relation = shared.join_projection(observed, target, clock=clock,
            plan_reference=target_binding["plan"], study=plan["study"])
        command_projection(request, arm=self._arm, cell_id=target["cell_id"],
            plan_reference=target_binding["plan"], study_root=str(study.root))
        for ref in [request["implementation"], request["executable"], *request["source_references"],
                    *terminal["raw_streams"].values()]:
            read.raw(self._measurement, ref)
        for row in terminal["declared_outputs"]:
            require(type(row["present"]) is bool, "actual declared-output state")
            if row["present"]:
                read.raw(self._measurement, row["reference"])
        sources = source_join(request, plan, study, read)
        require(observed["clock"]["boot_sha256"] == sha256(self._observer["boot_id"].encode()).hexdigest(),
                "read-only current join and original caller boot differ")
        read.before(); study.check()
        require(same(self._measurement.check_files(), original)
                and same(self._target.check_files(), target_binding),
                "current caller or original submission files changed during the cost join")
        read.before()
        binding = {"schema": SCHEMA, "plan": target_binding["plan"], "task_id": target_binding["task_id"],
            "public_sha256": target_binding["public_task"]["sha256"], "cohort": target_binding["phase"],
            "clock": clock, "role": "learner", "arm": self._arm, "cell_id": target["cell_id"],
            "measurement_request": original["request"], "measurement_terminal": original["terminal"],
            "original_launch_reference": reference(target["launch_reference"]),
            "original_owner_request_sha256": target["original_owner_request_sha256"],
            "source": sources, "original_target_binding": target_binding}
        missing = [name for name in terminal["missing_obligations"]
                   if name != "original_descendant_owner_ECHILD_chain"
                   or not relation["original_descendant_owner_closed"]]
        document = {"schema": SCHEMA, "binding": binding, "measurement": observed, "relation": relation,
            "original_measurement_document": terminal, "original_measurement_request": request,
            "original_measurement_launch": launch, "original_target": target,
            "complete_byte_inventory": [read.inventory[key] for key in sorted(read.inventory)],
            "all_four_original_learner_costs": self._target.costs,
            "original_caller_terminal_observed": True, "caller_final_serialization_closed": True,
            "resolved_original_obligation": target["resolved_obligation"],
            "missing_obligations": missing + ["current_unknown_learner_prefix_costs",
                "current_audit_and_publisher_original_terminal_costs",
                "shared_preparation_original_clock_intervals_and_receipt_cost_reconciliation",
                "original_readonly_assessment_caller_identity_and_terminal_coverage",
                "whole_study_original_coverage_inventory", "join_final_serialization_and_caller_terminal_tail"],
            "private_judge_authority_granted": False, "complete_economic_cost_authenticated": False,
            "economic_status": "UNSETTLED", "complete_economic_wall_ns": None}
        return binding, document


def read_caller_cost(measurement, target, *, expected_request_sha256, arm, observer_interval):
    require(type(measurement) is boundary.TerminalCallerMeasurement,
            "serialized endpoint is not an actual caller terminal capability")
    _target_capability(target)
    require(arm in runner.ARMS, "fixed original current learner arm required")
    shared.judge.hexadecimal(expected_request_sha256, "original caller request")
    observer = shared.physical.observation_interval(observer_interval)
    value = CallerCostReadback(_JOINED, measurement, target, expected_request_sha256, arm, observer)
    value.check_files()
    return value
