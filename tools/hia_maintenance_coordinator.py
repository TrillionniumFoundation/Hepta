"""Coordinate one frozen forty-cell public learner cohort.

This module never creates tasks or private inputs and never changes a learner's
180+3 owner, three turns, 32768 inclusive tokens or cumulative native budget.
Dispatch is opt-in through an actual Coordinator object and invokes only the
existing source-frozen runner CLI. The supplied plan still needs the runner's
real parent admission; opening a coordinator grants no parent qualification.

One original direct child may be pending. Advancing also requires the separate
actual cost reader and caller-cost join to close its owner/ECHILD, effects and
usage. JSON, /proc absence and a deadline are not terminal authority. A lost
coordinator/handle is not reconstructed from its journal and is never replayed.

The cooperative same-user host guard excludes other coordinators using this
module. It cannot attest that unrelated host processes are idle. Audits are
deferred until all forty learners close; independent private gates still apply.
"""
from __future__ import annotations

from contextlib import contextmanager
from copy import deepcopy
from hashlib import sha256
import fcntl
import os
from pathlib import Path
import stat
import sys
import time

from tools import hia_maintenance_runner as runner
from tools import hia_maintenance_caller_boundary as boundary
from tools import hia_maintenance_caller_costs as caller_costs
from tools import hia_maintenance_audit_readback as physical

SCHEMA = "hepta.hia.maintenance-public-coordinator.v1"
SELF = "tools/hia_maintenance_coordinator.py"
ORDERING = ("calibration before heldout; within each phase lexicographic complete "
            "public-document SHA256; arms rotate left by global task index 0..9")
PROTOCOL_ORDERING = ("Canonical task order, arms rotate by task index; one "
                    "native/performance cell at a time on the timing host.")
_COHORT = object()
_CLOSED = frozenset(("CLOSED_COMPLETED", "CLOSED_FAILED"))
_STATES = _CLOSED | {"NOT_DISPATCHED", "PENDING", "TERMINAL_UNJOINED", "UNKNOWN"}
MAX_EVENTS = 4096


class CoordinationUnsettled(ValueError):
    pass


def require(ok, message):
    if not ok:
        raise CoordinationUnsettled("E_HIA_MAINTENANCE_COORDINATOR: " + message)


def same(left, right):
    return boundary.encoded(left) == boundary.encoded(right)


def canonical_schedule(plan_raw, expected_plan_sha256):
    """Pure original-plan projection. This is neither permission nor a result."""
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


def _new_rows(schedule):
    return [{**deepcopy(row), "state": "NOT_DISPATCHED", "dispatch_attempts": 0,
        "caller_request_sha256": None, "original_owner_request_sha256": None,
        "original_status": None, "known_cost_evidence": [], "missing_obligations": [],
        "retained_in_original_denominator": True, "correctness": "UNSETTLED"}
        for row in schedule["cells"]]


def next_original(rows):
    """Pure state validation; pending/unknown rows cannot be skipped or replaced."""
    require(type(rows) is list and len(rows) == 40, "fixed original denominator")
    seen, next_index = set(), None
    for index, row in enumerate(rows):
        require(type(row) is dict and row.get("index") == index
                and type(row.get("cell_id")) is str and row["cell_id"] not in seen
                and row.get("state") in _STATES, "complete unique original state sequence")
        seen.add(row["cell_id"])
        attempts = row.get("dispatch_attempts")
        require(type(attempts) is int and attempts in (0, 1), "one original dispatch only")
        require((attempts == 0) is (row["state"] == "NOT_DISPATCHED"),
                "a dispatched original cannot become unattempted")
        if row["state"] not in _CLOSED and next_index is None:
            next_index = index
        if next_index is not None and index > next_index:
            require(row["state"] == "NOT_DISPATCHED", "original schedule was skipped")
    if next_index is None:
        return None
    require(rows[next_index]["state"] == "NOT_DISPATCHED",
            "original pending, unknown or unjoined caller forbids another dispatch")
    return next_index


def _clock_and_process():
    return boundary._clock(), boundary._proc_identity(os.getpid())


