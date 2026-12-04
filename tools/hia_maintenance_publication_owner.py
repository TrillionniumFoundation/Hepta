"""Run the original process supervisor until an existing audit deadline.

This adapter creates the original supervisor's ordinary request with the exact
already-existing absolute deadline. It does not call a relative-time launcher,
modify the supervisor, start a provider or extend the audit. The retained raw
owner request/receipt and real wait result are required for publication closure.
"""
from __future__ import annotations

from hashlib import sha256
import json
import math
import os
from pathlib import Path
import stat
import subprocess
import sys
import time


OWNER_SHA256 = "36946082b3345f45ee2b28f1f810a22936d182a586cd0404154dfb01b3bd53a2"
WORK_NS = 180_000_000_000
CLEANUP_NS = 3_000_000_000
MAX_REQUEST = 262144


def require(condition, message):
    if not condition:
        raise ValueError("E_HIA_MAINTENANCE_PUBLICATION_OWNER: " + message)


def encoded(value):
    return (json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False) + "\n").encode()


def strict_json(raw):
    def unique(pairs):
        value = {}
        for key, item in pairs:
            require(key not in value, "duplicate original owner field")
            value[key] = item
        return value
    return json.loads(raw, object_pairs_hook=unique,
        parse_constant=lambda value: (_ for _ in ()).throw(ValueError(value)))


def stamp(info):
    return [info.st_dev, info.st_ino, info.st_mode, info.st_uid, info.st_gid,
            info.st_nlink, info.st_size, info.st_mtime_ns, info.st_ctime_ns]


def read(path, maximum, *, mode=None):
    path = Path(path)
    require(path.is_absolute() and path.parent.resolve(strict=True) == path.parent,
            "physical complete original owner path required")
    descriptor = os.open(path, os.O_RDONLY | os.O_CLOEXEC | os.O_NOFOLLOW | os.O_NONBLOCK)
    try:
        info = os.fstat(descriptor)
        require(stat.S_ISREG(info.st_mode) and info.st_nlink == 1 and not info.st_mode & 0o022
                and info.st_uid in {0, os.geteuid()} and 0 <= info.st_size <= maximum
                and (mode is None or stat.S_IMODE(info.st_mode) == mode), "original owner file is not ordinary and complete")
        chunks, remaining = [], info.st_size
        while remaining:
            chunk = os.read(descriptor, min(remaining, 1 << 20))
            require(bool(chunk), "short original owner file")
            chunks.append(chunk); remaining -= len(chunk)
        require(not os.read(descriptor, 1) and stamp(info) == stamp(os.fstat(descriptor))
                == stamp(path.lstat()), "original owner file changed during read")
        return b"".join(chunks), stamp(info)
    finally:
        os.close(descriptor)


def create(path, raw):
    descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC, 0o600)
    with os.fdopen(descriptor, "wb") as stream:
        stream.write(raw); stream.flush(); os.fsync(stream.fileno())


def check_interval(interval, *, now=None):
    require(type(interval) is dict and set(interval) == {"origin_ns", "deadline_ns", "boot_id"},
            "original independent audit interval required")
    require(type(interval["origin_ns"]) is type(interval["deadline_ns"]) is int
            and 0 <= interval["origin_ns"] < interval["deadline_ns"]
            and interval["deadline_ns"] - interval["origin_ns"] == WORK_NS
            and interval["boot_id"] == Path("/proc/sys/kernel/random/boot_id").read_text().strip(),
            "original independent audit interval or boot changed")
    current = time.monotonic_ns() if now is None else now
    require(type(current) is int and interval["origin_ns"] <= current < interval["deadline_ns"],
            "publication cannot renew an expired original audit interval")
    return current


def request_interval(request, audit_interval):
    """The integer deadline is authoritative; never reconstruct it from float."""
    fields = {"schema", "command", "cwd", "env", "stdout_path", "stderr_path", "receipt_path",
              "parent_pid", "started_ns", "deadline_ns", "qualification_seconds", "cleanup_seconds",
              "implementation_sha256"}
    require(type(request) is dict and set(request) == fields
            and request["schema"] == "hepta.hia.selfhost-process-owner.v1"
            and request["implementation_sha256"] == OWNER_SHA256, "original exact supervisor request required")
    started, deadline, seconds = request["started_ns"], request["deadline_ns"], request["qualification_seconds"]
    require(type(started) is type(deadline) is int
            and audit_interval["origin_ns"] <= started < deadline == audit_interval["deadline_ns"]
            and type(seconds) is float and math.isfinite(seconds)
            and seconds == (deadline - started) / 1e9 and 0 < seconds <= 180
            and type(request["cleanup_seconds"]) is int and request["cleanup_seconds"] == 3,
            "publication owner must use the exact unrenewed original deadline and cleanup")
    return {"origin_ns": started, "deadline_ns": deadline, "boot_id": audit_interval["boot_id"]}


