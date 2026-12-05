"""Own one development author invocation and its ordinary Linux descendants.

The existing cold-process supervisor performs subreaper setup, descendant
termination and the final kernel ECHILD observation. This adapter preserves the
preparation entry's one absolute work deadline and captures optional binary
stdin in a sealed memfd before exec. It never extends a timed-out author's work.
"""
from __future__ import annotations

from hashlib import sha256
import json
import math
import os
from pathlib import Path
import signal
import subprocess
import sys
import time

from tools import hia_selfhost_process_owner as owner

CLEANUP_SECONDS = 3
MAX_WORK_SECONDS = 120


def _stdin_command(command, path, raw, environment):
    # All code and expected identities are in the supervisor's hashed request.
    # The original author is exec'ed in this same child; no extra unowned child
    # or pipe feeder is created. A regular, no-follow capture precedes sealing.
    code = '''import fcntl, hashlib, os, stat
path, expected_size, expected_sha, command, environment = CAPTURE
flags = os.O_RDONLY | os.O_CLOEXEC | os.O_NOFOLLOW | os.O_NONBLOCK
source = os.open(path, flags)
sealed = os.memfd_create("hia-preparation-stdin", os.MFD_CLOEXEC | os.MFD_ALLOW_SEALING)
try:
    before = os.fstat(source)
    if not stat.S_ISREG(before.st_mode) or before.st_size != expected_size:
        raise RuntimeError("preparation input is not the captured regular file")
    digest = hashlib.sha256()
    remaining = expected_size
    while remaining:
        block = os.read(source, min(65536, remaining))
        if not block:
            raise RuntimeError("preparation input was truncated")
        digest.update(block)
        remaining -= len(block)
        view = memoryview(block)
        while view:
            written = os.write(sealed, view)
            if written <= 0:
                raise RuntimeError("preparation input sealing write failed")
            view = view[written:]
    after = os.fstat(source)
    fields = ("st_dev", "st_ino", "st_size", "st_mtime_ns", "st_ctime_ns")
    if (os.read(source, 1) or digest.hexdigest() != expected_sha
            or any(getattr(before, name) != getattr(after, name) for name in fields)):
        raise RuntimeError("preparation input changed during capture")
    # Linux UAPI values are stable even when this Python omits their names.
    # The actual kernel operation and readback remain mandatory.
    seals = 1 | 2 | 4 | 8
    fcntl.fcntl(sealed, getattr(fcntl, "F_ADD_SEALS", 1033), seals)
    if fcntl.fcntl(sealed, getattr(fcntl, "F_GET_SEALS", 1034)) & seals != seals:
        raise RuntimeError("preparation input is not sealed")
    os.lseek(sealed, 0, os.SEEK_SET)
    os.dup2(sealed, 0, inheritable=True)
finally:
    os.close(source)
    os.close(sealed)
os.execve(command[0], command, environment)
'''
    capture = (str(path), len(raw), sha256(raw).hexdigest(), command, environment)
    return [sys.executable, "-I", "-S", "-B", "-c", code.replace("CAPTURE", repr(capture), 1)]


