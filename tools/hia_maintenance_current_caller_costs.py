"""Read-only actual caller costs for current learner, audit and publisher work.

This adapter accepts the real current four-submission capability and an actual
live direct-child terminal measurement. It shares unchanged measurement and
cross-receipt relations, with explicit current plan, CLI and source admission.
It starts no process and grants no private-audit or complete economic result.

Current terminal and cost-prefix capabilities retain failed and unknown work.
Audit and publisher callers use their original physical owner and exact CLI.
Shared preparation, external assessment and whole-study coverage remain explicit
economic obligations; absent costs never become zero or private authority.
"""
from __future__ import annotations

from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import os
import sys
import time

from tools import hia_maintenance_caller_costs as shared
from tools import hia_maintenance_caller_boundary as boundary
from tools import hia_maintenance_current_caller_boundary as pipe_boundary
from tools import hia_maintenance_current_runner as runner
from tools import hia_maintenance_current_submissions as submissions
from tools import hia_maintenance_current_audit_readback as physical
from tools import hia_maintenance_current_assessment as assessment

SCHEMA = "hepta.hia.maintenance-current-caller-cost-readback.v1"
SELF = "tools/hia_maintenance_current_caller_costs.py"
BOUNDARY = "tools/hia_maintenance_caller_boundary.py"
SHARED_GIT_BLOBS = {
    "tools/hia_maintenance_caller_costs.py": "65ed70ad09b80aec4d98b817376113199c57e685",
    BOUNDARY: "30c2ae6e2876fbe380d76c2f9cf51c695a2c6ba3",
}
_JOINED = object()
ROLES = ("learner", "audit", "publisher")
REVISION = "current-original-physical-caller-costs-v1"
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
    if type(value) is assessment.TaskAssessment:
        value = value._cap
    require(type(value) in (submissions.ClosedSubmissionSet, physical.TerminalAuditReadback, physical.TaskCostReadback),
            "actual current four-submission or terminal/cost-only capability required")
    return value


def command_projection(request, *, arm, cell_id, plan_reference, study_root, role="learner", task_id=None,
                       audit_launch_sha256=None):
    """Recognize only current frozen CLI entry points; never execute argv."""
    require(role in ROLES and (arm in assessment.ARMS if role == "learner" else arm is None),
            "fixed original caller role and arm")
    module = runner.SELF if role == "learner" else physical.audit_runner.SELF
    path = str(Path(study_root) / module)
    argv = request["argv"]
    require(type(argv) is list and all(type(part) is str for part in argv), "complete original argv")
    prefixes = ([request["executable"]["path"], "-I", "-B", path],
                [request["executable"]["path"], "-I", "-S", "-B", path])
    chosen = next((prefix for prefix in prefixes if argv[:len(prefix)] == prefix), None)
    require(chosen is not None and request["cwd"] == study_root,
            "caller is not the actual frozen isolated CLI source")
    arguments = argv[len(chosen):]
    if role != "learner":
        require(arguments and arguments[0] == ("launch" if role == "audit" else "publish"),
                "original audit caller mode differs")
        arguments = arguments[1:]
    require(len(arguments) % 2 == 0, "complete original named CLI arguments")
    pairs = list(zip(arguments[::2], arguments[1::2]))
    values = dict(pairs)
    require(len(values) == len(pairs), "duplicate original CLI argument")
    expected = {"--plan": plan_reference["path"], "--plan-sha256": plan_reference["sha256"]}
    if role == "learner":
        expected["--cell-id"] = cell_id
    else:
        expected["--task-id"] = task_id
        if role == "publisher":
            expected["--launch-sha256"] = audit_launch_sha256
        else:
            require(type(values.get("--commitment-reference")) is str
                    and Path(values["--commitment-reference"]).is_absolute(),
                    "original public commitment descriptor argument")
            expected["--commitment-reference"] = values["--commitment-reference"]
    require(values == expected, "original caller changed plan, cell, task or audit launch")
    return module


