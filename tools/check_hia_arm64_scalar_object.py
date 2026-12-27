"""Validate supplied scalar ARM64 Core/object bytes; never emit or execute them.

An owned Python child captures the inputs, models the actual object and retains
queries. One owner deadline includes capture, solver work, cleanup and final
publication. Its receipt is not permission to link, load or adopt code.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
if ROOT.name == "_data" and ROOT.parent.name == "hepta":
    # Explicit wheel resource layout: <installation>/hepta/_data/tools/.
    ROOT = ROOT.parent.parent
if __package__ in {None, ""}:
    sys.path.insert(0, str(ROOT))

from hepta import clang_capture
from hepta import hia_arm64_object_validation as validator_module
from hepta.hia_arm64_object_format import MAX_OBJECT_BYTES, SUPPLIED_TARGETS
from hepta.hia_arm64_object_validation import (
    Budget, MAX_CORE_BYTES, SCHEMA, ValidationDeadline, _save, _validate, capture_regular,
)

MAX_REPORT_BYTES = 36 * 1024 * 1024
CLEANUP_SECONDS = 3.0
PUBLICATION_RESERVE_SECONDS = 0.25
_DIGEST = re.compile(r"[0-9a-f]{64}\Z")


def _now():
    return datetime.now(timezone.utc).isoformat()


def _owner_identity(budget):
    capture_path = Path(clang_capture.__file__).resolve()
    identity = {"tool": capture_regular(Path(__file__).resolve(), 1024 * 1024, budget),
                "process_capture": capture_regular(capture_path, 1024 * 1024, budget),
                "validation_owner_helpers": capture_regular(Path(validator_module.__file__).resolve(), 1024 * 1024, budget)}
    # The dispatcher launches these existing platform owners from separate
    # source files. Bind the selected helper before and after its lifecycle.
    helper = ("windows_capture.py" if os.name == "nt" else
              "darwin_capture.py" if sys.platform == "darwin" else None)
    if helper is not None:
        identity["platform_process_capture"] = {
            "file": helper, **capture_regular(capture_path.with_name(helper), 1024 * 1024, budget)}
    return identity


def _import_locations():
    return {name: str(Path(sys.modules[name].__file__).resolve()) for name in (
        "hepta", "hepta.clang_capture", "hepta.hia_arm64_object_validation",
        "hepta.hia_arm64_object_format", "hepta.hia_arm64_object_machine")}


def _worker(request):
    destination = Path(request["output"])
    budget = Budget(request["timeout_ms"], deadline=request["deadline"])
    record = {"schema": "hepta.hia.arm64-scalar-object-worker.v1", "ok": False,
              "status": "unknown", "inputs": {}, "started_utc": _now(),
              "outer_owner_terminal_required": True, "native_execution_observed": False}
    record["import_locations"] = _import_locations()
    try:
        snapshots = {}
        for kind, name, limit in (("source", "source.core.hepta", MAX_CORE_BYTES),
                                  ("object", "candidate.o", MAX_OBJECT_BYTES)):
            data, identity = capture_regular(request[kind], limit, budget, retain=True)
            snapshots[kind] = data
            with (destination / name).open("xb") as stream:
                stream.write(data)
            record["inputs"][kind] = {**identity, "snapshot": name}
            _save(destination / "worker.json", record)
            pin = request["expected_sha256"].get(kind)
            if pin is not None and identity["sha256"] != pin:
                raise ValueError("supplied " + kind + " SHA256 differs from its expected identity")
            budget.check()
        validation = _validate(snapshots["source"], snapshots["object"], request["target"],
                               budget, destination / "queries")
        record["validation"] = validation
        for kind in ("source", "object"):
            identity = capture_regular(destination / record["inputs"][kind]["snapshot"],
                                       MAX_CORE_BYTES if kind == "source" else MAX_OBJECT_BYTES, budget)
            if identity != {key: record["inputs"][kind][key] for key in ("bytes", "sha256")}:
                raise RuntimeError("retained immutable " + kind + " snapshot changed")
        record.update(ok=validation["ok"], status=validation["status"])
    except Exception as exc:
        record.update(ok=False, status="unknown", error={"type": type(exc).__name__, "message": str(exc)})
    record.update(completed_utc=_now(), elapsed_seconds=time.monotonic() - budget.started)
    try:
        _save(destination / "worker.json", record)
        budget.check()
    except Exception as exc:
        record.update(ok=False, status="unknown",
                      publication_error={"type": type(exc).__name__, "message": str(exc)})
        try:
            _save(destination / "worker.json", record)
        except OSError:
            pass
    print(json.dumps({"ok": record["ok"], "status": record["status"]}, sort_keys=True))
    return 0 if record["ok"] and time.monotonic() < budget.deadline else 1


def _streams(destination, stdout, stderr, record, totals=None):
    for name, data in (("stdout", stdout), ("stderr", stderr)):
        (destination / ("worker." + name)).write_bytes(data)
        record[name] = {"bytes": len(data), "sha256": sha256(data).hexdigest(),
                        "total_bytes": len(data) if totals is None else totals[name]}


def check(source, object_path, output, *, target, timeout_ms=15000, expected_sha256=None):
    budget = Budget(timeout_ms)
    destination = Path(output).absolute()
    if destination.parent.resolve() != destination.parent:
        raise ValueError("evidence parent must not traverse a symlink")
    destination.mkdir(parents=False, exist_ok=False, mode=0o700)
    record = {"schema": "hepta.hia.arm64-scalar-object-check.v1", "ok": False,
              "status": "running", "started_utc": _now(), "timeout_ms": timeout_ms,
              "target": target, "inputs": {}, "compiler_invoked": False,
              "linker_invoked": False, "native_execution_observed": False, "adopted": False,
              "final_image_checked": False, "loaded_image_checked": False,
              "finality": {"requires_command_exit_zero": True,
                           "requires_stdout_receipt_sha256_match": True,
                           "isolated_file_is_execution_authority": False},
              "deadline_scope": "owner-entry-through-input-capture-queries-cleanup-and-terminal-publication",
              "parent_io_deadline_enforcement": "cooperative_checks",
              "child_deadline_enforcement": "owned_process_lifecycle",
              "process": {"started": False, "leader_reaped": False, "cleanup_confirmed": False,
                          "detached_descendant_containment": False}}
    record["import_locations"] = _import_locations()
    result_path = destination / "attempt.json"
    _save(result_path, record)
    try:
        budget.check()
        if type(target) is not str or target not in SUPPLIED_TARGETS:
            raise ValueError("one exact supported ARM64 object target is required")
        pins = {} if expected_sha256 is None else expected_sha256
        if (type(pins) is not dict or set(pins) - {"source", "object"}
                or any(type(value) is not str or _DIGEST.fullmatch(value) is None for value in pins.values())):
            raise ValueError("expected identities must be lowercase source/object SHA256 values")
        record["owner_before"] = _owner_identity(budget)
        child_deadline = budget.deadline - CLEANUP_SECONDS - PUBLICATION_RESERVE_SECONDS
        child_timeout = child_deadline - time.monotonic()
        if child_timeout <= 0:
            raise ValidationDeadline("total deadline has no remaining child/cleanup/publication window")
        request = {"source": str(Path(source).absolute()), "object": str(Path(object_path).absolute()),
                   "output": str(destination), "target": target, "timeout_ms": timeout_ms,
                   "deadline": child_deadline, "expected_sha256": pins}
        request_text = json.dumps(request, sort_keys=True, separators=(",", ":"))
        if len(request_text.encode()) > 16384:
            raise ValueError("request exceeds 16 KiB")
        (destination / "request.json").write_text(request_text + "\n", encoding="utf-8")
        argv = [sys.executable, "-B", str(Path(__file__).resolve()), "--worker"]
        record["process"].update(argv=argv, timeout_seconds=child_timeout,
                                  cleanup_budget_seconds=CLEANUP_SECONDS)
        _save(result_path, record)
        # Recompute after all parent preparation. The absolute child deadline
        # in stdin and the capture window name the same remaining interval.
        child_timeout = child_deadline - time.monotonic()
        if child_timeout <= 0:
            raise ValidationDeadline("child deadline expired during request publication")
        record["process"]["timeout_seconds"] = child_timeout
        record["process"]["launch_state"] = "requested"
        record["process"]["started"] = None
        # Inherit the unchanged environment through the existing platform
        # owner. The worker must still reject any selected native helpers.
        completed = clang_capture.run_bounded(
            argv, input_text=request_text, timeout=child_timeout,
            stdout_limit=65536, stderr_limit=131072, stdin_limit=16384)
        record["process"].update(returncode=completed.returncode, leader_reaped=True,
                                  cleanup_confirmed=True, started=True, launch_state="completed")
        _streams(destination, completed.raw_stdout if completed.raw_stdout is not None else completed.stdout.encode(),
                 completed.raw_stderr if completed.raw_stderr is not None else completed.stderr.encode(), record["process"])
        budget.check()
        raw, identity = capture_regular(destination / "worker.json", MAX_REPORT_BYTES, budget, retain=True)
        worker = json.loads(raw)
        record["worker_report"] = {"bytes": identity["bytes"], "sha256": identity["sha256"], "path": "worker.json"}
        record["inputs"] = worker.get("inputs", {})
        if "validation" in worker:
            record["validation"] = worker["validation"]
        record["owner_after"] = _owner_identity(budget)
        if record["owner_before"] != record["owner_after"]:
            raise RuntimeError("owner source identity changed during the child lifecycle")
        validation = worker.get("validation", {})
        if worker.get("schema") != "hepta.hia.arm64-scalar-object-worker.v1":
            raise RuntimeError("owned worker returned an unexpected worker schema")
        if not validation and worker.get("ok") is not True:
            record.update(status=worker.get("status", "unknown"),
                          error=worker.get("error", {"message": "worker stopped before validation"}))
        elif validation.get("schema") != SCHEMA:
            raise RuntimeError("owned worker did not complete the validation schema")
        elif completed.returncode != 0 or worker.get("ok") is not True or validation.get("ok") is not True:
            record.update(status=worker.get("status", "unknown"),
                          error=worker.get("error", validation.get("error", {"message": "owned validation did not pass"})))
        elif (validation["status"] != "smt_validated_not_executed"
              or validation["input_sha256"] != record["inputs"]["source"]["sha256"]
              or validation["object_sha256"] != record["inputs"]["object"]["sha256"]
              or validation["target"] != target):
            raise RuntimeError("worker validation identity differs from the captured request")
        else:
            record.update(ok=True, status="smt_validated_not_executed")
        budget.check()
    except Exception as exc:
        record.update(ok=False, status="unknown", error={"type": type(exc).__name__, "message": str(exc)})
        failure = getattr(exc, "capture", None)
        if failure is not None:
            record["process"].update(returncode=failure.returncode, capture_error=getattr(exc, "code", None))
            try:
                _streams(destination, failure.stdout, failure.stderr, record["process"],
                         {"stdout": failure.stdout_total_bytes, "stderr": failure.stderr_total_bytes})
            except OSError as retention:
                record["process"]["stream_retention_error"] = str(retention)
        if getattr(exc, "capture_error", None) is not None:
            record["process"]["capture_retention_error"] = exc.capture_error
        if (destination / "queries" / "validation.json").is_file():
            record["partial_validation_path"] = "queries/validation.json"
    record.update(completed_utc=_now(), elapsed_seconds=time.monotonic() - budget.started)
    try:
        _save(result_path, record)
        budget.check()
        published = capture_regular(result_path, MAX_REPORT_BYTES, budget)
        budget.check()
    except Exception as exc:
        record.update(ok=False, status="unknown",
                      publication_error={"type": type(exc).__name__, "message": str(exc)})
        _save(result_path, record)
        published = None
    # Return-only fields: the hash names the already published exact bytes.
    # A file left behind by a killed owner has no successful process terminal.
    record["published_receipt_sha256"] = None if published is None else published["sha256"]
    record["owner_deadline_monotonic"] = budget.deadline
    return record


def main(argv=None):
    if argv is None and sys.argv[1:] == ["--worker"]:
        raw = sys.stdin.buffer.read(16385)
        if len(raw) > 16384:
            raise ValueError("worker request exceeds 16 KiB")
        return _worker(json.loads(raw))
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", required=True)
    parser.add_argument("--object", dest="object_path", required=True)
    parser.add_argument("--target", choices=tuple(SUPPLIED_TARGETS), required=True)
    parser.add_argument("--output", required=True, help="new evidence directory under an existing parent")
    parser.add_argument("--timeout-ms", type=int, default=15000)
    parser.add_argument("--source-sha256")
    parser.add_argument("--object-sha256")
    args = parser.parse_args(argv)
    pins = {name: getattr(args, name + "_sha256") for name in ("source", "object")
            if getattr(args, name + "_sha256") is not None}
    result = check(args.source, args.object_path, args.output, target=args.target,
                   timeout_ms=args.timeout_ms, expected_sha256=pins)
    on_time = time.monotonic() < result["owner_deadline_monotonic"]
    print(json.dumps({"ok": result["ok"] and on_time,
                      "status": result["status"] if on_time else "unknown", "inputs": result["inputs"],
                      "output": str(Path(args.output).absolute()), "error": result.get("error"),
                      "receipt_sha256": result["published_receipt_sha256"],
                      "elapsed_seconds": time.monotonic() - (result["owner_deadline_monotonic"] - args.timeout_ms / 1000)},
                     sort_keys=True), flush=True)
    return 0 if result["ok"] and time.monotonic() < result["owner_deadline_monotonic"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
