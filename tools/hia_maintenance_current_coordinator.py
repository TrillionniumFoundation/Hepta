"""Coordinate the explicit current forty-cell public learner profile.

This module selects only the current plan, CLI and physical cost capabilities.
It reuses complete source-pinned historical lock/state/observation primitives;
it neither rewrites their globals nor manufactures a historical capability.
The fixed original budgets, cohort and same-user host guard remain unchanged.

Opening is not parent qualification. Each original current runner still performs
its actual F/D/R admission before model/native work. No private input or model is
opened here, no lost live handle is reconstructed, and unknown original costs
prevent advancing. Current audit and whole-study economic gates remain separate.
"""
from __future__ import annotations

from copy import deepcopy
from hashlib import sha256
import os
from pathlib import Path
import stat
import sys
import time

from tools import hia_maintenance_coordinator as shared
from tools import hia_maintenance_caller_boundary as boundary
from tools import hia_maintenance_current_runner as runner
from tools import hia_maintenance_current_caller_costs as caller_costs
from tools import hia_maintenance_current_audit_readback as physical
from tools import hia_maintenance_current_assessment as assessment

SCHEMA = "hepta.hia.maintenance-current-public-coordinator.v1"
SELF = "tools/hia_maintenance_current_coordinator.py"
SHARED_GIT_BLOB = "8a40edb4649ef7a5baaa09deedc8c052e63901cc"
ORDERING, PROTOCOL_ORDERING = shared.ORDERING, shared.PROTOCOL_ORDERING
CoordinationUnsettled = shared.CoordinationUnsettled
require, same = shared.require, shared.same
next_original = shared.next_original
_COHORT = object()


def canonical_schedule(plan_raw, expected_plan_sha256):
    """Pure current plan projection, without dispatch or evidence authority."""
    plan = runner.validate_plan(plan_raw, expected_plan_sha256)
    groups = {}
    for row in plan["cells"]:
        require(row["id"] != "audits", "reserved original audit namespace")
        groups.setdefault((row["phase"], row["public"]["sha256"]), {})[row["arm"]] = row
    keys = sorted(groups, key=lambda key: (0 if key[0] == "calibration" else 1, key[1]))
    schedule = []
    for task_index, key in enumerate(keys):
        offset = task_index % len(runner.ARMS)
        arms = runner.ARMS[offset:] + runner.ARMS[:offset]
        for within_task_index, arm in enumerate(arms):
            row = groups[key][arm]
            schedule.append({"index": len(schedule), "task_index": task_index,
                "within_task_index": within_task_index, "cell_id": row["id"],
                "arm": arm, "phase": row["phase"], "public": deepcopy(row["public"]),
                "calibration": deepcopy(row["calibration"])})
    require(len(schedule) == 40 and len(keys) == 10, "original forty cells must remain present")
    return {"schema": SCHEMA, "plan_sha256": expected_plan_sha256, "ordering": ORDERING,
        "original_protocol_ordering": PROTOCOL_ORDERING, "cells": schedule,
        "planned_cell_denominator": 40, "planned_task_denominator": 10,
        "calibration_tasks": 2, "heldout_tasks": 8, "original_budget": deepcopy(runner.BUDGET),
        "public_task_bytes_opened": False, "private_task_bytes_opened": False,
        "dispatch_authority": False, "whole_study_qualified": False}


def source_admission(study):
    """Keep executed current modules and whole shared primitives in one freeze."""
    physical.source_admission(study)
    caller_costs._source_admission(study)
    modules = ((SELF, sys.modules[__name__]), (shared.SELF, shared),
        (assessment.SELF, assessment), (assessment.shared.SELF, assessment.shared))
    for name, module in modules:
        require(name in study.files and Path(module.__file__).resolve(strict=True) == study.root / name,
                "current coordination modules must use the complete original source freeze")
        runner.source_bytes(study.root, name, study.files[name])
    require(study.files[shared.SELF]["git_blob"] == SHARED_GIT_BLOB
            and study.files[assessment.shared.SELF]["git_blob"] == assessment.SHARED_GIT_BLOB,
            "whole shared coordination or assessment source changed without an explicit profile")
    require(same(runner.BUDGET, shared.runner.BUDGET)
            and runner.ARMS == shared.runner.ARMS and runner.TASK_COUNTS == shared.runner.TASK_COUNTS,
            "shared state projections cannot change original budgets or cohort")