def _source_admission(study):
    submissions._source_admission(study)
    for module, name in ((sys.modules[__name__], SELF), (shared, shared.SELF), (boundary, BOUNDARY),
                         (pipe_boundary, pipe_boundary.SELF)):
        require(name in study.files and Path(module.__file__).resolve(strict=True) == study.root/name,
                "current caller cost reader must use its frozen complete study source")
        runner.source_bytes(study.root, name, study.files[name])
        if name in SHARED_GIT_BLOBS:
            require(study.files[name]["git_blob"] == SHARED_GIT_BLOBS[name],
                    "original caller primitives changed without an explicit current profile")


def source_join(request, plan, study, read, *, required_entry=runner.SELF):
    _source_admission(study)
    implementation = pipe_boundary.SELF if request["schema"] == pipe_boundary.SCHEMA else BOUNDARY
    require(request["schema"] in {boundary.SCHEMA, pipe_boundary.SCHEMA}
            and request["implementation"]["path"] == str(study.root / implementation),
            "actual original measurement profile or source path differs")
    if implementation == pipe_boundary.SELF:
        require(request.get("shared_implementation", {}).get("path") == str(study.root / BOUNDARY)
                and request["shared_implementation"] in request["source_references"]
                and study.files[BOUNDARY]["git_blob"] == pipe_boundary.SHARED_GIT_BLOB,
                "current pipe measurement must retain its whole original source helper")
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
    require(required_entry in paths, "current CLI source was not captured before the original spawn")
    read.before()
    return {"study": deepcopy(plan["study"]),
            "join_source_sha256": study.files[SELF]["sha256"],
            "primitive_source_sha256": study.files[implementation]["sha256"],
            "shared_primitive_source_sha256": study.files[BOUNDARY]["sha256"],
            "measurement_profile": request["schema"],
            "original_caller_source_references": deepcopy(sources)}


def target_projection(cap, read, arm):
    """Read only already-captured launch and original complete owner bytes."""
    require(type(cap) is submissions.ClosedSubmissionSet,
            "actual closed current submissions required for this learner projection")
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



