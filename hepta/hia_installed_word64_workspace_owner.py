"""Explicit installed four-role composition with a fresh owned child.

This private entry is not a Worker/MCP profile and never runs the linked target.
The parent admits mutable outputs only after the unchanged 20+3 owner terminal
and ECHILD. Historical generation records never substitute for this invocation.
"""
from __future__ import annotations

from hashlib import sha256
import json
import os
from pathlib import Path
import re
import resource
import signal
import stat
import struct
import sys
import threading
import time
from uuid import uuid4

# A direct -I -S -B launch may add only its own installed package parent.
# The canonical import avoids a second context class under __main__.
if __name__ == "__main__" and __package__ in (None, ""):
    here = Path(__file__).resolve(strict=True)
    package = here.parent
    if not (sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode
            and package.name == "hepta"
            and (package / "_data").is_dir()
            and (package / "_data").resolve(strict=True) == package / "_data"
            and not (package.parent / "pyproject.toml").exists()
            and not any(name == "hepta" or name.startswith("hepta.") for name in sys.modules)):
        raise RuntimeError("fresh isolated installed package entry required")
    sys.path.insert(0, str(package.parent))
    from hepta.hia_installed_word64_workspace_owner import main
    raise SystemExit(main())

from .hia_installed_m3_core_producer import InstalledM3Selection
from .hia_installed_word64_owner_view import InstalledM3FourRoleView, ROLES, owner_specs
from . import hia_word64_workspace_process_owner as process_owner

SCHEMA = "hepta.audit.installed-word64-owned-request.v1"
OPERATION_SCHEMA = "hepta.audit.installed-word64-owned-operation.v1"
BINDING_SCHEMA = "hepta.audit.installed-word64-live-child.v1"
NATIVE_SCHEMA = "hepta.audit.installed-word64-native-result.v1"
ADMISSION_SCHEMA = "hepta.audit.installed-word64-owned-admission.v1"
QUALIFICATION_SECONDS = 20
CLEANUP_SECONDS = 3
CONTROLLER_SECONDS = 180
MAX_REQUEST_BYTES = 1 << 20
MAX_NATIVE_BYTES = 1 << 20
MAX_OUTPUT_FILES = 1024
MAX_CALLS = 192
CLEAN_ENV = {"PATH": "/usr/bin:/bin", "LANG": "C", "LC_ALL": "C",
             "TZ": "UTC", "PYTHONDONTWRITEBYTECODE": "1"}
IMPLEMENTATION_FILES = (
    "hepta/hia_installed_word64_workspace_owner.py",
    "hepta/hia_installed_word64_owner_view.py",
    "hepta/hia_word64_workspace_owned.py",
    "hepta/hia_word64_workspace_process_owner.py",
    "hepta/hia_word64_workspace_products.py",
    "hepta/hia_word64_workspace_protocol.py",
    "hepta/hia_word64_workspace_pipeline.py",
    "hepta/hia_word64_workspace_transport.py",
    "hepta/hia_installed_word64_workspace_selection.py",
    "hepta/hia_installed_word64_workspace_bridge.py",
    "hepta/hia_installed_word64_workspace_agent.py",
    "hepta/hia_installed_word64_assembly.py",
    "hepta/hia_assembly_workspace_native.py",
    "hepta/hia_assembly_core_native.py",
    "hepta/hia_assembly_source_positions.py",
)
FIXED_OUTPUT_FILES = frozenset((
    "request.json", "workspace.json", "owner.json", "owner.json.request.json",
    "owner.json.stdout.log", "owner.json.stderr.log",
    "child.stdout.raw", "child.stderr.raw", "child-process-binding.json",
    "native-result.json", "installed-word64-selection.before.json",
    "installed-word64-selection.after.json", "graph.facts.bin", "graph.result.bin",
    "complete-core.json", "workspace-binding.json", "linker.input.bin",
    "compiled.linked", "compiled.elf", "compiled.abi",
))
_CONTEXT_TOKEN = object()


def require(value, message):
    if not value:
        raise ValueError(message)


def digest(raw):
    return sha256(raw).hexdigest()


