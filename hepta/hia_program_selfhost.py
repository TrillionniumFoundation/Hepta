"""Explicit, pinned native HIA compilation for bounded Core and canonical nominal inputs.

The selected syscall-only executable owns representation lowering, semantic
checking, machine code and ELF emission. This Python adapter still owns public
Core verification, source custody, process lifetime and local publication. Its
operator-pinned manifest is executable authority, not a correctness proof.
"""
from __future__ import annotations

from dataclasses import dataclass
import ctypes
from hashlib import sha256
import json
import math
import os
from pathlib import Path
import platform
import re
import selectors
import stat
import struct
import subprocess
import sys
import tempfile
import time

from .artifact_publication import publish_verified, verify_published, withdraw_own_link
from .clang_capture import _posix_observe, _require_posix_ownership, _terminate
from .hia_json_preflight_native import _source_resource_path
from .object_symbols import inspect_object_symbols

SCHEMA = "hepta.hia.program-selfhost-compiler.v1"
PROFILE = "hepta.hia.program.selfhost-elf-linux-x86_64.v1"
TARGET = "x86_64-unknown-linux-gnu"
AARCH64_SCHEMA = "hepta.hia.program-selfhost-cross-compiler.v1"
AARCH64_PROFILE = "hepta.hia.program.selfhost-elf-linux-aarch64.v1"
AARCH64_TARGET = "aarch64-unknown-linux-gnu"
SOURCE_FILES = (
    "examples/hia_bootstrap/selfhost.hepta",
    "examples/hia_bootstrap/core_json_frontend.hepta",
    "examples/hia_bootstrap/core_json_cli_packer.hepta",
    "docs/HIA_SELFHOST_CORE_SUPPORT.json",
)
AARCH64_SOURCE_FILES = (
    "examples/hia_bootstrap/selfhost_aarch64.hepta",
    "examples/hia_bootstrap/core_json_frontend.hepta",
    "examples/hia_bootstrap/core_json_cli_packer.hepta",
    "docs/HIA_SELFHOST_CORE_SUPPORT.json",
)
MAX_MANIFEST_BYTES = 16384
MAX_SOURCE_BYTES = 1 << 20
MAX_EXECUTABLE_BYTES = 1 << 20
MAX_INPUT_BYTES = 8 << 20
MAX_OBJECT_BYTES = 1 << 20
MAX_STDERR_BYTES = 65536
IMPORTS = frozenset({"calloc", "free"})
# Linux UAPI values are stable even when a Python build omits these names.
# Import fcntl after host admission so unsupported hosts can discover the
# backend and receive its public target diagnostic.
F_ADD_SEALS = 1033
F_GET_SEALS = 1034
REQUIRED_SEALS = 0x0001 | 0x0002 | 0x0004 | 0x0008


class SelfhostBuildRejected(ValueError):
    def __init__(self, code, message):
        self.code = code
        self.capture = None
        super().__init__(code + ": " + message)


def _reject(code, message):
    raise SelfhostBuildRejected(code, message)


def _require_host():
    if (sys.platform != "linux" or platform.machine().lower() not in {"x86_64", "amd64"}
            or sys.byteorder != "little"
            or any(ctypes.sizeof(kind) != 8 for kind in
                   (ctypes.c_void_p, ctypes.c_long, ctypes.c_size_t))
            or not callable(getattr(os, "memfd_create", None))
            or any(not hasattr(os, name) for name in ("MFD_CLOEXEC", "MFD_ALLOW_SEALING"))):
        _reject("E_HIA_SELFHOST_TARGET", "sealed native compilation requires Linux x86-64 LP64")
    try:
        import fcntl
    except ImportError:
        _reject("E_HIA_SELFHOST_TARGET", "sealed native compilation requires Python fcntl support")
    return fcntl


def _digest(value):
    return type(value) is str and re.fullmatch("[0-9a-f]{64}", value) is not None


