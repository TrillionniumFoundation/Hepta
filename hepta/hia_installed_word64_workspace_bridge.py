"""Fresh controller transport for one explicit installed word64 operation.

Only public original Worker bytes and the already-issued context enter this
bridge. It does not discover an outer Worker deadline. It projects the context
deadline once and preserves the original independent 120/180 second owners.
Every generated target stays unexecuted.
"""
from __future__ import annotations

from hashlib import sha256
import json
import os
from pathlib import Path
import re
import signal
import stat
import sys
import threading
import time
from uuid import uuid4

if __name__ == "__main__" and __package__ in (None, ""):
    here = Path(__file__).resolve(strict=True)
    package = here.parent
    if not (sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode
            and package.name == "hepta" and (package / "_data").is_dir()
            and (package / "_data").resolve(strict=True) == package / "_data"
            and not (package.parent / "pyproject.toml").exists()
            and not any(name == "hepta" or name.startswith("hepta.") for name in sys.modules)):
        raise RuntimeError("fresh isolated installed controller required")
    sys.path.insert(0, str(package.parent))
    from hepta.hia_installed_word64_workspace_bridge import main
    raise SystemExit(main())

from . import hia_installed_word64_workspace_owner as native
from . import hia_word64_workspace_process_owner as process_owner
from .hia_installed_word64_workspace_selection import (
    InstalledWord64Selection, PROFILE, selected_word64_workspace, original_worker_request,
)
from .hia_agent_store import wire as agent_wire

SCHEMA = "hepta.audit.installed-word64-controller-request.v1"
BINDING_SCHEMA = "hepta.audit.installed-word64-controller-child.v1"
RESULT_SCHEMA = "hepta.audit.installed-word64-controller-result.v1"
ADMISSION_SCHEMA = "hepta.audit.installed-word64-controller-admission.v1"
MAX_RETAINED_BYTES = 64 << 20
MAX_CONTROLLER_FILES = 14
_TOKEN = object()
require, same, digest, wire, decode = native.require, native.same, native.digest, native.wire, native.decode
integer, hash_value = native.integer, native.hash_value
CONTROLLER_FILES = frozenset((
    "controller-request.json", "worker-request.original.json", "context.original.json", "workspace.json",
    "owner.json", "owner.json.request.json", "owner.json.stdout.log", "owner.json.stderr.log",
    "controller.stdout.raw", "controller.stderr.raw", "controller-binding.json", "controller-result.json",
))


def _original_worker(raw, context_ref, operation):
    value = decode(raw)
    require(type(value) is dict and set(value) == {
        "schema", "tool", "arguments", "request_sha256", "profile_sha256", "catalog_sha256"}
        and value["schema"] == "hia-agent-worker-request-v1"
        and all(hash_value(value[key]) for key in ("request_sha256", "profile_sha256", "catalog_sha256"))
        and value["request_sha256"] == digest(agent_wire({key: item for key, item in value.items()
                                                         if key != "request_sha256"}))
        and type(value["arguments"]) is dict
        and same(value["arguments"].get("context"), context_ref)
        and value["tool"] in (("hia_emit",) if operation == "full_compile" else
                             (("hia_candidate",) if operation == "assembly_graph_admit"
                              else ("hia_candidate", "hia_verify"))),
        "original Worker stdin does not bind this context and operation")
    if value["tool"] == "hia_candidate":
        change = value["arguments"].get("change")
        require(type(change) is dict and change.get("kind") == "import"
                and change.get("format") == ("hia-asm-workspace.v1" if operation == "assembly_graph_admit"
                                             else "core-workspace-json.v1"),
                "graph admission requires its original explicit source format")
    if value["tool"] == "hia_verify":
        require(same(value["arguments"].get("subject"), {"kind": "core"})
                and same(value["arguments"].get("claims"), ["core_admission"]),
                "graph re-admission cannot become another verification claim")
    return value


def project_context(service, context):
    """One conservative epoch-to-monotonic projection; no outer-owner remainder."""
    start = time.monotonic_ns()
    remaining_ms = service._remaining_ms(context)
    require(type(remaining_ms) is int and remaining_ms > 0, "original context is expired")
    row = service.store.db.execute("SELECT * FROM contexts WHERE id=?", (context["ref"]["id"],)).fetchone()
    require(row is not None and row["sha256"] == context["ref"]["sha256"],
            "original server context row changed")
    original_ref = decode(row["artifact"])
    original, metadata = service.store.get(original_ref, kind="context")
    document = decode(original)
    require(digest(original) == context["ref"]["sha256"]
            and same(document, {key: value for key, value in context.items() if key != "ref"})
            and same(document["installation"], service.identities),
            "original context artifact or installation differs")
    created = int(row["created_ns"])
    total = context["budget"]["max_total_wall_ms"]
    require(integer(created, minimum=1) and integer(total, minimum=1), "original context epoch budget required")
    epoch_deadline = created + total * 1_000_000
    deadline = min(start + remaining_ms * 1_000_000, start + 180_000_000_000)
    require(time.time_ns() < epoch_deadline and time.monotonic_ns() < deadline,
            "context expired during its sole conservative projection")
    return {"context_ref": context["ref"], "context_artifact": original_ref,
        "context_bytes": len(original), "context_sha256": digest(original),
        "context_created_epoch_ns": created, "context_deadline_epoch_ns": epoch_deadline,
        "projection_started_monotonic_ns": start, "remaining_ms_observed": remaining_ms,
        "projected_deadline_ns": deadline, "deadline_scope": "original-context-conservative-projection",
        "outer_Worker_deadline_available": False}, original