def wire(value):
    return (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()


def same(left, right):
    return wire(left) == wire(right)


def decode(raw):
    def pairs(items):
        result = {}
        for key, value in items:
            require(key not in result, "duplicate JSON key")
            result[key] = value
        return result

    def invalid(_value):
        raise ValueError("non-finite JSON value")

    return json.loads(raw, object_pairs_hook=pairs, parse_constant=invalid)


def integer(value, *, minimum=0, maximum=(1 << 63) - 1):
    return type(value) is int and minimum <= value <= maximum


def hash_value(value):
    return type(value) is str and re.fullmatch(r"[0-9a-f]{64}", value) is not None


def physical(info):
    return (info.st_dev, info.st_ino, info.st_mode, info.st_uid, info.st_gid,
            info.st_nlink, info.st_size, info.st_mtime_ns, info.st_ctime_ns)


def directory_identity(info):
    return (info.st_dev, info.st_ino, info.st_mode, info.st_uid, info.st_gid)


def open_directory(path):
    require(type(path) is Path or isinstance(path, Path), "directory path required")
    require(path.is_absolute() and path.resolve(strict=True) == path, "canonical absolute directory required")
    fd = os.open("/", os.O_RDONLY | os.O_DIRECTORY | os.O_CLOEXEC)
    try:
        for name in path.parts[1:]:
            following = os.open(name, os.O_RDONLY | os.O_DIRECTORY | os.O_CLOEXEC | os.O_NOFOLLOW, dir_fd=fd)
            os.close(fd)
            fd = following
        return fd
    except BaseException:
        os.close(fd)
        raise


class _Capture:
    def __init__(self, path, raw, identity):
        self.path, self.raw, self.identity = path, raw, identity

    def pin(self):
        return {"bytes": len(self.raw), "sha256": digest(self.raw), "identity": list(self.identity)}


class _Directory:
    """One held, private directory; no nested outputs and no file-byte cache."""
    def __init__(self, path, deadline_ns):
        require(integer(deadline_ns, minimum=1), "absolute caller deadline required")
        self.path, self.deadline_ns = Path(path), deadline_ns
        self.fd = open_directory(self.path)
        self.identity = directory_identity(os.fstat(self.fd))
        self.pins = {}
        try:
            info = os.fstat(self.fd)
            require(stat.S_ISDIR(info.st_mode) and info.st_uid == os.geteuid()
                    and stat.S_IMODE(info.st_mode) == 0o700, "owned 0700 output directory required")
            self.check()
        except BaseException:
            self.close()
            raise

    def check(self):
        require(time.monotonic_ns() < self.deadline_ns, "original caller deadline exhausted")
        current = open_directory(self.path)
        try:
            require(directory_identity(os.fstat(current)) == self.identity
                    and directory_identity(os.fstat(self.fd)) == self.identity,
                    "owned output directory was replaced")
        finally:
            os.close(current)

    @staticmethod
    def name(name):
        require(type(name) is str and name not in ("", ".", "..")
                and Path(name).name == name and "/" not in name and "\0" not in name,
                "one closed flat output name required")

    def capture_file(self, path, limit, *, allow_empty=False):
        path = Path(path)
        require(path.parent == self.path, "capture escapes its owned directory")
        self.name(path.name)
        require(integer(limit, minimum=1, maximum=(64 << 20) + 96), "original capture extent required")
        self.check()
        fd = os.open(path.name, os.O_RDONLY | os.O_CLOEXEC | os.O_NONBLOCK | os.O_NOFOLLOW, dir_fd=self.fd)
        try:
            before = os.fstat(fd)
            require(stat.S_ISREG(before.st_mode) and before.st_uid == os.geteuid()
                    and stat.S_IMODE(before.st_mode) in (0o400, 0o600)
                    and before.st_nlink == 1 and (allow_empty or before.st_size > 0)
                    and before.st_size <= limit, "owned bounded single-link regular output required")
            chunks, count = [], 0
            while True:
                self.check()
                block = os.read(fd, min(65536, limit + 1 - count))
                if not block:
                    break
                chunks.append(block)
                count += len(block)
                require(count <= limit, "output grew beyond its original bound")
            raw = b"".join(chunks)
            after = os.fstat(fd)
            named = os.stat(path.name, dir_fd=self.fd, follow_symlinks=False)
            require(physical(before) == physical(after) == physical(named)
                    and len(raw) == before.st_size, "owned output changed during its complete read")
        finally:
            os.close(fd)
        self.check()
        item = _Capture(path, raw, physical(before))
        old = self.pins.get(path.name)
        pin = item.pin()
        if old is not None:
            require(same(pin, old["pin"]), "previously captured output changed")
        else:
            self.pins[path.name] = {"pin": pin, "limit": limit, "allow_empty": allow_empty}
        return item

    def write(self, name, raw, *, read_only=False):
        self.name(name)
        require(type(raw) is bytes and 0 < len(raw) <= 8 << 20, "bounded original control bytes required")
        self.check()
        fd = os.open(name, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC,
                     0o600, dir_fd=self.fd)
        try:
            offset = 0
            while offset < len(raw):
                self.check()
                amount = os.write(fd, raw[offset:offset + 65536])
                require(amount > 0, "original control write incomplete")
                offset += amount
            if read_only:
                os.fchmod(fd, 0o400)
            os.fsync(fd)
        finally:
            os.close(fd)
        os.fsync(self.fd)
        self.check()
        item = self.capture_file(self.path / name, len(raw))
        require(item.raw == raw, "original control complete readback differs")
        return item

    def names(self):
        self.check()
        names = []
        with os.scandir(self.fd) as entries:
            for entry in entries:
                self.check()
                require(len(names) < MAX_OUTPUT_FILES, "closed output inventory exceeds its bound")
                self.name(entry.name)
                info = entry.stat(follow_symlinks=False)
                require(stat.S_ISREG(info.st_mode) and info.st_uid == os.geteuid()
                        and info.st_nlink == 1, "unlisted directory, link or special output")
                names.append(entry.name)
        self.check()
        return frozenset(names)

    def recheck(self):
        for name, row in tuple(self.pins.items()):
            self.capture_file(self.path / name, row["limit"], allow_empty=row["allow_empty"])
        self.check()

    def close(self):
        if self.fd is not None:
            os.close(self.fd)
            self.fd = None


def regular_file(path, limit):
    path = Path(path)
    require(path.is_absolute() and path.resolve(strict=True) == path, "canonical implementation path required")
    directory = open_directory(path.parent)
    fd = None
    try:
        fd = os.open(path.name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC, dir_fd=directory)
        before = os.fstat(fd)
        require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1
                and before.st_uid in (0, os.geteuid()) and not before.st_mode & 0o022
                and 0 < before.st_size <= limit, "bounded immutable implementation required")
        chunks, count = [], 0
        while True:
            block = os.read(fd, min(65536, limit + 1 - count))
            if not block:
                break
            chunks.append(block)
            count += len(block)
            require(count <= limit, "implementation exceeded its extent")
        raw = b"".join(chunks)
        require(len(raw) == before.st_size and physical(before) == physical(os.fstat(fd))
                == physical(os.stat(path.name, dir_fd=directory, follow_symlinks=False))
                and path.resolve(strict=True) == path, "implementation bytes or named identity changed")
        return _Capture(path, raw, physical(before))
    finally:
        if fd is not None:
            os.close(fd)
        os.close(directory)


def proc_bytes(path, maximum):
    require(type(path) is str and path.startswith("/proc/") and integer(maximum, minimum=1),
            "bounded fixed proc read required")
    fd = os.open(path, os.O_RDONLY | os.O_CLOEXEC | os.O_NONBLOCK | os.O_NOFOLLOW)
    try:
        first = os.fstat(fd)
        raw = os.read(fd, maximum + 1)
        last = os.fstat(fd)
        require(len(raw) <= maximum and first.st_dev == last.st_dev and first.st_ino == last.st_ino,
                "bounded process metadata changed")
        return raw
    finally:
        os.close(fd)


def process_identity(pid):
    require(integer(pid, minimum=1, maximum=2147483647), "actual positive process identifier required")
    raw = proc_bytes("/proc/%d/stat" % pid, 65536)
    end = raw.rfind(b")")
    require(raw.startswith((str(pid) + " (").encode()) and end >= 0, "process stat identity differs")
    fields = raw[end + 2:].split()
    require(len(fields) >= 20, "process stat is incomplete")
    result = {"pid": pid, "ppid": int(fields[1]), "pgid": int(fields[2]),
              "sid": int(fields[3]), "start_ticks": int(fields[19])}
    require(all(integer(value, minimum=1) for value in result.values()), "invalid process birth identity")
    return result


def boot_and_namespace():
    boot = proc_bytes("/proc/sys/kernel/random/boot_id", 64).decode("ascii").strip()
    require(re.fullmatch(r"[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}", boot) is not None,
            "actual boot identity required")
    namespace = Path("/proc/self/ns/pid")
    info = namespace.stat()
    return {"boot_id": boot, "pid_namespace": os.readlink(namespace),
            "pid_namespace_dev": info.st_dev, "pid_namespace_ino": info.st_ino}


def package_bindings(selection):
    require(type(selection) is InstalledM3Selection and selection.installed is True,
            "actual installed M3 selection required")
    selection.check()
    package = Path(__file__).resolve(strict=True).parent
    result = {}
    for name in IMPLEMENTATION_FILES:
        item = selection.source_snapshots.get(name)
        require(item is not None and item.path == package.parent / name,
                "required executable implementation absent from the installed source roster")
        result[name] = {"path": str(item.path), "bytes": len(item.raw),
                        "sha256": digest(item.raw), "identity": list(item.identity)}
    require(result["hepta/hia_installed_word64_workspace_owner.py"]["path"] == str(Path(__file__).resolve(strict=True))
            and result["hepta/hia_word64_workspace_process_owner.py"]["path"]
                == str(Path(process_owner.__file__).resolve(strict=True)),
            "entry and process owner resolved outside their installed package")
    check_loaded_package(selection)
    selection.check()
    return result


def check_loaded_package(selection):
    for name, module in tuple(sys.modules.items()):
        require(not (name == "tools" or name.startswith("tools.")
                     or name == "experiments" or name.startswith("experiments.")),
                "repository executable namespace is outside the installed entry")
        if name == "hepta" or name.startswith("hepta."):
            origin = getattr(module, "__file__", None)
            require(type(origin) is str, "package module has no concrete installed source")
            path = Path(origin)
            require(path.is_absolute() and path.resolve(strict=True) == path and path.suffix == ".py",
                    "package module is not its original Python source")
            key = "hepta/" + path.relative_to(Path(__file__).resolve(strict=True).parent).as_posix()
            item = selection.source_snapshots.get(key)
            require(item is not None and item.path == path, "loaded package module is outside the source inventory")


