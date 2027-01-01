#!/usr/bin/env python3
"""Observe the original V4 process and admit its complete actual outcome.

The 13860/+3 coordinator, 10800/+3 Core and 2700 Runtime owners are unchanged.
This entry uses the existing 13920-second V4 transport bound. It neither
restarts an unknown invocation nor manufactures a previous process result.
"""
from __future__ import annotations
import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import stat
import sys
import time
import traceback
from types import SimpleNamespace

SCHEMA = "hepta.audit.original-v4-process-record.v1"
SECONDS = 13920
FLAGS = ("plan", "core-plan", "core-root", "runtime-root", "transport-root",
         "transport-head", "python-report", "rust-toolchain", "rust-report", "tmpdir", "output")


def need(value, message):
    if not value:
        raise ValueError(message)


def document(raw):
    def pairs(items):
        value = {}
        for key, item in items:
            need(key not in value, "duplicate entry JSON key")
            value[key] = item
        return value
    return json.loads(raw.decode("utf-8"), object_pairs_hook=pairs,
        parse_constant=lambda value: (_ for _ in ()).throw(ValueError(value)))


def source_module(path, expected, name, deadline):
    raw, physical = observed(path, 1 << 20, deadline)
    need(len(raw) == expected["bytes"] and hashlib.sha256(raw).hexdigest() == expected["sha256"],
         "complete entry source pin differs")
    need(name not in sys.modules, "entry module already loaded")
    module = importlib.util.module_from_spec(importlib.util.spec_from_file_location(name, path))
    sys.modules[name] = module
    try:
        exec(compile(raw, str(path), "exec", dont_inherit=True), module.__dict__)
    except BaseException:
        sys.modules.pop(name, None)
        raise
    return module


def native(info):
    return {k: getattr(info, k) for k in ("st_dev", "st_ino", "st_uid", "st_gid", "st_mode",
            "st_nlink", "st_size", "st_mtime_ns", "st_ctime_ns")}


def observed(path, maximum, deadline):
    need(path.is_absolute() and path.resolve(strict=True) == path, "canonical entry input required")
    before = path.lstat()
    need(stat.S_ISREG(before.st_mode) and before.st_nlink == 1
         and before.st_uid in (0, os.geteuid()) and not before.st_mode & 0o7022
         and 0 <= before.st_size <= maximum, "bounded ordinary entry input required")
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC | os.O_NONBLOCK)
    try:
        need(native(os.fstat(fd)) == native(before), "entry input open identity differs")
        chunks, total = [], 0
        while True:
            need(time.monotonic_ns() < deadline, "entry absolute deadline expired")
            part = os.read(fd, 65536)
            if not part:
                break
            chunks.append(part)
            total += len(part)
            need(total <= maximum, "entry input expanded during read")
        raw = b"".join(chunks)
        need(len(raw) == before.st_size
             and native(os.fstat(fd)) == native(path.lstat()) == native(before),
             "complete entry input bytes/native9 changed")
        return raw, native(before)
    finally:
        os.close(fd)


def original_arguments(values, bundle, chain, data, python):
    need(type(values) is list and len(values) == 2 * len(FLAGS), "closed original V4 argv required")
    fields = {}
    for flag, value in zip(values[::2], values[1::2], strict=True):
        need(type(flag) is str and flag.startswith("--") and flag[2:] in FLAGS and flag[2:] not in fields
             and type(value) is str and value, "original V4 argument differs")
        fields[flag[2:]] = value
    need(set(fields) == set(FLAGS), "original V4 argument omitted")
    expected = {"plan": data["plan"]["path"], "core-plan": data["core_plan"]["path"],
                "core-root": data["core_root"], "runtime-root": data["runtime_root"],
                "transport-root": data["transport_root"], "transport-head": data["transport_head"],
                "python-report": data["python_report"]["path"], "rust-toolchain": data["rust_toolchain"],
                "rust-report": data["rust_report"]["path"], "tmpdir": data["environment"]["TMPDIR"],
                "output": str(chain)}
    need(fields == expected, "recorded original argv differs from actual V4 input")
    return [python, "-I", "-B", str(bundle / "SSH_WRAPPER.py"), *values]


