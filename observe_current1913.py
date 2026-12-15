"""Observe one complete current1913 source gate on an independent fixed GitHub checkout.

The audit branch is only a runner. Product bytes always belong to the fixed current1913 source commit.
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
    "head": "9029e1172bee41697bb856a20b7b763e3b18bd82",
    "tree": "b0e9e921387c6ee612286a8bc518955ce2d656e0",
    "source_count": 11244,
    "source_bytes": 704615744,
    "expected_tests": 28,
    "inner_seconds": 180,
    "cleanup_seconds": 3,
    "test_selector": "tests.test_hia_current_composition_ordinary_profile",
    "native_authority_sha256": "0e59205db3c29c552a864f2bc171876eb2fe572facb01a803c74d2f594732924",
}
RUNNER_BRANCH = "audit/hia-current1913-bound-source-actions-38b4-v5"
RUNNER_FILES = (".github/workflows/hia-current1913-source.yml", "observe_current1913.py")
TEST_OWNER_PIN = {"bytes": 2142, "sha256": "2db0eb85d2be8d70b2d601287e4e9161c32ae85381a2f8417a6d36d9c24b4437"}
EXPECTED_CLASSES = ["CurrentCompositionOrdinaryProfileSourceTests","CurrentCompositionOrdinaryBindingSourceTests"]
EXPECTED_METHODS = [
    "test_complete_fixed_declaration_keeps_all_obligations_unbound",
    "test_ordinary_entry_refuses_both_write_modes_and_preserves_registered_bytes",
    "test_component_entry_refuses_without_reading_supplier_or_creating_output",
    "test_unknown_and_cross_profile_values_refuse_before_capture",
    "test_single_binding_or_qualification_bit_cannot_enable_execution",
    "test_changed_shape_counts_budget_and_duplicate_keys_refuse",
    "test_fixed_physical_capture_rejects_links_and_oversized_inputs",
    "test_postflight_runs_and_preserves_the_original_unbound_error",
    "test_complete_previous_entrypoint_bytes_and_functions_restore",
    "test_real_public_clis_select_the_unbound_profile_without_output",
    "test_three_registered_sources_and_explicit_public_cli_choices",
    "test_fixed_registry_cannot_be_replaced_in_loaded_namespace",
    "test_complete_relations_replay_and_reject_other_preimages",
    "test_duplicate_json_nonfinite_and_boolean_byte_sizes_refuse",
    "test_capture_checks_same_bytes_inode_replacement_and_links",
    "test_named_comparison_never_replaces_physical_callback",
    "test_private_complete_classes_preserve_super_defaults_and_original_namespace",
    "test_complete_program_selection_requires_unique_preimage_and_full_inverse",
    "test_all_complete_retained_programs_and_selections_replay_inversely",
    "test_full_supplier_bodies_are_reused_without_dropping_predicates",
    "test_original_sixty_phase_topology_and_cleanup_remain_required",
    "test_current_provenance_rejects_old_domain_and_broader_claims",
    "test_complete_binding_data_schema_is_implemented_without_granting_execution",
    "test_loaded_factory_defaults_constants_and_full_code_are_checked",
    "test_complete_frozen_comparison_projects_changed_extra_inputs_before_original_reader",
    "test_exported_private_views_keep_complete_identity_and_binding_domain",
    "test_one_engine_runtime_values_remain_permitted_through_complete_view_aliases",
    "test_actual_normal_report_binds_binary_manifest_separately_from_json"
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
    "schema": "hepta.audit.current1913-bound-actions-source-controls.v1",
    "passed": False,
    "source_head": INPUT["head"],
    "source_tree": INPUT["tree"],
    "source_count": INPUT["source_count"],
    "source_bytes": INPUT["source_bytes"],
    "expected_tests": 28,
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
    start = own_raw.index(b'\n    argv = [sys.executable, "-B", "tools/run_hia_unittest_gate.py", INPUT["test_selector"]]') + 1
    end_marker = b'    report["passed"] = True\n'
    end = own_raw.index(end_marker, start) + len(end_marker)
    require(pin(own_raw[start:end]) == TEST_OWNER_PIN, "original complete 2142-byte test owner changed")
    report["original_test_owner"] = TEST_OWNER_PIN
    before = snapshot("SOURCE_BEFORE")
    report["source_before"] = before
    authority = ordinary(SOURCE / "docs/HIA_NATIVE_SOURCE_AUTHORITY.json")[0]
    authority_value = json.loads(authority)
    require(hashlib.sha256(authority).hexdigest() == INPUT["native_authority_sha256"]
            and len(authority_value["paths"]) == 1913, "actual native authority differs")
    report["native_authority"] = {**pin(authority), "files": 1913, "changed": False}
    (EVIDENCE / "HIA_NATIVE_SOURCE_AUTHORITY.json").write_bytes(authority)
    test_source = ordinary(SOURCE / "tests/test_hia_current_composition_ordinary_profile.py")[0]
    module = ast.parse(test_source)
    classes = [node for node in module.body if isinstance(node, ast.ClassDef)]
    require([node.name for node in classes] == EXPECTED_CLASSES,
            "the complete original and new test classes differ")
    names = [node.name for item in classes for node in item.body
             if isinstance(node, ast.FunctionDef) and node.name.startswith("test_")]
    require(names == EXPECTED_METHODS and len(set(names)) == 28,
            "current1913 complete method inventory differs")
    report["test_methods"] = names
    save()
    argv = [sys.executable, "-B", "tools/run_hia_unittest_gate.py", INPUT["test_selector"]]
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