def original_scope_inactive():
    from .hia_producer_scope_state import COMPILER_PRODUCER
    from .hia_native_helpers import native_helpers_scope_active
    require(COMPILER_PRODUCER.get() is None and not native_helpers_scope_active()
            and not any(name.startswith(("HEPTA_HIA_", "HIA_")) for name in os.environ),
            "explicit installed composition requires inactive ambient native selections")


def interpreter_binding():
    launch = sys.executable
    require(type(launch) is str and Path(launch).is_absolute(), "absolute original interpreter required")
    resolved = Path(launch).resolve(strict=True)
    item = regular_file(resolved, 64 << 20)
    return {"launch": launch, "resolved": str(resolved), **item.pin()}


def child_command(request, request_sha, folder):
    return [request["interpreter"]["launch"], "-I", "-S", "-B",
            request["implementation"]["hepta/hia_installed_word64_workspace_owner.py"]["path"],
            "--child", "--output", str(folder), "--request-sha256", request_sha]


def validate_request(value):
    original_fields = {
        "schema", "invocation", "manifest", "manifest_sha256", "selection", "implementation",
        "workspace", "entry", "directory_identity", "parent", "boot", "interpreter",
        "controller_deadline_ns", "budgets"}
    operation_fields = {"operation", "expected_core", "controller_binding"}
    assembly_operation = (type(value) is dict and value.get("schema") == OPERATION_SCHEMA
                          and value.get("operation") == "assembly_graph_admit")
    if assembly_operation:
        operation_fields.add("assembly")
    require(type(value) is dict and set(value) == (original_fields | operation_fields
            if value.get("schema") == OPERATION_SCHEMA else original_fields),
            "closed installed invocation request required")
    require(value["schema"] in (SCHEMA, OPERATION_SCHEMA) and type(value["invocation"]) is str
            and re.fullmatch(r"[0-9a-f]{32}", value["invocation"]) is not None
            and hash_value(value["manifest_sha256"])
            and type(value["manifest"]) is str and Path(value["manifest"]).is_absolute()
            and type(value["implementation"]) is dict
            and tuple(value["implementation"]) == tuple(sorted(IMPLEMENTATION_FILES))
            and type(value["workspace"]) is dict and set(value["workspace"]) == {"name", "bytes", "sha256"}
            and value["workspace"]["name"] == "workspace.json"
            and integer(value["workspace"]["bytes"], minimum=1, maximum=8 << 20)
            and hash_value(value["workspace"]["sha256"])
            and type(value["entry"]) is str and re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]{0,63}", value["entry"])
            and integer(value["controller_deadline_ns"], minimum=1),
            "installed invocation source, entry or original bytes differ")
    require(same(value["budgets"], {"stage_seconds": 20, "cleanup_seconds": 3, "cpu_seconds": 10,
            "address_space_bytes": 256 << 20, "stack_bytes": 8 << 20, "core_bytes": 0}),
            "original child or cleanup limits differ")
    if value["schema"] == OPERATION_SCHEMA:
        require(value["operation"] in ("graph_admit", "assembly_graph_admit", "full_compile")
                and type(value["controller_binding"]) is dict
                and value["controller_binding"].get("schema") == "hepta.audit.installed-word64-controller-child.v1"
                and value["controller_binding"].get("operation") == value["operation"]
                and same(value["controller_binding"].get("controller"), value["parent"])
                and same(value["controller_binding"].get("boot"), value["boot"])
                and same(value["controller_binding"].get("owned_controller_deadline_ns"),
                         value["controller_deadline_ns"]),
                "fresh controller operation binding differs")
        expected = value["expected_core"]
        if value["operation"] in ("graph_admit", "assembly_graph_admit"):
            require(expected is None, "graph-only admission cannot borrow an issued Core")
        else:
            require(type(expected) is dict and set(expected) == {"name", "bytes", "sha256"}
                    and expected["name"] == "expected-core.json"
                    and integer(expected["bytes"], minimum=1, maximum=8 << 20)
                    and hash_value(expected["sha256"]),
                    "full compile requires the exact issued canonical Core")
        if assembly_operation:
            from .hia_installed_word64_assembly import validate_extension
            validate_extension(value["assembly"])
    return value


class _OwnedInvocationContext:
    """Issued only after actual supervisor/request/process admission."""
    def __init__(self, token, *, view, directory, request, request_raw, process_raw, binding):
        require(token is _CONTEXT_TOKEN, "private admitted child context required")
        self.view, self.directory = view, directory
        self.request, self.request_raw, self.process_raw = request, request_raw, process_raw
        self.binding = binding
        self.pid, self.thread = os.getpid(), threading.get_ident()
        self.active = True
        self.deadline_ns = decode(process_raw)["deadline_ns"]

    def check(self, view, folder, role=None):
        require(self.active is True and type(view) is InstalledM3FourRoleView and view is self.view
                and Path(folder) == self.directory.path
                and self.pid == os.getpid() and self.thread == threading.get_ident()
                and (role is None or type(role) is str and role in ROLES)
                and (self.request.get("operation") not in ("graph_admit", "assembly_graph_admit")
                     or role in (None, "graph")),
                "fresh owner context, process, thread, folder or fixed role differs")
        self.directory.check()
        require(time.monotonic_ns() < self.deadline_ns
                and same(process_identity(os.getpid()), self.binding["child"])
                and same(process_identity(os.getppid()), self.binding["supervisor"])
                and same(boot_and_namespace(), self.request["boot"])
                and same(dict(os.environ), CLEAN_ENV) and Path.cwd() == self.directory.path,
                "live child origin, environment or original deadline changed")
        require(self.directory.capture_file(self.directory.path / "request.json", MAX_REQUEST_BYTES).raw
                    == self.request_raw
                and self.directory.capture_file(self.directory.path / "owner.json.request.json",
                                                process_owner.MAX_REQUEST_BYTES).raw == self.process_raw,
                "live owner or invocation request changed")
        check_loaded_package(view._selection)

    def expected_canonical_core(self):
        self.check(self.view, self.directory.path)
        if self.request["schema"] == SCHEMA or self.request["operation"] in ("graph_admit", "assembly_graph_admit"):
            return None
        expected = self.request["expected_core"]
        raw = self.directory.capture_file(self.directory.path / expected["name"], 8 << 20).raw
        require(len(raw) == expected["bytes"] and digest(raw) == expected["sha256"],
                "issued canonical Core original changed")
        return raw

    def close(self):
        self.active = False


