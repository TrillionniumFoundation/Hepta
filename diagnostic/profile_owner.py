"""Own only fixed-case diagnostic children; preserve both original 1800s failures."""
from __future__ import annotations
import argparse
import base64
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time
import traceback

HEAD = "93dc38752bc4300664d57aee58086a7c6d92fda8"
TREE = "7b48fe7bda828f7fc28f110ce84f04d6b3afcef3"
BUDGET_SECONDS = 600
CHILD_SECONDS = 120
HERE = Path(__file__).resolve().parent

def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True, allow_nan=False).encode()

def pin(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}

def read(path):
    path = Path(path)
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC | os.O_NONBLOCK)
    try:
        import stat
        before = os.fstat(fd)
        if not stat.S_ISREG(before.st_mode) or before.st_nlink != 1:
            raise ValueError("diagnostic output must be a private regular file")
        def stamp(s):
            return s.st_dev, s.st_ino, s.st_mode, s.st_nlink, s.st_size, s.st_mtime_ns, s.st_ctime_ns
        data = bytearray()
        while True:
            part = os.read(fd, 1 << 20)
            if not part:
                break
            data.extend(part)
        if len(data) != before.st_size or stamp(os.fstat(fd)) != stamp(before) or stamp(path.lstat()) != stamp(before):
            raise ValueError("diagnostic output changed during complete read")
        return bytes(data)
    finally:
        os.close(fd)

def save(path, value):
    raw = canonical(value) + b"\n"
    path = Path(path)
    temporary = path.with_name(path.name + ".tmp")
    with temporary.open("xb") as stream:
        stream.write(raw); stream.flush(); os.fsync(stream.fileno())
    os.replace(temporary, path)
    fd = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)
    return pin(raw)

def same_stream(left, right):
    a, b = read(left), read(right)
    if a != b:
        raise ValueError("complete selected semantic/late bytes differ: " + str(left) + " vs " + str(right))
    return pin(a)

