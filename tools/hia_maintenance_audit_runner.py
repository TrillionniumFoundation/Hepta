"""Own one fixed independent audit and publish its committed private input.

The launch command never receives private answers. It starts the unchanged
180+3 supervisor with captured study source. The separate publication command
first reopens the live original owner, source and all four closed submissions,
then reads one bounded input from stdin and publishes it without replacement.
No model, alternate task identity, renewed deadline or retry exists here.
"""
from __future__ import annotations

import argparse
import base64
from contextlib import contextmanager, ExitStack
from copy import deepcopy
import ctypes
from hashlib import sha1, sha256
import importlib
import json
import os
from pathlib import Path
import re
import select
import stat
import sys
import time
import types


SCHEMA = "hepta.hia.maintenance-audit-runner.v3"
SELF = "tools/hia_maintenance_audit_runner.py"
RUNNER = "tools/hia_maintenance_runner.py"
PUBLICATION_OWNER = "tools/hia_maintenance_publication_owner.py"
LIMIT = 64 << 20
WORK_NS = 180_000_000_000
_PUBLICATION = object()


def require(condition, message):
    if not condition:
        raise ValueError("E_HIA_MAINTENANCE_AUDIT_RUNNER: " + message)


def encoded(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False, allow_nan=False).encode()


def pin(raw):
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}


def audit_identity(task_id):
    return "audit." + sha256(task_id.encode()).hexdigest()


def initial_read(path, maximum=LIMIT):
    """Small stdlib-only bootstrap before the captured common runner exists."""
    path = Path(path)
    require(path.is_absolute() and path.resolve(strict=True) == path,
            "bootstrap must name a physical absolute file")
    descriptor = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC)
    try:
        before = os.fstat(descriptor)
        require(stat.S_ISREG(before.st_mode) and before.st_uid in {0, os.geteuid()}
                and before.st_nlink == 1 and not before.st_mode & 0o022
                and 0 < before.st_size <= maximum, "unsafe bootstrap input")
        pieces, left = [], before.st_size
        while left:
            part = os.read(descriptor, min(left, 1 << 20))
            require(bool(part), "short complete bootstrap input")
            pieces.append(part); left -= len(part)
        require(not os.read(descriptor, 1), "bootstrap input grew")
        after = os.fstat(descriptor)
        named = path.stat(follow_symlinks=False)
        stamp = lambda value: (value.st_dev, value.st_ino, value.st_mode, value.st_uid,
            value.st_gid, value.st_nlink, value.st_size, value.st_mtime_ns, value.st_ctime_ns)
        require(stamp(before) == stamp(after) == stamp(named)
                and path.resolve(strict=True) == path, "bootstrap input changed during capture")
        return b"".join(pieces), stamp(after)
    finally:
        os.close(descriptor)


def initial_json(raw, expected):
    require(type(expected) is str and re.fullmatch(r"[0-9a-f]{64}", expected)
            and sha256(raw).hexdigest() == expected, "externally frozen complete bootstrap digest")
    def unique(pairs):
        value = {}
        for key, item in pairs:
            require(key not in value, "duplicate bootstrap field")
            value[key] = item
        return value
    value = json.loads(raw, object_pairs_hook=unique,
                       parse_constant=lambda text: (_ for _ in ()).throw(ValueError(text)))
    require(encoded(value) == raw, "canonical complete bootstrap document required")
    return value


def common(plan_path, expected_plan_sha256):
    """Execute common runner bytes only after their original external pin."""
    raw, physical = initial_read(plan_path)
    initial = initial_json(raw, expected_plan_sha256)
    selected = initial["study"]
    inventory_raw, _ = initial_read(selected["inventory"]["path"])
    inventory = initial_json(inventory_raw, selected["inventory"]["sha256"])
    require(len(inventory_raw) == selected["inventory"]["bytes"], "complete study inventory extent")
    root = Path(selected["root"])
    captured = {}
    for name in (SELF, RUNNER):
        row = inventory["files"][name]
        source, source_physical = initial_read(root / name)
        require(pin(source) == {key: row[key] for key in ("bytes", "sha256")}
                and stat.S_IMODE(source_physical[2]) == row["mode"]
                and sha1(b"blob " + str(len(source)).encode() + b"\0" + source).hexdigest() == row["git_blob"],
                "whole original audit/common runner source changed")
        captured[name] = (source, source_physical)
    require(Path(__file__).resolve(strict=True) == root / SELF
            and initial_read(Path(__file__).absolute())[0] == captured[SELF][0],
            "audit launcher is not the exact frozen source")
    module_name = "_hia_captured_audit_common_runner"
    require(module_name not in sys.modules, "common runner bootstrap cannot be reused")
    runner = types.ModuleType(module_name)
    runner.__file__ = str(root / RUNNER)
    sys.modules[module_name] = runner
    exec(compile(captured[RUNNER][0], runner.__file__, "exec"), runner.__dict__)
    plan = runner.validate_plan(raw, expected_plan_sha256)
    manifest, _, _ = runner.study_manifest(plan["study"])
    require(manifest == inventory, "common runner and original source inventory disagree")
    return runner, plan, raw, physical, captured


def task_selection(runner, plan, task_id):
    require(type(task_id) is str and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.:-]{0,127}", task_id),
            "one original registered task id")
    seen, selected = {}, []
    for row in plan["cells"]:
        key = row["public"]["sha256"]
        if key not in seen:
            raw, _ = runner.read_reference(row["public"])
            public = runner.canonical(raw, key, "original public task")
            seen[key] = public
        if seen[key]["id"] == task_id:
            selected.append(row)
    require(len(selected) == 4 and {row["arm"] for row in selected} == set(runner.ARMS)
            and len({row["phase"] for row in selected}) == 1
            and all(row["public"] == selected[0]["public"] for row in selected),
            "exactly the original four-arm task is required")
    require(len({value["id"] for value in seen.values()}) == 10,
            "all original ten task identities must be unique")
    return selected[0], seen


def output_path(runner, plan, task_id):
    root = runner.physical_path(plan["output_root"], "original output root")
    require(root.resolve(strict=True) == root and all(row["id"] != "audits" for row in plan["cells"]),
            "reserved audit namespace must not collide with any original learner")
    return root / "audits" / task_id