def admit_child(directory, request_sha):
    require(sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode
            and sys.platform == "linux" and os.uname().machine == "x86_64"
            and same(dict(os.environ), CLEAN_ENV) and Path.cwd() == directory.path
            and signal.getsignal(signal.SIGCHLD) == signal.SIG_DFL,
            "fresh original isolated Linux child required")
    original_scope_inactive()
    request_raw = directory.capture_file(directory.path / "request.json", MAX_REQUEST_BYTES).raw
    require(digest(request_raw) == request_sha, "original invocation request digest differs")
    request = validate_request(decode(request_raw))
    require(same(list(directory.identity), request["directory_identity"])
            and same(boot_and_namespace(), request["boot"]), "actual output directory or boot identity differs")
    process_raw = directory.capture_file(directory.path / "owner.json.request.json",
                                         process_owner.MAX_REQUEST_BYTES).raw
    process = decode(process_raw)
    require(type(process) is dict and set(process) == {
        "schema", "command", "cwd", "env", "stdout_path", "stderr_path", "receipt_path",
        "parent_pid", "started_ns", "deadline_ns", "qualification_seconds", "cleanup_seconds",
        "implementation_sha256"},
        "closed actual supervisor request required")
    require(process["schema"] == process_owner.SCHEMA
            and same(process["command"], child_command(request, request_sha, directory.path))
            and process["cwd"] == str(directory.path) and same(process["env"], CLEAN_ENV)
            and process["stdout_path"] == str(directory.path / "child.stdout.raw")
            and process["stderr_path"] == str(directory.path / "child.stderr.raw")
            and process["receipt_path"] == str(directory.path / "owner.json")
            and integer(process["qualification_seconds"]) and process["qualification_seconds"] == 20
            and integer(process["cleanup_seconds"]) and process["cleanup_seconds"] == 3
            and integer(process["started_ns"]) and integer(process["deadline_ns"])
            and process["deadline_ns"] - process["started_ns"] == 20_000_000_000
            and process["started_ns"] <= time.monotonic_ns() < process["deadline_ns"]
            and process["deadline_ns"] < request["controller_deadline_ns"]
            and process["implementation_sha256"]
                == request["implementation"]["hepta/hia_word64_workspace_process_owner.py"]["sha256"],
            "actual supervisor command, implementation or original budget differs")
    child = process_identity(os.getpid())
    supervisor = process_identity(child["ppid"])
    parent = process_identity(supervisor["ppid"])
    require(same(parent, request["parent"]) and type(process["parent_pid"]) is int
            and process["parent_pid"] == parent["pid"] and child["sid"] == supervisor["pid"]
            and child["pgid"] == supervisor["pid"] and supervisor["sid"] == supervisor["pid"]
            and not (directory.path / "owner.json").exists(),
            "child does not belong to the fresh dedicated supervisor")
    expected_argv = [request["interpreter"]["launch"], "-I", "-S", "-B",
                     request["implementation"]["hepta/hia_word64_workspace_process_owner.py"]["path"],
                     "--request", str(directory.path / "owner.json.request.json"),
                     "--request-sha256", digest(process_raw)]
    require(proc_bytes("/proc/%d/cmdline" % supervisor["pid"], 65536)
                == b"\0".join(part.encode() for part in expected_argv) + b"\0"
            and proc_bytes("/proc/self/cmdline", 65536)
                == b"\0".join(part.encode() for part in process["command"]) + b"\0",
            "actual supervisor/child command line differs")
    require(same(interpreter_binding(), request["interpreter"])
            and physical(Path("/proc/%d/exe" % supervisor["pid"]).stat())
                == tuple(request["interpreter"]["identity"]),
            "actual supervisor or child interpreter differs")
    selection = InstalledM3Selection(Path(request["manifest"]), request["manifest_sha256"])
    view = InstalledM3FourRoleView(selection)
    require(same(package_bindings(selection), request["implementation"])
            and same(view.identity(), request["selection"]), "installed child selection differs from the parent")
    workspace = directory.capture_file(directory.path / "workspace.json", 8 << 20)
    require(len(workspace.raw) == request["workspace"]["bytes"]
            and digest(workspace.raw) == request["workspace"]["sha256"], "original workspace bytes differ")
    binding = {"schema": BINDING_SCHEMA, "invocation": request["invocation"],
        "request_sha256": request_sha, "process_request_sha256": digest(process_raw),
        "child": child, "supervisor": supervisor, "parent": parent, "boot": request["boot"],
        "implementation_sha256": process["implementation_sha256"],
        "installed_selection_sha256": digest(wire(request["selection"])),
        "started_ns": process["started_ns"], "deadline_ns": process["deadline_ns"],
        "actual_environment": dict(CLEAN_ENV)}
    directory.write("child-process-binding.json", wire(binding))
    context = _OwnedInvocationContext(_CONTEXT_TOKEN, view=view, directory=directory, request=request,
        request_raw=request_raw, process_raw=process_raw, binding=binding)
    context.check(view, directory.path)
    return context, workspace.raw


def child(output, request_sha):
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    resource.setrlimit(resource.RLIMIT_CPU, (10, 10))
    resource.setrlimit(resource.RLIMIT_AS, (256 << 20, 256 << 20))
    resource.setrlimit(resource.RLIMIT_STACK, (8 << 20, 8 << 20))
    os.umask(0o077)
    # Only a fixed read-only request is read to learn the already-running
    # parent's deadline; full process admission is performed before mapping.
    initial = regular_file(Path(output) / "request.json", MAX_REQUEST_BYTES)
    require(digest(initial.raw) == request_sha, "child request bytes differ before admission")
    request = validate_request(decode(initial.raw))
    directory = _Directory(Path(output), request["controller_deadline_ns"])
    context = None
    observations, events = [], []
    assembly_progress = None
    report = {"schema": NATIVE_SCHEMA, "status": "HOLD", "request_sha256": request_sha,
              "completed_native_calls": 0, "observations": observations, "events": events,
              "target_executed": False, "ordinary_Worker_or_MCP_admission": False}
    try:
        context, raw = admit_child(directory, request_sha)
        from .hia_word64_workspace_owned import _compile_in_owner, _admit_graph_in_owner
        context.check(context.view, directory.path)
        assembly, semantic_raw = None, raw
        if request.get("operation") == "assembly_graph_admit":
            from .hia_installed_word64_assembly import represent_in_owner
            assembly_progress = {"native_entries_started": 0, "native_entries_returned": 0,
                                 "completed_native_calls": 0, "observations": []}
            semantic_raw, assembly = represent_in_owner(raw, request["entry"], context.view,
                directory.path, context, assembly_progress)
        invoke = (_admit_graph_in_owner if request.get("operation") in
                  ("graph_admit", "assembly_graph_admit") else _compile_in_owner)
        result = invoke(semantic_raw, request["entry"], context.view, directory.path,
                        observations, events, context)
        context.check(context.view, directory.path)
        require(same(package_bindings(context.view._selection), request["implementation"]),
                "installed executable source changed during child composition")
        report.update(status="RETURNED_AWAITING_PARENT_ADMISSION",
            process_binding_sha256=digest(wire(context.binding)), result=result["compiled"],
            selection=result["selection"], source_unchanged=True,
            completed_native_calls=len(observations))
        if assembly is not None:
            from .hia_installed_word64_assembly import wrap_native_result
            report = wrap_native_result(report, assembly)
        directory.write("native-result.json", wire(report))
        return 0
    except BaseException as error:
        report.update(status="HOLD", error={"type": type(error).__name__, "message": str(error)[:4096]},
                      completed_native_calls=len(observations))
        if assembly_progress is not None:
            report["assembly_progress"] = assembly_progress
            report["completed_native_calls"] += assembly_progress["completed_native_calls"]
        if not (directory.path / "native-result.json").exists():
            directory.write("native-result.json", wire(report))
        return 1
    finally:
        if context is not None:
            context.close()
        directory.close()