def complete_owner(owner, request_raw, audit_interval):
    try:
        request = strict_json(request_raw)
        request_interval(request, audit_interval)
    except (ValueError, TypeError, KeyError, UnicodeError):
        return False
    cleanup = owner.get("cleanup", {}) if type(owner) is dict else {}
    if (type(owner) is not dict or type(cleanup) is not dict
            or owner.get("schema") != request["schema"]
            or owner.get("request_sha256") != sha256(request_raw).hexdigest()
            or owner.get("implementation_sha256") != OWNER_SHA256
            or type(owner.get("parent_pid")) is not int or owner["parent_pid"] != request["parent_pid"]
            or type(owner.get("qualification_seconds")) is not float
            or owner["qualification_seconds"] != request["qualification_seconds"]
            or type(owner.get("cleanup_seconds")) is not int or owner["cleanup_seconds"] != 3
            or owner.get("subreaper_enabled") is not True or owner.get("event_overflow") is not False
            or cleanup.get("complete") is not True or cleanup.get("observed_echild") is not True
            or cleanup.get("leader_reaped") is not True or cleanup.get("deadline_exceeded") is not False
            or cleanup.get("remaining_direct_children") != [] or cleanup.get("errors") != []
            or type(cleanup.get("started_ns")) is not int or type(cleanup.get("elapsed_ns")) is not int
            or not 0 <= cleanup["elapsed_ns"] <= CLEANUP_NS
            or not request["started_ns"] <= cleanup["started_ns"]
            or cleanup["started_ns"] + cleanup["elapsed_ns"] > request["deadline_ns"] + CLEANUP_NS):
        return False
    return True


def run_until(command, *, owner_source, cwd, env, output, audit_interval):
    """Capture real owner termination without allocating a new work interval."""
    check_interval(audit_interval)
    require(sys.platform == "linux" and type(command) is list and command
            and all(type(item) is str and "\0" not in item for item in command)
            and Path(command[0]).is_absolute(), "explicit Linux publication command required")
    require(type(env) is dict and all(type(key) is type(value) is str and key and "=" not in key
            and "\0" not in key + value for key, value in env.items()), "complete publication environment")
    output, owner_source, cwd = Path(output), Path(owner_source), Path(cwd)
    require(output.is_absolute() and output.resolve(strict=True) == output
            and stat.S_IMODE(output.stat().st_mode) == 0o700 and output.stat().st_uid == os.geteuid(),
            "permanent owned publication output directory required")
    require(cwd.is_absolute() and cwd.resolve(strict=True) == cwd, "original study working directory required")
    owner_raw, owner_physical = read(owner_source, 1 << 20)
    require(sha256(owner_raw).hexdigest() == OWNER_SHA256, "unchanged original supervisor bytes required")
    paths = {"stdout_path": str(output / "stdout"), "stderr_path": str(output / "stderr"),
             "receipt_path": str(output / "owner.json")}
    create(Path(paths["stdout_path"]), b""); create(Path(paths["stderr_path"]), b"")
    require(not os.path.lexists(paths["receipt_path"]), "original publication owner cannot be replaced")
    started = check_interval(audit_interval)
    deadline = audit_interval["deadline_ns"]
    request = {"schema": "hepta.hia.selfhost-process-owner.v1", "command": list(command), "cwd": str(cwd),
        "env": dict(env), **paths, "parent_pid": os.getpid(), "started_ns": started, "deadline_ns": deadline,
        "qualification_seconds": (deadline - started) / 1e9, "cleanup_seconds": 3,
        "implementation_sha256": OWNER_SHA256}
    request_interval(request, audit_interval)
    request_raw = encoded(request)
    require(len(request_raw) <= MAX_REQUEST, "complete original publication owner request exceeds its bound")
    request_path = output / "owner.json.request.json"
    create(request_path, request_raw)
    owner_stdout, owner_stderr = output / "owner.json.stdout.log", output / "owner.json.stderr.log"
    create(owner_stdout, b""); create(owner_stderr, b"")
    require(read(owner_source, 1 << 20) == (owner_raw, owner_physical), "original supervisor custody changed before launch")
    with owner_stdout.open("ab", buffering=0) as stdout, owner_stderr.open("ab", buffering=0) as stderr:
        process = subprocess.Popen([sys.executable, "-I", "-S", "-B", str(owner_source),
            "--request", str(request_path), "--request-sha256", sha256(request_raw).hexdigest()],
            stdin=subprocess.DEVNULL, stdout=stdout, stderr=stderr, close_fds=True, start_new_session=True)
    try:
        process.wait(timeout=max(0.001, (deadline + CLEANUP_NS - time.monotonic_ns()) / 1e9))
    except subprocess.TimeoutExpired:
        # Never kill the subreaper before it has finished reaping descendants.
        # The original request/owner remains the sole reconciliation identity.
        return {"schema": "hepta.hia.selfhost-process-owner.v1", "status": "OWNER_UNCONFIRMED_HOLD",
            "supervisor_pid": process.pid, "returncode": None, "cleanup": {"complete": False},
            "original_deadline_ns": deadline, "automatic_retry": False}
    try:
        raw, unused = read(output / "owner.json", 4 << 20, mode=0o600)
        owner = strict_json(raw)
    except (OSError, ValueError, UnicodeError) as error:
        return {"schema": "hepta.hia.selfhost-process-owner.v1", "status": "OWNER_RECEIPT_UNAVAILABLE_HOLD",
            "supervisor_pid": process.pid, "supervisor_returncode": process.returncode,
            "returncode": None, "cleanup": {"complete": False}, "error": type(error).__name__,
            "original_deadline_ns": deadline, "automatic_retry": False}
    require(owner.get("supervisor_pid") == process.pid
            and owner.get("request_sha256") == sha256(request_raw).hexdigest()
            and owner.get("implementation_sha256") == OWNER_SHA256
            and read(owner_source, 1 << 20) == (owner_raw, owner_physical),
            "original source-bound publication supervisor identity changed")
    result = {**owner, "supervisor_returncode": process.returncode, "receipt_sha256": sha256(raw).hexdigest()}
    if process.returncode != 0 and result.get("status") == "OWNED_PROCESS_COMPLETED":
        result["status"] = "OWNER_EXIT_MISMATCH_HOLD"
    return result