def private_reference(runner, plan, task_id, commitment_reference, output, public_tasks):
    runner.file_reference(commitment_reference)
    require(commitment_reference["sha256"] == plan["audit_commitment_sha256"]
            and commitment_reference["mode"] == 0o400, "original private manifest commitment required")
    raw, _ = runner.read_reference(commitment_reference)
    manifest = runner.canonical(raw, plan["audit_commitment_sha256"], "original private manifest")
    runner.shape(manifest, {"schema", "protocol_sha256", "tasks"}, "private manifest")
    require(manifest["schema"] == "hepta.hia.maintenance-audit-commitment.v3"
            and type(manifest["tasks"]) is list and len(manifest["tasks"]) == 10,
            "complete original ten-task manifest")
    inventory, _, _ = runner.study_manifest(plan["study"])
    require(manifest["protocol_sha256"] == inventory["files"][runner.PROTOCOL]["sha256"],
            "private commitment selects another original protocol")
    expected = {(row["phase"], row["public"]["sha256"], public_tasks[row["public"]["sha256"]]["id"])
                for row in plan["cells"]}
    observed, selected = set(), []
    for row in manifest["tasks"]:
        runner.shape(row, {"task_id", "phase", "public_sha256", "private_bundle"}, "original private task")
        key = (row["phase"], row["public_sha256"], row["task_id"])
        require(key not in observed, "duplicate original private task")
        observed.add(key)
        bundle = row["private_bundle"]
        runner.shape(bundle, {"bytes", "sha256"}, "complete private bundle pin")
        require(type(bundle["bytes"]) is int and 0 < bundle["bytes"] <= 16 << 20,
                "original private bundle extent")
        runner.digest(bundle["sha256"], "original private bundle digest")
        if row["task_id"] == task_id:
            selected.append(bundle)
    require(observed == expected and len(selected) == 1, "private manifest differs from the complete original plan")
    return {"path": str(output / "private" / "INPUT.json"), **selected[0], "mode": 0o400}


def bootstrap(raw, packet, source_path, *, entry="child_main"):
    require(entry in {"child_main", "publication_child_main"}, "fixed original owned entry required")
    return ("import base64,sys,types\n"
            "m=types.ModuleType('_hia_original_owned_audit_runner')\n"
            "m.__file__=" + repr(str(source_path)) + "\n"
            "sys.modules[m.__name__]=m\n"
            "exec(compile(base64.b64decode(" + repr(base64.b64encode(raw).decode())
            + "),m.__file__,'exec'),m.__dict__)\n"
            "raise SystemExit(m." + entry + "(" + repr(packet) + "))\n")


def original_command(launch, launch_raw, self_raw):
    packet = {"plan": launch["plan"]["path"], "plan_sha256": launch["plan"]["sha256"],
              "task_id": launch["task_id"], "output": launch["output"],
              "launch_sha256": sha256(launch_raw).hexdigest()}
    return [sys.executable, "-I", "-B", "-c", bootstrap(self_raw, packet, Path(launch["study"]["root"]) / SELF)]


def checked_launch(runner, plan, packet, self_raw):
    output = output_path(runner, plan, packet["task_id"])
    raw, _ = runner.read_regular(output / "LAUNCH.json", LIMIT, 0o400)
    launch = runner.canonical(raw, packet["launch_sha256"], "original independent audit launch")
    row, public_tasks = task_selection(runner, plan, packet["task_id"])
    require(launch["schema"] == SCHEMA and launch["task_id"] == packet["task_id"]
            and launch["audit_id"] == audit_identity(packet["task_id"])
            and launch["phase"] == row["phase"] and launch["public_task"] == row["public"]
            and launch["study"] == plan["study"] and launch["plan"]["path"] == packet["plan"]
            and launch["plan"]["sha256"] == packet["plan_sha256"]
            and launch["output"] == packet["output"] == str(output)
            and launch["child_environment"] == runner.ENVIRONMENT,
            "original launch, complete plan or single-use audit namespace differs")
    require(launch["private_reference"] == private_reference(runner, plan, packet["task_id"],
                launch["commitment_reference"], output, public_tasks), "original private input pin changed")
    return launch, raw, original_command(launch, raw, self_raw)


@contextmanager
def captured_admission(runner, plan, interval, references):
    """Reuse the common runner's complete source/parent/support admission."""
    runner.before_deadline(interval)
    study = runner.Study(plan["study"])
    require(not any(name == "tools" or name.startswith("tools.") or name == "hepta"
                    or name.startswith("hepta.") for name in sys.modules),
            "foreign project modules preceded independent audit admission")
    reader_name = "tools/hia_maintenance_parent.py"
    reader = runner.load_frozen(study.root, reader_name, study.files[reader_name],
                               "_hia_audit_parent_bootstrap")
    protocol = runner.protocol_admission(study, plan, reader)
    source_audit = reader.PhysicalInputs((study.root,))
    reader.import_source_inventory(study.root, study.files, source_audit)
    finder = runner.SourceFinder(reader, study, source_audit)
    sys.meta_path.insert(0, finder)
    support_root = None
    try:
        with ExitStack() as guards:
            guards.enter_context(reader.CapturedSourceLoaders(((study.root, study.files),), source_audit))
            importlib.import_module("tools")
            sys.modules["tools.hia_maintenance_parent"] = reader
            parent = reader.admit_parent(**{key: plan["parent"][key] for key in
                ("runtime_source", "hepta_source", "campaign", "outer_sha256")}, deadline_ns=interval["deadline_ns"])
            require(sha256(encoded(parent.binding)).hexdigest() == plan["parent"]["binding_sha256"],
                    "actual complete parent differs from the frozen audit parent")
            module = importlib.import_module("tools.hia_maintenance_support")
            support = module.read_support(parent, plan["parent"]["hepta_source"], plan["support"]["output"])
            support_raw = references.read(plan["support"]["manifest"])
            require(encoded(support.binding) == support_raw
                    and sha256(support_raw).hexdigest() == plan["support"]["binding_sha256"],
                    "actual complete support differs from the frozen audit support")
            support_root, support_files, support_audit = runner.support_sources(support, reader)
            finder.support = (support_root, support_files, support_audit)
            guards.enter_context(reader.CapturedSourceLoaders(((support_root, support_files),), support_audit))
            sys.path.insert(0, str(support_root))
            runner.before_deadline(interval)
            yield parent, support, study, protocol
            parent.check_parent(); support.check_files(); study.check()
            source_audit.terminal(); support_audit.terminal(); references.terminal()
            runner.before_deadline(interval)
    finally:
        if support_root is not None and str(support_root) in sys.path:
            sys.path.remove(str(support_root))
        if finder in sys.meta_path:
            sys.meta_path.remove(finder)


