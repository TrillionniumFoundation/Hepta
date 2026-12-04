"""Read-only joins of actual direct-caller terminals to original task costs.

NEW revision after the transient executor lost the unpersisted first draft.
No caller is started here. A direct-child wait is not descendant cleanup,
private judging authority, or complete study economic coverage.
"""
from __future__ import annotations

from copy import deepcopy
from hashlib import sha256
import os
from pathlib import Path
import sys
import time

from tools import hia_maintenance_assessment as assessment
from tools import hia_maintenance_caller_boundary as boundary

physical, runner, judge = assessment.physical, assessment.runner, assessment.judge
SELF = "tools/hia_maintenance_caller_costs.py"
BOUNDARY = "tools/hia_maintenance_caller_boundary.py"
SCHEMA = "hepta.hia.maintenance-caller-cost-readback.v1"
REVISION = "new-caller-cost-join-after-exec-reset-20261204"
REFERENCE = {"path", "bytes", "sha256", "mode"}
ROLES = {"learner", "audit", "publisher"}
_JOINED = object()


class CallerCostUnsettled(ValueError):
    pass


def require(condition, message):
    if not condition:
        raise CallerCostUnsettled("E_HIA_CALLER_COST_READBACK: " + message)


def same(left, right):
    return judge.encoded(left) == judge.encoded(right)


def integer(value, where, minimum=0):
    require(type(value) is int and value >= minimum, "actual exact integer: " + where)
    return value


def identity(value, where):
    require(type(value) is dict and set(value) == {"pid", "ppid", "start_ticks"},
            where + " complete process identity")
    for key in value:
        integer(value[key], where + "." + key, 1 if key == "pid" else 0)
    return value


def reference(value):
    require(type(value) is dict and REFERENCE <= set(value), "complete original file reference required")
    result = {key: value[key] for key in REFERENCE}
    runner.file_reference(result)
    return result


class _Read:
    def __init__(self, observer):
        self.observer, self.inventory = observer, {}

    def before(self):
        now = time.monotonic_ns()
        require(self.observer["origin_ns"] <= now < self.observer["deadline_ns"]
                and runner.boot_id() == self.observer["boot_id"],
                "original separate read-only interval expired or changed boot")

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

    def document(self, capability, value, *, canonical=False):
        raw = self.raw(capability, value)
        result = runner.strict_json(raw)
        require(type(result) is dict, "complete original object required")
        require(not canonical or raw == judge.encoded(result), "canonical original object bytes differ")
        return result


def measurement_projection(binding, request, launch, terminal, *, expected_request_sha256):
    """Pure relations only; submitted dictionaries confer no authority."""
    judge.hexadecimal(expected_request_sha256, "original caller measurement request")
    require(binding["request"]["sha256"] == expected_request_sha256
            == terminal["request_sha256"] == launch["request_sha256"]
            and all(row.get("schema") == boundary.SCHEMA for row in (request, launch, terminal)),
            "original measurement request or schema differs")
    require(same(binding["plan_reference"], request["plan_reference"])
            and same(binding["plan_reference"], terminal["plan_reference"])
            and same(binding["launch"], terminal["launch_reference"])
            and request["episode_id"] == terminal["episode_id"], "original plan, launch or episode differs")
    clock = request["clock"]
    judge.shape(clock, judge.CLOCK_FIELDS, "original caller clock")
    require(clock["kind"] == "linux-monotonic-ns" and same(clock, binding["clock"])
            and same(clock, terminal["clock"]), "original caller host/boot changed")
    for key in ("host_sha256", "boot_sha256"):
        judge.hexadecimal(clock[key], "caller " + key)
    caller, observer = identity(terminal["caller"], "caller"), identity(request["observer"], "observer")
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
    return {"clock": deepcopy(clock), "caller": deepcopy(caller), "start_ns": start, "end_ns": end,
            "measurement_prefix_end_ns": prefix_end, "returncode": code,
            "request_sha256": expected_request_sha256}