def validate_owner_terminal(owner, raw_owner, process, request, request_sha, directory):
    require(type(owner) is dict and type(raw_owner) is dict
            and set(owner) == set(raw_owner) | {"supervisor_returncode", "receipt_sha256"}
            and same({key: value for key, value in owner.items()
                      if key not in ("supervisor_returncode", "receipt_sha256")}, raw_owner),
            "returned owner differs from its original terminal receipt")
    cleanup = owner.get("cleanup")
    require(owner.get("schema") == process_owner.SCHEMA
            and owner.get("status") == "OWNED_PROCESS_COMPLETED"
            and type(owner.get("returncode")) is int and owner["returncode"] == 0
            and type(owner.get("supervisor_returncode")) is int and owner["supervisor_returncode"] == 0
            and owner.get("qualification_started") is True and owner.get("subreaper_enabled") is True
            and owner.get("timed_out") is False and owner.get("exit_observed_before_deadline") is True
            and type(owner.get("qualification_seconds")) is int and owner["qualification_seconds"] == 20
            and type(owner.get("cleanup_seconds")) is int and owner["cleanup_seconds"] == 3
            and owner.get("event_overflow") is False and same(owner.get("interrupted_signals"), [])
            and type(cleanup) is dict and cleanup.get("complete") is True
            and cleanup.get("observed_echild") is True and cleanup.get("leader_reaped") is True
            and cleanup.get("deadline_exceeded") is False and same(cleanup.get("errors"), [])
            and same(cleanup.get("remaining_direct_children"), [])
            and integer(cleanup.get("elapsed_ns")) and cleanup["elapsed_ns"] < 3_000_000_000,
            "actual original 20+3 owner terminal or ECHILD is not complete")
    require(type(process) is dict and process.get("schema") == owner["schema"]
            and same(process.get("command"), child_command(request, request_sha, directory.path))
            and process.get("cwd") == str(directory.path) and same(process.get("env"), CLEAN_ENV)
            and process.get("stdout_path") == str(directory.path / "child.stdout.raw")
            and process.get("stderr_path") == str(directory.path / "child.stderr.raw")
            and process.get("receipt_path") == str(directory.path / "owner.json")
            and integer(process.get("parent_pid")) and integer(owner.get("parent_pid"))
            and process["parent_pid"] == owner["parent_pid"] == request["parent"]["pid"]
            and type(process.get("qualification_seconds")) is int and process["qualification_seconds"] == 20
            and type(process.get("cleanup_seconds")) is int and process["cleanup_seconds"] == 3
            and integer(process.get("started_ns")) and integer(process.get("deadline_ns"))
            and process["deadline_ns"] - process["started_ns"] == 20_000_000_000
            and process["deadline_ns"] < request["controller_deadline_ns"]
            and owner.get("implementation_sha256") == process.get("implementation_sha256")
                == request["implementation"]["hepta/hia_word64_workspace_process_owner.py"]["sha256"],
            "raw original owner request, command, implementation or deadline differs")
    require(integer(owner.get("supervisor_pid"), minimum=1)
            and integer(owner.get("qualification_pid"), minimum=1), "actual supervisor and child PIDs required")


def bind_current_child(owner, process, binding, request, request_sha):
    require(type(binding) is dict and set(binding) == {
        "schema", "invocation", "request_sha256", "process_request_sha256", "child", "supervisor",
        "parent", "boot", "implementation_sha256", "installed_selection_sha256", "started_ns",
        "deadline_ns", "actual_environment"}
        and binding["schema"] == BINDING_SCHEMA and binding["invocation"] == request["invocation"]
        and binding["request_sha256"] == request_sha
        and binding["process_request_sha256"] == owner["request_sha256"]
        and same(binding["parent"], request["parent"]) and same(binding["boot"], request["boot"])
        and binding["implementation_sha256"] == process["implementation_sha256"]
        and binding["installed_selection_sha256"] == digest(wire(request["selection"]))
        and same(binding["started_ns"], process["started_ns"])
        and same(binding["deadline_ns"], process["deadline_ns"])
        and same(binding["actual_environment"], CLEAN_ENV),
        "new child binding differs from the actual parent/request/selection")
    child_id, supervisor_id = binding["child"], binding["supervisor"]
    for item in (child_id, supervisor_id):
        require(type(item) is dict and set(item) == {"pid", "ppid", "pgid", "sid", "start_ticks"}
                and all(integer(value, minimum=1) for value in item.values()), "complete actual process birth required")
    require(child_id["pid"] == owner["qualification_pid"]
            and child_id["ppid"] == supervisor_id["pid"] == owner["supervisor_pid"]
            and supervisor_id["ppid"] == request["parent"]["pid"]
            and child_id["sid"] == child_id["pgid"] == supervisor_id["sid"] == supervisor_id["pid"],
            "child/supervisor relation differs from the actual owner")
    inventory = owner.get("direct_and_adopted_children")
    require(type(inventory) is list and sum(same(row, child_id) for row in inventory) == 1,
            "actual child birth is absent or duplicated in original owner inventory")
    events = owner.get("events")
    require(type(events) is list and len(events) <= process_owner.MAX_EVENTS, "bounded actual owner events required")
    exits = [row for row in events if type(row) is dict and row.get("kind") == "qualification_exit_observed"]
    reaped = [row for row in events if type(row) is dict and row.get("kind") == "owned_child_reaped"
              and row.get("pid") == child_id["pid"]]
    require(len(exits) == len(reaped) == 1 and type(exits[0].get("pid")) is int
            and exits[0]["pid"] == child_id["pid"]
            and type(exits[0].get("si_code")) is int and exits[0]["si_code"] == os.CLD_EXITED
            and type(exits[0].get("si_status")) is int and exits[0]["si_status"] == 0
            and integer(exits[0].get("monotonic_ns"))
            and process["started_ns"] <= exits[0]["monotonic_ns"] < process["deadline_ns"]
            and type(reaped[0].get("returncode")) is int and reaped[0]["returncode"] == 0
            and type(reaped[0].get("start_ticks")) is int
            and reaped[0]["start_ticks"] == child_id["start_ticks"],
            "actual kernel terminal observation and reaping differ")
    return exits[0]["monotonic_ns"]


def closed_output_names(module_count, call_count):
    require(integer(module_count, minimum=1, maximum=64)
            and integer(call_count, minimum=4, maximum=MAX_CALLS)
            and call_count == 2 * module_count + 2, "original finite pipeline inventory required")
    names = set(FIXED_OUTPUT_FILES)
    for index in range(module_count):
        names.update("module-%03d%s" % (index, suffix) for suffix in (".wire.json", ".packet", ".o"))
    for index in range(call_count):
        names.update("call-%03d%s" % (index, suffix) for suffix in (".input.bin", ".request.json", ".observation.json"))
        names.update("owned-workspace-%03d-%s.bin" % (index, role) for role in ("output", "workspace"))
    require(len(names) <= MAX_OUTPUT_FILES, "original finite output names exceed their bound")
    return frozenset(names)