def command(request, request_sha, folder):
    return [request["interpreter"]["launch"], "-I", "-S", "-B",
        request["implementation"]["hepta/hia_installed_word64_workspace_bridge.py"]["path"],
        "--controller", "--output", str(folder), "--request-sha256", request_sha]


def validate_request(value):
    require(type(value) is dict and set(value) == {
        "schema", "invocation", "operation", "wrapper_path", "wrapper_sha256", "selection",
        "implementation", "workspace", "expected_core", "entry", "worker_request", "context",
        "worker", "boot", "interpreter", "directory_identity", "projected_deadline_ns",
        "controller_seconds", "cleanup_seconds", "context_deadline_epoch_ns"},
        "closed fresh-controller request required")
    require(value["schema"] == SCHEMA and value["operation"] in ("graph_admit", "assembly_graph_admit", "full_compile")
            and type(value["invocation"]) is str and re.fullmatch("[0-9a-f]{32}", value["invocation"])
            and type(value["wrapper_path"]) is str and Path(value["wrapper_path"]).is_absolute()
            and hash_value(value["wrapper_sha256"])
            and type(value["entry"]) is str and re.fullmatch("[A-Za-z_][A-Za-z0-9_]{0,63}", value["entry"])
            and integer(value["controller_seconds"], minimum=29, maximum=180)
            and type(value["cleanup_seconds"]) is int and value["cleanup_seconds"] == 3
            and integer(value["projected_deadline_ns"], minimum=1)
            and integer(value["context_deadline_epoch_ns"], minimum=1),
            "controller operation, selection, entry or original limits differ")
    for key, name, limit in (("workspace", "workspace.json", 8 << 20),
                             ("worker_request", "worker-request.original.json", 8 << 20)):
        row = value[key]
        require(type(row) is dict and set(row) == {"name", "bytes", "sha256"}
                and row["name"] == name and integer(row["bytes"], minimum=1, maximum=limit)
                and hash_value(row["sha256"]), "original controller input pin differs")
    expected = value["expected_core"]
    require((value["operation"] in ("graph_admit", "assembly_graph_admit") and expected is None)
            or (value["operation"] == "full_compile" and type(expected) is dict
                and set(expected) == {"name", "bytes", "sha256"}
                and expected["name"] == "expected-core.json"
                and integer(expected["bytes"], minimum=1, maximum=8 << 20)
                and hash_value(expected["sha256"])), "exact issued Core pin required")
    projection = value["context"]
    require(type(projection) is dict and set(projection) == {
        "context_ref", "context_artifact", "context_bytes", "context_sha256",
        "context_created_epoch_ns", "context_deadline_epoch_ns", "projection_started_monotonic_ns",
        "remaining_ms_observed", "projected_deadline_ns", "deadline_scope", "outer_Worker_deadline_available"}
        and projection["deadline_scope"] == "original-context-conservative-projection"
        and projection["outer_Worker_deadline_available"] is False
        and integer(projection["context_bytes"], minimum=1, maximum=1 << 20)
        and hash_value(projection["context_sha256"])
        and integer(projection["context_created_epoch_ns"], minimum=1)
        and same(projection["projected_deadline_ns"], value["projected_deadline_ns"])
        and same(projection["context_deadline_epoch_ns"], value["context_deadline_epoch_ns"])
        and integer(projection["projection_started_monotonic_ns"], minimum=1)
        and integer(projection["remaining_ms_observed"], minimum=1)
        and projection["projected_deadline_ns"] == min(
            projection["projection_started_monotonic_ns"] + projection["remaining_ms_observed"] * 1_000_000,
            projection["projection_started_monotonic_ns"] + 180_000_000_000),
        "controller replaced or renewed the original context projection")
    return value


