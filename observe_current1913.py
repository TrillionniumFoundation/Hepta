"""Observe the complete narrow-journal source gate on an independent fixed GitHub checkout.

The audit branch is only a runner. Product bytes always belong to the fixed authority-and-entry composition source commit.
This does not execute or qualify a native constructor, cold build or delivery.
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
    "head": "1900c0382b5bd5a4fd4dc6d39f94f0c3a46b17b0",
    "tree": "d505ded60ec6f80c10c2bd14a02e9a897db3c640",
    "source_count": 11353,
    "source_bytes": 722521819,
    "expected_tests": 72,
    "inner_seconds": 180,
    "cleanup_seconds": 3,
    "test_selectors": [
        "tests.test_hia_cold_small_records",
        "tests.test_hia_cold_lz_dictionary",
        "tests.test_hia_cold_journal_raw_bypass",
        "tests.test_hia_cold_codec_word_reductions",
        "tests.test_hia_cold_driver_frame",
        "tests.test_hia_cold_codec_loops",
        "tests.test_hia_cold_bulk_word.ColdBulkWordScopeTests.test_driver_only_put_changes_and_original_partial_trap_order_remains",
        "tests.test_hia_current_composition_ndu_profile",
        "tests.test_hia_release_build_entry_parent",
        "tests.test_hia_current_base_ndu_profile",
        "tests.test_hia_reference_word_current_cold_profile"
    ],
    "native_authority_sha256": "e7f397672b56dd9a0cd5db61bad16b79954520a19ea658db20f4fdf3e77c4a38"
}
NATIVE_AUTHORITY_COUNT = 1914
NATIVE_INPUT_COUNT = 1913
# Complete actual contract bytes and its exact changed native inputs are bound at freeze.
PENDING_NATIVE_CONTRACT_PIN = {'bytes': 376191, 'sha256': 'db5346b93d0488e4ea61c91067e2eaa262573b65688cc9331a815586bfa11f92'}
EXPECTED_CHANGED_NATIVE_INPUTS = []
RUNNER_BRANCH = "audit/hia-current-base-final-source-controls-38b4-v1"
RUNNER_FILES = (".github/workflows/hia-current1913-source.yml", "observe_current1913.py")
TEST_OWNER_PIN = {"bytes":2144,"sha256":"676e0ff104eb97552f33198c9104b476e90ff521576f469bf13093f1fa57881e"}
EXPECTED_CLASSES = ["ColdSmallRecordAuthorTests"]
EXPECTED_METHODS = [
    "test_default_author_selects_exact_reviewed_hia_and_complete_inverse",
    "test_earlier_author_profiles_are_retained_without_coalescing",
    "test_new_option_is_boolean_and_explicit_true_matches_default",
    "test_short_argument_records_keep_complete_bytes_and_next_state",
    "test_payload_word_and_empty_records_retain_original_codec_boundaries"
]

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--source", required=True, type=Path)
parser.add_argument("--audit-root", required=True, type=Path)
parser.add_argument("--evidence", required=True, type=Path)
args = parser.parse_args()
SOURCE = args.source.absolute()
AUDIT = args.audit_root.absolute()
EVIDENCE = args.evidence.absolute()
TMP = EVIDENCE.parent / "tmp"
if any(value is None for value in (INPUT["head"], INPUT["tree"], INPUT["source_count"],
        INPUT["source_bytes"], INPUT["expected_tests"], INPUT["native_authority_sha256"],
        NATIVE_AUTHORITY_COUNT, NATIVE_INPUT_COUNT,
        PENDING_NATIVE_CONTRACT_PIN, EXPECTED_CHANGED_NATIVE_INPUTS)):
    raise ValueError("final source-control identity, complete method count and exact contract relation are unbound")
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
    "schema": "hepta.audit.current1913-authority-entry-actions-source-controls.v1",
    "passed": False,
    "source_head": INPUT["head"],
    "source_tree": INPUT["tree"],
    "source_count": INPUT["source_count"],
    "source_bytes": INPUT["source_bytes"],
    "expected_tests": INPUT["expected_tests"],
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
    head = git(AUDIT, "rev-parse", "HEAD").decode().strip()
    require(re.fullmatch(r"[0-9a-f]{40}", head) is not None
            and head == os.environ.get("GITHUB_SHA"), "runner HEAD differs from the triggering commit")
    commit = git(AUDIT, "cat-file", "commit", head)
    require(blob(commit, "commit") == head, "runner commit bytes differ")
    rows = {}
    for entry in git(AUDIT, "ls-tree", "-r", "-z", "--full-tree", "HEAD").split(b"\0"):
        if not entry:
            continue
        metadata, path = entry.split(b"\t", 1)
        mode, kind, expected = metadata.decode().split()
        name = path.decode()
        require(name in RUNNER_FILES and mode == "100644" and kind == "blob",
                "runner tree has an extra workflow or source file")
        raw, info = ordinary(AUDIT / name)
        require(stat.S_IMODE(info.st_mode) == 0o644 and blob(raw) == expected,
                "runner file mode or complete Git bytes differ")
        rows[name] = {**pin(raw), "git_blob": expected, "git_mode": mode}
        if label == "RUNNER_BEFORE":
            target = EVIDENCE / "runner" / name
            target.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
            target.write_bytes(raw)
    require(set(rows) == set(RUNNER_FILES), "runner tree is not the exact two-file runner")
    require(git(AUDIT, "status", "--porcelain=v1") == b""
            and git(AUDIT, "ls-files", "--others", "-z") == b"", "runner checkout is dirty")
    value = {"head": head, "tree": git(AUDIT, "rev-parse", "HEAD^{tree}").decode().strip(),
             "commit": pin(commit), "files": rows,
             "index": pin(git(AUDIT, "ls-files", "--stage", "-z"))}
    (EVIDENCE / (label + ".json")).write_bytes(canonical(value))
    return value


try:
    require(sys.platform == "linux" and sys.version_info[:2] == (3, 12),
            "this source observation requires the declared Linux CPython 3.12 runner")
    require(os.environ.get("GITHUB_ACTIONS") == "true"
            and os.environ.get("GITHUB_EVENT_NAME") == "push"
            and os.environ.get("GITHUB_REF") == "refs/heads/" + RUNNER_BRANCH
            and os.environ.get("GITHUB_RUN_ATTEMPT") == "1",
            "not the first push attempt on the dedicated runner branch")
    require(not SOURCE.is_relative_to(AUDIT) and not AUDIT.is_relative_to(SOURCE)
            and not EVIDENCE.is_relative_to(SOURCE) and not TMP.is_relative_to(SOURCE)
            and not EVIDENCE.is_relative_to(AUDIT) and not TMP.is_relative_to(AUDIT),
            "runner, product and writable evidence must be separate")
    require(Path(__file__).absolute() == AUDIT / "observe_current1913.py",
            "observer was not loaded from the runner checkout")
    available = sorted(os.sched_getaffinity(0))
    require(bool(available), "runner has no allowed CPU")
    selected_cpu = available[0]
    os.sched_setaffinity(0, {selected_cpu})
    require(os.sched_getaffinity(0) == {selected_cpu}, "actual single-CPU affinity was not applied")
    original_nice = os.getpriority(os.PRIO_PROCESS, 0)
    if original_nice < 10:
        os.nice(10 - original_nice)
    report["environment"] = {
        "provider": "GitHub Actions",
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
    for name, version in (("jsonschema", "4.26.0"), ("setuptools", "78.1.1"),
                          ("z3-solver", "4.15.4.0")):
        require(importlib.metadata.version(name) == version, "declared dependency version differs: " + name)
    runner_before = runner_snapshot("RUNNER_BEFORE")
    report["runner_before"] = runner_before
    own_raw = ordinary(AUDIT / "observe_current1913.py")[0]
    start = own_raw.index(b'\n    argv = [sys.executable, "-B", "tools/run_hia_unittest_gate.py", *INPUT["test_selectors"]]') + 1
    end_marker = b'    report["passed"] = True\n'
    end = own_raw.index(end_marker, start) + len(end_marker)
    require(pin(own_raw[start:end]) == TEST_OWNER_PIN, "original test owner with only explicit selector expansion changed")
    report["original_test_owner"] = TEST_OWNER_PIN
    before = snapshot("SOURCE_BEFORE")
    report["source_before"] = before
    authority = ordinary(SOURCE / "docs/HIA_NATIVE_SOURCE_AUTHORITY.json")[0]
    authority_value = json.loads(authority)
    require(hashlib.sha256(authority).hexdigest() == INPUT["native_authority_sha256"]
            and len(authority_value["paths"]) == NATIVE_AUTHORITY_COUNT, "actual native authority differs")
    report["native_authority"] = {**pin(authority), "files": NATIVE_AUTHORITY_COUNT, "changed": False}
    (EVIDENCE / "HIA_NATIVE_SOURCE_AUTHORITY.json").write_bytes(authority)
    test_source = ordinary(SOURCE / "tests/test_hia_cold_small_records.py")[0]
    module = ast.parse(test_source)
    classes = [node for node in module.body if isinstance(node, ast.ClassDef)]
    require([node.name for node in classes] == EXPECTED_CLASSES,
            "the complete original and new test classes differ")
    names = [node.name for item in classes for node in item.body
             if isinstance(node, ast.FunctionDef) and node.name.startswith("test_")]
    require(names == EXPECTED_METHODS and len(set(names)) == 5,
            "current1913 complete method inventory differs")
    report["test_methods"] = names
    report["all_test_selectors"] = INPUT["test_selectors"]
    # The current native contract producer has not executed for these new inputs.
    contract_path = "docs/HIA_SELFHOST_CORE_SUPPORT.json"
    contract_raw = ordinary(SOURCE / contract_path)[0]
    require(pin(contract_raw) == PENDING_NATIVE_CONTRACT_PIN,
            "the retained pending native contract was replaced")
    contract = json.loads(contract_raw)
    native_files = contract["source_identity"]["files"]
    require(type(native_files) is dict and len(native_files) == NATIVE_INPUT_COUNT
            and set(native_files) == set(authority_value["paths"]) - {contract_path},
            "the fixed current native contract input domain differs")
    captured = json.loads(gzip.decompress((EVIDENCE / "SOURCE_BEFORE.json.gz").read_bytes()))
    changed_inputs = sorted(name for name, digest in native_files.items()
                            if captured[name]["sha256"] != digest)
    require(changed_inputs == EXPECTED_CHANGED_NATIVE_INPUTS,
            "unexpected unproduced native contract input")
    report["pending_native_contract"] = {
        "old_contract": pin(contract_raw), "source_inputs": NATIVE_INPUT_COUNT,
        "changed_actual_inputs": changed_inputs, "actual_native_producer_executed": False,
        "new_preseed_required": True, "normal_native_prepare_required": True,
        "source_gate_grants_native_construction": False,
    }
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