def command_projection(request, *, role, arm, cell_id, task_id, plan_reference, study_root,
                       audit_launch_sha256=None):
    """Recognize only existing frozen CLI entry points; never execute argv."""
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


def source_join(request, target, plan, required_entry, read):
    assessment.source_identity(target)
    manifest, raw_manifest, unused = runner.study_manifest(plan["study"])
    root = Path(plan["study"]["root"])
    for name, module in ((SELF, sys.modules[__name__]), (BOUNDARY, boundary)):
        read.before()
        require(name in manifest["files"] and Path(module.__file__).resolve(strict=True) == root / name,
                "join and primitive must execute the original frozen study source")
        runner.source_bytes(root, name, manifest["files"][name])
    require(request["implementation"]["path"] == str(root / BOUNDARY),
            "actual measurement primitive source path differs")
    sources = [request["implementation"], *request["source_references"]]
    paths = set()
    for ref in sources:
        read.before()
        path = Path(ref["path"])
        require(path.is_absolute() and path.is_relative_to(root), "caller source is outside original study")
        name = path.relative_to(root).as_posix()
        require(name in manifest["files"], "caller source is outside complete original source inventory")
        row = manifest["files"][name]
        require(all(ref[key] == row[key] for key in ("bytes", "sha256", "mode")),
                "complete caller source pin differs")
        runner.source_bytes(root, name, row)
        paths.add(name)
    require(required_entry in paths, "actual CLI source was not captured before original spawn")
    read.before()
    return {"study": deepcopy(plan["study"]), "manifest_sha256": sha256(raw_manifest).hexdigest(),
            "join_source_sha256": manifest["files"][SELF]["sha256"],
            "primitive_source_sha256": manifest["files"][BOUNDARY]["sha256"],
            "original_caller_source_references": deepcopy(sources)}


def _owner(read, cap, request_ref, owner_ref, expected_owner, *, publication_interval=None):
    raw = read.raw(cap, request_ref)
    request, owner = runner.strict_json(raw), read.document(cap, owner_ref)
    require(same(owner, expected_owner), "owner bytes differ from actual original task readback")
    complete = (runner.complete_owner(owner, raw) if publication_interval is None else
                physical.publication_owner.complete_owner(owner, raw, publication_interval))
    require(complete, "separate original descendant owner/ECHILD chain is incomplete")
    end = integer(owner["cleanup"]["started_ns"], "original cleanup start") + integer(
        owner["cleanup"]["elapsed_ns"], "original cleanup elapsed")
    return {"request_sha256": sha256(raw).hexdigest(), "request": request, "owner": owner,
            "end_ns": end, "descendants_closed_by_original_owner": True}


def target_projection(cap, record, read, role, arm):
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
            owner = _owner(read, cap, original["result"]["owner_request"],
                           original["result"]["owner_receipt"], original["owner"])
        else:
            prefix = raw["captured_prefix"] or {}
            launch_ref = prefix.get("originals", {}).get("LAUNCH.json")
            require(launch_ref is not None, "unknown learner has no immutable original launch")
            missing.append("original_learner_descendant_owner_and_complete_effects_remain_unsettled")
        launch = read.document(cap, launch_ref, canonical=True)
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
        owner = _owner(read, cap, originals["owner.json.request.json"], originals["owner.json"], expected_owner)
        resolved, creation = "audit_outer_caller_terminal_endpoint", launch["created_ns"]
    else:
        publisher = cap.costs.get("publisher")
        require(type(publisher) is dict, "actual original publisher receipt chain is absent")
        result = read.document(cap, publisher["terminal_reference"], canonical=True)
        require(same(result, publisher["original_terminal"]), "original publisher terminal differs")
        originals = result["originals"]
        launch_ref = reference(originals["PUBLISHER-PREPARATION.json"])
        launch = read.document(cap, launch_ref, canonical=True)
        owner = _owner(read, cap, originals["publisher-owner/owner.json.request.json"],
                       originals["publisher-owner/owner.json"], publisher["owner"],
                       publication_interval=binding["original_audit_interval"])
        require(same(owner["request"], publisher["request"]), "publication owner request differs")
        reported_end = integer(result["endpoint_ns"], "publication reported prefix endpoint")
        resolved, creation = "publisher_outer_final_serialization_and_terminal_endpoint", launch["started_ns"]
    require(launch["task_id"] == record["task_id"], "original audit/publication task changed")
    return {"role": role, "arm": None, "cell_id": None, "launcher": launch["launcher"],
            "launch": launch, "launch_reference": launch_ref, "creation_ns": creation,
            "original_owner_request_sha256": owner["request_sha256"], "owner": owner,
            "reported_endpoint_ns": reported_end, "resolved_obligation": resolved, "missing_obligations": missing}