def controller_names(directory, request, *, phase):
    directory.check()
    names = set()
    with os.scandir(directory.fd) as entries:
        for item in entries:
            require(len(names) < MAX_CONTROLLER_FILES + 1, "controller inventory is not finite")
            native._Directory.name(item.name)
            info = item.stat(follow_symlinks=False)
            if item.name == "native":
                require(stat.S_ISDIR(info.st_mode) and info.st_uid == os.geteuid()
                        and stat.S_IMODE(info.st_mode) == 0o700, "one private native child directory required")
            else:
                require(stat.S_ISREG(info.st_mode) and info.st_uid == os.geteuid() and info.st_nlink == 1,
                        "controller published a link, extra directory or special file")
            names.add(item.name)
    require(phase in ("child_returning", "worker_after_terminal"),
            "explicit controller publication phase required")
    expected = set(CONTROLLER_FILES) | {"native"}
    if phase == "child_returning":
        # run_owned creates its request and four streams before launch. Its
        # supervisor publishes owner.json only after this child has exited.
        expected.remove("owner.json")
    if request["expected_core"] is not None:
        expected.add("expected-core.json")
    require(names == expected, "controller closed output inventory differs for its actual publication phase")
    directory.check()
    return frozenset(names)


class _ControllerInvocationContext:
    """Issued only by the fresh controller after its real supervisor is bound."""
    def __init__(self, token, selection, directory, request, raw, process_raw, binding):
        require(token is _TOKEN, "private fresh controller context required")
        self.selection, self.directory, self.request = selection, directory, request
        self.raw, self.process_raw, self.binding = raw, process_raw, binding
        self.owner = (os.getpid(), threading.get_ident())
        self.active = True
        self.deadline_ns = decode(process_raw)["deadline_ns"]

    def check(self):
        require(self.active is True and self.owner == (os.getpid(), threading.get_ident())
                and same(native.process_identity(os.getpid()), self.binding["controller"])
                and same(native.process_identity(os.getppid()), self.binding["supervisor"])
                and same(native.boot_and_namespace(), self.request["boot"])
                and same(dict(os.environ), native.CLEAN_ENV) and Path.cwd() == self.directory.path
                and time.monotonic_ns() < self.deadline_ns <= self.request["projected_deadline_ns"]
                and time.time_ns() < self.request["context_deadline_epoch_ns"],
                "fresh controller birth, origin or original context deadline changed")
        native.original_scope_inactive()
        self.directory.check()
        require(self.directory.capture_file(self.directory.path / "controller-request.json",
                                            native.MAX_REQUEST_BYTES).raw == self.raw
                and self.directory.capture_file(self.directory.path / "owner.json.request.json",
                                                process_owner.MAX_REQUEST_BYTES).raw == self.process_raw,
                "actual controller requests changed")
        self.selection.check()
        require(same(self.selection.identity(), self.request["selection"])
                and same(native.package_bindings(self.selection.original), self.request["implementation"]),
                "controller installed source selection changed")


def _payload_binding(worker, workspace, canonical=None, *, completed=False):
    """Bind actual original stdin to these bytes before and after ownership."""
    require(type(workspace) is bytes and 0 < len(workspace) <= 8 << 20
            and type(completed) is bool, "bounded original workspace bytes required")
    arguments = worker["arguments"]
    if worker["tool"] == "hia_candidate":
        reference = arguments["change"].get("source")
        require(type(reference) is dict and set(reference) == {"id", "sha256", "uri"}
                and all(type(reference[key]) is str and reference[key] for key in reference)
                and hash_value(reference["sha256"])
                and reference["sha256"] == digest(workspace),
                "original import source does not name the actual workspace bytes")
    else:
        reference = arguments.get("candidate")
        require(type(reference) is dict and set(reference) == {"id", "sha256", "uri"}
                and all(type(reference[key]) is str and reference[key] for key in reference)
                and hash_value(reference["sha256"]),
                "original verify/emit request has no exact issued candidate reference")
        require(canonical is None or (type(canonical) is bytes and 0 < len(canonical) <= 8 << 20
                and digest(canonical) == reference["sha256"]),
                "original requested candidate does not name the actual canonical Core")
        require(not completed or type(canonical) is bytes,
                "completed verify/emit admission lacks its exact original candidate bytes")
        require(worker["tool"] != "hia_emit" or type(canonical) is bytes,
                "full compilation must bind the actual requested candidate before launch")