def capture(command, *, cwd, env, output, label, raw=None, timeout=120, started_ns=None):
    """Return CompletedProcess and a source-bound ownership receipt, even on failure.

    The caller must require preparation_completed, not merely returncode == 0.
    Unknown ownership/receipt state is a hold and cannot authorize a successor.
    """
    started = time.monotonic_ns() if started_ns is None else started_ns
    owner.require(type(started) is int and 0 <= started <= time.monotonic_ns(),
                  "preparation start clock is invalid")
    owner.require(type(timeout) in (int, float) and math.isfinite(timeout)
                  and 0 < timeout <= MAX_WORK_SECONDS and int(timeout * 1e9) > 0,
                  "preparation work budget is outside its original bound")
    owner.require(type(command) is list and command
                  and all(type(arg) is str and arg and "\0" not in arg for arg in command),
                  "nonempty shell-free preparation command required")
    owner.require(Path(command[0]).is_absolute(), "preparation executable must be absolute")
    owner.require(type(env) is dict and all(type(k) is str and type(v) is str and k
                  and "=" not in k and "\0" not in k + v for k, v in env.items()),
                  "explicit preparation environment required")
    owner.require(type(label) is str and label and all(c.isascii() and (c.isalnum() or c in "-_")
                                                     for c in label), "invalid preparation label")
    owner.require(raw is None or type(raw) is bytes, "preparation input must be exact bytes")
    owner.require_linux()
    output = Path(output).resolve(strict=True)
    paths = {key: str(output / (label + suffix)) for key, suffix in (
        ("stdout_path", ".stdout"), ("stderr_path", ".stderr"), ("receipt_path", ".owner.json"))}
    selected = list(command)
    if raw is not None:
        input_path = output / (label + ".input")
        owner.create(input_path, raw)
        selected = _stdin_command(selected, input_path, raw, dict(env))
    for key in ("stdout_path", "stderr_path"):
        owner.create(paths[key], b"")
    owner.require(not Path(paths["receipt_path"]).exists(), "new preparation owner receipt required")
    implementation = Path(owner.__file__).resolve()
    implementation_hash = sha256(implementation.read_bytes()).hexdigest()
    deadline = started + int(timeout * 1e9)
    request = {"schema": owner.SCHEMA, "command": selected, "cwd": str(Path(cwd).resolve(strict=True)),
        "env": dict(env), **paths, "parent_pid": os.getpid(), "started_ns": started,
        "deadline_ns": deadline, "qualification_seconds": timeout,
        "cleanup_seconds": CLEANUP_SECONDS, "implementation_sha256": implementation_hash}
    request_raw = owner.wire(request)
    owner.require(len(request_raw) <= owner.MAX_REQUEST_BYTES, "preparation owner request exceeds its bound")
    request_path = Path(paths["receipt_path"] + ".request.json")
    owner.create(request_path, request_raw)
    request_hash = sha256(request_raw).hexdigest()
    owner_out, owner_err = (Path(paths["receipt_path"] + suffix) for suffix in (".stdout.log", ".stderr.log"))
    owner.create(owner_out, b"")
    owner.create(owner_err, b"")
    with owner_out.open("ab", buffering=0) as stdout, owner_err.open("ab", buffering=0) as stderr:
        supervisor = subprocess.Popen([sys.executable, "-I", "-S", "-B", str(implementation),
            "--request", str(request_path), "--request-sha256", request_hash], stdin=subprocess.DEVNULL,
            stdout=stdout, stderr=stderr, close_fds=True, start_new_session=True)
    confirmed = True
    try:
        supervisor.wait(timeout=max(0.001, (deadline - time.monotonic_ns()) / 1e9 + CLEANUP_SECONDS + 2))
    except subprocess.TimeoutExpired:
        # The owner handles this signal and reaps its descendants. Killing the
        # owner first would recreate the defect this adapter is fixing.
        supervisor.send_signal(signal.SIGTERM)
        try:
            supervisor.wait(timeout=CLEANUP_SECONDS)
        except subprocess.TimeoutExpired:
            confirmed = False
    result = {"schema": owner.SCHEMA, "status": "OWNER_UNCONFIRMED_HOLD" if not confirmed
              else "OWNER_RECEIPT_MISSING_HOLD", "supervisor_pid": supervisor.pid,
              "supervisor_returncode": supervisor.returncode, "returncode": None,
              "cleanup": {"complete": False}, "preparation_completed": False,
              "work_deadline_ns": deadline, "work_started_ns": started}
    receipt_path = Path(paths["receipt_path"])
    if confirmed and receipt_path.is_file():
        receipt_raw = receipt_path.read_bytes()
        owner.require(len(receipt_raw) <= 4 * 1024 * 1024, "preparation owner receipt exceeds its bound")
        try:
            observed = json.loads(receipt_raw)
        except (ValueError, UnicodeError):
            observed = None
        if type(observed) is dict:
            owner.require(observed.get("schema") == owner.SCHEMA
                          and observed.get("request_sha256") == request_hash
                          and observed.get("implementation_sha256") == implementation_hash
                          and observed.get("supervisor_pid") == supervisor.pid
                          and sha256(implementation.read_bytes()).hexdigest() == implementation_hash,
                          "preparation owner receipt or implementation identity changed")
            result.update(observed, supervisor_returncode=supervisor.returncode,
                          receipt_sha256=sha256(receipt_raw).hexdigest())
            killed = [event for event in observed.get("events", [])
                      if event.get("kind") == "owned_child_sigkill"]
            result["preparation_completed"] = (
                observed.get("status") == "OWNED_PROCESS_COMPLETED"
                and supervisor.returncode == 0 and observed.get("returncode") == 0
                and observed.get("cleanup", {}).get("complete") is True
                and observed.get("cleanup", {}).get("observed_echild") is True and not killed)
            result["terminated_descendants"] = len(killed)
        else:
            result.update(status="OWNER_RECEIPT_INVALID_HOLD", receipt_bytes=len(receipt_raw),
                          receipt_sha256=sha256(receipt_raw).hexdigest())
    process = subprocess.CompletedProcess(command, result["returncode"],
        Path(paths["stdout_path"]).read_bytes(), Path(paths["stderr_path"]).read_bytes())
    return process, result
