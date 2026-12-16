"""Observe eight data-only Core batch custody controls on a fixed local checkout.

The full product tree is captured before and after. The original 180+3+3 test
owner is retained. All builder/process calls inside this eight-method suite
are explicit data-only test doubles; no HIA/native component is executed.
"""
from __future__ import annotations

import argparse
import ast
import gzip
import hashlib
import importlib.metadata
import json
import os
from pathlib import Path
import platform
import re
import signal
import stat
import subprocess
import sys
import time
import traceback

INPUT = {
    "head": "d03881fc5279169b9c0a4ceb53241d75d258f1fc",
    "tree": "b3e90cfbf886b1b0c38e5c03f84c4d398299b6e9",
    "source_count": 11425,
    "source_bytes": 725761382,
    "expected_tests": 8,
    "inner_seconds": 180,
    "cleanup_seconds": 3,
    "test_selectors": [
        "tests.test_hia_current_core_component_inputs"
    ]
}
RUNNER_BRANCH = "audit/hia-current-core-batch-custody-data-38b4-v1"
RUNNER_FILES = ("observe_local.py",)
TEST_OWNER_PIN = {"bytes":2144,"sha256":"676e0ff104eb97552f33198c9104b476e90ff521576f469bf13093f1fa57881e"}
EXPECTED_CLASSES = ["CurrentCoreComponentInputDataTests"]
EXPECTED_METHODS = [
    "test_actual_writer_frame_reply_and_three_roles_are_bound",
    "test_current_cold_rejection_precedes_complete_reply_selection",
    "test_rebound_changed_source_in_reply_is_not_current_source",
    "test_rebound_role_image_cannot_differ_from_actual_batch_reply",
    "test_success_label_does_not_replace_a_missing_original",
    "test_retained_and_live_bootstrap_copies_must_be_identical",
    "test_equal_bytes_replacement_invalidates_current_physical_capture",
    "test_record_paths_cannot_change_a_fixed_role_member"
]

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--source", required=True, type=Path)
parser.add_argument("--audit-root", required=True, type=Path)
parser.add_argument("--evidence", required=True, type=Path)
parser.add_argument("--observer-sha256", required=True)
args = parser.parse_args()
SOURCE = args.source.absolute()
AUDIT = args.audit_root.absolute()
EVIDENCE = args.evidence.absolute()
TMP = EVIDENCE.parent / "tmp"
if any(value is None for value in (INPUT["head"], INPUT["tree"], INPUT["source_count"],
        INPUT["source_bytes"])):
    raise ValueError("current Core data-control source identity is unbound")
if EVIDENCE.exists() or TMP.exists():
    raise ValueError("the unique evidence and temporary directories must not exist")
EVIDENCE.mkdir(mode=0o700, parents=True)
TMP.mkdir(mode=0o700)
os.environ["TMPDIR"] = str(TMP)
os.environ["PYTHONDONTWRITEBYTECODE"] = "1"
os.environ["PYTHONNOUSERSITE"] = "1"
sys.dont_write_bytecode = True
previous_umask = os.umask(0o022)
ENV = {"PATH": "/usr/bin:/bin", "LANG": "C", "LC_ALL": "C",
       "GIT_NO_LAZY_FETCH": "1", "GIT_OPTIONAL_LOCKS": "0",
       "GIT_TERMINAL_PROMPT": "0", "GIT_CONFIG_NOSYSTEM": "1",
       "GIT_CONFIG_GLOBAL": "/dev/null"}
started = time.monotonic()
report = {
    "schema": "hepta.audit.current-core-component-input-local-data-controls.v1",
    "passed": False,
    "source_head": INPUT["head"],
    "source_tree": INPUT["tree"],
    "source_count": INPUT["source_count"],
    "source_bytes": INPUT["source_bytes"],
    "expected_tests": 8,
    "test_seconds": 180,
    "cleanup_seconds": 3,
    "cleanup_escalation_seconds": 3,
    "source_only": True,
    "native_executed": False,
    "native_construct_qualified": False,
    "whole_cold_qualified": False,
    "whole_native_delivery_qualified": False,
    "source_unchanged": False,
    "runner_unchanged": False,
}
before = None
runner_before = None

def require(condition, message):
    if not condition:
        raise ValueError(message)

def pin(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}

