"""Independent source-only trial of the explicit Core reference input view."""
import argparse
import ast
import hashlib
import json
import os
from pathlib import Path
import re
import signal
import stat
import subprocess
import sys
import time
import traceback

CANDIDATE = "53ea5e2bae6a1513e82ad09e9772da745869541a"
TREE = "36e20512c5a8d45c4c2285d0c8b24d960f3e9e57"
BASE = "93dc38752bc4300664d57aee58086a7c6d92fda8"
PINS = {
 "tools/hia_core_reference_source.py": (35110, "c41bf7a003f74463800f477d23f0617606b480bc635cc526076a5078fd88066b"),
 "tests/test_hia_core_reference_source.py": (18423, "46fc5a731c671b53d0460ad647a0d8066e8f4dbef69176fac14aae8377be7890"),
 ".github/workflows/hia-core.yml": (251500, "a0a08883c95ae364be8bf471d8e97eaf8acbc1caa6e56bd54e35c3180dc0a0aa"),
 "tools/hia_agent_proof_source_history.py": (4000, "96cbd4f82fd93212e7dd726aaecb575c0390b4223b2a86e8cefc9b6ede5f92b7"),
 "tests/test_hia_agent_native_proof_contract.py": (25975, "b11263806603e5c3c28c14f2ff5a3633bdf18405444744cdac99d2c013936bcb"),
 "tools/run_hia_unittest_gate.py": (2935, "3adb7e277e8b5b6dbfb4b7225c84b6c1b73fa98ff7fe32f34bf01a46c74b7fa4"),
}
def pin(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}

def stamp(info):
    return (info.st_dev, info.st_ino, info.st_mode, info.st_uid, info.st_nlink,
            info.st_size, info.st_mtime_ns, info.st_ctime_ns)

def held(path, maximum=64 << 20):
    path = Path(path).absolute()
    assert ".." not in path.parts
    fds = []
    parents = []
    try:
        fds.append(os.open("/", os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW))
        for part in path.parts[1:-1]:
            child = os.open(part, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=fds[-1])
            parents.append((fds[-1], part, child, os.fstat(child)))
            fds.append(child)
        fd = os.open(path.name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=fds[-1])
        fds.append(fd)
        before = os.fstat(fd)
        assert stat.S_ISREG(before.st_mode) and before.st_uid == os.geteuid() and before.st_nlink == 1
        assert before.st_size <= maximum
        blocks = []
        count = 0
        while True:
            block = os.read(fd, min(1 << 20, maximum + 1 - count))
            if not block:
                break
            blocks.append(block)
            count += len(block)
            assert count <= maximum
        assert count == before.st_size and stamp(os.fstat(fd)) == stamp(before)
        assert stamp(os.stat(path.name, dir_fd=fds[-2], follow_symlinks=False)) == stamp(before)
        for parent, name, child, old in parents:
            for now in (os.fstat(child), os.stat(name, dir_fd=parent, follow_symlinks=False)):
                assert (now.st_dev, now.st_ino, now.st_mode) == (old.st_dev, old.st_ino, old.st_mode)
        return b"".join(blocks), stat.S_IMODE(before.st_mode)
    finally:
        for fd in reversed(fds):
            os.close(fd)


def publish(path, value):
    raw = value if type(value) is bytes else (json.dumps(value, sort_keys=True, indent=2) + "\n").encode()
    with path.open("xb") as stream:
        os.fchmod(stream.fileno(), 0o600)
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())
    assert held(path, max(64 << 20, len(raw)))[0] == raw
    return pin(raw)

def git(source, *arguments):
    return subprocess.check_output(["git", "--no-replace-objects", "--no-optional-locks",
                                    "-C", str(source), *arguments], timeout=60)

def launch(output, label, command, source, timeout):
    row = {"argv": list(map(str, command)), "cwd": str(source), "timeout_seconds": timeout,
           "cleanup_seconds": 3, "timed_out": False, "error": None}
    started = time.monotonic()
    deadline = started + timeout
    child = None
    with (output / (label + ".stdout")).open("xb") as stdout, (output / (label + ".stderr")).open("xb") as stderr:
        os.fchmod(stdout.fileno(), 0o600)
        os.fchmod(stderr.fileno(), 0o600)
        try:
            assert time.monotonic() < deadline
            child = subprocess.Popen(row["argv"], cwd=source,
                env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"},
                stdin=subprocess.DEVNULL, stdout=stdout, stderr=stderr, start_new_session=True)
            row["pid"] = child.pid
            left = deadline - time.monotonic()
            if left <= 0:
                raise subprocess.TimeoutExpired(row["argv"], timeout)
            child.wait(timeout=left)
        except BaseException as error:
            row["timed_out"] = isinstance(error, subprocess.TimeoutExpired)
            row["error"] = {"type": type(error).__name__, "message": str(error)}
        finally:
            if child is not None:
                cleanup_deadline = time.monotonic() + 3
                if child.poll() is None:
                    try:
                        assert os.getpgid(child.pid) == child.pid
                        os.killpg(child.pid, signal.SIGKILL)
                        row["cleanup_signal"] = "SIGKILL"
                    except ProcessLookupError:
                        pass
                try:
                    child.wait(timeout=max(0, cleanup_deadline - time.monotonic()))
                except BaseException as error:
                    row["cleanup_error"] = {"type": type(error).__name__, "message": str(error)}
                row["returncode"] = child.poll()
                row["owned_child_reaped"] = row["returncode"] is not None
                try:
                    os.killpg(child.pid, 0)
                    row["owned_group_absent"] = False
                except ProcessLookupError:
                    row["owned_group_absent"] = True
        stdout.flush()
        stderr.flush()
        os.fsync(stdout.fileno())
        os.fsync(stderr.fileno())
    row["elapsed_seconds"] = time.monotonic() - started
    for suffix in ("stdout", "stderr"):
        row[suffix] = pin(held(output / (label + "." + suffix))[0])
    publish(output / (label + ".command.json"), row)
    return row