def join_projection(measurement, target, *, clock, plan_reference, study):
    """Pure cross-receipt relation; never a terminal or cleanup authority mint."""
    require(same(measurement["clock"], clock), "caller and original task differ in host or boot")
    require(same(identity(target["launcher"], "original launcher"), measurement["caller"]),
            "same numeric PID is insufficient: original launcher identity differs")
    require(same(target["launch"]["plan"], plan_reference) and same(target["launch"]["study"], study),
            "original launcher selected another complete plan or study")
    start, end = measurement["start_ns"], measurement["end_ns"]
    require(start <= integer(target["creation_ns"], "actual launcher creation") <= end,
            "launcher is outside actual measured caller interval")
    if "boot_id" in target["launch"]:
        require(sha256(target["launch"]["boot_id"].encode()).hexdigest() == clock["boot_sha256"],
                "original launch and caller boot differ")
    owner = target["owner"]
    if owner is not None:
        require(owner["request"]["parent_pid"] == measurement["caller"]["pid"]
                and start <= owner["request"]["started_ns"] <= end,
                "owner request is not from this original caller")
        if owner["descendants_closed_by_original_owner"]:
            require(owner["end_ns"] <= end, "original descendant cleanup ends after caller terminal")
    if target["reported_endpoint_ns"] is not None:
        require(start <= target["reported_endpoint_ns"] <= end, "publisher prefix exceeds actual wait")
    allocation = target["arm"] if target["role"] == "learner" else "shared"
    request = None if allocation == "shared" else target["original_owner_request_sha256"] or measurement["request_sha256"]
    return {"allocation": allocation, "owner_request_sha256": request,
            "allocation_uses_measured_caller_request_because_original_owner_is_missing":
                allocation != "shared" and target["original_owner_request_sha256"] is None,
            "original_descendant_owner_closed": bool(owner is not None and owner["descendants_closed_by_original_owner"]),
            "direct_caller_does_not_grant_descendant_authority": True}


def _target_capability(value):
    if type(value) is assessment.TaskAssessment:
        value = value._cap
    require(type(value) in (physical.TaskCostReadback, physical.TerminalAuditReadback),
            "actual original task cost or terminal audit capability required")
    return value