def _path(value):
    value = Path(value)
    if ".." in value.parts or "\0" in str(value):
        _reject("E_HIA_SELFHOST_PATH", "parent traversal is not a compiler path")
    return value.absolute()


def _identity(info):
    return tuple(getattr(info, name) for name in (
        "st_dev", "st_ino", "st_mode", "st_uid", "st_nlink", "st_size",
        "st_mtime_ns", "st_ctime_ns"))


def _open_directory(path):
    path = _path(path)
    descriptor = os.open("/", os.O_RDONLY | os.O_DIRECTORY | os.O_CLOEXEC)
    try:
        for part in path.parts[1:]:
            following = os.open(part, os.O_RDONLY | os.O_DIRECTORY | os.O_CLOEXEC
                                | os.O_NOFOLLOW, dir_fd=descriptor)
            os.close(descriptor)
            descriptor = following
        return descriptor
    except BaseException:
        os.close(descriptor)
        raise


class _OutputDirectory:
    """Keep every staging/publication effect in the admitted directory inode."""
    def __init__(self, path):
        self.path = _path(path)
        self.fd = _open_directory(self.path)
        info = os.fstat(self.fd)
        self.identity = (info.st_dev, info.st_ino)
        # The optional native publication child must resolve the owner's
        # retained descriptor, not the same descriptor number in its own table.
        self.anchor = Path("/proc/" + str(os.getpid()) + "/fd/" + str(self.fd))

    def check(self):
        descriptor = _open_directory(self.path)
        try:
            info = os.fstat(descriptor)
            if (info.st_dev, info.st_ino) != self.identity:
                _reject("E_HIA_SELFHOST_OUTPUT", "output parent changed during compilation")
        finally:
            os.close(descriptor)

    def close(self):
        os.close(self.fd)


@dataclass(frozen=True)
class _Snapshot:
    path: Path
    raw: bytes
    identity: tuple


def _read(path, limit):
    """Open every directory and the file without following any symlink."""
    path = _path(path)
    directory = os.open("/", os.O_RDONLY | os.O_DIRECTORY | os.O_CLOEXEC)
    try:
        for part in path.parts[1:-1]:
            following = os.open(part, os.O_RDONLY | os.O_DIRECTORY | os.O_CLOEXEC
                                | os.O_NOFOLLOW, dir_fd=directory)
            os.close(directory)
            directory = following
        fd = os.open(path.name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK
                     | os.O_CLOEXEC, dir_fd=directory)
        with os.fdopen(fd, "rb") as stream:
            before = os.fstat(stream.fileno())
            if (not stat.S_ISREG(before.st_mode) or before.st_nlink != 1
                    or before.st_uid not in (0, os.getuid()) or before.st_mode & 0o022
                    or not 0 < before.st_size <= limit):
                _reject("E_HIA_SELFHOST_FILE", "compiler input must be an owned bounded regular file")
            raw = stream.read(limit + 1)
            after = os.fstat(stream.fileno())
            if len(raw) != before.st_size or _identity(before) != _identity(after):
                _reject("E_HIA_SELFHOST_STALE", "compiler input changed during read")
        observed = os.stat(path.name, dir_fd=directory, follow_symlinks=False)
        if _identity(observed) != _identity(before):
            _reject("E_HIA_SELFHOST_STALE", "compiler pathname changed during read")
        return _Snapshot(path, raw, _identity(before))
    finally:
        os.close(directory)