def child_main(packet):
    runner, plan, plan_raw, _, captured = common(packet["plan"], packet["plan_sha256"])
    runner.shape(packet, {"plan", "plan_sha256", "task_id", "output", "launch_sha256"}, "original audit child")
    launch, _, command = checked_launch(runner, plan, packet, captured[SELF][0])
    output = Path(launch["output"])
    interval, owner_raw, supervisor = runner.owned_interval(output, launch, packet["launch_sha256"])
    require(command == list(sys.orig_argv), "original captured audit command differs")
    start = {"schema": SCHEMA, "task_id": packet["task_id"], "audit_id": launch["audit_id"],
             "launch_sha256": packet["launch_sha256"], "owner_request": pin(owner_raw),
             "owner_interval": interval, "supervisor": supervisor,
             "child": runner.process_identity(os.getpid()), "started_ns": time.monotonic_ns()}
    runner.create(output / "CHILD-START.json", encoded(start))
    result = {**deepcopy(start), "status": "failed", "audit_entered": False, "audit_result": None,
              "audit_origin": None, "actual_model_calls": 0, "qualified_task_label": "UNSETTLED",
              "evidence_authenticated": False, "whole_study_qualified": False}
    try:
        references = runner.References()
        require(references.read(launch["plan"]) == plan_raw, "original audit plan changed")
        references.read(launch["commitment_reference"])
        references.read(launch["public_task"])
        with captured_admission(runner, plan, interval, references) as (parent, support, study, protocol):
            result["protocol"] = protocol
            audit = importlib.import_module("tools.hia_maintenance_audit")
            result["audit_entered"] = True
            observed = audit.run_audit(plan_path=packet["plan"], expected_plan_sha256=packet["plan_sha256"],
                task_id=packet["task_id"], audit_id=launch["audit_id"], owner_interval=interval,
                admission=parent, support=support, commitment_reference=launch["commitment_reference"],
                private_reference=launch["private_reference"], output=output / "audit")
            result["status"] = observed["status"]
            result["audit_result"], audit_raw = runner.raw_evidence(output / "audit" / "AUDIT-RESULT.json")
            require(audit_raw == encoded(observed) + b"\n", "original complete audit result differs from returned observation")
            result["audit_origin"], _ = runner.raw_evidence(output / "audit" / "CELL-ORIGIN.json")
        result["complete_terminal_readback"] = True
    except BaseException as error:
        result["status"] = "unknown" if result["audit_entered"] else "refused"
        result["error"] = {"type": type(error).__name__, "message": str(error)[:2048]}
    finally:
        result["endpoint_ns"] = time.monotonic_ns()
        runner.create(output / "CHILD-RESULT.json", encoded(result))
    return 0 if result["status"] == "completed" else 2


def private_directory(path, *, create=False):
    if create:
        os.mkdir(path, 0o700)
    info = path.stat(follow_symlinks=False)
    require(path.resolve(strict=True) == path and stat.S_ISDIR(info.st_mode)
            and info.st_uid == os.geteuid() and stat.S_IMODE(info.st_mode) == 0o700,
            "owned private physical audit directory required")
    return (info.st_dev, info.st_ino, info.st_mode, info.st_uid, info.st_gid)


def terminal_links(runner, launch, launch_raw, command, originals, raw, documents):
    request_raw = raw["owner.json.request.json"]
    require(type(request_raw) is bytes and bool(request_raw), "original audit owner request is absent")
    request = runner.strict_json(request_raw)
    # Validate against the original start instant; this is terminal readback,
    # not permission to restart or republish an expired audit.
    interval = runner.validate_owner_request(request, launch, now_ns=request["started_ns"],
        current_boot=launch["boot_id"], command=command)
    owner = documents["owner.json"]
    require(type(owner) is dict and owner.get("parent_pid") == launch["launcher"]["pid"]
            and owner.get("request_sha256") == sha256(request_raw).hexdigest(), "owner receipt changed original request")
    child = documents["CHILD-RESULT.json"]
    if child is None:
        return
    require(child.get("schema") == SCHEMA and child.get("task_id") == launch["task_id"]
            and child.get("audit_id") == launch["audit_id"]
            and child.get("launch_sha256") == sha256(launch_raw).hexdigest()
            and encoded(child.get("owner_interval")) == encoded(interval)
            and child.get("owner_request") == pin(request_raw)
            and child.get("supervisor", {}).get("pid") == owner.get("supervisor_pid"),
            "original independent child does not bind its complete original owner")
    observed = documents["audit/AUDIT-RESULT.json"]
    if child.get("audit_result") is None:
        require(observed is None, "independent audit result is unlinked")
        return
    require(child.get("audit_result") == originals["audit/AUDIT-RESULT.json"]
            and child.get("audit_origin") == originals["audit/CELL-ORIGIN.json"],
            "original independent result/origin complete physical bytes changed")
    require(type(observed) is dict and observed.get("schema") == "hepta.hia.maintenance-independent-audit.v3"
            and observed.get("task_id") == launch["task_id"] and observed.get("audit_id") == launch["audit_id"]
            and encoded(observed.get("owner_interval")) == encoded(interval)
            and type(observed.get("model_calls")) is int and observed["model_calls"] == 0
            and observed.get("costs", {}).get("scope") == "independent_audit"
            and observed.get("costs", {}).get("original_deadline_ns") == interval["deadline_ns"],
            "actual audit changed its task, scope, model use or original owner interval")