def source_pins(source):
    rows = {}
    for name, expected in PINS.items():
        raw, mode = held(source / name)
        assert pin(raw) == {"bytes": expected[0], "sha256": expected[1]}, name
        assert mode == 0o644, name
        if name.endswith(".py"):
            ast.parse(raw, filename=name)
        rows[name] = {**pin(raw), "mode": mode}
    return rows

def main():
    assert sys.dont_write_bytecode and not sys.flags.optimize
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    source = args.source.absolute()
    output = args.output.absolute()
    output.mkdir(mode=0o700)
    started = time.monotonic()
    report = {"schema": "hepta.core-reference-source-probe.v1", "status": "HOLD",
              "candidate": CANDIDATE, "tree": TREE, "base": BASE, "commands": [],
              "original_core_full_suite_executed": False, "original_inspect_step_executed": False,
              "current_product_execution_qualified": False, "whole_native_stack_qualified": False}
    try:
        assert git(source, "rev-parse", "HEAD").decode().strip() == CANDIDATE
        assert git(source, "rev-parse", "HEAD^{tree}").decode().strip() == TREE
        assert not git(source, "status", "--porcelain=v1", "--untracked-files=all")
        before = source_pins(source)
        report["source_pins_before"] = before
        controls = launch(output, "boundary-controls",
            [sys.executable, "-B", "tools/run_hia_unittest_gate.py",
             "tests.test_hia_core_reference_source", "tests.test_hia_agent_proof_source_history"],
             source, 180)
        report["commands"].append(controls)
        raw = held(output / "boundary-controls.stderr")[0]
        matches = re.findall(rb"^Ran ([0-9]+) tests? in ([0-9.]+)s$", raw, re.M)
        report["controls"] = {"expected": 28, "actual": int(matches[-1][0]) if matches else None,
                              "complete_original_stderr": pin(raw)}
        assert controls["returncode"] == 0 and not controls["timed_out"]
        assert controls["owned_child_reaped"] and controls["owned_group_absent"]
        assert report["controls"]["actual"] == 28 and re.search(rb"^OK$", raw, re.M)
        actual = launch(output, "original-proof-related-subset",
            [sys.executable, "-B", "tools/hia_core_reference_source.py",
             "--source", str(source), "--scope", "proof-focused",
             "--output", str(output / "actual-reference")], source, 903)
        report["commands"].append(actual)
        inner_path = output / "actual-reference/report.json"
        if inner_path.is_file():
            inner_raw = held(inner_path)[0]
            inner = json.loads(inner_raw)
            report["reference_report"] = {"pin": pin(inner_raw), "value": inner}
        else:
            inner = {}
        after = source_pins(source)
        assert before == after and not git(source, "status", "--porcelain=v1", "--untracked-files=all")
        report["source_pins_after"] = after
        report["exact_candidate_source_unchanged"] = True
        if (actual["returncode"] == 0 and not actual["timed_out"]
                and actual["owned_child_reaped"] and actual["owned_group_absent"]
                and inner.get("status") == "CURRENT_PROOF_AND_REVIEWED_REFERENCE_CONTROLS_PASS"
                and inner.get("current_proof_controls_passed") is True
                and inner.get("reviewed_reference_controls_passed") is True
                and inner.get("physical_source_full_readback_identical") is True
                and inner.get("reviewed_source_full_readback_identical") is True
                and not (output / "actual-reference/late-outcome.json").exists()):
            report["status"] = "BOUND_SOURCE_CONTROLS_AND_ORIGINAL_PROOF_SUBSET_PASS"
    except BaseException as error:
        report["error"] = {"type": type(error).__name__, "message": str(error),
                           "traceback": traceback.format_exc()}
    report["elapsed_seconds"] = time.monotonic() - started
    report_pin = publish(output / "observer-report.json", report)
    for relative in ("boundary-controls.stdout", "boundary-controls.stderr",
                     "original-proof-related-subset.stdout", "original-proof-related-subset.stderr",
                     "actual-reference/physical-current-proof.stdout",
                     "actual-reference/physical-current-proof.stderr",
                     "actual-reference/original-reference.stdout",
                     "actual-reference/original-reference.stderr"):
        path = output / relative
        if path.is_file():
            raw = held(path)[0]
            print("CORE_REFERENCE_CAPTURE " + json.dumps({"path": relative, **pin(raw),
                "text": raw.decode("utf-8", errors="strict")}, sort_keys=True), flush=True)
    print("CORE_REFERENCE_PROBE_RESULT " + json.dumps(
        {"report_pin": report_pin, "report": report}, sort_keys=True), flush=True)
    return 0 if report["status"] == "BOUND_SOURCE_CONTROLS_AND_ORIGINAL_PROOF_SUBSET_PASS" else 1

if __name__ == "__main__":
    raise SystemExit(main())