def terminal_target_projection(cap, record, read, role, arm):
    """Read target originals through their existing capability, never arbitrary paths."""
    binding = cap.binding
    owner, reported_end, missing = None, None, []
    if role == "learner":
        require(arm in assessment.ARMS, "original learner arm required")
        raw = cap.arms[arm]
        original = raw if type(cap) is physical.TerminalAuditReadback else raw["original"]
        prefix = {}
        if original is not None:
            launch_ref = original["launch_reference"]
            owner = shared._owner(read, cap, original["result"]["owner_request"],
                           original["result"]["owner_receipt"], original["owner"])
        else:
            prefix = raw["captured_prefix"] or {}
            launch_ref = prefix.get("originals", {}).get("LAUNCH.json")
            require(launch_ref is not None, "unknown learner has no immutable original launch")
            missing.append("original_learner_descendant_owner_and_complete_effects_remain_unsettled")
        launch = read.document(cap, launch_ref, canonical=True)
        require(launch.get("schema") == runner.SCHEMA, "original current learner launch schema differs")
        cell = record["learners"][arm]
        require(launch["cell_id"] == cell["cell_id"] and launch["arm"] == arm
                and launch["phase"] == record["cohort"], "original caller selected another learner cell")
        request_sha = None if owner is None else owner["request_sha256"]
        if owner is None and prefix.get("request_binding_verified") is True:
            ref = prefix["originals"]["owner.json.request.json"]
            raw_request = read.raw(cap, ref)
            require(sha256(raw_request).hexdigest() == raw["original_request_sha256"],
                    "original pending owner request changed")
            request_sha = ref["sha256"]
            owner = {"request_sha256": request_sha, "request": runner.strict_json(raw_request),
                     "owner": None, "end_ns": None, "descendants_closed_by_original_owner": False}
        require(request_sha is None or request_sha == cell["original_request_sha256"],
                "learner cost and owner request disagree")
        return {"role": role, "arm": arm, "cell_id": cell["cell_id"], "launcher": launch["launcher"],
                "launch": launch, "launch_reference": launch_ref, "creation_ns": launch["created_ns"],
                "original_owner_request_sha256": request_sha, "owner": owner, "reported_endpoint_ns": None,
                "resolved_obligation": cell["cell_id"] + ":original_outer_caller_final_serialization_and_terminal_endpoint",
                "missing_obligations": missing}
    require(arm is None and type(cap) is physical.TerminalAuditReadback,
            "audit or publisher requires the actual terminal audit capability")
    if role == "audit":
        launch_ref = binding["original_audit_launch"]
        launch = read.document(cap, launch_ref, canonical=True)
        result = read.document(cap, binding["original_audit_runner"], canonical=True)
        originals = result["originals"]
        expected_owner = read.document(cap, originals["owner.json"])
        owner = shared._owner(read, cap, originals["owner.json.request.json"], originals["owner.json"], expected_owner)
        resolved, creation = "audit_outer_caller_terminal_endpoint", launch["created_ns"]
    else:
        publisher = cap.costs.get("publisher")
        require(type(publisher) is dict, "actual original publisher receipt chain is absent")
        result = read.document(cap, publisher["terminal_reference"], canonical=True)
        require(same(result, publisher["original_terminal"]), "original publisher terminal differs")
        originals = result["originals"]
        launch_ref = reference(originals["PUBLISHER-PREPARATION.json"])
        launch = read.document(cap, launch_ref, canonical=True)
        owner = shared._owner(read, cap, originals["publisher-owner/owner.json.request.json"],
                       originals["publisher-owner/owner.json"], publisher["owner"],
                       publication_interval=binding["original_audit_interval"])
        require(same(owner["request"], publisher["request"]), "publication owner request differs")
        reported_end = integer(result["endpoint_ns"], "publication reported prefix endpoint")
        resolved, creation = "publisher_outer_final_serialization_and_terminal_endpoint", launch["started_ns"]
    require(launch.get("schema") == physical.audit_runner.SCHEMA
            and launch["task_id"] == record["task_id"], "original audit/publication task changed")
    return {"role": role, "arm": None, "cell_id": None, "launcher": launch["launcher"],
            "launch": launch, "launch_reference": launch_ref, "creation_ns": creation,
            "original_owner_request_sha256": owner["request_sha256"], "owner": owner,
            "reported_endpoint_ns": reported_end, "resolved_obligation": resolved, "missing_obligations": missing}


def _measurement_type(value, role):
    return type(value) is boundary.TerminalCallerMeasurement or (
        role == "publisher" and type(value) is pipe_boundary.TerminalCallerMeasurement)


def _measurement_reader(value):
    require(type(value) in (boundary.TerminalCallerMeasurement, pipe_boundary.TerminalCallerMeasurement),
            "actual original terminal capability required")
    return pipe_boundary if type(value) is pipe_boundary.TerminalCallerMeasurement else boundary


def _measurement_projection(value, binding, request, launch, terminal, *, expected_request_sha256):
    if type(value) is pipe_boundary.TerminalCallerMeasurement:
        return pipe_measurement_projection(binding, request, launch, terminal,
                                           expected_request_sha256=expected_request_sha256)
    require(type(value) is boundary.TerminalCallerMeasurement, "actual original terminal type required")
    return shared.measurement_projection(binding, request, launch, terminal,
                                         expected_request_sha256=expected_request_sha256)