def _directory(path):
    path = Path(path)
    require(path.is_absolute() and path.resolve(strict=True) == path, "physical directory required")
    info = path.lstat()
    require(stat.S_ISDIR(info.st_mode) and info.st_uid == os.geteuid()
            and stat.S_IMODE(info.st_mode) == 0o700, "private owned coordination directory required")
    return [info.st_dev, info.st_ino, info.st_mode, info.st_uid, info.st_gid]


def _sync_directory(path):
    descriptor = os.open(path, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC)
    try:
        os.fsync(descriptor)
    finally:
        os.close(descriptor)


class _Guard:
    """A cooperative lock plus a durable fail-sticky marker, not host isolation."""
    def __init__(self, root, marker):
        self.root = Path(root)
        self.fd, self.marker_ref, self.marker_physical = None, None, None
        try:
            self.root.mkdir(mode=0o700)
        except FileExistsError:
            pass
        self.directory = _directory(self.root)
        path = self.root / "LOCK"
        descriptor = os.open(path, os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW | os.O_CLOEXEC, 0o600)
        try:
            info = os.fstat(descriptor)
            require(stat.S_ISREG(info.st_mode) and info.st_nlink == 1 and info.st_uid == os.geteuid()
                    and stat.S_IMODE(info.st_mode) == 0o600 and info.st_size == 0
                    and boundary.stamp(info) == boundary.stamp(path.lstat()), "original cooperative lock changed")
            fcntl.flock(descriptor, fcntl.LOCK_EX | fcntl.LOCK_NB)
            require(not os.path.lexists(self.root / "ACTIVE.json"),
                    "a previous original cohort remains unresolved; no replacement coordinator")
            self.lock_physical = boundary.stamp(info)
            self.marker_raw = boundary.encoded(marker)
            self.marker_physical = boundary._create(self.root / "ACTIVE.json", self.marker_raw)
            self.marker_ref = boundary.reference(self.root / "ACTIVE.json")
            require(self.marker_ref == {"path": str(self.root / "ACTIVE.json"),
                    **boundary.pin(self.marker_raw), "mode": 0o600}
                    and boundary.read_regular(self.root / "ACTIVE.json") ==
                        (self.marker_raw, self.marker_physical), "authored active marker changed")
            _sync_directory(self.root)
            self.fd = descriptor
        except BaseException:
            os.close(descriptor)
            raise

    def check(self):
        require(self.fd is not None and _directory(self.root) == self.directory
                and boundary.stamp(os.fstat(self.fd)) == self.lock_physical
                == boundary.stamp((self.root / "LOCK").lstat()), "original cooperative guard was lost")
        require(boundary.read_regular(self.root / "ACTIVE.json") ==
                (self.marker_raw, self.marker_physical), "original active cohort marker changed")

    def release_completed(self):
        """Only Coordinator calls this after all actual original closure gates."""
        self.check()
        os.unlink(self.root / "ACTIVE.json")
        _sync_directory(self.root)
        fcntl.flock(self.fd, fcntl.LOCK_UN)
        os.close(self.fd)
        self.fd = None

    def abandon(self):
        """Release the OS descriptor but retain the unresolved durable marker."""
        if self.fd is not None:
            os.close(self.fd)
            self.fd = None


def _host_guard_root():
    # Fixed for this local uid; callers cannot evade it by supplying another plan.
    # Other uids, native services and manual CLI calls remain outside this guard.
    return Path("/tmp") / ("hia-maintenance-coordinator-" + str(os.geteuid()))


def _sources(plan, files):
    study = runner.Study(plan["study"])
    modules = ((SELF, sys.modules[__name__]),
        (runner.SELF, runner), ("tools/hia_maintenance_caller_boundary.py", boundary),
        (caller_costs.SELF, caller_costs), (physical.SELF, physical),
        ("tools/hia_maintenance_assessment.py", caller_costs.assessment))
    refs = []
    for name, module in modules:
        require(name in study.files and Path(module.__file__).resolve(strict=True) == study.root / name,
                "coordinator and actual capability modules must use the complete original source freeze")
        raw, unused = runner.source_bytes(study.root, name, study.files[name])
        refs.append(files.capture(study.root / name,
            {"path": str(study.root / name), **boundary.pin(raw), "mode": study.files[name]["mode"]}))
    files.capture(plan["study"]["inventory"]["path"], plan["study"]["inventory"])
    raw, unused = runner.source_bytes(study.root, runner.PROTOCOL, study.files[runner.PROTOCOL])
    protocol = runner.strict_json(raw)
    require(protocol.get("execution", {}).get("ordering") == PROTOCOL_ORDERING,
            "original protocol ordering differs; this coordinator cannot silently reinterpret it")
    runner.protocol_admission(study, plan, physical.parent_reader)
    return study, refs