def classify(runner, owner, request_raw, child, audit):
    if request_raw is None or not runner.complete_owner(owner, request_raw):
        return "unknown"
    if type(child) is not dict:
        return "unknown"
    if child.get("audit_entered") is False and child.get("status") == "refused":
        return "refused" if owner.get("status") == "QUALIFICATION_FAILED" else "unknown"
    if type(audit) is not dict or child.get("complete_terminal_readback") is not True:
        return "unknown"
    costs = audit.get("costs", {})
    if (type(costs) is not dict or costs.get("pending_phase") is not None
            or costs.get("model_usage_complete") is not True
            or type(costs.get("known_model_tokens")) is not int or costs["known_model_tokens"] != 0
            or audit.get("original_pending_mcp_request") is not None
            or audit.get("native_outcomes_complete") is not True):
        return "unknown"
    if (owner.get("status") == "OWNED_PROCESS_COMPLETED" and type(owner.get("returncode")) is int
            and owner["returncode"] == 0 and owner.get("exit_observed_before_deadline") is True
            and owner.get("timed_out") is False and child.get("status") == audit.get("status") == "completed"
            and costs.get("child_measurement_within_original_budget") is True):
        return "completed"
    if owner.get("status") == "QUALIFICATION_FAILED" and child.get("status") == audit.get("status") == "failed":
        return "failed"
    return "unknown"


def launch_audit(plan_path, expected_plan_sha256, task_id, commitment_reference):
    outer_started = time.monotonic_ns()
    runner, plan, plan_raw, plan_physical, captured = common(plan_path, expected_plan_sha256)
    row, public_tasks = task_selection(runner, plan, task_id)
    output = output_path(runner, plan, task_id)
    try:
        private_directory(output.parent, create=True)
    except FileExistsError:
        private_directory(output.parent)
    private_directory(output, create=True)  # Permanently consumes this task's one audit.
    private_directory(output / "private", create=True)
    pending_private = private_reference(runner, plan, task_id, commitment_reference, output, public_tasks)
    inventory, _, _ = runner.study_manifest(plan["study"])
    root = Path(plan["study"]["root"])
    owner_raw, owner_physical = runner.source_bytes(root, runner.OWNER, inventory["files"][runner.OWNER])
    require(sha256(owner_raw).hexdigest() == runner.OWNER_SHA256, "original 180+3 owner changed")
    launch = {"schema": SCHEMA, "plan": {"path": str(plan_path), **pin(plan_raw), "mode": stat.S_IMODE(plan_physical[2])},
        "task_id": task_id, "audit_id": audit_identity(task_id), "phase": row["phase"], "public_task": row["public"],
        "study": plan["study"], "output": str(output), "commitment_reference": commitment_reference,
        "private_reference": pending_private, "boot_id": runner.boot_id(),
        "launcher": runner.process_identity(os.getpid()), "created_ns": time.monotonic_ns(),
        "child_environment": deepcopy(runner.ENVIRONMENT), "bootstrap_reads": {
            "plan": plan_physical, "audit_runner": captured[SELF][1], "runner": captured[RUNNER][1], "owner": owner_physical},
        "pre_owner_admission_wall_ns": time.monotonic_ns() - outer_started,
        "pre_owner_cost_is_separately_recorded": True, "grants_extra_audit_budget": False}
    launch_raw = encoded(launch)
    runner.create(output / "LAUNCH.json", launch_raw)
    command = original_command(launch, launch_raw, captured[SELF][0])
    owner = runner.load_frozen(root, runner.OWNER, inventory["files"][runner.OWNER], "_hia_original_audit_owner")
    response, error = None, None
    try:
        response = owner.run_owned(command, cwd=root, env=launch["child_environment"],
            stdout_path=output / "child.stdout", stderr_path=output / "child.stderr",
            receipt_path=output / "owner.json", qualification_seconds=180, cleanup_seconds=3)
    except BaseException as failure:
        error = {"type": type(failure).__name__, "message": str(failure)[:2048]}
    originals, raw, documents = {}, {}, {}
    for name in ("owner.json", "owner.json.request.json", "owner.json.stdout.log", "owner.json.stderr.log",
                 "child.stdout", "child.stderr", "CHILD-START.json", "CHILD-RESULT.json",
                 "audit/AUDIT-RESULT.json", "audit/CELL-ORIGIN.json", "PUBLISHER-ATTEMPT.json", "PUBLISHER-RESULT.json"):
        try:
            originals[name], raw[name] = runner.raw_evidence(output / name)
        except BaseException as failure:
            originals[name] = {"path": str(output / name), "read_error": {"type": type(failure).__name__, "message": str(failure)[:2048]}}
            raw[name] = None
    for name in ("owner.json", "CHILD-RESULT.json", "audit/AUDIT-RESULT.json"):
        try:
            documents[name] = None if raw[name] is None else runner.strict_json(raw[name])
        except (ValueError, TypeError, UnicodeError):
            documents[name] = None
    status = "unknown"
    try:
        terminal_links(runner, launch, launch_raw, command, originals, raw, documents)
        status = classify(runner, documents["owner.json"], raw["owner.json.request.json"],
                          documents["CHILD-RESULT.json"], documents["audit/AUDIT-RESULT.json"])
        require(initial_read(plan_path) == (plan_raw, plan_physical)
                and initial_read(root / SELF) == captured[SELF] and initial_read(root / RUNNER) == captured[RUNNER]
                and runner.source_bytes(root, runner.OWNER, inventory["files"][runner.OWNER]) == (owner_raw, owner_physical)
                and runner.read_regular(output / "LAUNCH.json", LIMIT, 0o400)[0] == launch_raw,
                "original audit launch input custody changed")
    except BaseException as failure:
        error = error or {"type": type(failure).__name__, "message": str(failure)[:2048]}
        status = "unknown"
    if response is None or type(response.get("supervisor_returncode")) is not int or response["supervisor_returncode"] not in (0, 1) or error:
        status = "unknown"
    result = {"schema": SCHEMA, "status": status, "task_id": task_id, "audit_id": launch["audit_id"],
        "phase": row["phase"], "plan": launch["plan"], "launch_sha256": sha256(launch_raw).hexdigest(),
        "originals": originals, "original_owner_return": response, "launch_error": error,
        "pre_owner_admission_wall_ns": launch["pre_owner_admission_wall_ns"],
        "outer_observed_wall_ns": time.monotonic_ns() - outer_started,
        "original_interval_is_not_renewed": True, "automatically_retry_unknown": False,
        "serialized_receipts_are_not_independent_authentication": True,
        "evidence_authenticated": False, "qualified_task_label": "UNSETTLED", "whole_study_qualified": False}
    runner.create(output / "AUDIT-RUNNER-RESULT.json", encoded(result))
    return result