def pipe_measurement_projection(binding, request, launch, terminal, *, expected_request_sha256):
    """Pure relations only; submitted dictionaries confer no authority."""
    shared.judge.hexadecimal(expected_request_sha256, "original caller measurement request")
    require(binding["request"]["sha256"] == expected_request_sha256
            == terminal["request_sha256"] == launch["request_sha256"]
            and all(row.get("schema") == pipe_boundary.SCHEMA for row in (request, launch, terminal)),
            "original measurement request or schema differs")
    require(same(binding["plan_reference"], request["plan_reference"])
            and same(binding["plan_reference"], terminal["plan_reference"])
            and same(binding["launch"], terminal["launch_reference"])
            and request["episode_id"] == terminal["episode_id"], "original plan, launch or episode differs")
    clock = request["clock"]
    shared.judge.shape(clock, shared.judge.CLOCK_FIELDS, "original caller clock")
    require(clock["kind"] == "linux-monotonic-ns" and same(clock, binding["clock"])
            and same(clock, terminal["clock"]), "original caller host/boot changed")
    for key in ("host_sha256", "boot_sha256"):
        shared.judge.hexadecimal(clock[key], "caller " + key)
    caller, observer = shared.identity(terminal["caller"], "caller"), shared.identity(request["observer"], "observer")
    require(same(caller, launch["caller"]) and caller["ppid"] == observer["pid"],
            "terminal does not belong to the original direct child")
    waited, reaped = terminal["waitid"], terminal["waitpid"]
    require(type(waited) is dict and type(reaped) is dict
            and type(waited.get("pid")) is type(reaped.get("pid")) is int
            and waited["pid"] == reaped["pid"] == caller["pid"], "same-child terminal waits required")
    require(type(waited.get("si_code")) is int
            and waited["si_code"] in {os.CLD_EXITED, os.CLD_KILLED, os.CLD_DUMPED}
            and type(waited.get("si_status")) is int and type(reaped.get("status")) is int
            and type(reaped.get("returncode")) is int, "typed actual wait statuses required")
    code = waited["si_status"] if waited["si_code"] == os.CLD_EXITED else -waited["si_status"]
    require(code == reaped["returncode"] == os.waitstatus_to_exitcode(reaped["status"]),
            "original waitid and waitpid status differ")
    start = integer(request["started_ns"], "original measurement start")
    spawn = integer(launch["spawn_started_ns"], "original spawn start", start)
    returned = integer(launch["spawn_returned_ns"], "original spawn return", spawn)
    exited = integer(waited["observed_ns"], "actual waitid observation", returned)
    end = integer(reaped["observed_ns"], "actual waitpid observation", exited)
    require(same(terminal["interval"], {"start_ns": start, "end_ns": end, "observed_wall_ns": end - start}),
            "declared interval is not the actual original wait")
    prefix = terminal["measurement_observed_prefix"]
    prefix_end = integer(prefix["end_ns"], "actual measurement prefix end", end)
    require(integer(prefix["start_ns"], "prefix start") == start
            and integer(prefix["pre_spawn_wall_ns"], "pre-spawn wall") == spawn - start
            and integer(prefix["post_caller_observed_wall_ns"], "post-caller prefix") == prefix_end - end,
            "measurement preparation or post-caller cost differs")
    require(terminal.get("all_original_streams_reached_eof") is True
            and set(terminal["raw_streams"]) == {"stdout", "stderr"}
            and terminal.get("endpoint_is_actual_wait_observation") is True
            and terminal.get("exact_kernel_exit_instant_claimed") is False
            and terminal.get("caller_final_serialization_precedes_terminal_wait") is True,
            "actual complete streams and terminal observation required")
    require(all(terminal.get(key) is False for key in (
                "descendant_cleanup_authenticated", "whole_study_complete",
                "plan_qualification_authenticated", "original_cell_budget_extended"))
            and type(terminal.get("additional_model_turns_granted")) is int
            and terminal["additional_model_turns_granted"] == 0,
            "caller observation cannot grant descendant, study or business authority")
    pipe = pipe_boundary.validate_pipe_reference(request.get("stdin_passthrough"))
    require(same(launch.get("stdin_passthrough"), pipe) and same(terminal.get("stdin_passthrough"), pipe),
            "original current pipe changed between request, launch and terminal")
    return {"clock": deepcopy(clock), "caller": deepcopy(caller), "start_ns": start, "end_ns": end,
            "stdin_passthrough": pipe, "measurement_profile": pipe_boundary.SCHEMA,
            "measurement_prefix_end_ns": prefix_end, "returncode": code,
            "request_sha256": expected_request_sha256}



