"""Bind original qualification commands to exact sources and installed files.

No scheduled work is created. A reviewed plan pins repositories, compiler,
checker, catalog and image files plus each original command and outer budget.
Each command is run once. Status never promotes an old, skipped, unknown or
different-subject receipt. This custody index is not a proof checker, signature,
hostile-host attestation or authority to execute an artifact.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
from hashlib import sha256
import html
import json
import os
from pathlib import Path
import re
import selectors
import signal
import stat
import subprocess
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]
if __package__ in {None, ""}:
    sys.path.insert(0, str(ROOT))
from tools.hia_core_source_identity import _digest_file, _source_state
from hepta.native_tool_identity import update_stable_regular_hash

PLAN_SCHEMA = "hepta.hia.qualification-plan.v1"
RECEIPT_SCHEMA = "hepta.hia.bound-qualification.v1"
STATUS_SCHEMA = "hepta.hia.qualification-status.v1"
MAX_JSON_BYTES = 1024 * 1024


def require(condition, message):
    if not condition:
        raise ValueError(message)


def canonical(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=True, separators=(",", ":"), allow_nan=False).encode()


def identity(value):
    return sha256(canonical(value)).hexdigest()


def _pairs(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, "duplicate JSON key: " + key)
        result[key] = value
    return result


def _read_json_bound(path):
    path = Path(path)
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC)
    with os.fdopen(fd, "rb") as source:
        before = os.fstat(source.fileno())
        require(stat.S_ISREG(before.st_mode) and before.st_size <= MAX_JSON_BYTES,
                "JSON input must be a bounded regular file")
        data = source.read(MAX_JSON_BYTES + 1)
        after = os.fstat(source.fileno())
    final = path.lstat()
    signatures = {(s.st_dev, s.st_ino, s.st_mode, s.st_size, s.st_mtime_ns, s.st_ctime_ns)
                  for s in (before, after, final)}
    require(len(signatures) == 1 and len(data) == before.st_size, "JSON input changed during read")
    value = json.loads(data, object_pairs_hook=_pairs,
                       parse_constant=lambda value: (_ for _ in ()).throw(ValueError("nonfinite JSON")))
    return value, sha256(data).hexdigest()


def read_json(path):
    return _read_json_bound(path)[0]


def _name(value):
    return type(value) is str and re.fullmatch(r"[A-Za-z][A-Za-z0-9_.-]{0,127}", value) is not None


def _digest(value):
    return type(value) is str and re.fullmatch(r"[0-9a-f]{64}", value) is not None


def validate_plan(plan):
    require(type(plan) is dict and set(plan) == {"schema", "sources", "files", "gates"}
            and plan["schema"] == PLAN_SCHEMA, "unsupported qualification plan")
    for name, maximum in (("sources", 8), ("files", 128), ("gates", 128)):
        require(type(plan[name]) is dict and 1 <= len(plan[name]) <= maximum
                and all(_name(key) for key in plan[name]), "invalid " + name + " inventory")
    for source in plan["sources"].values():
        require(type(source) is dict and set(source) == {"root", "head"}
                and type(source["root"]) is str and Path(source["root"]).is_absolute()
                and type(source["head"]) is str and re.fullmatch(r"[0-9a-f]{40}", source["head"]),
                "source requires an absolute root and exact commit")
    for file in plan["files"].values():
        require(type(file) is dict and set(file) == {"role", "path", "sha256"}
                and type(file["role"]) is str
                and file["role"] in {"compiler", "checker", "catalog", "installed_image", "dependency"}
                and type(file["path"]) is str and Path(file["path"]).is_absolute()
                and _digest(file["sha256"]), "file identity is incomplete")
    roles = {file["role"] for file in plan["files"].values()}
    require({"compiler", "checker", "catalog", "installed_image"} <= roles,
            "compiler, checker, catalog and installed image must all be bound")
    for gate in plan["gates"].values():
        require(type(gate) is dict and set(gate) == {"cwd_source", "argv", "executable_sha256", "timeout_seconds", "max_output_bytes"}
                and type(gate["cwd_source"]) is str and gate["cwd_source"] in plan["sources"]
                and type(gate["argv"]) is list and 1 <= len(gate["argv"]) <= 256
                and all(type(arg) is str and "\0" not in arg for arg in gate["argv"])
                and Path(gate["argv"][0]).is_absolute() and len(canonical(gate["argv"])) <= 32768
                and _digest(gate["executable_sha256"])
                and type(gate["timeout_seconds"]) is int and 1 <= gate["timeout_seconds"] <= 86400
                and type(gate["max_output_bytes"]) is int and 1 <= gate["max_output_bytes"] <= 128 * 1024 * 1024,
                "gate command or original outer budget is invalid")
    return plan


def capture(plan):
    validate_plan(plan)
    sources, files, executables = {}, {}, {}
    for name, spec in plan["sources"].items():
        state = _source_state(root=Path(spec["root"]))
        require(state["head"] == spec["head"] and not state["status"], "source is stale or dirty: " + name)
        sources[name] = {"head": state["head"], "tree": state["tree"], "tracked_files": len(state["files"]),
                         "file_inventory_sha256": identity(state["files"])}
    for name, spec in plan["files"].items():
        actual = _digest_file(Path(spec["path"]))
        require(actual == spec["sha256"], "artifact bytes differ: " + name)
        files[name] = {"role": spec["role"], "sha256": actual}
    for name, gate in plan["gates"].items():
        executable = Path(gate["argv"][0]).resolve(strict=True)
        actual = _digest_file(executable)
        require(actual == gate["executable_sha256"], "gate executable differs: " + name)
        executables[name] = {"path": str(executable), "sha256": actual}
    return {"plan_sha256": identity(plan), "sources": sources, "files": files,
            "executables": executables,
            "observer_sha256": {name: _digest_file(ROOT / name) for name in
                                ("tools/hia_qualification_status.py", "tools/hia_core_source_identity.py",
                                 "hepta/native_tool_identity.py")}}


def _write(path, value):
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(dir=path.parent, prefix="." + path.name + ".", delete=False) as stream:
            temporary = Path(stream.name)
            stream.write(json.dumps(value, indent=2, sort_keys=True, allow_nan=False).encode() + b"\n")
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def _stop(process):
    # A successfully waited child is already reaped. Its numeric PID/process
    # group may be reused; cleanup errors must not signal that later owner.
    if process.returncode is not None:
        return process.returncode
    try:
        os.killpg(process.pid, signal.SIGKILL)
    except ProcessLookupError:
        pass
    return process.wait(timeout=3)


def _execute(gate, cwd, output):
    started = time.monotonic()
    deadline = started + gate["timeout_seconds"]
    result = {"timed_out": False, "output_limit_exceeded": False, "exit_code": None}
    process = subprocess.Popen(gate["argv"], cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                               stdin=subprocess.DEVNULL, start_new_session=True)
    try:
        with selectors.DefaultSelector() as selector, (output / "stdout").open("xb") as stdout, (output / "stderr").open("xb") as stderr:
            selector.register(process.stdout, selectors.EVENT_READ, stdout)
            selector.register(process.stderr, selectors.EVENT_READ, stderr)
            retained = 0
            while selector.get_map():
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    result["timed_out"] = True
                    break
                for key, _ in selector.select(min(0.1, remaining)):
                    chunk = os.read(key.fileobj.fileno(), 65536)
                    if not chunk:
                        selector.unregister(key.fileobj)
                        continue
                    keep = min(len(chunk), gate["max_output_bytes"] - retained)
                    key.data.write(chunk[:keep])
                    retained += keep
                    if keep != len(chunk):
                        result["output_limit_exceeded"] = True
                        break
                if result["output_limit_exceeded"]:
                    break
            if result["timed_out"] or result["output_limit_exceeded"]:
                result["exit_code"] = _stop(process)
            else:
                try:
                    result["exit_code"] = process.wait(timeout=max(0, deadline - time.monotonic()))
                except subprocess.TimeoutExpired:
                    result["timed_out"] = True
                    result["exit_code"] = _stop(process)
    except BaseException:
        _stop(process)
        raise
    finally:
        process.stdout.close()
        process.stderr.close()
    result["elapsed_seconds"] = time.monotonic() - started
    result["streams"] = {name: {"bytes": (output / name).stat().st_size,
                                "sha256": _digest_file(output / name)} for name in ("stdout", "stderr")}
    return result


def run_gate(plan, gate_name, output_directory):
    validate_plan(plan)
    require(gate_name in plan["gates"], "unknown gate")
    require(os.name == "posix", "qualified process-group cancellation requires POSIX")
    gate = plan["gates"][gate_name]
    output = Path(output_directory).absolute()
    output.mkdir(mode=0o700, parents=True, exist_ok=False)
    receipt = {"schema": RECEIPT_SCHEMA, "plan_sha256": identity(plan), "gate": gate_name,
               "contract_sha256": identity(gate), "ok": False, "status": "not_started",
               "started_utc": datetime.now(timezone.utc).isoformat(), "timeout_seconds": gate["timeout_seconds"],
               "exit_code": None, "timed_out": False, "subject": None, "subject_after": None,
               "serialized_receipt_is_authority": False}
    _write(output / "plan.json", plan)
    try:
        before = capture(plan)
        receipt["subject"] = before
        _write(output / "report.json", receipt)
        receipt.update(_execute(gate, plan["sources"][gate["cwd_source"]]["root"], output))
        after = capture(plan)
        receipt["subject_after"] = after
        require(canonical(before) == canonical(after), "qualification subjects changed during execution")
        receipt["ok"] = receipt["exit_code"] == 0 and not receipt["timed_out"] and not receipt["output_limit_exceeded"]
        receipt["status"] = "passed" if receipt["ok"] else "failed"
    except Exception as error:
        receipt.update(status="blocked", error={"type": type(error).__name__, "message": str(error)})
    _write(output / "report.json", receipt)
    return receipt


def build_status(plan, receipt_paths):
    validate_plan(plan)
    current, error = None, None
    try:
        current = capture(plan)
    except Exception as failure:
        error = {"type": type(failure).__name__, "message": str(failure)}
    receipts = {}
    for path in receipt_paths:
        value, receipt_hash = _read_json_bound(path)
        require(type(value) is dict and value.get("schema") == RECEIPT_SCHEMA
                and value.get("gate") in plan["gates"], "not a receipt for a required gate")
        require(value["gate"] not in receipts, "ambiguous duplicate gate receipts")
        receipts[value["gate"]] = (Path(path), value, receipt_hash)
    rows = []
    for name, gate in plan["gates"].items():
        row = {"gate": name, "status": "missing", "timeout_seconds": gate["timeout_seconds"]}
        if name in receipts:
            path, value, receipt_hash = receipts[name]
            row.update(receipt_sha256=receipt_hash, receipt=str(path),
                       exit_code=value.get("exit_code"), elapsed_seconds=value.get("elapsed_seconds"))
            if current is None:
                row["status"] = "unobservable"
            elif (value.get("plan_sha256") != identity(plan) or value.get("contract_sha256") != identity(gate)
                  or canonical(value.get("subject")) != canonical(current)
                  or canonical(value.get("subject_after")) != canonical(current)):
                row["status"] = "stale"
            elif (value.get("ok") is True and value.get("status") == "passed"
                  and type(value.get("exit_code")) is int and value["exit_code"] == 0
                  and value.get("timed_out") is False and value.get("output_limit_exceeded") is False):
                # Retain complete observed logs. A moved report without its
                # original streams or a changed log cannot qualify this gate.
                streams = value.get("streams", {})
                valid = type(streams) is dict and set(streams) == {"stdout", "stderr"} \
                    and all(type(record) is dict and set(record) == {"bytes", "sha256"}
                            and type(record["bytes"]) is int and record["bytes"] >= 0 and _digest(record["sha256"])
                            for record in streams.values())
                valid = valid and sum(record["bytes"] for record in streams.values()) <= gate["max_output_bytes"]
                for stream in ("stdout", "stderr"):
                    if not valid:
                        break
                    try:
                        record = streams[stream]
                        file = path.parent / stream
                        digest = sha256()
                        update_stable_regular_hash(digest, file, max_bytes=gate["max_output_bytes"], allow_empty=True)
                        valid = file.stat().st_size == record["bytes"] and digest.hexdigest() == record["sha256"]
                    except (OSError, KeyError, TypeError, ValueError):
                        valid = False
                row["status"] = "passed" if valid else "evidence_changed"
            else:
                row["status"] = "failed"
        rows.append(row)
    if current is not None:
        try:
            require(canonical(current) == canonical(capture(plan)), "status subjects changed during receipt observation")
        except Exception as failure:
            current, error = None, {"type": type(failure).__name__, "message": str(failure)}
            for row in rows:
                if row["status"] != "missing":
                    row["status"] = "unobservable"
    return {"schema": STATUS_SCHEMA, "observed_utc": datetime.now(timezone.utc).isoformat(),
            "plan_sha256": identity(plan), "current_subject": current, "observation_error": error,
            "gates": rows, "all_required_gates_passed": current is not None and all(row["status"] == "passed" for row in rows),
            "whole_language_soundness_proved": False, "running_process_image_observed": False,
            "serialized_receipt_is_authority": False}


def render_status(status):
    rows = "".join("<tr>" + "".join("<td>" + html.escape(str(row.get(field, ""))) + "</td>"
                   for field in ("gate", "status", "timeout_seconds", "exit_code", "elapsed_seconds")) + "</tr>"
                   for row in status["gates"])
    detail = html.escape(json.dumps(status, sort_keys=True, indent=2))
    return ("<!doctype html><html lang='en'><meta charset='utf-8'><title>HIA qualification status</title>"
            "<style>body{font:16px system-ui;max-width:1100px;margin:40px auto;padding:0 24px;color:#17202a}"
            "table{border-collapse:collapse;width:100%}th,td{padding:10px;border-bottom:1px solid #ddd;text-align:left}"
            "pre{white-space:pre-wrap;overflow-wrap:anywhere;background:#f3f5f8;padding:20px}</style>"
            "<h1>HIA qualification status</h1><p>Exact source, compiler, checker, catalog, installed file and command bindings. "
            "This index does not attest a running process or prove implementation soundness.</p>"
            "<table><tr><th>Gate</th><th>Status</th><th>Original outer budget (s)</th><th>Exit</th><th>Elapsed (s)</th></tr>"
            + rows + "</table><h2>Complete identities and limitations</h2><pre>" + detail + "</pre></html>")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    run = commands.add_parser("run")
    run.add_argument("--plan", required=True)
    run.add_argument("--gate", required=True)
    run.add_argument("--output-directory", required=True)
    status = commands.add_parser("status")
    status.add_argument("--plan", required=True)
    status.add_argument("--receipt", action="append", default=[])
    status.add_argument("--output", required=True)
    status.add_argument("--html")
    args = parser.parse_args()
    plan = read_json(args.plan)
    if args.command == "run":
        result = run_gate(plan, args.gate, args.output_directory)
        print(json.dumps({key: result[key] for key in ("gate", "ok", "status")}))
        raise SystemExit(0 if result["ok"] else 1)
    result = build_status(plan, args.receipt)
    _write(Path(args.output), result)
    if args.html:
        Path(args.html).write_text(render_status(result), encoding="utf-8")
    print(json.dumps({"all_required_gates_passed": result["all_required_gates_passed"], "gates": result["gates"]}))
    raise SystemExit(0 if result["all_required_gates_passed"] else 1)


if __name__ == "__main__":
    main()