class CallerCostReadback:
    """Live cost-only join; never a substitute for ReadbackAuthentication."""
    def __init__(self, token, measurement, target, request_sha256, role, arm, observer):
        require(token is _JOINED and type(measurement) is boundary.TerminalCallerMeasurement,
                "original live terminal measurement required")
        self._measurement, self._target = measurement, _target_capability(target)
        self._request_sha256, self._role, self._arm = request_sha256, role, arm
        self._observer, self._operations, self._broken = observer, [], False
        self._binding, self._document = None, None

    @property
    def binding(self): return deepcopy(self._binding)

    @property
    def document(self): return deepcopy(self._document)

    @property
    def costs(self):
        return {"caller_measurement_observation": self._measurement.observation_costs,
                "caller_join_observation": {"operations": deepcopy(self._operations),
                    "declared_interval": deepcopy(self._observer), "declared_origin_is_not_cost": True,
                    "new_business_work": False, "original_business_allowance_renewed": False},
                "target_readonly_observation": self._target.costs,
                "final_serialization_and_external_caller_terminal_tail_missing": True,
                "complete_economic_wall_ns": None}

    def check_files(self):
        require(not self._broken, "caller cost join is already unsettled")
        started, complete = time.monotonic_ns(), False
        try:
            binding, document = self._read()
            require(self._binding is None or same(binding, self._binding), "original caller join identity changed")
            require(self._document is None or same(document, self._document), "original caller join evidence changed")
            self._binding, self._document = binding, document
            complete = True
            return self.binding
        except BaseException:
            self._broken = True
            raise
        finally:
            ended = time.monotonic_ns()
            self._operations.append({"operation": "complete_original_caller_cost_join", "start_ns": started,
                                     "end_ns": ended, "wall_ns": ended - started, "complete": complete})

    def _read(self):
        read = _Read(self._observer)
        read.before()
        target_binding = self._target.binding
        require(same(self._target.check_files(), target_binding), "actual task readback changed")
        terminal = boundary.reread_terminal(self._measurement, expected_request_sha256=self._request_sha256)
        original = self._measurement.binding
        request = read.document(self._measurement, original["request"], canonical=True)
        launch = read.document(self._measurement, original["launch"], canonical=True)
        require(same(read.document(self._measurement, original["terminal"], canonical=True), terminal),
                "terminal bytes differ from actual live measurement")
        observed = measurement_projection(original, request, launch, terminal,
                                           expected_request_sha256=self._request_sha256)
        require(same(original["plan_reference"], target_binding["plan"]), "caller and task original plan refs differ")
        plan_raw = read.raw(self._measurement, original["plan_reference"])
        require(read.raw(self._target, target_binding["plan"]) == plan_raw, "complete original plan bytes differ")
        plan = runner.validate_plan(plan_raw, target_binding["plan"]["sha256"])
        require(same(plan["study"], target_binding["study"]), "task source inventory differs from original plan")
        record = assessment.cost_record(self._target, plan_raw, target_binding["plan"]["sha256"])
        target = target_projection(self._target, record, read, self._role, self._arm)
        relation = join_projection(observed, target, clock=record["clock"],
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
        sources = source_join(request, self._target, plan, entry, read)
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


def read_caller_cost(measurement, target, *, expected_request_sha256, role, arm=None, observer_interval):
    require(type(measurement) is boundary.TerminalCallerMeasurement,
            "serialized endpoint is not an actual caller terminal capability")
    _target_capability(target)
    require(role in ROLES and (arm in assessment.ARMS if role == "learner" else arm is None),
            "fixed original caller role")
    judge.hexadecimal(expected_request_sha256, "original caller request")
    observer = physical.observation_interval(observer_interval)
    value = CallerCostReadback(_JOINED, measurement, target, expected_request_sha256, role, arm, observer)
    value.check_files()
    return value


def caller_intervals(document, costs):
    """Pure observed interval projection; inputs alone are not authority."""
    binding, observed, relation = document["binding"], document["measurement"], document["relation"]
    request, clock = binding["measurement_request"]["sha256"], binding["clock"]
    rows = [assessment.interval("caller." + request, clock, observed["start_ns"], observed["end_ns"],
        relation["allocation"], relation["owner_request_sha256"], binding["measurement_terminal"]["sha256"],
        "original_direct_caller_terminal"),
        assessment.interval("caller.measurement.prefix." + request, clock, observed["end_ns"],
        observed["measurement_prefix_end_ns"], "shared", None, binding["measurement_terminal"]["sha256"],
        "original_measurement_post_caller_prefix")]
    for key, scope in (("caller_measurement_observation", "actual_original_caller_measurement_operation"),
                       ("caller_join_observation", "actual_original_caller_join_operation")):
        rows.extend(assessment.observation_intervals(costs[key]["operations"], clock, binding, scope))
    return rows


def merge_intervals(originals):
    """Retain all conflicting endpoints; never choose the latest."""
    joined, unjoined, conflicts = {}, [], set()
    for row in originals:
        key = row["id"]
        if key in conflicts or key in joined and not same(joined[key], row):
            if key in joined:
                unjoined.append(joined.pop(key))
            if not any(same(row, prior) for prior in unjoined):
                unjoined.append(deepcopy(row))
            conflicts.add(key)
        else:
            joined[key] = deepcopy(row)
    return list(joined.values()), unjoined


def augment_cost_report(original_report, original_rows, original_failures=()):
    """Pure reporting after capability checks; dictionaries confer no authority."""
    report, failures = deepcopy(original_report), deepcopy(list(original_failures))
    observed, resolved, episodes = [], [], {}
    for row in original_rows:
        episodes.setdefault(row["document"]["binding"]["measurement_request"]["sha256"], []).append(row)
    for rows in episodes.values():
        first = rows[0]["document"]
        if any(not same(row["document"], first) for row in rows[1:]):
            failures.append({"reason": "same original measured caller has conflicting target joins",
                             "retained_original_readbacks": deepcopy(rows)})
            continue
        binding, key = first["binding"], first["binding"]["public_sha256"]
        if (binding["plan"]["sha256"] != report["plan_sha256"] or key not in report["tasks"]
                or report["tasks"][key]["task_id"] != binding["task_id"]):
            failures.append({"reason": "caller cannot introduce an unplanned or unavailable original task",
                             "retained_original_readbacks": deepcopy(rows)})
            continue
        for row in rows:
            report["tasks"][key]["intervals"].extend(caller_intervals(row["document"], row["costs"]))
            report["tasks"][key].setdefault("original_caller_readbacks", []).append(deepcopy(row))
            observed.append(deepcopy(row))
        resolved.append({"task_id": binding["task_id"], "reason": first["resolved_original_obligation"]})
    conflicts = []
    for task in report["tasks"].values():
        task["intervals"], unjoined = merge_intervals(task["intervals"])
        if unjoined:
            conflicts.append({"task_id": task["task_id"], "original_interval_records": unjoined})
    def union(rows, scope):
        try:
            return assessment.union_intervals(rows)
        except ValueError as error:
            failures.append({"scope": scope, "reason": str(error), "original_interval_records": deepcopy(rows)})
            return None
    report["base_observed_clock_interval_unions"] = report["observed_clock_interval_unions"]
    report["observed_clock_interval_unions"] = union(
        [r for task in report["tasks"].values() for r in task["intervals"]], "all_original_callers")
    for name, cohorts in (("calibration_inclusive", {"calibration", "heldout"}), ("heldout_only", {"heldout"})):
        scope = report["scopes"][name]
        scope["base_observed_clock_interval_unions"] = scope["observed_clock_interval_unions"]
        scope["observed_clock_interval_unions"] = union(
            [r for task in report["tasks"].values() if task["cohort"] in cohorts for r in task["intervals"]], name)
    report["original_caller_readbacks"] = observed
    report["unsettled_caller_readbacks"] = failures
    report["unjoined_caller_interval_records"] = conflicts
    report["resolved_original_caller_obligations"] = resolved
    report["missing_complete_cost_evidence"] = [row for row in report["missing_complete_cost_evidence"]
        if not any(same(row, done) for done in resolved)]
    report["missing_complete_cost_evidence"].extend({"reason": reason} for reason in (
        "whole_study_original_coverage_inventory", "shared_preparation_original_intervals_and_cost_reconciliation",
        "original_readonly_assessment_external_caller_terminal", "caller_measurement_and_join_final_unobserved_tail"))
    report["caller_endpoint_joins_do_not_grant_private_or_descendant_authority"] = True
    report["whole_study_qualified"], report["economic_status"] = False, "UNSETTLED"
    report["complete_economic_wall_ns"] = report["billed_money"] = report["cpu_cost"] = None
    return report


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
    return augment_cost_report(report, rows, failures)