def admit(chain, bundle, data, cargo, wrapper, held, deadline):
    """Admit original reports together with their actual enclosing process.

    Success-shaped reports alone do not supply a return code. The pinned entry
    records the original process it actually awaited, including full streams,
    cleanup and completion of the command's original result publication.
    """
    d = wrapper.d
    d.check_time(deadline)
    terminal = chain.with_name(chain.name + ".v4-terminal")
    entry_raw = held.read(terminal / "REPORT.json")
    entry = d.document(entry_raw)
    need(entry["schema"] == SCHEMA and entry["status"] == "RECORDED_V4_PROCESS_SUCCESS"
         and entry["error"] is None and entry["closure"] == []
         and entry["seconds"] == SECONDS and entry["cleanup_seconds"] == 3,
         "complete original V4 process record is missing, unknown or failed")
    top_raw = held.read(chain / "REPORT.json")
    top_ref = d.pin(top_raw, chain / "REPORT.json")
    top = d.document(top_raw)
    command = entry["command"]
    need(type(command["returncode"]) is int and command["returncode"] == 0
         and command["timed_out"] is False and command["error"] is None
         and command["cleanup_errors"] == [] and command["ECHILD"] is True
         and command["original_group_absent"] is True and command["status"] == "PASS"
         and command["seconds"] == SECONDS and command["cleanup_seconds"] == 3,
         "actual V4 coordinator did not return zero with confirmed cleanup")
    process_directory = terminal / "01-original-v4"
    need(type(entry["actual_pid"]) is int and entry["actual_pid"] > 0
         and type(command["pid"]) is int and command["pid"] > 0
         and command["parent_pid"] == entry["actual_pid"]
         and command["report"]["path"] == str(process_directory / "RESULT.json")
         and all(command["streams"][name]["path"] == str(process_directory / (name + ".bin"))
                 for name in ("stdout", "stderr")),
         "actual original process parent or evidence location differs")
    publication = command["publication"]
    need(publication["status"] == "PASS"
         and publication["deadline_ns"] == command["deadline_ns"]
         and type(command["started_ns"]) is int and type(command["finished_ns"]) is int
         and command["started_ns"] < command["finished_ns"] <= publication["finished_ns"]
         < command["deadline_ns"] <= entry["deadline_ns"]
         and entry["started_ns"] <= command["started_ns"]
         and publication["finished_ns"] <= entry["finished_ns"] < entry["deadline_ns"]
         and command["deadline_ns"] - command["started_ns"] <= SECONDS * 1_000_000_000,
         "actual V4 return/publication is late or incomplete")
    need(d.same(entry["actual_v4_report"], top_ref), "original outer report differs")
    original_record = {k: v for k, v in command.items() if k not in ("report", "publication")}
    need(d.same(d.document(held.pinned(command["report"])), original_record),
         "full original process RESULT differs")
    request_raw = held.read(process_directory / "REQUEST.json")
    request = d.document(request_raw)
    request_keys = {"argv", "cwd", "environment", "started_ns", "deadline_ns", "seconds",
                    "cleanup_seconds", "returncode", "timed_out", "error", "cleanup_errors", "stdin", "streams"}
    d.exact(request, request_keys, "full actual coordinator request required")
    need(d.same(request, {**{key: command[key] for key in request_keys},
         "returncode": None, "timed_out": False, "error": None, "cleanup_errors": [], "streams": {}})
         and command["stdin"] == {"bytes": 0, "sha256": hashlib.sha256(b"").hexdigest()},
         "actual coordinator request and completion differ")
    outer_input = d.document(held.pinned(top["input"]))
    need(top["input"]["path"] == str(chain / "ACTUAL_INPUT.json"), "original actual input path differs")
    for key in ("schema", "plan", "plan_value", "core_plan", "core_root", "runtime_root",
                "transport_root", "runtime_identity", "transport_identity", "transport_head",
                "python_report", "rust_report", "rust_toolchain", "cargo_workspace"):
        need(d.same(outer_input[key], data[key]), "original V4 input relation differs: " + key)
    python = str(Path(sys.executable).resolve(strict=True))
    expected = original_arguments(entry["original_arguments"], bundle, chain, outer_input, python)
    need(command["argv"] == expected and d.same(command["environment"], entry["original_environment"])
         and all(command["environment"][k] == outer_input["environment"][k] for k in ("PATH", "TMPDIR")),
         "actual coordinator argv or environment differs")
    need(top["schema"] == wrapper.SCHEMA and top["status"] == "PASS_INSTALLED_NATIVE_WORKER_SSH"
         and top["error"] is None and top["closure"] == []
         and d.same(top["budgets"], wrapper.EXPECTED_BUDGETS)
         and top["actual_mcp12_qualified"] is True and top["same_key_runtime_restart_qualified"] is True
         and command["started_ns"] < top["finished_ns"] < command["finished_ns"]
         and all(d.same(top[k], v) for k, v in wrapper.SCOPE.items()),
         "complete V4 outer result was not successful within its actual process")
    need(held.pinned(command["streams"]["stderr"]) == b""
         and held.pinned(command["streams"]["stdout"]) == d.wire({
             "schema": wrapper.SCHEMA, "status": top["status"], "report": top_ref}),
         "complete actual V4 streams differ from its published report")
    owner_path = chain / "scenario-owner"
    owner_raw = held.read(owner_path / "PROFILE.json")
    owner_ref = d.pin(owner_raw, owner_path / "PROFILE.json")
    owner = d.document(owner_raw)
    outer_owner = dict(top["original_owner"])
    need(d.same(outer_owner.pop("report"), owner_ref) and d.same(outer_owner, owner),
         "complete top/scenario owner PROFILE relation differs")
    d.exact(owner, {"schema", "mode", "seconds", "cleanup_seconds", "command", "owner_returned",
        "owner_files", "status", "child_report", "returned_file", "observed_status", "observed_error"},
        "complete original scenario owner required")
    need(owner["schema"] == wrapper.SCHEMA and owner["mode"] == "scenario"
         and owner["seconds"] == wrapper.SECONDS == 13860 and owner["cleanup_seconds"] == 3
         and owner["status"] == "PASS" and owner["observed_error"] is None
         and owner["observed_status"] == "PASS_INSTALLED_NATIVE_WORKER_SSH",
         "actual original scenario owner was not successful")
    names = {"request": "owner.json.request.json", "receipt_path": "owner.json", "stdout_path": "stdout.bin",
             "stderr_path": "stderr.bin", "owner_stdout": "owner.json.stdout.log", "owner_stderr": "owner.json.stderr.log"}
    d.exact(owner["owner_files"], names, "all original scenario owner streams required")
    for key, name in names.items():
        need(owner["owner_files"][key]["path"] == str(owner_path / name), "original owner file path differs")
        held.pinned(owner["owner_files"][key])
    need(owner["returned_file"]["path"] == str(owner_path / "RETURNED.json")
         and d.same(d.document(held.pinned(owner["returned_file"])), owner["owner_returned"]),
         "original owner RETURNED differs")
    expected_owner = wrapper.command(top["input"], chain / "scenario", owner_path / "owner.json.request.json", "scenario")
    need(owner["command"] == expected_owner, "original scenario command differs")
    paths = {key: str(owner_path / names[key]) for key in ("stdout_path", "stderr_path", "receipt_path")}
    request, receipt = d.validate_completed_owner(owner["owner_returned"],
        held.pinned(owner["owner_files"]["request"]), held.pinned(owner["owner_files"]["receipt_path"]),
        schema=wrapper.OWNER_SCHEMA, seconds=13860, command=expected_owner,
        cwd=Path(data["core_root"]), environment=outer_input["environment"], paths=paths,
        implementation=wrapper.OWNER_SHA, parent_pid=command["pid"])
    scenario_raw = held.pinned(owner["child_report"])
    scenario = d.document(scenario_raw)
    need(owner["child_report"]["path"] == str(chain / "scenario/REPORT.json")
         and d.same(top["actual_observation"], owner["child_report"])
         and scenario["schema"] == wrapper.SCHEMA and scenario["status"] == "PASS_INSTALLED_NATIVE_WORKER_SSH"
         and scenario["error"] is None and scenario["closure"] == []
         and scenario["fixture_started"] is True and scenario["fixture_closed"] is True
         and scenario["fixture_close_errors"] == [] and scenario["actual_mcp12_qualified"] is True
         and scenario["same_key_runtime_restart_qualified"] is True
         and scenario["actual_pid"] == receipt["qualification_pid"]
         and scenario["actual_parent_pid"] == receipt["supervisor_pid"]
         and scenario["deadline_ns"] == request["deadline_ns"]
         and request["started_ns"] < scenario["finished_ns"] < request["deadline_ns"]
         and scenario["finished_ns"] < top["finished_ns"]
         and request["deadline_ns"] + 3_000_000_000 < command["deadline_ns"]
         and d.same(scenario["input"], top["input"])
         and d.same(scenario["owner_request"], owner["owner_files"]["request"])
         and d.same(scenario["budgets"], wrapper.EXPECTED_BUDGETS)
         and all(d.same(scenario[k], v) for k, v in wrapper.SCOPE.items()),
         "complete original scenario outcome or actual owner relation differs")
    need(held.pinned(owner["owner_files"]["stderr_path"]) == b""
         and held.pinned(owner["owner_files"]["stdout_path"]) == d.wire({
             "schema": wrapper.SCHEMA, "status": scenario["status"], "report": owner["child_report"]}),
         "complete actual scenario streams differ")
    need(d.same(scenario["core_chain"], data["core_chain"])
         and d.same(scenario["runtime_observation"], cargo["actual_child_report"])
         and d.same(scenario["runtime_owner"]["report"], cargo["completed_owner_profile"]),
         "scenario does not bind the actual Core and Cargo/MCP predecessors")
    d.check_time(deadline)
    return {"entry_report": d.pin(entry_raw, terminal / "REPORT.json"), "actual_returncode": 0,
            "actual_process_request": d.pin(request_raw, process_directory / "REQUEST.json"),
            "v4_report": top_ref, "scenario_owner": owner_ref,
            "scenario_report": owner["child_report"], "publication": publication,
            "original_long_budgets_changed": False}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--bundle", type=Path, required=True)
    parser.add_argument("--template", type=Path, required=True)
    parser.add_argument("original", nargs=argparse.REMAINDER)
    args = parser.parse_args(argv)
    values = args.original[1:] if args.original[:1] == ["--"] else args.original
    need(len(values) == 2 * len(FLAGS) and set(values[::2]) == {"--" + k for k in FLAGS},
         "exact original V4 argument set required")
    fields = dict(zip((v[2:] for v in values[::2]), values[1::2], strict=True))
    need(sys.flags.isolated and sys.dont_write_bytecode and sys.platform == "linux"
         and os.getuid() == os.geteuid() > 0, "original unprivileged isolated Linux process required")
    bundle = args.bundle
    chain = Path(fields["output"])
    need(bundle.is_absolute() and bundle.resolve(strict=True) == bundle
         and chain.is_absolute() and chain.resolve(strict=False) == chain
         and chain.parent.is_dir() and not chain.exists(), "fresh original V4 output required")
    terminal = chain.with_name(chain.name + ".v4-terminal")
    need(not terminal.exists(), "original process record already exists; never retry unknown")
    os.umask(0o077)
    terminal.mkdir(mode=0o700)
    start = time.monotonic_ns()
    deadline = start + SECONDS * 1_000_000_000
    report = {"schema": SCHEMA, "status": "FAIL", "error": None, "closure": [],
              "actual_pid": os.getpid(), "actual_parent_pid": os.getppid(),
              "seconds": SECONDS, "cleanup_seconds": 3, "started_ns": start,
              "deadline_ns": deadline, "original_arguments": values,
              "original_environment": dict(os.environ), "command": None,
              "original_owners_changed": False, "previous_outcomes_inherited": False}
    maker = bridge = None
    captured = {}
    before = {}
    modules = []
    try:
        path = args.template.resolve(strict=True)
        raw, physical = observed(path, 4 << 20, min(deadline, start + 180_000_000_000))
        captured["template"] = (path, raw, physical, 4 << 20)
        template = document(raw)
        for name, module_name in (("MAKE_SELECTED_BINDING.py", "_v4_entry_maker"),
                                  ("selected_installation_bridge.py", "_v4_entry_bridge")):
            path = bundle / name
            payload, physical = observed(path, 4 << 20, min(deadline, start + 180_000_000_000))
            captured[name] = (path, payload, physical, 4 << 20)
            loaded = source_module(path, template["sources"][name], module_name,
                                   min(deadline, start + 180_000_000_000))
            modules.append((module_name, loaded))
            if name == "MAKE_SELECTED_BINDING.py":
                maker = loaded
                maker._DEADLINE = min(deadline, start + 180_000_000_000)
                selected, captured, before = maker.template(bundle, args.template, captured, before)
            else:
                bridge = loaded
        need(Path(__file__).resolve(strict=True) == bundle / "V4_FOUNDATION.py",
             "actual foundation entry source differs")
        need(fields["plan"] == str(bundle / "SSH_PLAN.json")
             and fields["core-plan"] == str(bundle / "PLAN.json")
             and fields["transport-root"] == str(bundle.parents[1]),
             "entry must execute the original plans from this actual carrier")
        runner = SimpleNamespace(output=terminal, number=0, deadline=deadline,
            environment=dict(os.environ), report={"commands": []})
        bridge._ACTIVE_DEADLINE = deadline
        command = [str(Path(sys.executable).resolve(strict=True)), "-I", "-B",
                   str(bundle / "SSH_WRAPPER.py"), *values]
        stdout, result = bridge.Bridge.command(runner, "original-v4", command, SECONDS,
                                               cwd=Path.cwd().resolve(strict=True))
        report["command"] = result
        top_raw, top_physical = bridge.read(chain / "REPORT.json")
        captured["original_v4_report"] = (chain / "REPORT.json", top_raw, top_physical["native9"], 64 << 20)
        top = bridge.document(top_raw)
        top_ref = bridge.pin(top_raw, chain / "REPORT.json")
        need(top["schema"] == "hepta.audit.current-installed-rust-mcp.v1"
             and top["status"] == "PASS_INSTALLED_NATIVE_WORKER_SSH"
             and top["error"] is None and top["closure"] == []
             and stdout == bridge.wire({"schema": top["schema"], "status": top["status"], "report": top_ref}),
             "actual V4 process did not publish a complete successful report")
        report.update(status="RECORDED_V4_PROCESS_SUCCESS", actual_v4_report=top_ref)
    except BaseException as error:
        report.update(status="FAIL", error={"type": type(error).__name__, "message": str(error),
                                            "traceback": traceback.format_exc()})
    finally:
        if "runner" in locals() and runner.report["commands"]:
            report["command"] = runner.report["commands"][-1]
        for key, (path, raw, physical, maximum) in list(captured.items()) + [
                ("source:" + key, (bundle / key, raw, physical, 4 << 20))
                for key, (raw, physical) in before.items()]:
            try:
                actual_raw, actual = observed(path, maximum, deadline)
                need(actual_raw == raw and actual == physical,
                     "complete entry input bytes/native9 changed: " + key)
            except BaseException as error:
                report["closure"].append({"domain": key, "error": repr(error)})
        for name, module in reversed(modules):
            if sys.modules.get(name) is not module:
                report["closure"].append({"module": name, "error": "loaded module identity changed"})
            else:
                sys.modules.pop(name)
        report["finished_ns"] = time.monotonic_ns()
        if report["closure"] or report["finished_ns"] >= deadline:
            report["status"] = "FAIL"
        payload = (json.dumps(report, sort_keys=True, separators=(",", ":"), allow_nan=False) + "\n").encode()
        path = terminal / "REPORT.json"
        with path.open("xb") as output:
            output.write(payload); output.flush(); os.fsync(output.fileno())
        need(path.read_bytes() == payload, "complete process record readback differs")
    print(json.dumps({"schema": SCHEMA, "status": report["status"], "report": {
        "path": str(path), "bytes": len(payload), "sha256": hashlib.sha256(payload).hexdigest()}},
        sort_keys=True), flush=True)
    return 0 if report["status"] == "RECORDED_V4_PROCESS_SUCCESS" and time.monotonic_ns() < deadline else 1


if __name__ == "__main__":
    raise SystemExit(main())