def _pairs(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            _reject("E_HIA_SELFHOST_MANIFEST", "duplicate compiler manifest field")
        result[key] = value
    return result


def _decode(raw):
    def constant(_value):
        _reject("E_HIA_SELFHOST_MANIFEST", "nonfinite compiler manifest value")
    return json.loads(raw, object_pairs_hook=_pairs, parse_constant=constant)


def _inspect_executable(raw):
    """Closed executable layout emitted by the HIA Core-JSON packer."""
    if (not 176 < len(raw) <= MAX_EXECUTABLE_BYTES
            or raw[:16] != b"\x7fELF\x02\x01\x01" + bytes(9)
            or struct.unpack_from("<HHIQQQIHHHHHH", raw, 16) !=
               (2, 62, 1, 0x4000b0, 64, 0, 0, 64, 56, 2, 0, 0, 0)
            or struct.unpack_from("<IIQQQQQQ", raw, 64) !=
               (1, 5, 0, 0x400000, 0x400000, len(raw), len(raw), 4096)
            or struct.unpack_from("<IIQQQQQQ", raw, 120) !=
               (0x6474e551, 6, 0, 0, 0, 0, 0, 16)):
        _reject("E_HIA_SELFHOST_EXECUTABLE", "compiler is not the closed syscall-only ELF profile")


def manifest_value(executable, *, compiler_sha256, frontend_sha256, packer_sha256,
                   source_sha256, cold_report_sha256, target=TARGET,
                   bootstrap_compiler_sha256=None, bootstrap_cold_report_sha256=None):
    """Build a selection record; callers retain their actual qualification scope.

    A null cold digest is a development build, never a fabricated cold pass.
    Runtime pins select trusted bytes; they do not independently prove the
    declared provenance or promote a development image into a release.
    """
    raw = Path(executable).read_bytes()
    _inspect_executable(raw)
    if target not in {TARGET, AARCH64_TARGET}:
        _reject("E_HIA_SELFHOST_TARGET", "unsupported native compiler output target")
    result = {"schema": SCHEMA, "profile": PROFILE, "target": target,
            "output_profile": "elf", "executable_path": Path(executable).name,
            "executable_sha256": sha256(raw).hexdigest(), "executable_bytes": len(raw),
            "compiler_sha256": compiler_sha256, "frontend_sha256": frontend_sha256,
            "packer_sha256": packer_sha256, "source_sha256": source_sha256,
            "cold_report_sha256": cold_report_sha256}
    if target == AARCH64_TARGET:
        if (cold_report_sha256 is not None or not _digest(bootstrap_compiler_sha256)
                or bootstrap_cold_report_sha256 is not None and not _digest(bootstrap_cold_report_sha256)):
            _reject("E_HIA_SELFHOST_MANIFEST", "A64 compiler and bootstrap cold provenance must remain separate")
        result.update({"schema": AARCH64_SCHEMA, "profile": AARCH64_PROFILE,
                       "compiler_host_target": TARGET,
                       "bootstrap_compiler_sha256": bootstrap_compiler_sha256,
                       "bootstrap_cold_report_sha256": bootstrap_cold_report_sha256})
    return result


class _Selection:
    def __init__(self, path, expected_sha256, *, target=TARGET):
        if target not in {TARGET, AARCH64_TARGET}:
            _reject("E_HIA_SELFHOST_TARGET", "unsupported native compiler output target")
        _require_host()
        if not _digest(expected_sha256):
            _reject("E_HIA_SELFHOST_PIN", "an exact lowercase compiler manifest SHA256 is required")
        manifest = _read(path, MAX_MANIFEST_BYTES)
        if sha256(manifest.raw).hexdigest() != expected_sha256:
            _reject("E_HIA_SELFHOST_PIN", "compiler manifest differs from the operator pin")
        value = _decode(manifest.raw)
        fields = {"schema", "profile", "target", "output_profile", "executable_path",
                  "executable_sha256", "executable_bytes", "compiler_sha256",
                  "frontend_sha256", "packer_sha256", "source_sha256", "cold_report_sha256"}
        schema, profile, source_files = SCHEMA, PROFILE, SOURCE_FILES
        if target == AARCH64_TARGET:
            fields = fields | {"compiler_host_target", "bootstrap_compiler_sha256",
                               "bootstrap_cold_report_sha256"}
            schema, profile, source_files = AARCH64_SCHEMA, AARCH64_PROFILE, AARCH64_SOURCE_FILES
        if (type(value) is not dict or set(value) != fields
                or value["schema"] != schema or value["profile"] != profile
                or value["target"] != target or value["output_profile"] != "elf"
                or target == AARCH64_TARGET and value["compiler_host_target"] != TARGET
                or target == AARCH64_TARGET and (
                    value["cold_report_sha256"] is not None
                    or not _digest(value["bootstrap_compiler_sha256"])
                    or value["bootstrap_cold_report_sha256"] is not None
                       and not _digest(value["bootstrap_cold_report_sha256"]))
                or type(value["executable_path"]) is not str or not value["executable_path"]
                or Path(value["executable_path"]).name != value["executable_path"]
                or value["executable_path"] in {".", ".."}
                or any(not _digest(value[key]) for key in (
                    "executable_sha256", "compiler_sha256", "frontend_sha256", "packer_sha256"))
                or type(value["executable_bytes"]) is not int
                or not 176 < value["executable_bytes"] <= MAX_EXECUTABLE_BYTES
                or type(value["source_sha256"]) is not dict
                or set(value["source_sha256"]) != set(source_files)
                or any(not _digest(digest) for digest in value["source_sha256"].values())
                or value["cold_report_sha256"] is not None and not _digest(value["cold_report_sha256"])):
            _reject("E_HIA_SELFHOST_MANIFEST", "unsupported native compiler selection contract")
        self.snapshots = [(manifest, MAX_MANIFEST_BYTES)]
        for name in source_files:
            snapshot = _read(_source_resource_path(name), MAX_SOURCE_BYTES)
            if sha256(snapshot.raw).hexdigest() != value["source_sha256"][name]:
                _reject("E_HIA_SELFHOST_SOURCE", "installed compiler source differs: " + name)
            self.snapshots.append((snapshot, MAX_SOURCE_BYTES))
        executable = _read(manifest.path.parent / value["executable_path"], MAX_EXECUTABLE_BYTES)
        if (len(executable.raw) != value["executable_bytes"]
                or sha256(executable.raw).hexdigest() != value["executable_sha256"]):
            _reject("E_HIA_SELFHOST_EXECUTABLE", "compiler executable differs from the operator-pinned bytes")
        _inspect_executable(executable.raw)
        self.snapshots.append((executable, MAX_EXECUTABLE_BYTES))
        self.value, self.sha256, self.executable = value, expected_sha256, executable.raw
        self.check()

    def check(self):
        for original, limit in self.snapshots:
            if _read(original.path, limit) != original:
                _reject("E_HIA_SELFHOST_STALE", "compiler selection changed during the operation")


def _sealed_executable(raw):
    fcntl = _require_host()
    fd = os.memfd_create("hia-selfhost-compiler", os.MFD_CLOEXEC | os.MFD_ALLOW_SEALING)
    try:
        offset = 0
        while offset < len(raw):
            count = os.write(fd, raw[offset:])
            if count <= 0:
                _reject("E_HIA_SELFHOST_CAPTURE", "short executable capture")
            offset += count
        os.fchmod(fd, 0o500)
        fcntl.fcntl(fd, F_ADD_SEALS, REQUIRED_SEALS)
        seals = fcntl.fcntl(fd, F_GET_SEALS)
        if seals & REQUIRED_SEALS != REQUIRED_SEALS or os.pread(fd, len(raw) + 1, 0) != raw:
            _reject("E_HIA_SELFHOST_CAPTURE", "kernel seal or captured executable readback failed")
        return fd, seals
    except BaseException:
        os.close(fd)
        raise


def _run(fd, wire, timeout_seconds, cwd, *, argv0=None,
         stdout_limit=MAX_OBJECT_BYTES, accepted_statuses=(0,), deadline=None):
    """Bound all streams and retain leader ownership through group cleanup.

    The admitted compiler has no fork/clone operation. This is lifetime control
    of that trusted compiler, not a sandbox for arbitrary operator-selected code.
    """
    _require_posix_ownership()
    if deadline is not None and (type(deadline) not in (int, float) or not math.isfinite(deadline)):
        _reject("E_HIA_SELFHOST_BUDGET", "absolute compilation deadline must be finite")
    started = time.monotonic()
    deadline = (started + timeout_seconds if deadline is None
                else min(deadline, started + timeout_seconds))
    if started >= deadline:
        _reject("E_HIA_SELFHOST_TIMEOUT", "native compilation exhausted its original wall-time budget")
    executable = "/proc/self/fd/" + str(fd)
    proc = subprocess.Popen([argv0 or executable], executable=executable, pass_fds=(fd,),
                            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                            env={"PATH": ""}, cwd=cwd, start_new_session=True, close_fds=True)
    captured = {"stdout": bytearray(), "stderr": bytearray()}
    written, eof = 0, set()
    failure = None
    try:
        with selectors.DefaultSelector() as selector:
            for stream, event, name in ((proc.stdin, selectors.EVENT_WRITE, "stdin"),
                                        (proc.stdout, selectors.EVENT_READ, "stdout"),
                                        (proc.stderr, selectors.EVENT_READ, "stderr")):
                os.set_blocking(stream.fileno(), False)
                selector.register(stream, event, name)
            while True:
                now = time.monotonic()
                if now >= deadline:
                    _reject("E_HIA_SELFHOST_TIMEOUT", "native compilation exceeded its wall-time budget")
                terminal = _posix_observe(proc)
                if terminal is not None and not selector.get_map():
                    break
                for key, _mask in selector.select(min(0.02, deadline - now)):
                    stream, name = key.fileobj, key.data
                    if name == "stdin":
                        try:
                            count = os.write(stream.fileno(), wire[written:written + 65536])
                            written += count
                        except BrokenPipeError:
                            count = 0
                        except BlockingIOError:
                            continue
                        if written == len(wire) or count == 0:
                            selector.unregister(stream)
                            stream.close()
                    else:
                        limit = stdout_limit if name == "stdout" else MAX_STDERR_BYTES
                        try:
                            chunk = os.read(stream.fileno(), min(65536, limit + 1 - len(captured[name])))
                        except BlockingIOError:
                            continue
                        if not chunk:
                            selector.unregister(stream)
                            stream.close()
                            eof.add(name)
                        else:
                            captured[name].extend(chunk)
                            if len(captured[name]) > limit:
                                _reject("E_HIA_SELFHOST_OUTPUT_LIMIT", "native compiler exceeded its " + name + " budget")
        elapsed = time.monotonic() - started
    except BaseException as error:
        failure = error
        raise
    finally:
        try:
            _terminate(proc)
        except BaseException as cleanup_error:
            if failure is None:
                raise
            failure.add_note("Native compiler cleanup failed: " + str(cleanup_error))
        finally:
            for stream in (proc.stdin, proc.stdout, proc.stderr):
                stream.close()
        if isinstance(failure, SelfhostBuildRejected):
            failure.capture = {
                "returncode": proc.returncode, "wall_seconds": time.monotonic() - started,
                "stdin_bytes": len(wire), "stdin_written_bytes": written,
                "stdout_bytes_retained": len(captured["stdout"]),
                "stderr_bytes_retained": len(captured["stderr"]),
                "stdout_sha256": sha256(captured["stdout"]).hexdigest(),
                "stderr_sha256": sha256(captured["stderr"]).hexdigest(),
                "stdout_complete": "stdout" in eof, "stderr_complete": "stderr" in eof,
                "leader_reaped": proc.returncode is not None,
                "execution": "sealed-memfd-exec"}
    stdout, stderr = bytes(captured["stdout"]), bytes(captured["stderr"])
    receipt = {"returncode": proc.returncode, "wall_seconds": elapsed,
               "stdin_bytes": len(wire), "stdin_written_bytes": written,
               "stdin_sha256": sha256(wire).hexdigest(),
               "stdout_bytes": len(stdout), "stdout_sha256": sha256(stdout).hexdigest(),
               "stderr_bytes": len(stderr), "stderr_sha256": sha256(stderr).hexdigest(),
               "stdout_complete": "stdout" in eof, "stderr_complete": "stderr" in eof,
               "leader_reaped": proc.returncode is not None,
               "execution": "sealed-memfd-exec", "runtime_executable_dependencies": []}
    if proc.returncode not in accepted_statuses or stderr or eof != {"stdout", "stderr"} or written != len(wire):
        error = SelfhostBuildRejected("E_HIA_SELFHOST_COMPILE",
            "native compiler refused input or failed (exit %s)" % proc.returncode)
        error.capture = receipt
        raise error
    return stdout, receipt


def _verify_selfhost_input(document, *, capture=None, timeout_seconds=30, deadline=None):
    """Retain public Core checks after the complete native nominal process."""
    from .hia_program import VerifiedProgram, _decode, _reject as reject_core, verify_program
    from .hia_schema import COMPOSITE_SCHEMAS

    original = document.structured_bytes if isinstance(document, VerifiedProgram) else None
    if original is not None and type(original) is not bytes:
        reject_core("structured input must be immutable canonical bytes", "E_HIA_FORMAT")
    value, raw = _decode(document if original is None else original)
    if (type(value) is not dict or type(value.get("schema")) is not str
            or value["schema"] not in COMPOSITE_SCHEMAS):
        return verify_program(document), None
    if original is not None:
        # This is an immutable representation check, before any executable is
        # launched. The HIA owner still proves correspondence to the nominal
        # program; a caller-created VerifiedProgram cannot launder extra bytes.
        if type(document.canonical_bytes) is not bytes:
            reject_core("structured input and executable core differ", "E_HIA_CORE")
        _core_value, canonical = _decode(document.canonical_bytes)
        if raw != original or canonical != document.canonical_bytes:
            reject_core("structured input and executable core differ", "E_HIA_CORE")
    from .hia_nominal_program_native import lower_nominal
    native_original, native_core, profile, receipt = lower_nominal(
        raw, timeout_seconds=timeout_seconds, deadline=deadline)
    if native_original != raw or profile != int(value["schema"][-1]):
        reject_core("complete native nominal input identity differs", "E_HIA_CORE")
    core = verify_program(native_core)
    if core.canonical_bytes != native_core:
        reject_core("complete native nominal Core is not canonical", "E_HIA_CORE")
    if capture is not None:
        capture.update(receipt)
    if original is not None and (raw != original or core.canonical_bytes != document.canonical_bytes):
        reject_core("structured input and executable core differ", "E_HIA_CORE")
    return VerifiedProgram(core.canonical_bytes, raw), value["schema"]


def build_program_selfhost(document, output, *, manifest=None, manifest_sha256=None,
                           timeout_seconds=30, target=TARGET, kind="object",
                           machine_plan=None, foreign_buffer_exports=()):
    """Compile bounded Core or native-lowered nominal inputs without the Python emitter."""
    if (target not in {TARGET, AARCH64_TARGET} or kind != "object" or machine_plan is not None
            or foreign_buffer_exports):
        _reject("E_HIA_SELFHOST_PROFILE", "selfhost supports canonical scalar ELF objects only")
    if (type(timeout_seconds) not in (int, float) or not math.isfinite(timeout_seconds)
            or not 0 < timeout_seconds <= 3600):
        _reject("E_HIA_SELFHOST_BUDGET", "compilation deadline must be finite and in (0,3600] seconds")
    # Admission, nominal lowering, compiler selection, code generation and
    # publication share the caller's original deadline. Each subprocess also
    # receives that deadline so the last boundary cannot grant a fresh budget.
    deadline = time.monotonic() + timeout_seconds

    def remaining():
        budget = deadline - time.monotonic()
        if budget <= 0:
            _reject("E_HIA_SELFHOST_TIMEOUT", "native build exhausted its original wall-time budget")
        return budget

    # Both x86-64 and AArch64 output profiles execute their selected compiler
    # on this Linux x86-64 host. Preserve that distinction before any effects.
    _require_host()
    destination = _path(output)
    if (destination.exists() or destination.is_symlink() or not destination.parent.is_dir()
            or destination.parent.resolve() != destination.parent):
        _reject("E_HIA_SELFHOST_OUTPUT", "output must be a new path under an existing nonsymlink directory")
    from .hia_public_selfhost_native import NativePublicOwner, complete_profile_selected
    if (manifest is None) != (manifest_sha256 is None):
        _reject("E_HIA_SELFHOST_PIN", "explicit compiler selection requires both manifest and SHA256")
    if manifest is None or complete_profile_selected(manifest):
        if target != TARGET:
            _reject("E_HIA_SELFHOST_TARGET", "complete native public owner requires Linux x86-64")
        selection = NativePublicOwner.package() if manifest is None else NativePublicOwner(manifest, manifest_sha256)
        from .hia_public_program_selfhost import build_public_program_selfhost
        return build_public_program_selfhost(document, destination, deadline=deadline, selection=selection)
    # An independent explicit D selection extends this original call surface.
    # Legacy x86/A64 manifests retain the complete existing path below. Once
    # selected, a D pin, source or native refusal cannot fall back to it.
    from .hia_public_program_selfhost import public_profile_selected, build_public_program_selfhost
    if public_profile_selected(manifest):
        if target != TARGET:
            _reject("E_HIA_SELFHOST_TARGET", "public D compiler requires its explicit Linux x86-64 target")
        return build_public_program_selfhost(document, destination,
            manifest=manifest, manifest_sha256=manifest_sha256, deadline=deadline)
    from .hia_program import SCALARS
    nominal_capture = {}
    program, nominal_schema = _verify_selfhost_input(document, capture=nominal_capture,
                                                     timeout_seconds=remaining(), deadline=deadline)
    remaining()
    value = program.as_dict()
    if value["schema"] not in {"hepta.hia.program.v6", "hepta.hia.program.v7",
                               "hepta.hia.program.v8", "hepta.hia.program.v9"}:
        _reject("E_HIA_SELFHOST_PROFILE", "selfhost accepts primitive Core v6-v9 or native-lowered canonical nominal input")
    exports = sorted(program.scalar_entrypoints)
    functions = {function["name"]: function for function in value["functions"]}
    if not 1 <= len(exports) <= 128:
        _reject("E_HIA_SELFHOST_PROFILE", "selfhost requires one to 128 scalar entrypoints")
    for name in exports:
        fn = functions[name]
        if (len(fn["params"]) > 16 or len(fn["returns"]) > 1
                or any(p["type"] not in SCALARS - {"unit"} for p in fn["params"])
                or any(t not in SCALARS for t in fn["returns"])):
            _reject("E_HIA_SELFHOST_PROFILE", "export is outside the selfhost scalar ABI: " + name)
    value["exports"] = exports
    wire = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
                      allow_nan=False).encode("utf-8")
    if len(wire) > MAX_INPUT_BYTES:
        _reject("E_HIA_SELFHOST_PROFILE", "native Core wire exceeds 8 MiB")
    remaining()
    directory = _OutputDirectory(destination.parent)
    try:
        selection = _Selection(manifest, manifest_sha256, target=target)
        remaining()
        if nominal_capture:
            admission_compiler = (selection.value["bootstrap_compiler_sha256"]
                                  if target == AARCH64_TARGET else selection.value["compiler_sha256"])
            if nominal_capture["compiler_sha256"] != admission_compiler:
                _reject("E_HIA_SELFHOST_NOMINAL", "nominal and compiler selections differ: compiler_sha256")
            contract = "docs/HIA_SELFHOST_CORE_SUPPORT.json"
            if nominal_capture["source_sha256"][contract] != selection.value["source_sha256"][contract]:
                _reject("E_HIA_SELFHOST_NOMINAL", "nominal and compiler source contracts differ")
        fd, seals = _sealed_executable(selection.executable)
        try:
            directory.check()
            with tempfile.TemporaryDirectory(prefix=".hia-selfhost-", dir=directory.anchor) as temporary:
                data, capture = _run(fd, wire, remaining(), temporary, deadline=deadline)
                remaining()
                symbols = inspect_object_symbols(data, "ELF64", 183 if target == AARCH64_TARGET else 62)
                remaining()
                if symbols["defined"] != frozenset(exports) or not symbols["undefined"] <= IMPORTS:
                    _reject("E_HIA_SELFHOST_OBJECT", "native object import/export inventory differs")
                selection.check()
                directory.check()
                remaining()
                stage = Path(temporary) / "program.o"
                captured_destination = directory.anchor / destination.name
                with stage.open("xb") as stream:
                    stream.write(data)
                    stream.flush()
                    os.fsync(stream.fileno())
                remaining()
                publication = publish_verified(stage, captured_destination, data)
                try:
                    selection.check()
                    directory.check()
                    verify_published(stage, destination, data)
                    directory.check()
                    remaining()
                except BaseException:
                    withdraw_own_link(stage, captured_destination)
                    raise
        finally:
            os.close(fd)
    finally:
        directory.close()
    report = {"schema": "hepta.hia.program.selfhost-native.v1", "ok": True,
            "status": "native_emitted_not_executed", "profile": selection.value["profile"],
            "target": target, "kind": "object", "output": str(destination),
            "input_sha256": program.input_sha256, "core_sha256": program.sha256,
            "compiler_wire_sha256": sha256(wire).hexdigest(),
            "compiler_manifest_sha256": selection.sha256,
            "compiler_executable_sha256": selection.value["executable_sha256"],
            "compiler_source_sha256": selection.value["source_sha256"],
            "compiler_cold_report_sha256": selection.value["cold_report_sha256"],
            "compiler_provenance": {key: selection.value[key] for key in (
                "compiler_sha256", "frontend_sha256", "packer_sha256")},
            "artifact_sha256": publication["sha256"], "artifact_bytes": publication["bytes"],
            "object_sha256": sha256(data).hexdigest(), "exports": exports,
            "binary_inventory": {name: sorted(values) for name, values in symbols.items()},
            "capture": capture, "kernel_executable_seals": seals,
            "claims": {"native_representation_and_codegen": True,
                "python_emitter_used": False, "external_linker_used": False,
                "fallback_used": False, "compiler_executed": True,
                "generated_program_executed": False, "hosted_cli_and_publication": True,
                "operator_pin_is_correctness_proof": False,
                "whole_native_delivery_qualified": False, "production_activated": False}}

    if nominal_schema is not None:
        report["nominal_capture"] = nominal_capture
        report["nominal_lowering"] = {
            "input_schema": nominal_schema, "core_schema": value["schema"],
            "semantic_owners": "selected-complete-HIA", "host_semantic_fallback": False,
            "primitive_core_reverified": True, "nominal_public_abi_promoted": False}
    if target == AARCH64_TARGET:
        report["compiler_host_target"] = TARGET
        report["output_abi"] = "AAPCS64 scalar exports; borrowed and owned resources remain internal"
        report["bootstrap_provenance"] = {"compiler_sha256": selection.value["bootstrap_compiler_sha256"],
            "cold_report_sha256": selection.value["bootstrap_cold_report_sha256"],
            "new_a64_compiler_cold_qualified": False}
    return report


from .hia_loaded_source import register_loaded_module as _register_loaded_source
_register_loaded_source(__name__)