def _closed_projection(row, plan_reference, study, clock, caller_request_sha256,
                       terminal, joined, original_arm):
    """Pure consistency checks after live capabilities have been physically read.

    Supplying dictionaries to this helper grants no dispatch or evidence
    authentication. Coordinator.settle_original performs the exact-type gates.
    """
    binding = joined["binding"]
    require(binding.get("role") == "learner" and binding.get("arm") == row["arm"]
            and binding.get("cell_id") == row["cell_id"]
            and binding.get("cohort") == row["phase"]
            and binding.get("public_sha256") == row["public"]["sha256"]
            and same(binding.get("plan"), plan_reference)
            and same(binding.get("clock"), clock)
            and same(binding.get("source", {}).get("study"), study),
            "actual closure belongs to another original cell, source, plan or clock")
    require(binding.get("measurement_request", {}).get("sha256") == caller_request_sha256
            and terminal.get("request_sha256") == caller_request_sha256
            and same(joined.get("original_measurement_document"), terminal),
            "actual same-id terminal differs from the caller-cost join")
    require(joined.get("original_caller_terminal_observed") is True
            and joined.get("caller_final_serialization_closed") is True
            and joined.get("relation", {}).get("original_descendant_owner_closed") is True,
            "a direct-child terminal is not complete original owner/ECHILD/effects closure")
    require(original_arm.get("closed") is True and original_arm.get("model_usage_complete") is True
            and original_arm.get("cell_id") == row["cell_id"]
            and original_arm.get("arm") == row["arm"] and original_arm.get("phase") == row["phase"]
            and original_arm.get("original_request_sha256") == binding.get("original_owner_request_sha256"),
            "actual immutable arm and original owner request are not closed")
    original = original_arm["original"]
    status = original.get("status")
    require(status in {"completed", "failed"} and original.get("cell", {}).get("status") == status
            and original["cell"].get("native_outcomes_complete") is True
            and original["cell"].get("original_pending_mcp_request") is None
            and original["cell"].get("costs", {}).get("model_usage_complete") is True
            and original["cell"]["costs"].get("pending_phase") is None,
            "failed or unknown native effects/usage cannot be relabelled as terminal")
    code = terminal.get("waitpid", {}).get("returncode")
    require(type(code) is int and code == (0 if status == "completed" else 2),
            "actual original runner CLI exit disagrees with its original result")
    interval = terminal["interval"]
    require(type(interval.get("start_ns")) is type(interval.get("end_ns")) is int
            and 0 <= interval["start_ns"] <= interval["end_ns"], "actual caller interval required")
    return {"state": "CLOSED_COMPLETED" if status == "completed" else "CLOSED_FAILED",
        "original_status": status, "original_owner_request_sha256": original_arm["original_request_sha256"],
        "caller_interval": deepcopy(interval), "caller_cost_binding": deepcopy(binding),
        "scope": "one original learner caller and its independently closed owner",
        "cell_budget_extended": False, "private_or_judge_authority_granted": False}


def _live_cost_readback(value):
    require(type(value) is physical.TaskCostReadback,
            "serialized rows, private audit capabilities or booleans cannot settle a scheduled original")
    return value