class CallerCostReadback:
    """Live current cost-only join, without private or economic authority."""
    def __init__(self, token, measurement, target, request_sha256, arm, observer, *, role="learner"):
        require(token is _JOINED and _measurement_type(measurement, role),
                "actual original caller terminal measurement required")
        self._measurement, self._target = measurement, _target_capability(target)
        self._request_sha256, self._arm, self._role = request_sha256, arm, role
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
                "target_readonly_observation": self._target.costs,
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
        if type(self._target) is not submissions.ClosedSubmissionSet:
            return self._read_terminal()
        require(self._role == "learner", "closed submissions do not grant audit or publisher authority")
        read = _Read(self._observer)
        read.before()
        target_binding = self._target.binding
        require(target_binding["audit_deadline_ns"] == self._observer["deadline_ns"],
                "current cost join cannot renew the original submission observation deadline")
        require(same(self._target.check_files(), target_binding), "actual current submissions changed")
        terminal = _measurement_reader(self._measurement).reread_terminal(
            self._measurement, expected_request_sha256=self._request_sha256)
        original = self._measurement.binding
        request = read.document(self._measurement, original["request"], canonical=True)
        launch = read.document(self._measurement, original["launch"], canonical=True)
        require(same(read.document(self._measurement, original["terminal"], canonical=True), terminal),
                "terminal bytes differ from the actual live caller measurement")
        observed = _measurement_projection(self._measurement, original, request, launch, terminal,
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


    def _read_terminal(self):
        read = _Read(self._observer)
        read.before()
        require(same(self._target._observer, self._observer),
                "current terminal caller join cannot replace its actual observation interval")
        target_binding = self._target.binding
        require(same(self._target.check_files(), target_binding), "actual task readback changed")
        terminal = _measurement_reader(self._measurement).reread_terminal(
            self._measurement, expected_request_sha256=self._request_sha256)
        original = self._measurement.binding
        request = read.document(self._measurement, original["request"], canonical=True)
        launch = read.document(self._measurement, original["launch"], canonical=True)
        require(same(read.document(self._measurement, original["terminal"], canonical=True), terminal),
                "terminal bytes differ from actual live measurement")
        observed = _measurement_projection(self._measurement, original, request, launch, terminal,
                                           expected_request_sha256=self._request_sha256)
        require(same(original["plan_reference"], target_binding["plan"]), "caller and task original plan refs differ")
        plan_raw = read.raw(self._measurement, original["plan_reference"])
        require(read.raw(self._target, target_binding["plan"]) == plan_raw, "complete original plan bytes differ")
        plan = runner.validate_plan(plan_raw, target_binding["plan"]["sha256"])
        require(same(plan["study"], target_binding["study"]), "task source inventory differs from original plan")
        record = assessment.cost_record(self._target, plan_raw, target_binding["plan"]["sha256"])
        target = terminal_target_projection(self._target, record, read, self._role, self._arm)
        relation = shared.join_projection(observed, target, clock=record["clock"],
                                   plan_reference=target_binding["plan"], study=plan["study"])
        entry = command_projection(request, role=self._role, arm=self._arm, cell_id=target["cell_id"],
            task_id=record["task_id"], plan_reference=target_binding["plan"], study_root=plan["study"]["root"],
            audit_launch_sha256=target_binding.get("original_audit_launch", {}).get("sha256"))
        for ref in [request["implementation"], request["executable"], *request["source_references"],
                    *terminal["raw_streams"].values()]:
            read.raw(self._measurement, ref)
        for row in terminal["declared_outputs"]:
            require(type(row["present"]) is bool, "actual declared-output state")
            if row["present"]:
                read.raw(self._measurement, row["reference"])
        study = runner.Study(plan["study"])
        sources = source_join(request, plan, study, read, required_entry=entry)
        require(observed["clock"]["boot_sha256"] == sha256(self._observer["boot_id"].encode()).hexdigest(),
                "read-only join and original caller boot differ")
        read.before()
        require(same(self._measurement.check_files(), original) and same(self._target.check_files(), target_binding),
                "caller or task original files changed during join")
        read.before()
        binding = {"schema": SCHEMA, "plan": target_binding["plan"], "task_id": record["task_id"],
            "public_sha256": record["public_sha256"], "cohort": record["cohort"], "clock": record["clock"],
            "role": self._role, "arm": self._arm, "cell_id": target["cell_id"],
            "measurement_request": original["request"], "measurement_terminal": original["terminal"],
            "original_launch_reference": reference(target["launch_reference"]),
            "original_owner_request_sha256": target["original_owner_request_sha256"],
            "source": sources, "original_target_binding": target_binding}
        missing = [name for name in terminal["missing_obligations"]
                   if name != "original_descendant_owner_ECHILD_chain"
                   or not relation["original_descendant_owner_closed"]]
        document = {"schema": SCHEMA, "revision": REVISION, "binding": binding,
            "measurement": observed, "relation": relation, "original_measurement_document": terminal,
            "original_measurement_request": request, "original_measurement_launch": launch, "original_target": target,
            "complete_byte_inventory": [read.inventory[key] for key in sorted(read.inventory)],
            "original_caller_terminal_observed": True, "caller_final_serialization_closed": True,
            "resolved_original_obligation": target["resolved_obligation"],
            "missing_obligations": target["missing_obligations"] + missing + [
                "shared_preparation_original_clock_intervals_and_receipt_cost_reconciliation",
                "original_readonly_assessment_caller_identity_and_terminal_coverage",
                "whole_study_original_coverage_inventory", "join_final_serialization_and_caller_terminal_tail"],
            "private_judge_authority_granted": False, "complete_economic_cost_authenticated": False,
            "economic_status": "UNSETTLED", "complete_economic_wall_ns": None}
        return binding, document


def read_caller_cost(measurement, target, *, expected_request_sha256, arm=None, observer_interval, role="learner"):
    require(_measurement_type(measurement, role),
            "serialized endpoint or wrong-profile role is not an actual caller terminal capability")
    _target_capability(target)
    require(role in ROLES and (arm in runner.ARMS if role == "learner" else arm is None),
            "fixed original current caller role and arm required")
    shared.judge.hexadecimal(expected_request_sha256, "original caller request")
    observer = shared.physical.observation_interval(observer_interval)
    value = CallerCostReadback(_JOINED, measurement, target, expected_request_sha256, arm, observer, role=role)
    value.check_files()
    return value


def aggregate_with_callers(plan_raw, *, plan_sha256, assessments=(), cost_readbacks=(), caller_readbacks=()):
    """Extend only observed costs, retaining whole-study UNSETTLED/null."""
    require(type(caller_readbacks) in (list, tuple)
            and all(type(row) is CallerCostReadback for row in caller_readbacks), "actual caller cost capabilities required")
    report = assessment.aggregate_study(plan_raw, plan_sha256=plan_sha256,
                                      assessments=assessments, cost_readbacks=cost_readbacks)
    targets = [_target_capability(row) for row in assessments] + [_target_capability(row) for row in cost_readbacks]
    rows, failures = [], []
    for capability in caller_readbacks:
        try:
            require(any(capability._target is target for target in targets),
                    "caller join target is absent from original aggregate inventory")
            capability.check_files()
            binding, document = capability.binding, capability.document
            require(binding["plan"]["sha256"] == plan_sha256 and binding["plan"]["bytes"] == len(plan_raw),
                    "caller join cannot replace original aggregate plan")
            # Exact plan bytes were reread through both live capabilities in
            # check_files, within its original separate observation deadline.
            rows.append({"document": document, "costs": capability.costs})
        except Exception as error:
            failures.append({"reason": type(error).__name__ + ": " + str(error)[:1024],
                "retained_original_binding": capability.binding, "retained_original_document": capability.document,
                "retained_observation_costs": capability.costs})
    return shared.augment_cost_report(report, rows, failures)