def live_owner(runner, launch, launch_raw, command):
    """Check real /proc identities and exact argv, never a reported PID alone."""
    output = Path(launch["output"])
    request_raw, _ = runner.read_regular(output / "owner.json.request.json", 262144, 0o600)
    request = runner.strict_json(request_raw)
    interval = runner.validate_owner_request(request, launch, now_ns=time.monotonic_ns(),
        current_boot=runner.boot_id(), command=command)
    start_raw, _ = runner.read_regular(output / "CHILD-START.json", LIMIT, 0o400)
    start = runner.strict_json(start_raw)
    require(start.get("schema") == SCHEMA and start.get("task_id") == launch["task_id"]
            and start.get("audit_id") == launch["audit_id"]
            and start.get("launch_sha256") == sha256(launch_raw).hexdigest()
            and start.get("owner_request") == pin(request_raw)
            and encoded(start.get("owner_interval")) == encoded(interval), "original live audit start changed")
    launcher, supervisor, child = (launch["launcher"], start["supervisor"], start["child"])
    for value in (launcher, supervisor, child):
        require(type(value.get("pid")) is int and value["pid"] > 0
                and encoded(runner.process_identity(value["pid"])) == encoded(value),
                "original live audit process identity changed")
    require(supervisor["ppid"] == launcher["pid"] and child["ppid"] == supervisor["pid"],
            "original live audit parent chain changed")
    owner_command = [sys.executable, "-I", "-S", "-B", str(Path(launch["study"]["root"]) / runner.OWNER),
        "--request", str(output / "owner.json.request.json"), "--request-sha256", sha256(request_raw).hexdigest()]
    for process, expected in ((supervisor, owner_command), (child, command)):
        actual = (Path("/proc") / str(process["pid"]) / "cmdline").read_bytes()
        require(actual == b"\0".join(part.encode() for part in expected) + b"\0", "original live audit argv changed")
    require(not (output / "owner.json").exists() and not (output / "CHILD-RESULT.json").exists(),
            "terminal audit cannot accept new private input")
    return interval, request_raw, start_raw


class PublicationAdmission:
    def __init__(self, token, *, runner, launch, launch_raw, command, interval, closed, ready_raw):
        require(token is _PUBLICATION, "actual live owner and physical four-submission gate required")
        self.runner, self.launch, self.launch_raw, self.command = runner, deepcopy(launch), launch_raw, list(command)
        self.interval, self.closed, self.ready_raw = deepcopy(interval), closed, ready_raw
        self.parent_physical = private_directory(Path(launch["private_reference"]["path"]).parent)
        self.used = False

    def check(self):
        require(not self.used, "private publication capability is single use")
        interval, _, _ = live_owner(self.runner, self.launch, self.launch_raw, self.command)
        require(encoded(interval) == encoded(self.interval), "private publication attempted to renew the audit interval")
        self.closed.check_files()
        require(private_directory(Path(self.launch["private_reference"]["path"]).parent) == self.parent_physical,
                "original private publication directory changed")
        current, _ = self.runner.read_regular(Path(self.launch["output"]) / "audit" / "PRIVATE-INPUT-READY.json", LIMIT, 0o400)
        require(current == self.ready_raw, "original private readiness bytes changed")
        self.runner.before_deadline(self.interval)


def publication_admission(runner, plan, launch, launch_raw, command, interval, parent, support):
    module = importlib.import_module("tools.hia_maintenance_submissions")
    closed = module.read_submissions(launch["plan"]["path"], launch["plan"]["sha256"], launch["task_id"],
        admission=parent, support=support, deadline_ns=interval["deadline_ns"])
    for arm in closed.arms.values():
        cleanup = arm["owner"]["cleanup"]
        require(cleanup["started_ns"] + cleanup["elapsed_ns"] <= interval["origin_ns"],
                "private publication preceded the end of an original learner owner")
    ready_raw, _ = runner.read_regular(Path(launch["output"]) / "audit" / "PRIVATE-INPUT-READY.json", LIMIT, 0o400)
    ready = runner.strict_json(ready_raw)
    expected = {"schema": "hepta.hia.maintenance-private-input-ready.v3", "task_id": launch["task_id"],
        "phase": closed.phase, "plan_sha256": launch["plan"]["sha256"],
        "submissions_sha256": sha256(encoded(closed.binding)).hexdigest(),
        "audit_commitment_sha256": plan["audit_commitment_sha256"], "private_reference": launch["private_reference"],
        "original_deadline_ns": interval["deadline_ns"], "original_boot_id": interval["boot_id"],
        "ready_ns": ready.get("ready_ns"), "private_path_was_absent_before_submission_admission": True}
    require(encoded(ready) == encoded(expected) and type(ready["ready_ns"]) is int
            and interval["origin_ns"] <= ready["ready_ns"] <= time.monotonic_ns() < interval["deadline_ns"],
            "private readiness is not bound to all actual original submissions and owner")
    target = Path(launch["private_reference"]["path"])
    require(not os.path.lexists(target), "original private input was already published")
    admission = PublicationAdmission(_PUBLICATION, runner=runner, launch=launch, launch_raw=launch_raw,
        command=command, interval=interval, closed=closed, ready_raw=ready_raw)
    admission.check()
    return admission


def read_stream(descriptor, reference, deadline_ns):
    """No stdin byte is read before publication admission; exact EOF required."""
    pieces, total = [], 0
    while True:
        left = (deadline_ns - time.monotonic_ns()) / 1e9
        require(left > 0, "original audit deadline expired while receiving private input")
        readable, _, _ = select.select([descriptor], [], [], left)
        require(bool(readable), "original audit deadline expired before private input EOF")
        piece = os.read(descriptor, min(1 << 20, reference["bytes"] + 1 - total))
        if not piece:
            break
        pieces.append(piece); total += len(piece)
        require(total <= reference["bytes"], "private stream exceeds its original complete extent")
    raw = b"".join(pieces)
    require(pin(raw) == {key: reference[key] for key in ("bytes", "sha256")}, "private stream changed its preregistered bytes")
    return raw