def _read_inputs(directory, request):
    values = {}
    for field in ("workspace", "worker_request", "expected_core"):
        pin = request[field]
        if pin is None:
            values[field] = None
            continue
        raw = directory.capture_file(directory.path / pin["name"], 8 << 20).raw
        require(len(raw) == pin["bytes"] and digest(raw) == pin["sha256"],
                "original controller input bytes differ")
        values[field] = raw
    projection = request["context"]
    raw = directory.capture_file(directory.path / "context.original.json", 1 << 20).raw
    require(len(raw) == projection["context_bytes"] and digest(raw) == projection["context_sha256"]
            and projection["context_artifact"]["sha256"] == digest(raw)
            and projection["context_ref"]["sha256"] == digest(raw),
            "original server context bytes differ")
    context = decode(raw)
    require(type(context) is dict and context.get("word64_workspace_profile") == PROFILE
            and context.get("word64_workspace_entry") == request["entry"]
            and context.get("baseline_program") is None
            and same(context.get("foreign_buffer_exports"), [])
            and context.get("compile_only") is True and context.get("execution_workload") is False
            and integer(context["budget"]["max_total_wall_ms"], minimum=1)
            and request["context_deadline_epoch_ns"] == projection["context_created_epoch_ns"]
                + context["budget"]["max_total_wall_ms"] * 1_000_000,
            "original context is not this bounded compile-only workspace")
    worker = _original_worker(values["worker_request"], projection["context_ref"], request["operation"])
    require(worker["catalog_sha256"] == context["catalog_sha256"],
            "actual Worker request catalog differs from the original context")
    _payload_binding(worker, values["workspace"], values["expected_core"])
    return values, context


def _process_request(directory, request, request_sha):
    raw = directory.capture_file(directory.path / "owner.json.request.json",
                                 process_owner.MAX_REQUEST_BYTES).raw
    value = decode(raw)
    require(type(value) is dict and set(value) == {
        "schema", "command", "cwd", "env", "stdout_path", "stderr_path", "receipt_path",
        "parent_pid", "started_ns", "deadline_ns", "qualification_seconds", "cleanup_seconds",
        "implementation_sha256"}
        and value["schema"] == process_owner.SCHEMA
        and same(value["command"], command(request, request_sha, directory.path))
        and value["cwd"] == str(directory.path) and same(value["env"], native.CLEAN_ENV)
        and value["stdout_path"] == str(directory.path / "controller.stdout.raw")
        and value["stderr_path"] == str(directory.path / "controller.stderr.raw")
        and value["receipt_path"] == str(directory.path / "owner.json")
        and type(value["parent_pid"]) is int and value["parent_pid"] == request["worker"]["pid"]
        and type(value["qualification_seconds"]) is int
        and value["qualification_seconds"] == request["controller_seconds"]
        and type(value["cleanup_seconds"]) is int and value["cleanup_seconds"] == 3
        and integer(value["started_ns"], minimum=1) and integer(value["deadline_ns"], minimum=1)
        and value["deadline_ns"] - value["started_ns"] == request["controller_seconds"] * 1_000_000_000
        and request["context"]["projection_started_monotonic_ns"] <= value["started_ns"]
        and value["deadline_ns"] + 8_000_000_000 <= request["projected_deadline_ns"]
        and value["implementation_sha256"]
            == request["implementation"]["hepta/hia_word64_workspace_process_owner.py"]["sha256"],
        "original controller supervisor request, identity or bounded deadline differs")
    return value, raw


def admit_controller(directory, request_sha):
    require(sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode
            and sys.platform == "linux" and os.uname().machine == "x86_64"
            and signal.getsignal(signal.SIGCHLD) == signal.SIG_DFL
            and same(dict(os.environ), native.CLEAN_ENV) and Path.cwd() == directory.path
            and not process_owner.children(),
            "fresh isolated single-threaded controller without children required")
    native.original_scope_inactive()
    raw = directory.capture_file(directory.path / "controller-request.json", native.MAX_REQUEST_BYTES).raw
    require(digest(raw) == request_sha, "controller original request digest differs")
    request = validate_request(decode(raw))
    require(same(list(directory.identity), request["directory_identity"])
            and same(native.boot_and_namespace(), request["boot"])
            and time.monotonic_ns() < request["projected_deadline_ns"]
            and time.time_ns() < request["context_deadline_epoch_ns"],
            "controller original directory, boot or context deadline differs")
    process, process_raw = _process_request(directory, request, request_sha)
    controller = native.process_identity(os.getpid())
    supervisor = native.process_identity(controller["ppid"])
    worker = native.process_identity(supervisor["ppid"])
    require(same(worker, request["worker"]) and controller["sid"] == controller["pgid"] == supervisor["pid"]
            and supervisor["sid"] == supervisor["pgid"] == supervisor["pid"]
            and not (directory.path / "owner.json").exists()
            and process["started_ns"] <= time.monotonic_ns() < process["deadline_ns"],
            "fresh controller does not belong to its actual Worker supervisor")
    expected = [request["interpreter"]["launch"], "-I", "-S", "-B",
        request["implementation"]["hepta/hia_word64_workspace_process_owner.py"]["path"],
        "--request", str(directory.path / "owner.json.request.json"),
        "--request-sha256", digest(process_raw)]
    require(native.proc_bytes("/proc/%d/cmdline" % supervisor["pid"], 65536)
                == b"\0".join(part.encode() for part in expected) + b"\0"
            and native.proc_bytes("/proc/self/cmdline", 65536)
                == b"\0".join(part.encode() for part in process["command"]) + b"\0"
            and same(native.interpreter_binding(), request["interpreter"])
            and native.physical(Path("/proc/%d/exe" % supervisor["pid"]).stat())
                == tuple(request["interpreter"]["identity"]),
            "actual controller interpreter or supervisor argv differs")
    selected = InstalledWord64Selection(request["wrapper_path"], request["wrapper_sha256"])
    require(same(selected.identity(), request["selection"])
            and same(native.package_bindings(selected.original), request["implementation"]),
            "fresh controller selected a different installed source")
    inputs, context = _read_inputs(directory, request)
    require(time.monotonic_ns() < process["deadline_ns"], "controller admission exhausted its original owner")
    binding = {"schema": BINDING_SCHEMA, "operation": request["operation"],
        "outer_request_sha256": request_sha, "process_request_sha256": digest(process_raw),
        "worker_request_sha256": request["worker_request"]["sha256"],
        "context_ref": request["context"]["context_ref"],
        "context_deadline_epoch_ns": request["context_deadline_epoch_ns"],
        "projected_deadline_ns": request["projected_deadline_ns"],
        "owned_controller_deadline_ns": process["deadline_ns"],
        "wrapper_sha256": request["wrapper_sha256"], "controller": controller,
        "supervisor": supervisor, "worker": worker, "boot": request["boot"]}
    directory.write("controller-binding.json", wire(binding))
    issued = _ControllerInvocationContext(_TOKEN, selected, directory, request, raw, process_raw, binding)
    issued.check()
    return issued, inputs


