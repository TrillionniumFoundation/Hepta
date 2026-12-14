"""Bounded Source-only successor; no native owner or product target is invoked."""
from __future__ import annotations

import argparse
import hashlib
import importlib.metadata
import json
import os
from pathlib import Path
import re
import signal
import stat
import subprocess
import sys
import time

STREAM_CAP = 4 << 20
CLEANUP_SECONDS = 3.0
WHOLE_SECONDS = 600.0
POST_RESERVE = 30.0
DERIVED = ("docs/HIA_SELFHOST_LANGUAGE_COVERAGE.json", "docs/HIA_SELFHOST_CORE_SUPPORT.json")
SOURCE_CLASS = "CompilerOwnedSourceProducerSourceTests"
SOURCE_METHODS = (
    "test_actual_complete_fixed_constructor_and_registered_source_authority",
    "test_actual_owner_file_capture_and_description_without_native_entries",
    "test_manifest_roles_and_ambient_selection_refuse_before_mapping",
    "test_scope_restores_original_context_after_body_exception",
    "test_complete_caller_and_fresh_admission_precede_public_builder",
    "test_public_builder_exact_arguments_and_after_source_custody",
    "test_complete_retained_originals_and_separate_policy_join",
)


def pin(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest(),
            "git_blob": hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()}


def wire(value):
    return json.dumps(value, sort_keys=True, indent=2, ensure_ascii=True,
                      allow_nan=False).encode("utf-8") + b"\n"


def save(path, raw):
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC, 0o600)
    with os.fdopen(fd, "wb") as stream:
        if stream.write(raw) != len(raw):
            raise OSError("incomplete evidence write")
        stream.flush()
        os.fsync(stream.fileno())
    return pin(raw)


def platform_precheck():
    if (sys.platform != "linux" or signal.getsignal(signal.SIGCHLD) != signal.SIG_DFL
            or any(not hasattr(os, name) for name in (
                "waitid", "P_PID", "WEXITED", "WNOHANG", "WNOWAIT", "getpgid", "getsid", "killpg"))):
        raise RuntimeError("default SIGCHLD and unreaped Linux waitid/PG/SID observation are required")


def observe_leader(process):
    value = os.waitid(os.P_PID, process.pid, os.WEXITED | os.WNOHANG | os.WNOWAIT)
    if value is not None and value.si_pid != process.pid:
        raise RuntimeError("waitid returned a different leader")
    return value


def signal_original_group(process, which, events):
    # No wait()/poll()/waitpid() has reaped this original leader.
    pgid, sid = os.getpgid(process.pid), os.getsid(process.pid)
    if pgid != process.pid or sid != process.pid:
        raise RuntimeError("original unreaped leader no longer has its exact PGID/SID")
    os.killpg(process.pid, which)
    events.append({"signal": int(which), "pgid": pgid, "sid": sid,
                   "leader_not_reaped": True})


def cleanup_original_group(process):
    """At most TERM/KILL then reap in one three-second cleanup window.

    This covers the original leader/process group, not subreaper ECHILD or
    escaped descendants. Every destructive signal precedes leader reaping.
    """
    began = time.monotonic()
    until = began + CLEANUP_SECONDS
    record = {"scope": "original process group and leader only", "signals": [],
              "leader_reaped": False, "ECHILD_claimed": False,
              "escaped_descendants_excluded": False, "status": "FAILED"}
    try:
        if signal.getsignal(signal.SIGCHLD) != signal.SIG_DFL:
            raise RuntimeError("SIGCHLD disposition changed before cleanup")
        observe_leader(process)
        signal_original_group(process, signal.SIGTERM, record["signals"])
        remaining = until - time.monotonic()
        if remaining <= 0:
            raise TimeoutError("Source group cleanup deadline before final signal")
        time.sleep(min(0.05, remaining))
        observe_leader(process)
        signal_original_group(process, signal.SIGKILL, record["signals"])
        remaining = until - time.monotonic()
        if remaining <= 0:
            raise TimeoutError("Source group cleanup deadline before leader reap")
        record["exit_code"] = process.wait(timeout=remaining)
        record["leader_reaped"] = True
        if time.monotonic() >= until:
            raise TimeoutError("Source group cleanup completed late")
        record["status"] = "GROUP_SIGNALED_AND_LEADER_REAPED"
    except BaseException as error:
        record["failure"] = {"type": type(error).__name__, "message": str(error)}
        raise
    finally:
        record["seconds"] = time.monotonic() - began
        process._hia_source_cleanup_record = record
    return record


