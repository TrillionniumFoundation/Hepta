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
    parser.add_argument("--control-receipt", type=Path, required=True)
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
        "original_checkout_modified": False, "explicit_private_candidate_executed": True,
        "candidate_source_is_not_original_qualification": True, "production_activated": False,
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
        control_raw = read(args.control_receipt)
        if pin(control_raw) != {"bytes": 1042060, "sha256": "78b12047e01b1524bb529836e9027e88b8de8a31c1572a151b3c2f4190fa015e"}:
            raise ValueError("prior historical control receipt bytes differ")
        boundary = json.loads(control_raw)
        if (boundary.get("status") != "DIAGNOSTIC_READY_WITH_ORIGINAL_SOURCE_HISTORY_HOLD"
                or boundary.get("original_source_history") != "HOLD"
                or boundary.get("other_actual_controls") != {"baseline":25,"candidate":51}
                or boundary.get("original_42_all_pass") is not False
                or boundary.get("whole_qualification") is not False):
            raise ValueError("exact original source-history failure boundary was not preserved")
        report["controls_receipt"] = pin(control_raw)
        report["original_source_history"] = "HOLD"
        report["prior_controls_are_original_diagnostic_history_only"] = True
        report["current_root_history_fixture_fix_not_reclassified"] = "8db3365f5a92771d27d2d5507519f1c059b65a82"
        report["candidate2_product_adoption"] = False
        report["all_source_controls_passed"] = False
        report["other_actual_controls"] = boundary["other_actual_controls"]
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
        plan = [("prepare", "prepare", "original", False, "original"),
                ("slot-original-a", "slot", "original", False, "original"),
                ("slot-original-b", "slot", "original", False, "original"),
                ("bootstrap-original-a", "bootstrap", "original", False, "original"),
                ("bootstrap-original-b", "bootstrap", "original", False, "original")]
        # No new ABBA or full gate: profile both arms on the same twelve frozen
        # cases and retain the complete original oracle channels for both.
        for kind in ("slot", "bootstrap"):
            for arm in ("baseline", "candidate"):
                plan.append((kind + "-" + arm + "-profile", kind, "vm", True, arm))
        report["plan"] = [{"label":label,"kind":kind,"lane":lane,"profiled":profiled,"execution_arm":arm}
                          for label,kind,lane,profiled,arm in plan]
        relation_raw = read(HERE / "candidate-edits.json")
        report["candidate_exact_reversible_relation"] = json.loads(relation_raw)
        report["candidate_relation_pin"] = pin(relation_raw)
        for label, kind, lane, profiled, arm in plan:
            remaining()
            command = [sys.executable, "-I", "-B", str(HERE / "profile_worker.py"),
                       "--root", str(root), "--output", str(output / label),
                       "--kind", kind, "--lane", lane, "--execution-arm", arm]
            if kind != "prepare":
                command += ["--selection", str(output / "prepare/selection.json")]
            if profiled:
                command += ["--profiled"]
            record = {"label": label, "kind": kind, "lane": lane, "profiled": profiled,
                      "execution_arm": arm,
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
                if lane == "vm":
                    from isolated_modules import expected_sources
                    expected = expected_sources(before, arm)
                    if (child.get("execution_arm") != arm
                            or child["execution_source_before"]["whole_files"] != expected
                            or child["execution_source_after"]["whole_files"] != expected):
                        raise ValueError("actual VM executable source closure differs")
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
                targets = [kind + "-original-b"] + [row["label"] for row in report["children"]
                           if row["kind"] == kind and row["lane"] == "vm"]
                for target in targets:
                    identity = same_stream(baseline, output / target / channel)
                    report["semantic_comparisons"].append({"kind": kind, "channel": channel,
                        "baseline": kind + "-original-a", "actual": target, "complete_bytes": identity})
        profiles = {}
        for kind in ("slot", "bootstrap"):
            rows = [row for row in report["children"] if row["kind"] == kind
                    and row["lane"] == "vm"]
            if len(rows) != 2 or [row["execution_arm"] for row in rows] != ["baseline", "candidate"]:
                raise ValueError("complete same-run profiled pair is absent")
            if not all(row["profiled"] and row["report"]["stats"] for row in rows):
                raise ValueError("complete actual cProfile rows are absent")
            for key in ("selection_ordinals", "selection_pin", "full_input_pin",
                        "ordered_ids", "per_case_vm_limits", "entries"):
                if rows[0]["report"][key] != rows[1]["report"][key]:
                    raise ValueError("actual profiled input identity differs: " + key)
            profiles[kind] = {arm: {
                "body_nanoseconds": row["report"]["body_nanoseconds"],
                "entries": row["report"]["entries"],
                "complete_stats": row["report"]["stats"],
                "owner_seconds": row["owner"]["elapsed_seconds"],
                "closure_copy_import_nanoseconds": row["report"]["execution_closure_setup_nanoseconds"],
                "setup_body_plus_closure_seconds": row["report"]["setup_body_plus_execution_closure_seconds"],
            } for row in rows for arm in (row["execution_arm"],)}
        report["actual_matched_profiles"] = profiles
        report["profiling_is_instrumented_not_an_unprofiled_benchmark"] = True
        report["original_12_case_distribution_is_not_whole_1800_cost_distribution"] = True
        after = closure(root)
        report["declared_component_source_after"] = after
        if before != after or git("status", "--porcelain", "--untracked-files=all"):
            raise ValueError("diagnostic source changed")
        remaining()
        report["status"] = "MATCHED_PROFILE_COMPLETE_SEMANTICS_EQUAL"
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
    return 0 if report["status"] == "MATCHED_PROFILE_COMPLETE_SEMANTICS_EQUAL" else 1

if __name__ == "__main__":
    raise SystemExit(main())