def atomic_private(path, raw):
    """Expose only complete 0400 bytes using Linux RENAME_NOREPLACE."""
    require(sys.platform == "linux", "atomic private publication requires Linux")
    parent = path.parent
    private_directory(parent)
    temporary = parent / "PUBLISHING.json"
    descriptor = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC, 0o600)
    try:
        with os.fdopen(descriptor, "wb", closefd=False) as stream:
            stream.write(raw); stream.flush()
            os.fchmod(descriptor, 0o400); os.fsync(descriptor)
        require(initial_read(temporary)[0] == raw, "complete private publication staging changed")
        libc = ctypes.CDLL(None, use_errno=True)
        rename = libc.renameat2
        rename.argtypes = [ctypes.c_int, ctypes.c_char_p, ctypes.c_int, ctypes.c_char_p, ctypes.c_uint]
        rename.restype = ctypes.c_int
        result = rename(-100, os.fsencode(temporary), -100, os.fsencode(path), 1)
        if result:
            raise OSError(ctypes.get_errno(), "private publication cannot replace any existing input")
        parent_fd = os.open(parent, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC)
        try:
            os.fsync(parent_fd)
        finally:
            os.close(parent_fd)
    finally:
        os.close(descriptor)
        if temporary.exists():
            temporary.unlink()


def publication_timing(started, ended, interval):
    require(type(started) is type(ended) is int and 0 <= started <= ended
            and type(interval["origin_ns"]) is type(interval["deadline_ns"]) is int
            and interval["deadline_ns"] - interval["origin_ns"] == WORK_NS,
            "original publication and owner timing required")
    origin, deadline = interval["origin_ns"], interval["deadline_ns"]
    cleanup_end = deadline + 3_000_000_000
    parts = {
        "before_allowed_work_window_ns": max(0, min(ended, origin) - started),
        "within_allowed_work_window_ns": max(0, min(ended, deadline) - max(started, origin)),
        "within_allowed_cleanup_window_ns": max(0, min(ended, cleanup_end) - max(started, deadline)),
        "after_allowed_cleanup_window_ns": max(0, ended - max(started, cleanup_end))}
    require(sum(parts.values()) == ended - started, "publication wall was omitted or charged twice")
    return {"start_ns": started, "end_ns": ended, "outer_observed_wall_ns": ended - started, **parts,
        "actual_owner_end_is_not_assumed": True,
        "requires_actual_owner_end_for_complete_cost_union": True,
        "final_receipt_serialization_is_outside_endpoint": True}


def publication_helper(runner, plan):
    manifest, _, _ = runner.study_manifest(plan["study"])
    require(PUBLICATION_OWNER in manifest["files"], "publication adapter must be in the original complete study freeze")
    return runner.load_frozen(Path(plan["study"]["root"]), PUBLICATION_OWNER,
        manifest["files"][PUBLICATION_OWNER], "_hia_original_publication_adapter")


def publication_command(launch, publication_raw, self_raw):
    packet = {"plan": launch["plan"]["path"], "plan_sha256": launch["plan"]["sha256"],
        "task_id": launch["task_id"], "output": launch["output"],
        "launch_sha256": launch["audit_launch_sha256"], "publication_launch_sha256": sha256(publication_raw).hexdigest()}
    return [sys.executable, "-I", "-B", "-c", bootstrap(self_raw, packet,
        Path(launch["study"]["root"]) / SELF, entry="publication_child_main")]


def owned_publication(runner, helper, plan, launch, launch_raw, command, interval, packet, self_raw):
    output = Path(launch["output"])
    publication_raw, _ = runner.read_regular(output / "PUBLISHER-LAUNCH.json", LIMIT, 0o400)
    publication = runner.canonical(publication_raw, packet["publication_launch_sha256"], "original publication launch")
    staged = {**launch["private_reference"], "path": str(output / "publisher-owner" / "INPUT.json")}
    require(publication.get("schema") == SCHEMA and publication.get("task_id") == launch["task_id"]
            and publication.get("output") == launch["output"] and publication.get("study") == plan["study"]
            and publication.get("plan") == launch["plan"]
            and publication.get("audit_launch_sha256") == sha256(launch_raw).hexdigest()
            and encoded(publication.get("original_audit_interval")) == encoded(interval)
            and publication.get("staged_input") == staged
            and publication.get("child_environment") == runner.ENVIRONMENT
            and publication.get("audit_runner_source") == pin(self_raw),
            "original publisher changed its source, staged bytes, task or audit interval")
    request_path = output / "publisher-owner" / "owner.json.request.json"
    request_raw, _ = runner.read_regular(request_path, 262144, 0o600)
    request = runner.strict_json(request_raw)
    owned = helper.request_interval(request, interval)
    expected = publication_command(publication, publication_raw, self_raw)
    require(request.get("command") == expected == list(sys.orig_argv)
            and request.get("cwd") == plan["study"]["root"] and request.get("env") == runner.ENVIRONMENT
            and request.get("parent_pid") == publication["launcher"]["pid"]
            and request.get("stdout_path") == str(output / "publisher-owner" / "stdout")
            and request.get("stderr_path") == str(output / "publisher-owner" / "stderr")
            and request.get("receipt_path") == str(output / "publisher-owner" / "owner.json")
            and publication["created_ns"] <= request["started_ns"] <= time.monotonic_ns() < interval["deadline_ns"],
            "actual publication worker is not covered by its original exact-deadline request")
    supervisor = runner.process_identity(os.getppid())
    launcher = runner.process_identity(publication["launcher"]["pid"])
    require(encoded(launcher) == encoded(publication["launcher"])
            and supervisor["ppid"] == launcher["pid"], "original publication launcher/supervisor identity changed")
    owner_command = [sys.executable, "-I", "-S", "-B", str(Path(plan["study"]["root"]) / runner.OWNER),
        "--request", str(request_path), "--request-sha256", sha256(request_raw).hexdigest()]
    actual = (Path("/proc") / str(supervisor["pid"]) / "cmdline").read_bytes()
    require(actual == b"\0".join(item.encode() for item in owner_command) + b"\0",
            "publication worker did not enter the unchanged source-bound supervisor")
    return publication, staged, {"publication_launch_sha256": packet["publication_launch_sha256"],
        "request": pin(request_raw), "owner_interval": owned, "supervisor": supervisor,
        "worker": runner.process_identity(os.getpid())}


def publication_child_main(packet):
    require(type(packet) is dict and set(packet) == {"plan", "plan_sha256", "task_id", "output",
            "launch_sha256", "publication_launch_sha256"}, "original owned publication packet required")
    result = publish_private(packet["plan"], packet["plan_sha256"], packet["task_id"],
        packet["launch_sha256"], publication_packet=packet)
    return 0 if result["status"] == "completed" else 2