def blob(raw, kind="blob"):
    return hashlib.sha1(kind.encode() + b" " + str(len(raw)).encode() + b"\0" + raw).hexdigest()

def canonical(value):
    return (json.dumps(value, indent=2, sort_keys=True) + "\n").encode()

def save():
    report["seconds"] = time.monotonic() - started
    (EVIDENCE / "RESULT.json").write_bytes(canonical(report))

def git(directory, *args, data=None, timeout=30):
    result = subprocess.run(["/usr/bin/git", "--no-replace-objects", "-C", str(directory), *args],
                            input=data, stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=ENV, timeout=timeout)
    require(result.returncode == 0, "git " + repr(args) + ": " + result.stderr.decode(errors="replace"))
    return result.stdout

def ordinary(path):
    path = Path(path)
    require(path.is_absolute() and all(not p.is_symlink() for p in (path, *path.parents)),
            "symlink input: " + str(path))
    before = path.lstat()
    require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1, "nonordinary input: " + str(path))
    raw = path.read_bytes()
    after = path.lstat()
    stamp = lambda x: (x.st_dev, x.st_ino, x.st_mode, x.st_uid, x.st_gid, x.st_nlink, x.st_size, x.st_mtime_ns, x.st_ctime_ns)
    require(stamp(before) == stamp(after), "changed input: " + str(path))
    return raw, after


def snapshot(label):
    require(git(SOURCE, "rev-parse", "HEAD").decode().strip() == INPUT["head"], "source HEAD differs")
    require(git(SOURCE, "rev-parse", "HEAD^{tree}").decode().strip() == INPUT["tree"], "source tree differs")
    commit_raw = git(SOURCE, "cat-file", "commit", INPUT["head"])
    require(blob(commit_raw, "commit") == INPUT["head"], "actual commit object bytes differ")
    tree_raw = git(SOURCE, "cat-file", "tree", INPUT["tree"])
    require(blob(tree_raw, "tree") == INPUT["tree"], "actual root tree bytes differ")
    rows, total = {}, 0
    tree_listing = git(SOURCE, "ls-tree", "-r", "-z", "--full-tree", "HEAD")
    for entry in tree_listing.split(b"\0"):
        if not entry:
            continue
        metadata, name = entry.split(b"\t", 1)
        mode, kind, expected = metadata.decode().split()
        name = name.decode()
        require(kind == "blob" and mode in ("100644", "100755"), "unsupported source entry")
        require(name not in rows and not Path(name).is_absolute()
                and all(part not in ("", ".", "..") for part in name.split("/")), "unsafe source path")
        raw, info = ordinary(SOURCE / name)
        require(stat.S_IMODE(info.st_mode) == (0o755 if mode == "100755" else 0o644),
                "source mode differs: " + name)
        require(blob(raw) == expected, "source Git bytes differ: " + name)
        rows[name] = {**pin(raw), "git_blob": expected, "git_mode": mode,
                      "mode": stat.S_IMODE(info.st_mode), "nlink": info.st_nlink,
                      "physical": [getattr(info, key) for key in ("st_dev", "st_ino", "st_mode",
                          "st_uid", "st_gid", "st_nlink", "st_size", "st_mtime_ns", "st_ctime_ns")]}
        total += len(raw)
    require(len(rows) == INPUT["source_count"] and total == INPUT["source_bytes"],
            "whole source count/size differs")
    require(git(SOURCE, "status", "--porcelain=v1") == b"", "source is dirty")
    require(git(SOURCE, "ls-files", "--others", "-z") == b"", "unknown or ignored source files")
    raw = canonical(rows)
    compressed = gzip.compress(raw, mtime=0)
    (EVIDENCE / (label + ".json.gz")).write_bytes(compressed)
    (EVIDENCE / (label + ".commit")).write_bytes(commit_raw)
    return {"files": len(rows), "source_bytes": total, "map": pin(raw),
            "map_gzip": pin(compressed), "head": INPUT["head"], "tree": INPUT["tree"],
            "tree_listing": pin(tree_listing), "index": pin(git(SOURCE, "ls-files", "--stage", "-z")),
            "commit": pin(commit_raw),
            "shallow_checkout": git(SOURCE, "rev-parse", "--is-shallow-repository").decode().strip()}