class Coordinator:
    def __init__(self, token):
        require(token is _COHORT, "use open_coordinator; a serialized journal cannot recreate live handles")

    @property
    def snapshot(self):
        pending = None if self._caller is None else self._caller.snapshot
        return {"schema": SCHEMA, "plan": deepcopy(self._plan_ref), "study": deepcopy(self._plan["study"]),
            "clock": deepcopy(self._clock), "coordinator": deepcopy(self._identity),
            "namespace": str(self._root), "source_references": deepcopy(self._sources),
            "ordering": ORDERING, "original_protocol_ordering": PROTOCOL_ORDERING,
            "planned_cell_denominator": 40, "planned_task_denominator": 10,
            "cells": deepcopy(self._rows), "next_index": self._next,
            "pending_original_caller": pending, "halted_reason": deepcopy(self._halted),
            "all_planned_learners_closed": self._completed,
            "observed_costs": {"coordinator_operations": deepcopy(self._operations),
                "caller_and_cost_readbacks": deepcopy(self._cost_evidence),
                "nested_spans_must_be_unioned_not_added": True,
                "coordinator_final_serialization_and_external_terminal_wall_ns": None},
            "original_budget": deepcopy(runner.BUDGET), "additional_model_turns_granted": 0,
            "unknown_costs_changed_to_zero": False, "automatic_retry": False,
            "serialized_journal_is_authority": False, "parent_qualification_granted": False,
            "private_inputs_opened": False, "audits_scheduled_by_this_module": 0,
            "cooperative_same_user_guard_only": True, "unrelated_host_concurrency_excluded": False,
            "audit_and_observer_costs_are_outside_learner_budget_but_remain_in_study_cost": True,
            "missing_obligations": ["actual_all_forty_original_learner_closures",
                "all_original_audits_and_private_gate_evidence",
                "unrelated_native_or_performance_work_exclusion",
                "shared_preparation_and_postrun_cost_coverage",
                "coordinator_final_serialization_and_original_external_terminal"],
            "task_labels": "UNSETTLED", "economic_status": "UNSETTLED",
            "complete_economic_wall_ns": None, "whole_study_qualified": False}

    @contextmanager
    def _operation(self, name):
        started, complete = time.monotonic_ns(), False
        try:
            yield
            complete = True
        finally:
            ended = time.monotonic_ns()
            self._operations.append({"operation": name, "start_ns": started, "end_ns": ended,
                "wall_ns": ended - started, "complete": complete, "allocation": "shared",
                "clock": deepcopy(self._clock), "new_learner_allowance": False})

    def _publish(self, name, value):
        require(self._events < MAX_EVENTS, "original coordinator evidence bound exhausted")
        self._events += 1
        path = self._root / ("event." + str(self._events).zfill(4) + "." + name + ".json")
        ref = boundary._create_captured(self._files, path, boundary.encoded(value))
        _sync_directory(self._root)
        return ref

    def _halt(self, reason):
        if self._halted is None:
            self._halted = {"reason": str(reason)[:2048], "observed_ns": time.monotonic_ns(),
                "same_original_readonly_observation_still_allowed": True}
        if self._pending is not None:
            row = self._rows[self._pending]
            row["state"] = "UNKNOWN"
            if self._halted["reason"] not in row["missing_obligations"]:
                row["missing_obligations"].append(self._halted["reason"])

    def _identity_check(self):
        clock, identity = _clock_and_process()
        require(same(clock, self._clock) and same(identity, self._identity),
                "coordinator cannot be handed off to another process, host or boot")
        require(_directory(self._root) == self._root_physical, "original coordinator namespace changed")

    def _before_dispatch(self, observer_interval):
        observer = physical.observation_interval(observer_interval)
        self._identity_check()
        require(sha256(observer["boot_id"].encode()).hexdigest() == self._clock["boot_sha256"],
                "read-only preflight changed the original boot")
        require(self._halted is None and not self._completed and self._pending is None,
                "unknown, pending or completed cohort cannot dispatch")
        self._guard.check()
        self._files.check()
        self._study.check()
        require(time.monotonic_ns() < observer["deadline_ns"], "read-only source admission expired")
        require(not os.path.lexists(Path(self._plan["output_root"]) / "audits"),
                "this learner cohort defers all same-plan audits until its forty closures")
        for row in self._rows:
            if row["state"] == "NOT_DISPATCHED":
                require(not os.path.lexists(Path(self._plan["output_root"]) / row["cell_id"]),
                        "another dispatcher already consumed an original planned cell namespace")
        require(next_original(self._rows) == self._next, "original scheduling cursor changed")
        return observer

    def dispatch_next(self, *, observer_interval):
        """Start exactly one original existing CLI, never a replacement or private audit."""
        with self._operation("original_dispatch_and_readonly_source_preflight"):
            try:
                observer = self._before_dispatch(observer_interval)
                index = self._next
                require(type(index) is int and 0 <= index < 40, "original next cell is absent")
                row = self._rows[index]
                argv = [self._executable["path"], "-I", "-B",
                    str(self._study.root / runner.SELF), "--plan", self._plan_ref["path"],
                    "--plan-sha256", self._plan_ref["sha256"], "--cell-id", row["cell_id"]]
                episode = "cell." + str(index).zfill(2) + "." + sha256(row["cell_id"].encode()).hexdigest()[:16]
                intent = {"schema": SCHEMA, "cell": {k: row[k] for k in
                    ("index", "task_index", "within_task_index", "cell_id", "arm", "phase", "public", "calibration")},
                    "argv": argv, "cwd": str(self._study.root), "env": deepcopy(runner.ENVIRONMENT),
                    "plan": self._plan_ref, "study": self._plan["study"], "clock": self._clock,
                    "episode_id": episode, "observer": self._identity,
                    "original_budget": deepcopy(runner.BUDGET), "dispatch_attempt": 1,
                    "observed_ns": time.monotonic_ns(), "cooperative_guard": self._guard.marker_ref}
                row["intent"] = self._publish("intent", intent)
                row["state"], row["dispatch_attempts"], self._pending = "PENDING", 1, index
                require(time.monotonic_ns() < observer["deadline_ns"], "readonly preflight expired before original dispatch")
                self._caller = boundary.start_original_caller(namespace=self._root / "callers", episode_id=episode,
                    argv=argv, cwd=self._study.root, env=deepcopy(runner.ENVIRONMENT),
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

    def observe_original(self, *, expected_request_sha256, wait_ns=0):
        """Drain/observe only the original live handle; observation never replays it."""
        with self._operation("same_id_original_caller_observation"):
            self._identity_check()
            require(self._caller is not None and self._pending is not None,
                    "no live original handle; serialized journals cannot resume or spawn")
            require(self._rows[self._pending]["caller_request_sha256"] == expected_request_sha256,
                    "observation selected another original request")
            try:
                actual = boundary.observe_original_caller(self._caller,
                    expected_request_sha256=expected_request_sha256, wait_ns=wait_ns)
                if type(actual) is boundary.TerminalCallerMeasurement:
                    require(actual._caller is self._caller, "terminal capability came from another original lifecycle")
                    self._terminal = actual
                    if self._halted is None:
                        self._rows[self._pending]["state"] = "TERMINAL_UNJOINED"
                    observed = {"actual_direct_caller_terminal": actual.document,
                                "observation_costs": actual.observation_costs}
                else:
                    require(type(actual) is dict, "original observation result is malformed")
                    observed = {"non_authoritative_original_snapshot": deepcopy(actual)}
                    if actual.get("errors"):
                        self._halt("original caller measurement remains unsettled")
                self._publish("observation", {"index": self._pending, **observed})
            except BaseException as error:
                self._halt(type(error).__name__ + ": " + str(error))
                self._publish("unsettled-observation", self.snapshot)
                raise
        return self.snapshot

    def settle_original(self, cost_readback, *, expected_request_sha256, observer_interval):
        """Advance only after real terminal/cost capabilities close this exact owner."""
        cap = _live_cost_readback(cost_readback)
        with self._operation("original_cost_owner_and_caller_closure"):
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
                        "cost reader is not this exact original scheduled public task")
                arm = cap.arms[row["arm"]]
                retained = {"cost_binding": binding, "original_arm": arm, "costs": cap.costs,
                            "captured_ns": time.monotonic_ns()}
                row["known_cost_evidence"].append(deepcopy(retained))
                self._cost_evidence.append(deepcopy(retained))
                require(arm.get("closed") is True, "original effects or usage are unknown; stop without retry or skip")
                joined = caller_costs.read_caller_cost(self._terminal, cap,
                    expected_request_sha256=expected_request_sha256, role="learner", arm=row["arm"],
                    observer_interval=observer_interval)
                require(type(joined) is caller_costs.CallerCostReadback and joined._measurement is self._terminal
                        and joined._target is cap, "closure join did not retain the actual two original capabilities")
                require(same(joined.check_files(), joined.binding), "actual original closure changed")
                projection = _closed_projection(row, self._plan_ref, self._plan["study"], self._clock,
                    expected_request_sha256, self._terminal.document, joined.document, arm)
                require(not os.path.lexists(Path(self._plan["output_root"]) / "audits"),
                        "an unscheduled same-plan audit appeared before all original learners closed")
                retained["caller_join"] = joined.document
                retained["caller_join_costs"] = joined.costs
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

    def abandon(self):
        """Stop future dispatch; keep its durable marker and all original forty rows."""
        with self._operation("abandon_without_replacement"):
            self._identity_check()
            self._halt("original coordinator stopped; live handles cannot be recreated from JSON")
            self._publish("abandoned", self.snapshot)
            self._guard.abandon()
        return self.snapshot