def publish_private(plan_path, expected_plan_sha256, task_id, launch_sha256, *, publication_packet):
    publication_started = time.monotonic_ns()
    runner, plan, plan_raw, _, captured = common(plan_path, expected_plan_sha256)
    output = output_path(runner, plan, task_id)
    packet = {"plan": str(plan_path), "plan_sha256": expected_plan_sha256, "task_id": task_id,
              "output": str(output), "launch_sha256": launch_sha256}
    launch, launch_raw, command = checked_launch(runner, plan, packet, captured[SELF][0])
    interval, request_raw, start_raw = live_owner(runner, launch, launch_raw, command)
    helper = publication_helper(runner, plan)
    publication, staged_reference, owned = owned_publication(runner, helper, plan, launch, launch_raw,
        command, interval, publication_packet, captured[SELF][0])
    attempt = {"schema": SCHEMA, "task_id": task_id, "launch_sha256": launch_sha256,
        "owner_request": pin(request_raw), "child_start": pin(start_raw), "interval": interval,
        "publisher": runner.process_identity(os.getpid()), "started_ns": publication_started,
        "publisher_source": pin(captured[SELF][0]), "common_runner_source": pin(captured[RUNNER][0]),
        "owned_publication": owned, "staged_input": staged_reference,
        "one_permanent_attempt": True, "reads_committed_input_only_after_physical_submission_admission": True}
    runner.create(output / "PUBLISHER-ATTEMPT.json", encoded(attempt))
    result = {**attempt, "status": "unknown", "committed_input_read": False, "private_input_published": False,
        "model_calls": 0, "evidence_authenticated": False, "whole_study_qualified": False}
    try:
        references = runner.References()
        require(references.read(launch["plan"]) == plan_raw, "publisher original plan changed")
        references.read(launch["commitment_reference"])
        references.read(launch["public_task"])
        with captured_admission(runner, plan, interval, references) as (parent, support, study, _):
            admission = publication_admission(runner, plan, launch, launch_raw, command, interval, parent, support)
            result["physical_submissions_sha256"] = sha256(encoded(admission.closed.binding)).hexdigest()
            require(publication["physical_submissions_sha256"] == result["physical_submissions_sha256"],
                    "owned publisher's independent full read differs from original external preparation")
            result["committed_input_read_started_ns"] = time.monotonic_ns()
            result["committed_input_read"] = None
            raw = references.read(staged_reference)
            result["committed_input_read"] = True
            result["complete_private_input"] = pin(raw)
            admission.check()
            admission.used = True
            atomic_private(Path(launch["private_reference"]["path"]), raw)
            result["private_input_published"] = True
            result["private_input_published_ns"] = time.monotonic_ns()
            readback, physical = runner.read_reference(launch["private_reference"])
            require(readback == raw, "published complete private input changed")
            result["private_physical"] = physical
            runner.before_deadline(interval)
        result["status"] = "completed"
    except BaseException as error:
        result["error"] = {"type": type(error).__name__, "message": str(error)[:2048]}
    finally:
        result["endpoint_ns"] = time.monotonic_ns()
        result["outer_observed_wall_ns"] = result["endpoint_ns"] - publication_started
        result["publication_timing"] = publication_timing(publication_started, result["endpoint_ns"], interval)
        runner.create(output / "PUBLISHER-RESULT.json", encoded(result))
    return result