def stream_observation(path):
    """An original stream prefix is never called complete or assigned its full pin."""
    if not path.exists():
        return {"available": False, "complete": False, "pin": None}
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC | os.O_NONBLOCK)
    with os.fdopen(fd, "rb") as stream:
        before = os.fstat(stream.fileno())
        if not stat.S_ISREG(before.st_mode) or before.st_nlink != 1:
            raise ValueError("original stream must remain an ordinary single-link file")
        raw = stream.read(STREAM_CAP + 1)
        after = os.fstat(stream.fileno())
    fields = ("st_dev", "st_ino", "st_mode", "st_uid", "st_gid",
              "st_nlink", "st_size", "st_mtime_ns", "st_ctime_ns")
    stable = (tuple(getattr(before, k) for k in fields) ==
              tuple(getattr(after, k) for k in fields) ==
              tuple(getattr(path.stat(follow_symlinks=False), k) for k in fields))
    complete = stable and before.st_size == len(raw) and len(raw) <= STREAM_CAP
    return {"available": True, "complete": complete, "observed_size": before.st_size,
            "stable": stable, "over_acceptance_cap": before.st_size > STREAM_CAP,
            "pin": pin(raw) if complete else None,
            "observed_prefix": None if complete else pin(raw[:STREAM_CAP])}


def run_phase(label, argv, budget, *, source, env, evidence, deadline):
    if re.fullmatch("[a-z0-9-]+", label) is None or budget not in (30.0, 60.0, 120.0):
        raise ValueError("fixed Source phase label/budget required")
    began = time.monotonic()
    if began + budget + CLEANUP_SECONDS >= deadline - POST_RESERVE:
        raise TimeoutError("insufficient original remaining Source window for a new phase")
    end = began + budget
    stdout, stderr = evidence / (label + ".stdout"), evidence / (label + ".stderr")
    process = leader = cleanup = original_error = cleanup_error = None
    timed_out = exceeded = False
    item = {"label": label, "argv": [str(x) for x in argv], "per_command_seconds": budget,
            "cleanup_seconds": CLEANUP_SECONDS, "status": "FAILED", "exit_code": None,
            "stdout": None, "stderr": None}
    try:
        platform_precheck()
        with stdout.open("xb") as out, stderr.open("xb") as err:
            stdout.chmod(0o600)
            stderr.chmod(0o600)
            process = subprocess.Popen(argv, cwd=source, env=env, stdin=subprocess.DEVNULL,
                                       stdout=out, stderr=err, start_new_session=True)
            while True:
                leader = observe_leader(process)
                exceeded = stdout.stat().st_size > STREAM_CAP or stderr.stat().st_size > STREAM_CAP
                timed_out = time.monotonic() >= end
                if leader is not None or exceeded or timed_out:
                    break
                time.sleep(min(0.01, max(0.0, end - time.monotonic())))
    except BaseException as error:
        original_error = error
        raise
    finally:
        # Exceptional waitid/stat/control-signal paths use the same cleanup.
        if process is not None:
            try:
                cleanup = cleanup_original_group(process)
            except BaseException as error:
                cleanup_error = error
                cleanup = getattr(process, "_hia_source_cleanup_record", None)
        try:
            item["stdout"] = stream_observation(stdout)
            item["stderr"] = stream_observation(stderr)
            exceeded = exceeded or any(row.get("over_acceptance_cap", False)
                                       for row in (item["stdout"], item["stderr"]))
            item.update({
                "seconds": time.monotonic() - began, "timed_out": timed_out,
                "capture_cap_exceeded": exceeded, "leader_observed_without_reaping": leader is not None,
                "cleanup": cleanup, "exit_code": cleanup.get("exit_code") if cleanup else None,
                "original_failure": ({"type": type(original_error).__name__, "message": str(original_error)}
                                     if original_error is not None else None),
                "cleanup_failure": ({"type": type(cleanup_error).__name__, "message": str(cleanup_error)}
                                    if cleanup_error is not None else None),
            })
            if (original_error is None and cleanup_error is None and leader is not None
                    and not timed_out and not exceeded and cleanup is not None
                    and cleanup["status"] == "GROUP_SIGNALED_AND_LEADER_REAPED"
                    and cleanup["exit_code"] == 0
                    and all(row.get("complete") is True for row in (item["stdout"], item["stderr"]))
                    and time.monotonic() < deadline - POST_RESERVE):
                item["status"] = "EXIT_ZERO"
            save(evidence / (label + ".command.json"), wire(item))
        except BaseException as evidence_error:
            if original_error is None or not isinstance(evidence_error, Exception):
                raise
        if cleanup_error is not None and (original_error is None or not isinstance(cleanup_error, Exception)):
            raise cleanup_error
    if item["status"] != "EXIT_ZERO":
        raise RuntimeError("Source phase did not complete within its original boundary: " + label)
    return item