def open_coordinator(plan_path, expected_plan_sha256, *, namespace, observer_interval):
    """Open a fresh public cohort; performs no provider/native/runner dispatch.

    The canonical ordering choice is now explicit and must be frozen with the
    implementation before task authorship. Existing cell/audit namespaces or an
    unresolved cooperative marker refuse admission rather than funding a rerun.
    """
    started = time.monotonic_ns()
    observer = physical.observation_interval(observer_interval)
    path = runner.physical_path(str(plan_path), "original coordination plan")
    raw, stamp = runner.read_regular(path)
    schedule = canonical_schedule(raw, expected_plan_sha256)
    plan = runner.validate_plan(raw, expected_plan_sha256)
    files = boundary._OriginalFiles()
    plan_ref = files.capture(path, {"path": str(path), **boundary.pin(raw), "mode": stat.S_IMODE(stamp[2])})
    study, sources = _sources(plan, files)
    require(time.monotonic_ns() < observer["deadline_ns"], "original readonly coordinator admission expired")
    clock, identity = _clock_and_process()
    require(sha256(observer["boot_id"].encode()).hexdigest() == clock["boot_sha256"], "original observer boot changed")
    executable = Path(sys.executable).resolve(strict=True)
    executable_ref = files.capture(executable)
    output = Path(plan["output_root"])
    _directory(output)
    require(all(not os.path.lexists(output / row["cell_id"]) for row in schedule["cells"])
            and not os.path.lexists(output / "audits"), "original output already has learner or audit attempts")
    root = runner.physical_path(str(namespace), "single-use coordinator namespace")
    require(root.parent.resolve(strict=True) == root.parent and not os.path.lexists(root),
            "new physical coordinator namespace required; existing journals are readonly evidence")
    for fixed in (study.root, output, Path(plan["support"]["output"]),
                  *(Path(plan["parent"][key]) for key in ("runtime_source", "hepta_source", "campaign"))):
        require(not root.is_relative_to(fixed) and not fixed.is_relative_to(root),
                "coordinator namespace must not overlap original inputs or cell outputs")
    marker = {"schema": SCHEMA, "plan": plan_ref, "study": plan["study"], "clock": clock,
        "coordinator": identity, "namespace": str(root), "started_ns": started,
        "ordering": ORDERING, "scope": "cooperative forty-learner cohort",
        "serialized_record_cannot_recreate_capability": True}
    guard = _Guard(_host_guard_root(), marker)
    value = Coordinator(_COHORT)
    try:
        root.mkdir(mode=0o700)
        (root / "callers").mkdir(mode=0o700)
        value._root, value._root_physical = root, _directory(root)
        value._plan, value._plan_ref, value._study, value._sources = plan, plan_ref, study, sources
        value._files, value._guard, value._executable = files, guard, executable_ref
        value._clock, value._identity = clock, identity
        value._rows, value._next, value._pending = _new_rows(schedule), 0, None
        value._caller, value._terminal, value._halted, value._completed = None, None, None, False
        value._closed_caps, value._cost_evidence, value._operations, value._events = [], [], [], 0
        value._publish("opened", {**marker, "schedule": schedule, "guard_reference": guard.marker_ref})
        files.check()
        require(time.monotonic_ns() < observer["deadline_ns"], "readonly coordinator publication expired")
        ended = time.monotonic_ns()
        value._operations.append({"operation": "open_original_public_coordinator",
            "start_ns": started, "end_ns": ended, "wall_ns": ended - started,
            "complete": True, "allocation": "shared", "clock": deepcopy(clock), "new_learner_allowance": False})
        return value
    except BaseException:
        guard.abandon()
        raise