def _sources(plan, files):
    study = runner.Study(plan["study"])
    source_admission(study)
    modules = ((SELF, sys.modules[__name__]), (shared.SELF, shared),
        (runner.SELF, runner), (caller_costs.BOUNDARY, boundary),
        (caller_costs.SELF, caller_costs), (physical.SELF, physical),
        (assessment.SELF, assessment))
    refs = []
    for name, module in modules:
        require(Path(module.__file__).resolve(strict=True) == study.root / name,
                "actual current coordination source path differs")
        raw, unused = runner.source_bytes(study.root, name, study.files[name])
        refs.append(files.capture(study.root / name,
            {"path": str(study.root / name), **boundary.pin(raw), "mode": study.files[name]["mode"]}))
    files.capture(plan["study"]["inventory"]["path"], plan["study"]["inventory"])
    raw, unused = runner.source_bytes(study.root, runner.PROTOCOL, study.files[runner.PROTOCOL])
    protocol = runner.strict_json(raw)
    require(protocol.get("execution", {}).get("ordering") == PROTOCOL_ORDERING,
            "original protocol ordering differs; current coordination cannot reinterpret it")
    runner.protocol_admission(study, plan, physical.parent_reader)
    return study, refs


def _normal_environment(plan, files):
    """Capture the existing normal-client observation, without replacing HOME."""
    environment, observation = runner.inherited_normal_environment(plan["provider"])
    ref = plan["provider"]["normal_environment"]
    captured = files.capture(ref["path"], ref)
    require(same(captured, observation["reference"])
            and same(files.rows[ref["path"]]["physical"], observation["physical"]),
            "normal-client environment observation changed during physical capture")
    return environment, observation


def learner_argv(executable_reference, study_root, plan_reference, cell_id):
    """Exact current CLI; no replacement arguments or historical entry point."""
    require(type(cell_id) is str and cell_id, "one original current cell required")
    return [executable_reference["path"], "-I", "-B", str(Path(study_root) / runner.SELF),
            "--plan", plan_reference["path"], "--plan-sha256", plan_reference["sha256"],
            "--cell-id", cell_id]


def _live_cost_readback(value):
    require(type(value) is physical.TaskCostReadback,
            "only an actual current task-cost capability can settle a scheduled original")
    return value