def read_stable(path, limit):
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC | os.O_NONBLOCK)
    with os.fdopen(fd, "rb") as stream:
        before = os.fstat(stream.fileno())
        if (not stat.S_ISREG(before.st_mode) or before.st_nlink != 1 or before.st_mode & 0o022
                or not 0 <= before.st_size <= limit):
            raise ValueError("fixed input must remain bounded/regular/single-link/non-writable")
        raw = stream.read(limit + 1)
        after = os.fstat(stream.fileno())
    fields = ("st_dev", "st_ino", "st_mode", "st_uid", "st_gid",
              "st_nlink", "st_size", "st_mtime_ns", "st_ctime_ns")
    if (len(raw) != before.st_size
            or tuple(getattr(before, k) for k in fields) !=
               tuple(getattr(after, k) for k in fields)
            or tuple(getattr(before, k) for k in fields) !=
               tuple(getattr(path.stat(follow_symlinks=False), k) for k in fields)):
        raise ValueError("fixed input changed during complete read")
    return raw, before


def source_snapshot(source, expected):
    names = {row["path"] for row in expected["files"]}
    observed = {p.relative_to(source).as_posix() for p in source.rglob("*") if p.is_file()}
    if observed != names:
        raise ValueError("complete exported source path set differs")
    rows = []
    for old in expected["files"]:
        path = source / old["path"]
        if path.resolve(strict=True) != path:
            raise ValueError("source export contains a symlinked path")
        raw, metadata = read_stable(path, 16 << 20)
        rows.append({"path": old["path"], "mode": "100755" if metadata.st_mode & 0o111 else "100644",
                     **pin(raw)})
    return {"schema": expected["schema"], "files": rows, "file_count": len(rows),
            "total_bytes": sum(row["bytes"] for row in rows)}


def tools_snapshot():
    python = Path(sys.executable).resolve(strict=True)
    package = importlib.metadata.distribution("jsonschema")
    if package.version != "4.26.0":
        raise ValueError("the independent Source method requires actual jsonschema 4.26.0")
    module = Path(package.locate_file("jsonschema/__init__.py")).resolve(strict=True)
    # Actual identities are observed, not inherited from a prior interpreter.
    executable, _ = read_stable(python, 64 << 20)
    package_raw, _ = read_stable(module, 1 << 20)
    return {"python_version": sys.version, "python": pin(executable),
            "jsonschema_version": package.version, "jsonschema_module": pin(package_raw)}


def read_pinned(path, expected, limit):
    raw, _ = read_stable(path, limit)
    if pin(raw) != expected:
        raise ValueError("fixed method input bytes differ: " + path.name)
    return raw


