"""Bounded sealed execution without compiler or publication imports.

These are the original selfhost process controls. Nominal admission consumes
them directly; the public compiler adapter re-exports the same functions.
"""
from __future__ import annotations

import ctypes
from hashlib import sha256
import math
import os
import platform
import selectors
import subprocess
import sys
import time

from .hia_process_ownership import _posix_observe, _require_posix_ownership, _terminate
from .hia_selected_input import SelfhostBuildRejected, _reject

MAX_OBJECT_BYTES = 1 << 20
MAX_STDERR_BYTES = 65536
# Stable Linux UAPI values; fcntl remains an admitted-host-only import.
F_ADD_SEALS = 1033
F_GET_SEALS = 1034
REQUIRED_SEALS = 0x0001 | 0x0002 | 0x0004 | 0x0008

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


for _public in (_require_host, _sealed_executable, _run):
    _public.__module__ = __package__ + '.hia_program_selfhost'
del _public


from .hia_loaded_source import register_loaded_module as _register_loaded_source
_register_loaded_source(__name__)