def require_exit(result):
    cleanup = result.get("owned_cleanup")
    if (type(result.get("exit_code")) is not int or result["exit_code"] != 0
            or result.get("timed_out") is not False or result.get("interruption") is not None
            or type(cleanup) is not dict or cleanup.get("reaped") is not True
            or cleanup.get("after") != [] or cleanup.get("signals") != []):
        raise ValueError("fixed diagnostic child did not naturally terminate and reap")

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    root = args.root.resolve(strict=True)
    output = args.output.resolve()
    output.mkdir(mode=0o700, parents=True, exist_ok=False)
    start = time.monotonic()
    deadline = start + BUDGET_SECONDS
    report = {"schema": "hepta.vm.fixed-original-diagnostic.v1", "status": "HOLD",
        "source_head": HEAD, "source_tree": TREE, "original_run": 47078689422,
        "original_job": 144156584085, "original_1800_gates_rerun": False,
        "original_failures_reclassified": False, "whole_qualification": False,
        "product_source_modified": False, "production_activated": False,
        "diagnostic_budget_seconds": BUDGET_SECONDS, "child_budget_seconds": CHILD_SECONDS,
        "cleanup_seconds": 5, "children": [], "semantic_comparisons": []}
    def remaining():
        if time.monotonic() >= deadline:
            raise TimeoutError("fixed diagnostic original 600-second owner expired")
    try:
        def git(*parts):
            remaining()
            return subprocess.check_output(["git", "-C", str(root), *parts],
                                           timeout=max(.001, deadline - time.monotonic())).decode().strip()
        if git("rev-parse", "HEAD") != HEAD or git("rev-parse", "HEAD^{tree}") != TREE:
            raise ValueError("diagnostic did not check out exact original D93")
        if git("status", "--porcelain", "--untracked-files=all"):
            raise ValueError("diagnostic source starts dirty")
        report["python"] = {"version": sys.version, "executable": sys.executable}
        if tuple(sys.version_info[:3]) != (3, 14, 10):
            raise ValueError("fixed profiling must use actual original Python 3.14.10")
        sys.path.insert(0, str(HERE))
        sys.path.insert(0, str(root))
        from tests.hia_slot_operations_qualification_support import run_owned
        from profile_worker import closure
        before = closure(root)
        report["declared_component_source_before"] = before
        save(output / "report.json", report)
        plan = [("prepare", "prepare", "original", False),
                ("slot-original-a", "slot", "original", False),
                ("slot-original-b", "slot", "original", False),
                ("bootstrap-original-a", "bootstrap", "original", False),
                ("bootstrap-original-b", "bootstrap", "original", False),
                ("slot-vm", "slot", "vm", False),
                ("bootstrap-vm", "bootstrap", "vm", False),
                ("slot-vm-profile", "slot", "vm", True),
                ("bootstrap-vm-profile", "bootstrap", "vm", True)]
        for label, kind, lane, profiled in plan:
            remaining()
            command = [sys.executable, "-I", "-B", str(HERE / "profile_worker.py"),
                       "--root", str(root), "--output", str(output / label),
                       "--kind", kind, "--lane", lane]
            if kind != "prepare":
                command += ["--selection", str(output / "prepare/selection.json")]
            if profiled:
                command += ["--profiled"]
            record = {"label": label, "kind": kind, "lane": lane, "profiled": profiled,
                      "planned_command": command}
            report["children"].append(record)
            save(output / "report.json", report)
            result = run_owned(command, cwd=root, directory=output / (label + "-owner"),
                               timeout_seconds=CHILD_SECONDS, deadline=deadline)
            record["owner"] = result
            save(output / "report.json", report)
            require_exit(result)
            raw = read(output / label / "report.json")
            child = json.loads(raw)
            record["report_pin"] = pin(raw)
            record["report"] = child
            if kind != "prepare":
                if (child["status"] != "RECORDED_SUBSET_ONLY" or child["source_head"] != HEAD
                        or child["kind"] != kind or child["lane"] != lane
                        or child["profiled"] is not profiled or child["whole_qualification"] is not False):
                    raise ValueError("diagnostic child scope differs")
                if read(output / label / "source-before.json") != read(output / label / "source-after.json"):
                    raise ValueError("diagnostic child source bytes changed")
                if json.loads(read(output / label / "source-before.json")) != before:
                    raise ValueError("diagnostic child source differs from parent")
            remaining()
            save(output / "report.json", report)
        for kind in ("slot", "bootstrap"):
            channels = ["semantic-observations.jsonl"]
            if kind == "bootstrap":
                channels += ["late-events.jsonl", "case-terminals.jsonl"]
            for channel in channels:
                baseline = output / (kind + "-original-a") / channel
                for target in (kind + "-original-b", kind + "-vm", kind + "-vm-profile"):
                    identity = same_stream(baseline, output / target / channel)
                    report["semantic_comparisons"].append({"kind": kind, "channel": channel,
                        "baseline": kind + "-original-a", "actual": target, "complete_bytes": identity})
        after = closure(root)
        report["declared_component_source_after"] = after
        if before != after or git("status", "--porcelain", "--untracked-files=all"):
            raise ValueError("diagnostic source changed")
        remaining()
        report["status"] = "FIXED_SUBSET_PROFILE_RECORDED_AND_SEMANTICS_EQUAL"
    except BaseException as error:
        report["error"] = {"type": type(error).__name__, "message": str(error),
                           "traceback": traceback.format_exc()}
    finally:
        report["seconds"] = time.monotonic() - start
        save(output / "report.json", report)
    if time.monotonic() >= deadline:
        first = read(output / "report.json")
        (output / "first-terminal-report.json").write_bytes(first)
        report["status"] = "HOLD"
        report["late_terminal"] = {"first_report": pin(first), "seconds": time.monotonic() - start}
        save(output / "report.json", report)
    print(json.dumps({"status": report["status"], "seconds": time.monotonic()-start,
                      "children": len(report["children"]), "whole_qualification": False}), flush=True)
    if time.monotonic() >= deadline and report["status"] != "HOLD":
        first = read(output / "report.json")
        (output / "first-postflush-report.json").write_bytes(first)
        report["status"] = "HOLD"
        report["late_stdout"] = {"first_report": pin(first), "seconds": time.monotonic()-start}
        save(output / "report.json", report)
    return 0 if report["status"] == "FIXED_SUBSET_PROFILE_RECORDED_AND_SEMANTICS_EQUAL" else 1

if __name__ == "__main__":
    raise SystemExit(main())