def require_source_stderr(raw):
    stderr = raw.decode("utf-8", errors="strict")
    ids = re.findall(r"^(test_[a-z0-9_]+) \(([^()]+)\) \.\.\. ok$", stderr, re.MULTILINE)
    expected_ids = sorted((name, "__main__." + SOURCE_CLASS + "." + name) for name in SOURCE_METHODS)
    if (sorted(ids) != expected_ids or len(ids) != len(set(ids))
            or "\nRan 7 tests in " not in stderr or not stderr.rstrip().endswith("\nOK")):
        raise ValueError("original Source stderr lacks all seven unique successful IDs")
    return [class_name for _method, class_name in ids]


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plan", required=True)
    parser.add_argument("--plan-sha256", required=True)
    parser.add_argument("--source", required=True)
    parser.add_argument("--evidence", required=True)
    args = parser.parse_args(argv)
    started = time.monotonic()
    deadline = started + WHOLE_SECONDS
    root = Path(__file__).resolve().parent
    plan_path = Path(args.plan).resolve(strict=True)
    plan_raw, _ = read_stable(plan_path, 65536)
    if hashlib.sha256(plan_raw).hexdigest() != args.plan_sha256:
        raise ValueError("exact frozen Source plan required")
    plan = json.loads(plan_raw)
    if (plan["schema"] != "hepta.audit.compiler-owned-producer-source-plan.v1"
            or plan.get("enabled") is not True
            or plan["base_commit"] != "06a32ab77f6cf7aadc294388b4c81d6b95344d40"
            or plan["base_tree"] != "b2da28a4e17a1a1abb32d7e8374407f8bc773d27"
            or plan["method"] != pin(Path(__file__).read_bytes())
            or plan["source_methods"] != list(SOURCE_METHODS)
            or plan["budgets"] != {"whole_seconds": 600, "post_reserve_seconds": 30,
                "cleanup_seconds": 3, "source_seconds": 120, "generation_seconds": 60,
                "supervisor_controls_seconds": 30, "per_stream_acceptance_bytes": STREAM_CAP}
            or plan["native_execution"] is not False):
        raise ValueError("closed exact Source plan differs")
    source = Path(args.source).resolve(strict=True)
    evidence = Path(args.evidence)
    if not evidence.is_absolute() or evidence.exists() or evidence.is_symlink():
        raise ValueError("a new independent evidence directory is required")
    if evidence.parent.resolve(strict=True) != evidence.parent or source == root:
        raise ValueError("independent real source/evidence parents required")
    evidence.mkdir(mode=0o700)
    manifest_raw = read_pinned(root / "author-map.json", plan["author_map"], 2 << 20)
    expected = json.loads(manifest_raw)
    read_pinned(root / "source_supervisor_controls.py", plan["supervisor_controls"], 1 << 20)
    if any(key.startswith("HEPTA_HIA_") and key.endswith("_MANIFEST") for key in os.environ):
        raise ValueError("Source method refuses every ambient HIA manifest key")
    env = {"PATH": "/usr/bin:/bin", "HOME": str(root), "TMPDIR": str(root),
           "LANG": "C.UTF-8", "LC_ALL": "C.UTF-8", "PYTHONDONTWRITEBYTECODE": "1"}
    commands = []
    report = {"schema": "hepta.audit.compiler-owned-producer-source-result.v1", "status": "HOLD",
              "base_commit": plan["base_commit"], "base_tree": plan["base_tree"],
              "method": plan["method"], "plan": pin(plan_raw), "author_map": plan["author_map"],
              "native_execution": False, "cold_execution": False, "product_owner_invoked": False,
              "old_span_or_discovery_tests_rerun": False, "source_before_after_equal": False}
    original = None

    def phase(label, command, budget):
        try:
            return run_phase(label, command, budget, source=source, env=env,
                             evidence=evidence, deadline=deadline)
        finally:
            receipt_path = evidence / (label + ".command.json")
            if receipt_path.exists():
                commands.append(json.loads(read_stable(receipt_path, 65536)[0]))

    try:
        before = source_snapshot(source, expected)
        if before != expected:
            raise ValueError("actual complete source differs from exact reviewed author view")
        save(evidence / "source-before-map.json", wire(before))
        tool_before = tools_snapshot()
        save(evidence / "tools-before.json", wire(tool_before))
        phase("supervisor-controls",
              [sys.executable, "-I", "-B", str(root / "source_supervisor_controls.py")], 30.0)
        controls = json.loads((evidence / "supervisor-controls.stdout").read_bytes())
        if (controls["status"] != "PASS" or controls["tests_run"] != plan["supervisor_control_count"]
                or controls["real_children"] != 0 or controls["real_signals"] != 0):
            raise ValueError("Source supervisor controls did not completely pass")
        generation = (
            ("coverage", [sys.executable, "-I", "-B",
                          "tests/test_hia_selfhost_language_coverage.py", "--generate-inventory"]),
            ("support", [sys.executable, "-I", "-B", "tools/generate_hia_selfhost_contract.py"]),
            ("check", [sys.executable, "-I", "-B", "tools/generate_hia_selfhost_contract.py", "--check"]),
        )
        round_maps = []
        by_path = {row["path"]: row for row in expected["files"]}
        for number in (1, 2):
            for label, command in generation:
                phase("round" + str(number) + "-" + label, command, 60.0)
            observed = source_snapshot(source, expected)
            changed = {row["path"] for row in observed["files"] if row != by_path[row["path"]]}
            if not changed <= set(DERIVED):
                raise ValueError("official generation changed a non-allowlisted source")
            round_maps.append(observed)
            save(evidence / ("round" + str(number) + "-map.json"), wire(observed))
            for path in DERIVED:
                save(evidence / ("round" + str(number) + "-" + Path(path).name),
                     read_stable(source / path, 16 << 20)[0])
        if round_maps[0] != round_maps[1]:
            raise ValueError("complete official generation source views differ between rounds")
        for path in DERIVED:
            if ((evidence / ("round1-" + Path(path).name)).read_bytes() !=
                    (evidence / ("round2-" + Path(path).name)).read_bytes()):
                raise ValueError("official generated original bytes differ between rounds")
        # Real positive current_sources follows both official generation/check rounds.
        phase("producer-source7", [sys.executable, "-I", "-B",
              "tests/test_hia_compiler_owned_source_producer.py", "-v"], 120.0)
        unique_ids = require_source_stderr((evidence / "producer-source7.stderr").read_bytes())
        after_tests = source_snapshot(source, expected)
        if after_tests != round_maps[1]:
            raise ValueError("complete generated source changed during the original Source controls")
        save(evidence / "source-after-tests-map.json", wire(after_tests))
        report.update({
            "status": "SOURCE7_AND_OFFICIAL_TWO_ROUNDS_PASS", "source_tests": 7,
            "source_unique_ids": unique_ids, "supervisor_controls": controls,
            "source_before_after_equal": True, "official_generation_commands": 6,
            "two_round_full_maps_equal": True,
            "generated_changes": [row["path"] for row in after_tests["files"]
                                  if row != by_path[row["path"]]],
            "final_source_map": pin(wire(after_tests)), "final_source_files": after_tests["file_count"],
            "final_source_bytes": after_tests["total_bytes"],
        })
    except BaseException as error:
        original = error
        report["failure"] = {"type": type(error).__name__, "message": str(error)}
        raise
    finally:
        try:
            current = source_snapshot(source, expected)
            save(evidence / "source-final-map.json", wire(current))
            tool_after = tools_snapshot()
            save(evidence / "tools-after.json", wire(tool_after))
            if tool_after != locals().get("tool_before"):
                raise ValueError("Source tool identity changed")
            report["tools_before_after_equal"] = True
        except BaseException as error:
            report["status"] = "HOLD"
            report["postcheck_failure"] = {"type": type(error).__name__, "message": str(error)}
            if not isinstance(error, Exception):
                raise
        report["commands"] = commands
        report["elapsed_seconds"] = time.monotonic() - started
        save(evidence / "commands.json", wire(commands))
        if time.monotonic() >= deadline:
            report["status"] = "HOLD"
            report["late_failure"] = "whole Source deadline before final record"
        result_pin = save(evidence / "result.json", wire(report))
        if time.monotonic() >= deadline:
            raise TimeoutError("whole Source deadline after final record")
        print(json.dumps({"status": report["status"], "result": result_pin,
                          "source_tests": report.get("source_tests", 0),
                          "native_execution": False}, sort_keys=True), flush=True)
        if time.monotonic() >= deadline:
            raise TimeoutError("whole Source deadline after final flush")
    return 0 if report["status"] == "SOURCE7_AND_OFFICIAL_TWO_ROUNDS_PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