def controller(output, request_sha):
    # The nested native child retains the original CPU/address-space/stack
    # limits. This controller maps no image and never calls a target.
    os.umask(0o077)
    initial = native.regular_file(Path(output) / "controller-request.json", native.MAX_REQUEST_BYTES)
    require(digest(initial.raw) == request_sha, "controller request changed before admission")
    request = validate_request(decode(initial.raw))
    directory = native._Directory(Path(output), request["projected_deadline_ns"])
    context = None
    result = {"schema": RESULT_SCHEMA, "status": "HOLD", "request_sha256": request_sha,
              "target_image_executed": False, "machine_refinement_proved": False}
    try:
        context, inputs = admit_controller(directory, request_sha)
        context.check()
        if request["operation"] == "assembly_graph_admit":
            admitted = native.admit_assembly_in_owned_process(
                context.selection.original, inputs["workspace"], request["entry"], directory.path / "native",
                deadline_ns=context.deadline_ns, controller_context=context)
        elif request["operation"] == "graph_admit":
            admitted = native.admit_graph_in_owned_process(
                context.selection.original, inputs["workspace"], request["entry"], directory.path / "native",
                deadline_ns=context.deadline_ns, controller_context=context)
        else:
            admitted = native.compile_in_owned_process(
                context.selection.original, inputs["workspace"], request["entry"], directory.path / "native",
                deadline_ns=context.deadline_ns, expected_canonical_core=inputs["expected_core"],
                controller_context=context)
        context.check()
        expected_status = ("OWNED_GRAPH_CORE_ADMITTED_UNEXECUTED" if request["operation"] in ("graph_admit", "assembly_graph_admit")
                           else "OWNED_WORKSPACE_COMPILED_UNEXECUTED")
        require(admitted["status"] == expected_status, "native operation has no actual terminal admission")
        raw = native.regular_file(directory.path / "native" / "admission.json", native.MAX_REQUEST_BYTES)
        require(same(decode(raw.raw), admitted), "native admission return differs from original bytes")
        core_original = native.regular_file(directory.path / "native" / "complete-core.json", 8 << 20).raw
        worker = _original_worker(inputs["worker_request"], request["context"]["context_ref"], request["operation"])
        _payload_binding(worker, inputs["workspace"], core_original, completed=True)
        result.update(status="RETURNED_AWAITING_WORKER_ADMISSION",
            controller_binding_sha256=digest(wire(context.binding)),
            native_admission_sha256=digest(raw.raw), native_request_sha256=admitted["request_sha256"],
            operation=request["operation"], source_unchanged=True)
        directory.write("controller-result.json", wire(result))
        controller_names(directory, request, phase="child_returning")
        return 0
    except BaseException as error:
        result.update(error={"type": type(error).__name__, "message": str(error)[:4096]})
        if time.monotonic_ns() < request["projected_deadline_ns"] and not (directory.path / "controller-result.json").exists():
            directory.write("controller-result.json", wire(result))
        return 1
    finally:
        if context is not None:
            context.active = False
        directory.close()