def operation_output_names(request, module_count, call_count):
    if request.get("operation") not in ("graph_admit", "assembly_graph_admit"):
        names = set(closed_output_names(module_count, call_count))
        if request["schema"] == OPERATION_SCHEMA:
            names.add("expected-core.json")
        return frozenset(names)
    assembly_count = request["assembly"]["module_count"] if request.get("operation") == "assembly_graph_admit" else 0
    require(integer(module_count, minimum=1, maximum=64)
            and type(call_count) is int and call_count == 1 + assembly_count
            and (assembly_count == 0 or module_count == assembly_count),
            "one independent graph call and every declared assembly module required")
    names = set(FIXED_OUTPUT_FILES) - {
        "linker.input.bin", "compiled.linked", "compiled.elf", "compiled.abi"}
    names.update("call-000" + suffix for suffix in (".input.bin", ".request.json", ".observation.json"))
    names.update("owned-workspace-000-" + role + ".bin" for role in ("output", "workspace"))
    if assembly_count:
        from .hia_installed_word64_assembly import output_names
        names.update(output_names(assembly_count))
    require(len(names) <= MAX_OUTPUT_FILES, "original finite output names exceed their bound")
    return frozenset(names)


def original_initials(role, source, public):
    from .hia_json_decode_native import arena_sizes
    from .hia_json_preflight_native import MAX_NODES, MAX_DEPTH
    if role == "graph":
        require(len(source) >= 80, "original graph header required")
        _magic, nm, nf, ni, nc, nx, *_ = struct.unpack_from("<10Q", source)
        require(nm <= 1024 and nf <= 1024 and ni <= 4096 and nc <= 16384 and nx <= 1024,
                "original graph allocation bound exceeded")
        output = 64 + 8 * (nm + ni + nc + nx)
        return bytes(output), bytes(output + 8 * (nf + nm))
    if role == "frontend":
        require(type(public) is bool, "actual module public flag required")
        workspace, keys = arena_sizes(len(source), MAX_NODES, MAX_DEPTH)
        initial = bytearray(workspace)
        struct.pack_into("<3Q", initial, 40, int(public), MAX_NODES, MAX_DEPTH)
        return bytes(max(1 << 20, keys)), bytes(initial)
    if role == "object":
        require(len(source) <= 1 << 20, "original object input extent exceeded")
        return b"\xa5" * (1 << 20), bytes(1 << 20)
    require(role == "linker" and len(source) <= 8 << 20, "original linker input extent exceeded")
    return b"\xa5" * (8 << 20), bytes(16 << 20)