def launch_publication(plan_path, expected_plan_sha256, task_id, launch_sha256, *, descriptor=0):
    """Own publication to its real exit, keeping the original audit deadline."""
    outer_started = time.monotonic_ns()
    runner, plan, plan_raw, _, captured = common(plan_path, expected_plan_sha256)
    output = output_path(runner, plan, task_id)
    packet = {"plan": str(plan_path), "plan_sha256": expected_plan_sha256, "task_id": task_id,
        "output": str(output), "launch_sha256": launch_sha256}
    launch, launch_raw, command = checked_launch(runner, plan, packet, captured[SELF][0])
    interval, request_raw, start_raw = live_owner(runner, launch, launch_raw, command)
    owner_output = output / "publisher-owner"
    private_directory(owner_output, create=True)  # No replacement publication after any failure.
    helper = publication_helper(runner, plan)
    helper_raw, _ = runner.source_bytes(Path(plan["study"]["root"]), PUBLICATION_OWNER,
        runner.study_manifest(plan["study"])[0]["files"][PUBLICATION_OWNER])
    preparation = {"schema": SCHEMA, "task_id": task_id, "audit_launch_sha256": launch_sha256,
        "plan": launch["plan"], "study": plan["study"], "output": str(output),
        "owner_request": pin(request_raw), "child_start": pin(start_raw), "original_audit_interval": interval,
        "launcher": runner.process_identity(os.getpid()), "started_ns": outer_started,
        "audit_runner_source": pin(captured[SELF][0]), "common_runner_source": pin(captured[RUNNER][0]),
        "publication_owner_source": pin(helper_raw), "private_stdin_read": False}
    runner.create(output / "PUBLISHER-PREPARATION.json", encoded(preparation))
    result = {**deepcopy(preparation), "status": "unknown", "private_input_published": False,
        "original_owner_return": None, "originals": {}, "evidence_authenticated": False,
        "whole_study_qualified": False, "automatically_retry_unknown": False}
    response = publication = publication_raw = None
    try:
        references = runner.References()
        require(references.read(launch["plan"]) == plan_raw, "original publication plan changed")
        references.read(launch["commitment_reference"]); references.read(launch["public_task"])
        with captured_admission(runner, plan, interval, references) as (parent, support, study, _):
            admitted = publication_admission(runner, plan, launch, launch_raw, command, interval, parent, support)
            result["physical_submissions_sha256"] = sha256(encoded(admitted.closed.binding)).hexdigest()
            result["ready_record"] = pin(admitted.ready_raw)
            result["private_stdin_read_started_ns"] = time.monotonic_ns()
            result["private_stdin_read"] = None
            raw = read_stream(descriptor, launch["private_reference"], interval["deadline_ns"])
            result["private_stdin_read"] = True
            result["complete_private_input"] = pin(raw)
            admitted.check()
            admitted.used = True
        # Preparing the exact input does not perform publication. The fresh
        # owned worker independently repeats admission before reading it.
        runner.before_deadline(interval)
        staged_reference = {**launch["private_reference"], "path": str(owner_output / "INPUT.json")}
        atomic_private(Path(staged_reference["path"]), raw)
        require(runner.read_reference(staged_reference)[0] == raw, "complete staged private input changed")
        publication = {"schema": SCHEMA, "task_id": task_id, "audit_launch_sha256": launch_sha256,
            "plan": launch["plan"], "study": plan["study"], "output": str(output),
            "original_audit_interval": interval, "staged_input": staged_reference,
            "launcher": preparation["launcher"], "created_ns": time.monotonic_ns(),
            "child_environment": deepcopy(runner.ENVIRONMENT), "audit_runner_source": pin(captured[SELF][0]),
            "common_runner_source": pin(captured[RUNNER][0]), "publication_owner_source": pin(helper_raw),
            "physical_submissions_sha256": result["physical_submissions_sha256"],
            "ready_record": result["ready_record"], "private_stdin_read_started_ns": result["private_stdin_read_started_ns"],
            "pre_owner_observed_wall_ns": time.monotonic_ns() - outer_started}
        publication_raw = encoded(publication)
        runner.create(output / "PUBLISHER-LAUNCH.json", publication_raw)
        result["publication_launch_sha256"] = sha256(publication_raw).hexdigest()
        child_command = publication_command(publication, publication_raw, captured[SELF][0])
        response = helper.run_until(child_command, owner_source=Path(plan["study"]["root"]) / runner.OWNER,
            cwd=Path(plan["study"]["root"]), env=runner.ENVIRONMENT, output=owner_output, audit_interval=interval)
        result["original_owner_return"] = response
        owner_raw, _ = runner.read_regular(owner_output / "owner.json", 4 << 20, 0o600)
        owner_request, _ = runner.read_regular(owner_output / "owner.json.request.json", 262144, 0o600)
        owner = runner.strict_json(owner_raw)
        require(helper.complete_owner(owner, owner_request, interval)
                and response.get("receipt_sha256") == sha256(owner_raw).hexdigest()
                and {key: value for key, value in response.items() if key not in {"receipt_sha256", "supervisor_returncode"}} == owner
                and type(response.get("supervisor_returncode")) is int,
                "original publication supervisor is not completely terminal")
        worker_raw, _ = runner.read_regular(output / "PUBLISHER-RESULT.json", LIMIT, 0o400)
        worker = runner.strict_json(worker_raw)
        require(worker.get("schema") == SCHEMA and worker.get("task_id") == task_id
                and worker.get("launch_sha256") == launch_sha256
                and worker.get("owned_publication", {}).get("publication_launch_sha256") == result["publication_launch_sha256"]
                and worker["owned_publication"]["request"] == pin(owner_request)
                and worker["owned_publication"]["supervisor"]["pid"] == owner["supervisor_pid"]
                and worker["owned_publication"]["worker"]["pid"] == owner["qualification_pid"],
                "publication terminal worker is not the child covered by the actual supervisor")
        result["private_input_published"] = worker.get("private_input_published") is True
        result["worker_result"] = pin(worker_raw)
        if (owner.get("status") == "OWNED_PROCESS_COMPLETED" and type(owner.get("returncode")) is int
                and owner["returncode"] == 0 and owner.get("exit_observed_before_deadline") is True
                and owner.get("timed_out") is False and response["supervisor_returncode"] == 0
                and worker.get("status") == "completed" and result["private_input_published"]
                and worker.get("committed_input_read") is True):
            result["status"] = "completed"
        else:
            result["status"] = "failed" if owner.get("status") == "QUALIFICATION_FAILED" else "unknown"
        if result["private_input_published"]:
            require(runner.read_reference(launch["private_reference"])[0] == raw, "complete published private bytes changed")
    except BaseException as error:
        result["status"] = "unknown"
        result["error"] = {"type": type(error).__name__, "message": str(error)[:2048]}
    finally:
        for name in ("PUBLISHER-PREPARATION.json", "PUBLISHER-LAUNCH.json", "PUBLISHER-ATTEMPT.json", "PUBLISHER-RESULT.json",
                     "publisher-owner/owner.json", "publisher-owner/owner.json.request.json",
                     "publisher-owner/owner.json.stdout.log", "publisher-owner/owner.json.stderr.log",
                     "publisher-owner/stdout", "publisher-owner/stderr", "publisher-owner/INPUT.json", "private/INPUT.json"):
            try:
                row, unused = runner.raw_evidence(output / name)
                result["originals"][name] = row
            except BaseException as error:
                result["originals"][name] = {"path": str(output / name), "read_error": type(error).__name__}
                result["status"] = "unknown"
        result["endpoint_ns"] = time.monotonic_ns()
        result["publication_timing"] = publication_timing(outer_started, result["endpoint_ns"], interval)
        result["outer_observed_wall_ns"] = result["endpoint_ns"] - outer_started
        result["original_absolute_deadline_not_renewed"] = True
        result["final_receipt_serialization_is_outside_endpoint"] = True
        runner.create(output / "PUBLISHER-OWNER-RESULT.json", encoded(result))
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("launch", "publish"))
    parser.add_argument("--plan", type=Path, required=True)
    parser.add_argument("--plan-sha256", required=True)
    parser.add_argument("--task-id", required=True)
    parser.add_argument("--commitment-reference", type=Path)
    parser.add_argument("--launch-sha256")
    args = parser.parse_args()
    if args.mode == "launch":
        require(args.commitment_reference is not None and args.launch_sha256 is None,
                "launch requires one public digest-manifest reference and no private input")
        reference_raw, _ = initial_read(args.commitment_reference, 65536)
        reference = json.loads(reference_raw)
        result = launch_audit(args.plan, args.plan_sha256, args.task_id, reference)
    else:
        require(args.launch_sha256 is not None and args.commitment_reference is None,
                "publication requires the original live launch digest")
        result = launch_publication(args.plan, args.plan_sha256, args.task_id, args.launch_sha256)
    print(json.dumps({key: result.get(key) for key in ("schema", "task_id", "status", "launch_error", "error",
        "private_input_published", "qualified_task_label", "whole_study_qualified")}, sort_keys=True))
    return 0 if result["status"] == "completed" else 1


if __name__ == "__main__":
    raise SystemExit(main())