class Coordinator(shared.Coordinator):
    """Keep only source-pinned, profile-independent inherited operations.

    The inherited operations own durable event writes, identity/guard checks,
    monotonic observations of the same live caller, and abandon-without-replay.
    Current plan admission, dispatch, capability settlement and schema are
    explicit below. The historical constructor/token is never invoked.
    """
    def __init__(self, token):
        require(token is _COHORT, "use current open_coordinator; JSON cannot recreate live handles")

    @property
    def snapshot(self):
        # This original projection only reads our state and the equal immutable
        # budget. It grants no capability or historical source qualification.
        value = shared.Coordinator.snapshot.fget(self)
        value["schema"] = SCHEMA
        value["current_profile"] = deepcopy(self._plan["current_profile"])
        value["normal_environment_observation"] = deepcopy(self._normal_environment)
        value["actual_F_D_R_parent_admission_is_still_required"] = True
        return value

    def _before_dispatch(self, observer_interval):
        observer = super()._before_dispatch(observer_interval)
        environment, observation = _normal_environment(self._plan, self._files)
        require(same(environment, self._environment) and same(observation, self._normal_environment),
                "original normal-client environment or its physical observation changed")
        require(time.monotonic_ns() < observer["deadline_ns"],
                "readonly original environment admission expired")
        return observer

    def dispatch_next(self, *, observer_interval):
        """Dispatch exactly one original current CLI under its original owner."""
        with self._operation("original_current_dispatch_and_readonly_source_preflight"):
            try:
                observer = self._before_dispatch(observer_interval)
                index = self._next
                require(type(index) is int and 0 <= index < 40, "original next cell is absent")
                row = self._rows[index]
                argv = learner_argv(self._executable, self._study.root, self._plan_ref, row["cell_id"])
                episode = "cell." + str(index).zfill(2) + "." + sha256(row["cell_id"].encode()).hexdigest()[:16]
                intent = {"schema": SCHEMA, "cell": {k: row[k] for k in
                    ("index", "task_index", "within_task_index", "cell_id", "arm", "phase", "public", "calibration")},
                    "argv": argv, "cwd": str(self._study.root), "env": deepcopy(self._environment),
                    "plan": self._plan_ref, "study": self._plan["study"], "clock": self._clock,
                    "episode_id": episode, "observer": self._identity,
                    "original_budget": deepcopy(runner.BUDGET), "dispatch_attempt": 1,
                    "observed_ns": time.monotonic_ns(), "cooperative_guard": self._guard.marker_ref}
                row["intent"] = self._publish("intent", intent)
                row["state"], row["dispatch_attempts"], self._pending = "PENDING", 1, index
                require(time.monotonic_ns() < observer["deadline_ns"],
                        "readonly preflight expired before original dispatch")
                self._caller = boundary.start_original_caller(namespace=self._root / "callers",
                    episode_id=episode, argv=argv, cwd=self._study.root, env=deepcopy(self._environment),
                    plan_reference=deepcopy(self._plan_ref), source_references=deepcopy(self._sources),
                    expected_outputs=())
                require(type(self._caller) is boundary.OriginalCaller, "original launch did not return its live handle")
                row["caller_request_sha256"] = self._caller.request_sha256
                row["initial_caller_snapshot"] = self._caller.snapshot
                self._publish("started", {"index": index, "original_caller": self._caller.snapshot})
            except BaseException as error:
                self._halt(type(error).__name__ + ": " + str(error))
                self._publish("unsettled-dispatch", self.snapshot)
                raise
        return self.snapshot

    def settle_original(self, cost_readback, *, expected_request_sha256, observer_interval):
        """Advance only from actual current task and original caller capabilities."""
        cap = _live_cost_readback(cost_readback)
        with self._operation("original_current_cost_owner_and_caller_closure"):
            self._identity_check()
            require(self._halted is None and self._pending is not None and self._caller is not None,
                    "halted or lost original lifecycle cannot advance")
            index, row = self._pending, self._rows[self._pending]
            require(row["caller_request_sha256"] == expected_request_sha256
                    and type(self._terminal) is boundary.TerminalCallerMeasurement
                    and self._terminal._caller is self._caller,
                    "observe the same actual original caller terminal before closing costs")
            try:
                self._guard.check()
                self._files.check()
                binding = cap.binding
                require(same(cap.check_files(), binding) and same(binding.get("plan"), self._plan_ref)
                        and same(binding.get("study"), self._plan["study"])
                        and same(binding.get("clock"), self._clock)
                        and same(binding.get("public_task"), row["public"])
                        and binding.get("phase") == row["phase"],
                        "cost reader is not this exact original current scheduled public task")
                arm = cap.arms[row["arm"]]
                retained = {"cost_binding": binding, "original_arm": arm, "costs": cap.costs,
                            "captured_ns": time.monotonic_ns()}
                row["known_cost_evidence"].append(deepcopy(retained))
                self._cost_evidence.append(deepcopy(retained))
                require(arm.get("closed") is True, "original effects or usage are unknown; no retry or skip")
                joined = caller_costs.read_caller_cost(self._terminal, cap,
                    expected_request_sha256=expected_request_sha256, role="learner", arm=row["arm"],
                    observer_interval=observer_interval)
                require(type(joined) is caller_costs.CallerCostReadback and joined._measurement is self._terminal
                        and joined._target is cap, "closure join lost its two actual original capabilities")
                require(same(joined.check_files(), joined.binding), "actual original closure changed")
                projection = shared._closed_projection(row, self._plan_ref, self._plan["study"], self._clock,
                    expected_request_sha256, self._terminal.document, joined.document, arm)
                require(not os.path.lexists(Path(self._plan["output_root"]) / "audits"),
                        "an unscheduled same-plan audit appeared before all original learners closed")
                retained["caller_join"], retained["caller_join_costs"] = joined.document, joined.costs
                retained["costs"] = cap.costs
                row["known_cost_evidence"][-1] = deepcopy(retained)
                self._cost_evidence[-1] = deepcopy(retained)
                self._publish("closed-original", {"index": index, "projection": projection, "evidence": retained})
                row.update(projection)
                self._closed_caps.append(joined)
                self._caller, self._terminal, self._pending = None, None, None
                self._next = next_original(self._rows)
                if self._next is None:
                    self._completed = True
                    self._publish("all-original-learners-closed", self.snapshot)
                    self._guard.release_completed()
            except BaseException as error:
                self._halt(type(error).__name__ + ": " + str(error))
                self._publish("unsettled-closure", self.snapshot)
                raise
        return self.snapshot