def runner_snapshot(label):
    require(re.fullmatch(r"[0-9a-f]{64}", args.observer_sha256) is not None,
            "a complete external observer SHA256 is required")
    rows = {}
    for name in RUNNER_FILES:
        raw, info = ordinary(AUDIT / name)
        require(hashlib.sha256(raw).hexdigest() == args.observer_sha256,
                "local observer differs from the externally frozen source")
        rows[name] = {**pin(raw), "git_blob": blob(raw),
                      "mode": stat.S_IMODE(info.st_mode),
                      "physical": [getattr(info, key) for key in ("st_dev", "st_ino", "st_mode",
                          "st_uid", "st_gid", "st_nlink", "st_size", "st_mtime_ns", "st_ctime_ns")]}
        if label == "RUNNER_BEFORE":
            target = EVIDENCE / "runner" / name
            target.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
            target.write_bytes(raw)
    value = {"profile": "local-data-only", "files": rows,
             "expected_observer_sha256": args.observer_sha256,
             "executed_python_code_attested": False}
    (EVIDENCE / (label + ".json")).write_bytes(canonical(value))
    return value


try:
    require(sys.platform == "linux" and sys.version_info[:2] == (3, 12),
            "this source observation requires the declared Linux CPython 3.12 local interpreter")
    require(os.environ.get("GITHUB_ACTIONS") != "true", "this is the distinct local data profile")
    require(not any(key.startswith("HEPTA_HIA_") for key in os.environ),
            "ambient HIA/native selections must be absent")
    os.environ.pop("PYTHONPATH", None)
    os.environ.pop("PYTHONHOME", None)
    require(not SOURCE.is_relative_to(AUDIT) and not AUDIT.is_relative_to(SOURCE)
            and not EVIDENCE.is_relative_to(SOURCE) and not TMP.is_relative_to(SOURCE)
            and not EVIDENCE.is_relative_to(AUDIT) and not TMP.is_relative_to(AUDIT),
            "runner, product and writable evidence must be separate")
    require(Path(__file__).absolute() == AUDIT / "observe_local.py",
            "observer was not loaded from its private frozen directory")
    available = sorted(os.sched_getaffinity(0))
    require(bool(available), "runner has no allowed CPU")
    selected_cpu = available[0]
    os.sched_setaffinity(0, {selected_cpu})
    require(os.sched_getaffinity(0) == {selected_cpu}, "actual single-CPU affinity was not applied")
    original_nice = os.getpriority(os.PRIO_PROCESS, 0)
    if original_nice < 10:
        os.nice(10 - original_nice)
    report["environment"] = {
        "provider": "local executor",
        "profile": "distinct local source/data control observation",
        "source_transport": "normal empty repository and TLS-verified depth-one fixed-commit fetch",
        "runner_os": os.environ.get("RUNNER_OS"),
        "runner_arch": os.environ.get("RUNNER_ARCH"),
        "image_os": os.environ.get("ImageOS"),
        "image_version": os.environ.get("ImageVersion"),
        "run_id": os.environ.get("GITHUB_RUN_ID"),
        "run_attempt": os.environ.get("GITHUB_RUN_ATTEMPT"),
        "repository": os.environ.get("GITHUB_REPOSITORY"),
        "trigger_head": os.environ.get("GITHUB_SHA"),
        "python": sys.version,
        "executable": sys.executable,
        "platform": platform.platform(),
        "cpu_affinity_before": available,
        "cpu_affinity_actual": sorted(os.sched_getaffinity(0)),
        "selected_cpu": selected_cpu,
        "logical_cpus": os.cpu_count(),
        "nice_before": original_nice,
        "nice_actual": os.getpriority(os.PRIO_PROCESS, 0),
        "cpu_quota_changed": False,
        "new_memory_limit": None,
        "dependencies": sorted(
            ({"name": item.metadata["Name"], "version": item.version}
             for item in importlib.metadata.distributions()),
            key=lambda item: (item["name"].lower(), item["version"])),
    }
    # Actual host distribution versions are retained above; no CI environment is claimed.
    runner_before = runner_snapshot("RUNNER_BEFORE")
    report["runner_before"] = runner_before
    own_raw = ordinary(AUDIT / "observe_local.py")[0]
    start = own_raw.index(b'\n    argv = [sys.executable, "-B", "tools/run_hia_unittest_gate.py", *INPUT["test_selectors"]]') + 1
    end_marker = b'    report["passed"] = True\n'
    end = own_raw.index(end_marker, start) + len(end_marker)
    require(pin(own_raw[start:end]) == TEST_OWNER_PIN, "original test owner with only explicit selector expansion changed")
    report["original_test_owner"] = TEST_OWNER_PIN
    before = snapshot("SOURCE_BEFORE")
    report["source_before"] = before
    test_source = ordinary(SOURCE / "tests/test_hia_current_core_component_inputs.py")[0]
    module = ast.parse(test_source)
    classes = [node for node in module.body if isinstance(node, ast.ClassDef)]
    require([node.name for node in classes] == EXPECTED_CLASSES,
            "the complete data-control class inventory differs")
    names = [node.name for item in classes for node in item.body
             if isinstance(node, ast.FunctionDef) and node.name.startswith("test_")]
    require(names == EXPECTED_METHODS and len(set(names)) == 8,
            "the complete eight data-control methods differ")
    report["test_methods"] = names
    report["all_test_selectors"] = INPUT["test_selectors"]
    report["qualification_scope"] = "eight custody data controls with explicit builder/process doubles"
    report["native_authority_or_cold_qualification_granted"] = False
    save()
    argv = [sys.executable, "-B", "tools/run_hia_unittest_gate.py", *INPUT["test_selectors"]]
    report["command"] = argv
    begin = time.monotonic()
    with (EVIDENCE / "stdout.bin").open("xb") as stdout, (EVIDENCE / "stderr.bin").open("xb") as stderr:
        child = subprocess.Popen(argv, cwd=SOURCE, stdin=subprocess.DEVNULL, stdout=stdout, stderr=stderr,
                                 start_new_session=True, env=dict(os.environ, TMPDIR=str(TMP), PYTHONDONTWRITEBYTECODE="1"))
        timed_out = False
        try:
            rc = child.wait(timeout=INPUT["inner_seconds"])
        except subprocess.TimeoutExpired:
            timed_out = True
            os.killpg(child.pid, signal.SIGTERM)
            try:
                rc = child.wait(timeout=INPUT["cleanup_seconds"])
            except subprocess.TimeoutExpired:
                os.killpg(child.pid, signal.SIGKILL)
                rc = child.wait(timeout=INPUT["cleanup_seconds"])
    try:
        os.killpg(child.pid, 0)
    except ProcessLookupError:
        group_terminal = True
    else:
        group_terminal = False
    try:
        waitpid = os.waitpid(-1, os.WNOHANG)
        echild = False
    except ChildProcessError:
        waitpid = None
        echild = True
    stdout_raw = (EVIDENCE / "stdout.bin").read_bytes()
    stderr_raw = (EVIDENCE / "stderr.bin").read_bytes()
    ran = re.findall(rb"Ran (\d+) tests? in", stderr_raw)
    skipped = re.findall(rb"skipped=(\d+)", stderr_raw)
    skipped_count = int(skipped[-1]) if skipped else 0
    report["test"] = {"returncode": rc, "timeout": timed_out, "seconds": time.monotonic() - begin,
                      "stdout": pin(stdout_raw), "stderr": pin(stderr_raw), "group_terminal": group_terminal,
                      "echild": echild, "waitpid": waitpid, "tests": int(ran[-1]) if ran else None,
                      "skipped": skipped_count}
    require(rc == 0 and not timed_out and group_terminal and echild and ran
            and int(ran[-1]) == INPUT["expected_tests"] and skipped_count == 0,
            "complete current NDU profile source-control gate failed")
    report["passed"] = True

except BaseException as error:
    report.update(passed=False, error=type(error).__name__ + ": " + str(error),
                  traceback=traceback.format_exc())
finally:
    if before is not None:
        try:
            report["source_after"] = snapshot("SOURCE_AFTER")
            report["source_unchanged"] = before == report["source_after"]
            require(report["source_unchanged"], "complete source changed")
        except BaseException as error:
            report.update(passed=False, after_error=type(error).__name__ + ": " + str(error))
    if runner_before is not None:
        try:
            report["runner_after"] = runner_snapshot("RUNNER_AFTER")
            report["runner_unchanged"] = runner_before == report["runner_after"]
            require(report["runner_unchanged"], "complete runner changed")
        except BaseException as error:
            report.update(passed=False, runner_after_error=type(error).__name__ + ": " + str(error))
    save()
print(json.dumps(report, sort_keys=True))
raise SystemExit(0 if report["passed"] else 1)
