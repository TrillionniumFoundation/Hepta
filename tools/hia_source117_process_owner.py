"""Source117 controller transport for the existing Linux process owner.

Only the transport and source-controller budget domain are new. The unchanged
cold owner's supervise() performs subreaper adoption, identity checks, cleanup
and final waitid(ECHILD). Its public cold run_owned() remains capped at 180s.
No result here qualifies a native compiler or installed product.
"""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
import math
import os
from pathlib import Path
import signal
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from tools import hia_selfhost_process_owner as lifecycle

SCHEMA = "hia.source117.controller-process.v1"
MAX_CONTROLLER_SECONDS = 2760
CLEANUP_SECONDS = 3
LIFECYCLE_BYTES = 19517
LIFECYCLE_SHA256 = "1c507ab9a1b67f80aecba5690c4057d6b19100cfd0e83e1681cf4add63b673eb"


def implementations():
    adapter = Path(__file__).resolve()
    original = Path(lifecycle.__file__).resolve()
    lifecycle.require(original == ROOT / "tools/hia_selfhost_process_owner.py",
                      "source controller lifecycle path differs")
    raw = original.read_bytes()
    lifecycle.require(len(raw) == LIFECYCLE_BYTES and sha256(raw).hexdigest() == LIFECYCLE_SHA256,
                      "source controller lifecycle source differs")
    return {"adapter_sha256": sha256(adapter.read_bytes()).hexdigest(),
            "lifecycle_sha256": LIFECYCLE_SHA256}


def validate_request(request):
    lifecycle.require(type(request) is dict and request.get("schema") == SCHEMA,
                      "source controller request schema differs")
    seconds = request["qualification_seconds"]
    lifecycle.require(type(seconds) in (int, float) and math.isfinite(seconds)
                      and 0 < seconds <= MAX_CONTROLLER_SECONDS and int(seconds * 1e9) > 0,
                      "source controller budget exceeds its domain")
    lifecycle.require(type(request["cleanup_seconds"]) is int and request["cleanup_seconds"] == 3,
                      "source controller cleanup budget differs")
    lifecycle.require(request["native_qualified"] is False,
                      "source controller cannot qualify native execution")
    lifecycle.require(request["implementations"] == implementations(),
                      "source controller implementation changed")
    lifecycle.require(type(request["parent_pid"]) is int and request["parent_pid"] > 0,
                      "invalid source controller parent")
    lifecycle.require(type(request["started_ns"]) is int and type(request["deadline_ns"]) is int
                      and request["deadline_ns"] == request["started_ns"] + int(seconds * 1e9),
                      "source controller deadline differs")
    command = request["command"]
    lifecycle.require(type(command) is list and command
                      and all(type(v) is str and v and "\0" not in v for v in command),
                      "nonempty shell-free command required")
    env = request["env"]
    lifecycle.require(type(env) is dict
                      and all(type(k) is str and type(v) is str and k and "=" not in k
                              and "\0" not in k + v for k, v in env.items()),
                      "explicit source controller environment required")
    paths = [request[key] for key in ("stdout_path", "stderr_path", "receipt_path")]
    lifecycle.require(all(type(p) is str and Path(p).is_absolute() for p in paths)
                      and len(set(paths)) == 3, "distinct absolute output paths required")
    lifecycle.require(type(request["cwd"]) is str and Path(request["cwd"]).is_absolute(),
                      "absolute source controller cwd required")