def open_coordinator(plan_path, expected_plan_sha256, *, namespace, observer_interval):
    """Open a new current cohort; no provider, parent or native dispatch occurs."""
    started = time.monotonic_ns()
    observer = physical.observation_interval(observer_interval)
    path = runner.physical_path(str(plan_path), "original current coordination plan")
    raw, stamp = runner.read_regular(path)
    schedule = canonical_schedule(raw, expected_plan_sha256)
    plan = runner.validate_plan(raw, expected_plan_sha256)
    files = boundary._OriginalFiles()
    plan_ref = files.capture(path, {"path": str(path), **boundary.pin(raw), "mode": stat.S_IMODE(stamp[2])})
    study, sources = _sources(plan, files)
    environment, normal_environment = _normal_environment(plan, files)
    require(time.monotonic_ns() < observer["deadline_ns"], "original readonly current admission expired")
    clock, identity = shared._clock_and_process()
    require(sha256(observer["boot_id"].encode()).hexdigest() == clock["boot_sha256"], "original observer boot changed")
    executable_ref = files.capture(Path(sys.executable).resolve(strict=True))
    output = Path(plan["output_root"])
    shared._directory(output)
    require(all(not os.path.lexists(output / row["cell_id"]) for row in schedule["cells"])
            and not os.path.lexists(output / "audits"), "original output already has learner or audit attempts")
    root = runner.physical_path(str(namespace), "single-use current coordinator namespace")
    require(root.parent.resolve(strict=True) == root.parent and not os.path.lexists(root),
            "new physical namespace required; existing journals are readonly evidence")
    for fixed in (study.root, output, Path(plan["support"]["output"]),
                  *(Path(plan["parent"][key]) for key in
                    ("runtime_source", "frontend_source", "hepta_source", "campaign"))):
        require(not root.is_relative_to(fixed) and not fixed.is_relative_to(root),
                "current coordinator must not overlap any original F/D/R input or output")
    marker = {"schema": SCHEMA, "plan": plan_ref, "study": plan["study"], "clock": clock,
        "coordinator": identity, "namespace": str(root), "started_ns": started,
        "ordering": ORDERING, "scope": "cooperative current forty-learner cohort",
        "serialized_record_cannot_recreate_capability": True}
    # Share the original fixed same-user host guard. Changing a plan/profile
    # cannot evade an unresolved historical or current cohort.
    guard = shared._Guard(shared._host_guard_root(), marker)
    value = Coordinator(_COHORT)
    try:
        root.mkdir(mode=0o700)
        (root / "callers").mkdir(mode=0o700)
        value._root, value._root_physical = root, shared._directory(root)
        value._plan, value._plan_ref, value._study, value._sources = plan, plan_ref, study, sources
        value._files, value._guard, value._executable = files, guard, executable_ref
        value._environment, value._normal_environment = environment, normal_environment
        value._clock, value._identity = clock, identity
        value._rows, value._next, value._pending = shared._new_rows(schedule), 0, None
        value._caller, value._terminal, value._halted, value._completed = None, None, None, False
        value._closed_caps, value._cost_evidence, value._operations, value._events = [], [], [], 0
        value._publish("opened", {**marker, "schedule": schedule, "guard_reference": guard.marker_ref})
        files.check()
        require(time.monotonic_ns() < observer["deadline_ns"], "readonly coordination publication expired")
        ended = time.monotonic_ns()
        value._operations.append({"operation": "open_original_current_public_coordinator",
            "start_ns": started, "end_ns": ended, "wall_ns": ended - started,
            "complete": True, "allocation": "shared", "clock": deepcopy(clock), "new_learner_allowance": False})
        return value
    except BaseException:
        guard.abandon()
        raise