def _terminal(directory, request, request_sha, owner):
    terminal = directory.capture_file(directory.path / "owner.json", 4 << 20)
    raw_owner = decode(terminal.raw)
    require(type(owner) is dict and type(raw_owner) is dict
            and set(owner) == set(raw_owner) | {"supervisor_returncode", "receipt_sha256"}
            and same({key: value for key, value in owner.items()
                      if key not in ("supervisor_returncode", "receipt_sha256")}, raw_owner)
            and owner["receipt_sha256"] == digest(terminal.raw),
            "actual outer owner return differs from its original terminal")
    cleanup = owner.get("cleanup")
    require(owner.get("schema") == process_owner.SCHEMA
            and owner.get("status") == "OWNED_PROCESS_COMPLETED"
            and type(owner.get("returncode")) is int and owner["returncode"] == 0
            and type(owner.get("supervisor_returncode")) is int and owner["supervisor_returncode"] == 0
            and owner.get("qualification_started") is True and owner.get("subreaper_enabled") is True
            and owner.get("timed_out") is False and owner.get("exit_observed_before_deadline") is True
            and type(owner.get("qualification_seconds")) is int
            and owner["qualification_seconds"] == request["controller_seconds"]
            and type(owner.get("cleanup_seconds")) is int and owner["cleanup_seconds"] == 3
            and owner.get("event_overflow") is False and same(owner.get("interrupted_signals"), [])
            and type(cleanup) is dict and cleanup.get("complete") is True
            and cleanup.get("observed_echild") is True and cleanup.get("leader_reaped") is True
            and cleanup.get("deadline_exceeded") is False and same(cleanup.get("errors"), [])
            and same(cleanup.get("remaining_direct_children"), [])
            and integer(cleanup.get("elapsed_ns")) and cleanup["elapsed_ns"] < 3_000_000_000,
            "outer controller terminal, cancellation or ECHILD is not complete")
    process, process_raw = _process_request(directory, request, request_sha)
    require(owner.get("request_sha256") == digest(process_raw)
            and owner.get("implementation_sha256") == process["implementation_sha256"]
            and type(owner.get("parent_pid")) is int and owner["parent_pid"] == request["worker"]["pid"],
            "outer original request or implementation differs")
    binding_raw = directory.capture_file(directory.path / "controller-binding.json", native.MAX_REQUEST_BYTES).raw
    binding = decode(binding_raw)
    require(type(binding) is dict and set(binding) == {
        "schema", "operation", "outer_request_sha256", "process_request_sha256", "worker_request_sha256",
        "context_ref", "context_deadline_epoch_ns", "projected_deadline_ns", "owned_controller_deadline_ns",
        "wrapper_sha256", "controller", "supervisor", "worker", "boot"}
        and binding["schema"] == BINDING_SCHEMA and binding["operation"] == request["operation"]
        and binding["outer_request_sha256"] == request_sha
        and binding["process_request_sha256"] == digest(process_raw)
        and binding["worker_request_sha256"] == request["worker_request"]["sha256"]
        and same(binding["context_ref"], request["context"]["context_ref"])
        and same(binding["context_deadline_epoch_ns"], request["context_deadline_epoch_ns"])
        and same(binding["projected_deadline_ns"], request["projected_deadline_ns"])
        and same(binding["owned_controller_deadline_ns"], process["deadline_ns"])
        and binding["wrapper_sha256"] == request["wrapper_sha256"]
        and same(binding["worker"], request["worker"]) and same(binding["boot"], request["boot"]),
        "outer controller live binding differs from the actual invocation")
    child, supervisor = binding["controller"], binding["supervisor"]
    for row in (child, supervisor):
        require(type(row) is dict and set(row) == {"pid", "ppid", "pgid", "sid", "start_ticks"}
                and all(integer(value, minimum=1) for value in row.values()),
                "outer actual process birth required")
    require(type(owner.get("qualification_pid")) is int and type(owner.get("supervisor_pid")) is int
            and child["pid"] == owner["qualification_pid"]
            and child["ppid"] == supervisor["pid"] == owner["supervisor_pid"]
            and supervisor["ppid"] == request["worker"]["pid"]
            and child["sid"] == child["pgid"] == supervisor["sid"] == supervisor["pgid"] == supervisor["pid"],
            "outer actual supervisor and controller lineage differs")
    inventory, events = owner.get("direct_and_adopted_children"), owner.get("events")
    require(type(inventory) is list and sum(same(row, child) for row in inventory) == 1
            and type(events) is list and len(events) <= process_owner.MAX_EVENTS,
            "outer actual child birth inventory is absent or duplicated")
    exits = [row for row in events if type(row) is dict and row.get("kind") == "qualification_exit_observed"]
    reaps = [row for row in events if type(row) is dict and row.get("kind") == "owned_child_reaped"
             and row.get("pid") == child["pid"]]
    require(len(exits) == len(reaps) == 1 and type(exits[0].get("pid")) is int
            and exits[0]["pid"] == child["pid"]
            and type(exits[0].get("si_code")) is int and exits[0]["si_code"] == os.CLD_EXITED
            and type(exits[0].get("si_status")) is int and exits[0]["si_status"] == 0
            and integer(exits[0].get("monotonic_ns"))
            and process["started_ns"] <= exits[0]["monotonic_ns"] < process["deadline_ns"]
            and type(reaps[0].get("returncode")) is int and reaps[0]["returncode"] == 0
            and type(reaps[0].get("start_ticks")) is int and reaps[0]["start_ticks"] == child["start_ticks"],
            "outer kernel exit observation or actual reaping differs")
    return binding, process, exits[0]["monotonic_ns"]