def run_source_command(command, *, cwd, env, stdout_path, stderr_path, receipt_path, budget_seconds):
    """Run one controller command in a fresh, unchanged lifecycle supervisor."""
    lifecycle.require_linux()
    paths = {key: str(Path(value).absolute()) for key, value in (
        ("stdout_path", stdout_path), ("stderr_path", stderr_path), ("receipt_path", receipt_path))}
    started = time.monotonic_ns()
    request = {
        "schema": SCHEMA, "command": command, "cwd": str(Path(cwd).absolute()), "env": env,
        **paths, "parent_pid": os.getpid(), "started_ns": started,
        "deadline_ns": started + int(budget_seconds * 1e9),
        "qualification_seconds": budget_seconds, "cleanup_seconds": CLEANUP_SECONDS,
        "native_qualified": False, "implementations": implementations(),
    }
    validate_request(request)
    raw = lifecycle.wire(request)
    lifecycle.require(len(raw) <= lifecycle.MAX_REQUEST_BYTES, "source controller request exceeds bound")
    lifecycle.require(not Path(paths["receipt_path"]).exists(), "new source controller receipt required")
    for key in ("stdout_path", "stderr_path"):
        lifecycle.create(paths[key], b"")
    request_path = Path(paths["receipt_path"] + ".request.json")
    lifecycle.create(request_path, raw)
    owner_out = Path(paths["receipt_path"] + ".stdout.log")
    owner_err = Path(paths["receipt_path"] + ".stderr.log")
    lifecycle.create(owner_out, b"")
    lifecycle.create(owner_err, b"")
    with owner_out.open("ab", buffering=0) as stdout, owner_err.open("ab", buffering=0) as stderr:
        owner = subprocess.Popen(
            [sys.executable, "-I", "-S", "-B", str(Path(__file__).resolve()),
             "--request", str(request_path), "--request-sha256", sha256(raw).hexdigest()],
            stdin=subprocess.DEVNULL, stdout=stdout, stderr=stderr,
            close_fds=True, start_new_session=True)
    # This is the existing transport allowance, not an extension of the
    # qualification deadline or its original three-second cleanup.
    bound = budget_seconds + CLEANUP_SECONDS + 2
    try:
        lifecycle.wait_owner_exit(owner, max(0.001, bound - (time.monotonic_ns() - started) / 1e9))
    except subprocess.TimeoutExpired:
        # Preserve the existing rule: never kill the subreaper first and then
        # claim its separately-sessioned descendants are gone.
        owner.send_signal(signal.SIGTERM)
        try:
            lifecycle.wait_owner_exit(owner, CLEANUP_SECONDS)
        except subprocess.TimeoutExpired:
            return {"schema": SCHEMA, "status": "OWNER_UNCONFIRMED_HOLD",
                    "supervisor_pid": owner.pid, "returncode": None,
                    "cleanup": {"complete": False}, "native_qualified": False}
    if not Path(paths["receipt_path"]).is_file():
        return {"schema": SCHEMA, "status": "OWNER_RECEIPT_MISSING_HOLD",
                "supervisor_pid": owner.pid, "supervisor_returncode": owner.returncode,
                "returncode": None, "cleanup": {"complete": False}, "native_qualified": False}
    receipt_raw = Path(paths["receipt_path"]).read_bytes()
    lifecycle.require(len(receipt_raw) <= 4 * 1024 * 1024, "source controller receipt exceeds bound")
    try:
        result = json.loads(receipt_raw)
    except (ValueError, UnicodeError):
        result = None
    if type(result) is not dict:
        return {"schema": SCHEMA, "status": "OWNER_RECEIPT_INVALID_HOLD",
                "supervisor_pid": owner.pid, "supervisor_returncode": owner.returncode,
                "returncode": None, "cleanup": {"complete": False}, "native_qualified": False,
                "receipt_bytes": len(receipt_raw), "receipt_sha256": sha256(receipt_raw).hexdigest()}
    lifecycle.require(
        result["schema"] == SCHEMA and result["request_sha256"] == sha256(raw).hexdigest()
        and result["implementations"] == request["implementations"] == implementations()
        and result["supervisor_pid"] == owner.pid and result["native_qualified"] is False,
        "source controller receipt identity differs")
    lifecycle.require(result["qualification_seconds"] == budget_seconds
                      and result["cleanup_seconds"] == CLEANUP_SECONDS,
                      "source controller receipt budgets differ")
    result["supervisor_returncode"] = owner.returncode
    result["receipt_sha256"] = sha256(receipt_raw).hexdigest()
    if owner.returncode != 0 and result["status"] == "OWNED_PROCESS_COMPLETED":
        result["status"] = "OWNER_EXIT_MISMATCH_HOLD"
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--request", required=True, type=Path)
    parser.add_argument("--request-sha256", required=True)
    args = parser.parse_args()
    raw = args.request.read_bytes()
    lifecycle.require(len(raw) <= lifecycle.MAX_REQUEST_BYTES
                      and sha256(raw).hexdigest() == args.request_sha256,
                      "source controller request identity differs")
    request = json.loads(raw)
    validate_request(request)
    # The dedicated child is single-threaded. No subreaper attributes are set
    # in the controller, which may also run its resource-observation thread.
    result = lifecycle.supervise(request)
    result["lifecycle_schema"] = result["schema"]
    result.update(schema=SCHEMA, request_sha256=args.request_sha256,
                  implementations=request["implementations"], native_qualified=False,
                  scope="source117 controller only; not a cold/native qualification")
    lifecycle.require(implementations() == request["implementations"],
                      "source controller source changed during execution")
    lifecycle.create(request["receipt_path"], lifecycle.wire(result))
    return 0 if result["status"] == "OWNED_PROCESS_COMPLETED" else 1


if __name__ == "__main__":
    raise SystemExit(main())