def reconcile_current(directory, native, binding, process, exit_ns, request, workspace, *, admission_present=False):
    from . import hia_word64_workspace_transport as transport
    from .hia_word64_workspace_products import reconcile_mutable_files, reconcile_compiled_result, reconcile_graph_result
    assembly_calls, semantic_workspace = 0, workspace
    if request.get("operation") == "assembly_graph_admit":
        from .hia_installed_word64_assembly import reconcile_representation
        represented = reconcile_representation(directory, request, native, binding, process, exit_ns,
            workspace, expected_producer=request["assembly"]["producer"])
        native, semantic_workspace = represented["compiler"], represented["workspace"]
        assembly_calls = represented["assembly_calls"]
    require(type(native) is dict and native.get("schema") == NATIVE_SCHEMA
            and native.get("status") == "RETURNED_AWAITING_PARENT_ADMISSION"
            and native.get("request_sha256") == digest(wire(request))
            and native.get("process_binding_sha256") == digest(wire(binding))
            and native.get("source_unchanged") is True and native.get("target_executed") is False
            and native.get("ordinary_Worker_or_MCP_admission") is False
            and same(native.get("selection"), request["selection"])
            and type(native.get("observations")) is list
            and integer(native.get("completed_native_calls"), minimum=1, maximum=MAX_CALLS)
            and len(native["observations"]) == native["completed_native_calls"]
            and type(native.get("result")) is dict, "complete original child native result required")
    result = native["result"]
    graph_only = request.get("operation") in ("graph_admit", "assembly_graph_admit")
    modules = result.get("modules") if not graph_only else []
    require(type(modules) is list and (graph_only or 1 <= len(modules) <= 64),
            "closed actual module inventory required")
    module_count = result.get("module_count") if graph_only else len(modules)
    count = len(native["observations"])
    require(type(admission_present) is bool
            and directory.names() == (operation_output_names(request, module_count, count + assembly_calls)
                                     | ({"admission.json"} if admission_present else set())),
            "owned file inventory differs")
    require(integer(result.get("started_ns")) and integer(result.get("completed_ns"))
            and process["started_ns"] <= result["started_ns"] <= result["completed_ns"] <= exit_ns,
            "actual pipeline interval is outside its owner terminal")
    sequence = ("graph",) if graph_only else ("graph",) + ("frontend", "object") * len(modules) + ("linker",)
    specs = owner_specs()
    previous = result["started_ns"]
    for index, (row, role) in enumerate(zip(native["observations"], sequence, strict=True)):
        require(type(row) is dict and type(row.get("sequence")) is int and row["sequence"] == index
                and row.get("role") == role and row.get("ABI") == "classic-six-C-arguments"
                and row.get("image_sha256") == specs[role]["sha256"]
                and integer(row.get("source_bytes"), maximum=8 << 20)
                and integer(row.get("output_bytes"), maximum=(64 << 20) + 64)
                and integer(row.get("workspace_bytes"), maximum=(64 << 20) + 64)
                and integer(row.get("core_u32"), maximum=0xffffffff)
                and integer(row.get("native_started_ns")) and integer(row.get("native_finished_ns"))
                and previous <= row["native_started_ns"] <= row["native_finished_ns"] <= result["completed_ns"],
                "native call role, exact integer extent or deadline lineage differs")
        previous = row["native_finished_ns"]
        stem = "call-%03d" % index
        actual = decode(directory.capture_file(directory.path / (stem + ".observation.json"), 65536).raw)
        require(same(actual, row), "child summary differs from original per-call observation")
        source = directory.capture_file(directory.path / (stem + ".input.bin"), 8 << 20).raw
        public = modules[(index - 1) // 2].get("public") if role == "frontend" else None
        output_initial, work_initial = original_initials(role, source, public)
        require(row["output_bytes"] == len(output_initial) and row["workspace_bytes"] == len(work_initial)
                and row.get("output_initial_sha256") == digest(output_initial)
                and row.get("workspace_initial_sha256") == digest(work_initial),
                "native allocation or original pre-entry initialization differs")
    before = decode(directory.capture_file(directory.path / "installed-word64-selection.before.json",
                                            MAX_REQUEST_BYTES).raw)
    after = decode(directory.capture_file(directory.path / "installed-word64-selection.after.json",
                                           MAX_REQUEST_BYTES).raw)
    require(same(before, request["selection"]) and type(after) is dict
            and after.get("composition_returned") is True and same(after.get("selection"), before)
            and after.get("fresh_process_owner_verified") is False
            and after.get("guarded_mutable_outputs_reconciled_by_parent") is False,
            "child selection or unadmitted result boundary changed")

    class CurrentCaptures:
        ROLES = {role: (spec["source"], spec["source_sha256"], spec["sha256"], spec["bytes"])
                 for role, spec in specs.items()}
        capture_file = staticmethod(directory.capture_file)

    require(reconcile_mutable_files(directory.path, native, CurrentCaptures) == 2 * count,
            "not all actual guarded output/workspace files were reconciled")
    if graph_only:
        require(reconcile_graph_result(directory.path, native, CurrentCaptures,
                                       request["entry"], semantic_workspace) == count,
                "actual graph-only Core product lineage is incomplete")
    else:
        require(reconcile_compiled_result(directory.path, native, CurrentCaptures, transport,
                                         request["entry"], workspace) == count,
                "actual graph/Core/module/object/linker product lineage is incomplete")
        if request["schema"] == OPERATION_SCHEMA:
            expected = request["expected_core"]
            original = directory.capture_file(directory.path / expected["name"], 8 << 20).raw
            actual = directory.capture_file(directory.path / "complete-core.json", 8 << 20).raw
            require(len(original) == expected["bytes"] and digest(original) == expected["sha256"]
                    and actual == original, "full compile differs from exact issued Core original")
    return count + assembly_calls


def compile_in_owned_process(selection, workspace, entry, output, *, deadline_ns,
                             expected_canonical_core=None, controller_context=None,
                             _operation="full_compile"):
    """Explicit fresh-controller API; no automatic Worker/MCP selection.

    deadline_ns is the caller's existing monotonic deadline, never a renewed
    context. Success still grants no execution of the resulting target.
    """
    require(sys.platform == "linux" and os.uname().machine == "x86_64"
            and signal.getsignal(signal.SIGCHLD) == signal.SIG_DFL
            and not process_owner.children(), "fresh single-threaded parent with default SIGCHLD required")
    now = time.monotonic_ns()
    require(integer(deadline_ns, minimum=1) and now < deadline_ns <= now + CONTROLLER_SECONDS * 1_000_000_000,
            "existing bounded controller deadline required")
    require(type(selection) is InstalledM3Selection and type(workspace) is bytes
            and 0 < len(workspace) <= 8 << 20 and type(entry) is str
            and re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]{0,63}", entry), "explicit original installed workspace required")
    original_scope_inactive()
    require(_operation in ("graph_admit", "assembly_graph_admit", "full_compile"), "closed installed operation required")
    operation_request = controller_context is not None
    if operation_request:
        from .hia_installed_word64_workspace_bridge import _ControllerInvocationContext
        require(type(controller_context) is _ControllerInvocationContext,
                "fresh admitted controller context required")
        controller_context.check()
        require(controller_context.request["operation"] == _operation
                and controller_context.deadline_ns == deadline_ns
                and controller_context.selection.original is selection,
                "controller operation, deadline or original M3 selection differs")
        require((_operation in ("graph_admit", "assembly_graph_admit") and expected_canonical_core is None)
                or (_operation == "full_compile" and type(expected_canonical_core) is bytes
                    and 0 < len(expected_canonical_core) <= 8 << 20),
                "original issued Core bytes required for full compilation")
    else:
        require(_operation == "full_compile" and expected_canonical_core is None,
                "new graph or bound compile operation requires its controller context")
    view = InstalledM3FourRoleView(selection)
    selected = view.identity()
    implementation = package_bindings(selection)
    parent = process_identity(os.getpid())
    executable = interpreter_binding()
    output = Path(output)
    require(output.is_absolute() and output.name not in ("", ".", "..")
            and output.parent.resolve(strict=True) == output.parent, "fresh canonical output path required")
    parent_fd = open_directory(output.parent)
    try:
        os.mkdir(output.name, 0o700, dir_fd=parent_fd)
    finally:
        os.close(parent_fd)
    directory = _Directory(output, deadline_ns)
    admission = {"schema": ADMISSION_SCHEMA, "status": "HOLD",
                 "target_execution_authority": False, "ordinary_Worker_or_MCP_admission": False}
    try:
        require(directory.names() == frozenset(), "new empty invocation directory required")
        request = {"schema": SCHEMA, "invocation": uuid4().hex,
            "manifest": str(selection.manifest_path), "manifest_sha256": selection.sha256,
            "selection": selected, "implementation": dict(sorted(implementation.items())),
            "workspace": {"name": "workspace.json", "bytes": len(workspace), "sha256": digest(workspace)},
            "entry": entry, "directory_identity": list(directory.identity), "parent": parent,
            "boot": boot_and_namespace(), "interpreter": executable, "controller_deadline_ns": deadline_ns,
            "budgets": {"stage_seconds": 20, "cleanup_seconds": 3, "cpu_seconds": 10,
                        "address_space_bytes": 256 << 20, "stack_bytes": 8 << 20, "core_bytes": 0}}
        if operation_request:
            request.update(schema=OPERATION_SCHEMA, operation=_operation,
                expected_core=(None if expected_canonical_core is None else {
                    "name": "expected-core.json", "bytes": len(expected_canonical_core),
                    "sha256": digest(expected_canonical_core)}),
                controller_binding=controller_context.binding)
        if _operation == "assembly_graph_admit":
            from .hia_installed_word64_assembly import request_extension
            request["assembly"] = request_extension(selection, workspace, entry)
        validate_request(request)
        raw = wire(request)
        require(len(raw) <= MAX_REQUEST_BYTES, "closed invocation request exceeds its original bound")
        directory.write("workspace.json", workspace, read_only=True)
        if expected_canonical_core is not None:
            directory.write("expected-core.json", expected_canonical_core, read_only=True)
        directory.write("request.json", raw, read_only=True)
        admission.update(invocation=request["invocation"], request_sha256=digest(raw))
        directory.recheck()
        require(same(view.identity(), selected) and same(package_bindings(selection), implementation)
                and same(interpreter_binding(), executable) and same(process_identity(os.getpid()), parent),
                "parent or installed implementation changed before launch")
        # The copied original owner can spend 20+3+2 and a final 3-second
        # supervisor-notification wait. Do not launch beyond the caller's
        # existing deadline, or change any of those original limits.
        require(deadline_ns - time.monotonic_ns() >= 28_000_000_000,
                "original caller deadline cannot accommodate the unchanged owner")
        if operation_request:
            controller_context.check()
        owner = process_owner.run_owned(child_command(request, digest(raw), output),
            cwd=output, env=CLEAN_ENV, stdout_path=output / "child.stdout.raw",
            stderr_path=output / "child.stderr.raw", receipt_path=output / "owner.json",
            qualification_seconds=20, cleanup_seconds=3)
        admission["owner"] = owner
        # No mutable native file is read before this actual owner gate.
        terminal = directory.capture_file(output / "owner.json", 4 << 20)
        process_capture = directory.capture_file(output / "owner.json.request.json",
                                                 process_owner.MAX_REQUEST_BYTES)
        process = decode(process_capture.raw)
        validate_owner_terminal(owner, decode(terminal.raw), process, request, digest(raw), directory)
        require(owner["receipt_sha256"] == digest(terminal.raw)
                and owner["request_sha256"] == digest(process_capture.raw),
                "actual terminal/request original byte hashes differ")
        for name in ("child.stdout.raw", "child.stderr.raw", "owner.json.stdout.log", "owner.json.stderr.log"):
            directory.capture_file(output / name, 4 << 20, allow_empty=True)
        binding_capture = directory.capture_file(output / "child-process-binding.json", MAX_REQUEST_BYTES)
        binding = decode(binding_capture.raw)
        exit_ns = bind_current_child(owner, process, binding, request, digest(raw))
        native_capture = directory.capture_file(output / "native-result.json", MAX_NATIVE_BYTES)
        native = decode(native_capture.raw)
        calls = reconcile_current(directory, native, binding, process, exit_ns, request, workspace)
        require(same(view.identity(), selected) and same(package_bindings(selection), implementation)
                and same(interpreter_binding(), executable) and same(process_identity(os.getpid()), parent),
                "installed selection or parent changed during owned compilation")
        directory.recheck()
        module_count = (native["result"]["module_count"] if _operation in ("graph_admit", "assembly_graph_admit")
                        else len(native["result"]["modules"]))
        require(directory.names() == operation_output_names(request, module_count, calls),
                "output inventory changed after complete admission")
        if operation_request:
            controller_context.check()
        admission.update(status=("OWNED_GRAPH_CORE_ADMITTED_UNEXECUTED" if _operation in ("graph_admit", "assembly_graph_admit")
                                 else "OWNED_WORKSPACE_COMPILED_UNEXECUTED"),
            installed_selection_sha256=digest(wire(selected)),
            process_binding_sha256=digest(binding_capture.raw), native_sha256=digest(native_capture.raw),
            completed_native_calls=calls, actual_terminal_and_ECHILD_verified=True,
            actual_guarded_mutable_files_reconciled=2 * calls,
            original_product_checks_completed=True, output_files=dict(sorted(directory.pins.items())),
            result=native["result"], inherited_cold_qualification=False, release_qualified=False)
        directory.write("admission.json", wire(admission))
        return admission
    except BaseException as error:
        admission.update(status="HOLD", error={"type": type(error).__name__, "message": str(error)[:4096]})
        # Preserve existing originals and partials. A deadline/cleanup failure
        # must not create a success receipt or cause a second invocation.
        if time.monotonic_ns() < deadline_ns and not (output / "admission.json").exists():
            directory.write("admission.json", wire(admission))
        raise
    finally:
        directory.close()


def review_completed_operation(selection, folder, *, deadline_ns, controller_binding,
                               workspace, expected_core, operation):
    """Recheck all actual native originals after the outer controller also reaped."""
    require(type(selection) is InstalledM3Selection and operation in ("graph_admit", "assembly_graph_admit", "full_compile"),
            "explicit installed completed operation required")
    directory = _Directory(Path(folder), deadline_ns)
    try:
        request_raw = directory.capture_file(directory.path / "request.json", MAX_REQUEST_BYTES).raw
        request = validate_request(decode(request_raw))
        require(request["schema"] == OPERATION_SCHEMA and request["operation"] == operation
                and same(request["controller_binding"], controller_binding)
                and same(request["selection"], InstalledM3FourRoleView(selection).identity())
                and same(request["implementation"], package_bindings(selection))
                and request["controller_deadline_ns"] == controller_binding["owned_controller_deadline_ns"]
                and request["controller_deadline_ns"] <= deadline_ns
                and directory.capture_file(directory.path / "workspace.json", 8 << 20).raw == workspace
                and request["workspace"]["bytes"] == len(workspace)
                and request["workspace"]["sha256"] == digest(workspace),
                "completed inner operation differs from the outer issued invocation")
        if operation == "assembly_graph_admit":
            from .hia_installed_word64_assembly import request_extension
            require(same(request["assembly"], request_extension(selection, workspace, request["entry"])),
                    "completed assembly input or original installed frontend changed")
        if operation == "full_compile":
            expected = request["expected_core"]
            require(type(expected_core) is bytes
                    and expected["bytes"] == len(expected_core) and expected["sha256"] == digest(expected_core)
                    and directory.capture_file(directory.path / "expected-core.json", 8 << 20).raw == expected_core,
                    "completed full operation changed the exact issued Core")
        else:
            require(expected_core is None, "graph-only review cannot accept a precompiled Core")
        admission_raw = directory.capture_file(directory.path / "admission.json", MAX_REQUEST_BYTES).raw
        admission = decode(admission_raw)
        require(type(admission) is dict and admission.get("schema") == ADMISSION_SCHEMA
                and admission.get("status") == ("OWNED_GRAPH_CORE_ADMITTED_UNEXECUTED" if operation in ("graph_admit", "assembly_graph_admit")
                                               else "OWNED_WORKSPACE_COMPILED_UNEXECUTED")
                and admission.get("actual_terminal_and_ECHILD_verified") is True
                and admission.get("target_execution_authority") is False
                and admission.get("ordinary_Worker_or_MCP_admission") is False,
                "completed inner admission is not a terminal original")
        terminal = directory.capture_file(directory.path / "owner.json", 4 << 20)
        process_capture = directory.capture_file(directory.path / "owner.json.request.json",
                                                process_owner.MAX_REQUEST_BYTES)
        process = decode(process_capture.raw)
        owner = admission["owner"]
        validate_owner_terminal(owner, decode(terminal.raw), process, request, digest(request_raw), directory)
        require(owner["receipt_sha256"] == digest(terminal.raw)
                and owner["request_sha256"] == digest(process_capture.raw),
                "completed inner terminal originals differ")
        for name in ("child.stdout.raw", "child.stderr.raw", "owner.json.stdout.log", "owner.json.stderr.log"):
            directory.capture_file(directory.path / name, 4 << 20, allow_empty=True)
        binding_raw = directory.capture_file(directory.path / "child-process-binding.json", MAX_REQUEST_BYTES).raw
        binding = decode(binding_raw)
        exit_ns = bind_current_child(owner, process, binding, request, digest(request_raw))
        native_raw = directory.capture_file(directory.path / "native-result.json", MAX_NATIVE_BYTES).raw
        native = decode(native_raw)
        count = reconcile_current(directory, native, binding, process, exit_ns, request, workspace,
                                  admission_present=True)
        require(admission.get("request_sha256") == digest(request_raw)
                and admission.get("process_binding_sha256") == digest(binding_raw)
                and admission.get("native_sha256") == digest(native_raw)
                and type(admission.get("completed_native_calls")) is int
                and admission["completed_native_calls"] == count
                and type(admission.get("actual_guarded_mutable_files_reconciled")) is int
                and admission["actual_guarded_mutable_files_reconciled"] == 2 * count
                and admission.get("original_product_checks_completed") is True
                and same(admission.get("result"), native["result"]),
                "completed inner admission substituted a result or call count")
        current = {name: row["pin"] for name, row in directory.pins.items() if name != "admission.json"}
        old = admission.get("output_files")
        require(type(old) is dict and all(type(row) is dict and "pin" in row for row in old.values())
                and same(current, {name: row["pin"] for name, row in old.items()}),
                "actual inner originals differ from their first complete parent captures")
        directory.recheck()
        selection.check()
        return admission
    finally:
        directory.close()


def admit_graph_in_owned_process(selection, workspace, entry, output, *, deadline_ns, controller_context):
    return compile_in_owned_process(selection, workspace, entry, output, deadline_ns=deadline_ns,
        controller_context=controller_context, _operation="graph_admit")


def admit_assembly_in_owned_process(selection, workspace, entry, output, *, deadline_ns, controller_context):
    return compile_in_owned_process(selection, workspace, entry, output, deadline_ns=deadline_ns,
        controller_context=controller_context, _operation="assembly_graph_admit")


def main(argv=None):
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--child", action="store_true", required=True)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--request-sha256", required=True)
    args = parser.parse_args(argv)
    require(args.child is True and hash_value(args.request_sha256), "fixed owned child entry required")
    return child(args.output, args.request_sha256)


if __name__ == "__main__":
    raise SystemExit(main())