def _retain_completed_files(directory, request):
    """Read originals completely only after both owner gates; never load their payload."""
    controller_names(directory, request, phase="worker_after_terminal")
    result, total = {}, 0
    inner = native._Directory(directory.path / "native", request["projected_deadline_ns"])
    try:
        for prefix, held, names in (("", directory, sorted(CONTROLLER_FILES | (
                {"expected-core.json"} if request["expected_core"] is not None else set()))),
                ("native/", inner, sorted(inner.names()))):
            for name in names:
                item = held.capture_file(held.path / name, (64 << 20) + 96, allow_empty=True)
                total += len(item.raw)
                require(total <= MAX_RETAINED_BYTES, "complete retained operation exceeds its bounded original bytes")
                result[prefix + name] = item.raw
        inner.recheck()
        directory.recheck()
        controller_names(directory, request, phase="worker_after_terminal")
        return result
    finally:
        inner.close()


def invoke(service, context, workspace, entry, output, *, operation, expected_core=None):
    """One new owned operation, bound to the original validated Worker stdin."""
    selected = service.word64_workspace
    require(type(selected) is InstalledWord64Selection and selected_word64_workspace() is selected
            and operation in ("graph_admit", "assembly_graph_admit", "full_compile") and type(workspace) is bytes
            and 0 < len(workspace) <= 8 << 20
            and type(entry) is str and re.fullmatch("[A-Za-z_][A-Za-z0-9_]{0,63}", entry)
            and signal.getsignal(signal.SIGCHLD) == signal.SIG_DFL,
            "explicit selected Worker invocation required")
    require((operation in ("graph_admit", "assembly_graph_admit") and expected_core is None)
            or (operation == "full_compile" and type(expected_core) is bytes and 0 < len(expected_core) <= 8 << 20),
            "full compilation requires its issued original Core")
    selected.check_selection()
    service._budget(context)
    worker_raw = original_worker_request()
    original_worker = _original_worker(worker_raw, context["ref"], operation)
    _payload_binding(original_worker, workspace, expected_core)
    projection, context_raw = project_context(service, context)
    deadline = projection["projected_deadline_ns"]
    implementation = native.package_bindings(selected.original)
    identity, worker, executable = selected.identity(), native.process_identity(os.getpid()), native.interpreter_binding()
    output = Path(output)
    require(output.is_absolute() and output.parent.resolve(strict=True) == output.parent
            and output.name not in ("", ".", ".."), "new canonical controller directory required")
    parent_fd = native.open_directory(output.parent)
    try:
        os.mkdir(output.name, 0o700, dir_fd=parent_fd)
    finally:
        os.close(parent_fd)
    directory = native._Directory(output, deadline)
    admission = {"schema": ADMISSION_SCHEMA, "status": "HOLD", "operation": operation,
        "target_image_executed": False, "machine_refinement_proved": False,
        "outer_Worker_deadline_available": False}
    try:
        require(directory.names() == frozenset(), "controller directory was not newly empty")
        directory.write("workspace.json", workspace, read_only=True)
        directory.write("worker-request.original.json", worker_raw, read_only=True)
        directory.write("context.original.json", context_raw, read_only=True)
        if expected_core is not None:
            directory.write("expected-core.json", expected_core, read_only=True)
        selected.check_selection()
        require(same(native.package_bindings(selected.original), implementation)
                and same(selected.identity(), identity) and same(native.interpreter_binding(), executable)
                and same(native.process_identity(os.getpid()), worker),
                "Worker origin or installed source changed before the controller request")
        seconds = (deadline - time.monotonic_ns() - 10_000_000_000) // 1_000_000_000
        require(integer(seconds, minimum=29, maximum=180),
                "original context cannot accommodate the unchanged 20+3 native owner")
        request = {"schema": SCHEMA, "invocation": uuid4().hex, "operation": operation,
            "wrapper_path": str(selected.path), "wrapper_sha256": selected.sha256, "selection": identity,
            "implementation": dict(sorted(implementation.items())),
            "workspace": {"name": "workspace.json", "bytes": len(workspace), "sha256": digest(workspace)},
            "expected_core": (None if expected_core is None else {
                "name": "expected-core.json", "bytes": len(expected_core), "sha256": digest(expected_core)}),
            "entry": entry, "worker_request": {"name": "worker-request.original.json",
                "bytes": len(worker_raw), "sha256": digest(worker_raw)},
            "context": projection, "worker": worker, "boot": native.boot_and_namespace(),
            "interpreter": executable, "directory_identity": list(directory.identity),
            "projected_deadline_ns": deadline, "controller_seconds": seconds,
            "cleanup_seconds": 3, "context_deadline_epoch_ns": projection["context_deadline_epoch_ns"]}
        validate_request(request)
        request_raw = wire(request)
        require(len(request_raw) <= native.MAX_REQUEST_BYTES, "controller request exceeds its fixed source bound")
        directory.write("controller-request.json", request_raw, read_only=True)
        directory.recheck()
        require(deadline - time.monotonic_ns() >= seconds * 1_000_000_000 + 8_000_000_000
                and time.time_ns() < request["context_deadline_epoch_ns"],
                "original context expired before any new controller launch")
        owner = process_owner.run_owned(command(request, digest(request_raw), output),
            cwd=output, env=native.CLEAN_ENV, stdout_path=output / "controller.stdout.raw",
            stderr_path=output / "controller.stderr.raw", receipt_path=output / "owner.json",
            qualification_seconds=seconds, cleanup_seconds=3)
        admission["owner"] = owner
        # No native product/mutable output is read before the outer actual
        # kernel, terminal, descendant cleanup and ECHILD gate.
        binding, process, exit_ns = _terminal(directory, request, digest(request_raw), owner)
        returned_raw = directory.capture_file(output / "controller-result.json", native.MAX_REQUEST_BYTES).raw
        returned = decode(returned_raw)
        require(type(returned) is dict and returned.get("schema") == RESULT_SCHEMA
                and returned.get("status") == "RETURNED_AWAITING_WORKER_ADMISSION"
                and returned.get("request_sha256") == digest(request_raw)
                and returned.get("controller_binding_sha256") == digest(wire(binding))
                and returned.get("source_unchanged") is True and returned.get("operation") == operation
                and returned.get("target_image_executed") is False
                and returned.get("machine_refinement_proved") is False,
                "controller has no matching completed result")
        inner = native.review_completed_operation(selected.original, output / "native", deadline_ns=deadline,
            controller_binding=binding, workspace=workspace, expected_core=expected_core, operation=operation)
        inner_original = native.regular_file(output / "native" / "admission.json", native.MAX_REQUEST_BYTES)
        require(returned.get("native_admission_sha256") == digest(inner_original.raw)
                and same(decode(inner_original.raw), inner)
                and returned.get("native_request_sha256") == inner["request_sha256"],
                "controller returned a different inner original admission")
        files = _retain_completed_files(directory, request)
        _payload_binding(original_worker, workspace, files["native/complete-core.json"], completed=True)
        selected.check_selection()
        service._budget(context)
        require(same(selected.identity(), identity)
                and same(native.package_bindings(selected.original), implementation)
                and same(native.process_identity(os.getpid()), worker)
                and same(native.interpreter_binding(), executable)
                and time.monotonic_ns() < deadline,
                "actual Worker, source or original context changed during completed admission")
        admission.update(status="OWNED_CONTROLLER_AND_NATIVE_ADMITTED_UNEXECUTED",
            request_sha256=digest(request_raw), controller_result_sha256=digest(returned_raw),
            controller_binding_sha256=digest(wire(binding)), inner_admission_sha256=digest(inner_original.raw),
            original_context_projection=projection, selection=identity,
            actual_controller_terminal_and_ECHILD=True, actual_native_terminal_and_ECHILD=True,
            complete_guarded_output_recheck=True, original_file_pins={
                name: {"bytes": len(raw), "sha256": digest(raw)} for name, raw in sorted(files.items())})
        directory.write("worker-admission.json", wire(admission))
        files["worker-admission.json"] = directory.capture_file(
            output / "worker-admission.json", native.MAX_REQUEST_BYTES).raw
        require(sum(len(raw) for raw in files.values()) <= MAX_RETAINED_BYTES,
                "final complete admission original exceeds its retained bound")
        service._budget(context)
        return {"admission": admission, "inner": inner, "files": files,
            "canonical_core": files["native/complete-core.json"],
            "image": files.get("native/compiled.elf"), "descriptor": files.get("native/compiled.abi")}
    except BaseException as error:
        admission.update(status="HOLD", error={"type": type(error).__name__, "message": str(error)[:4096]})
        if time.monotonic_ns() < deadline and not (output / "worker-admission.json").exists():
            directory.write("worker-admission.json", wire(admission))
        raise
    finally:
        directory.close()


def main(argv=None):
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--controller", action="store_true", required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--request-sha256", required=True)
    args = parser.parse_args(argv)
    require(args.controller is True and hash_value(args.request_sha256), "explicit fixed controller entry required")
    return controller(args.output, args.request_sha256)


if __name__ == "__main__":
    raise SystemExit(main())
