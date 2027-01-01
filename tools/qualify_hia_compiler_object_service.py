"""Consume one actual issued complete compiler under an explicit local operator.

This CLI selects the completed original M0 or explicitly selected M3 JSON/Core
Worker qualification. Each selection retains its own original producer identity.
It does not build an installation, emit a substitute object, register an MCP
tool, enable evaluate/adopt, or claim a fully self-hosted Worker. Private output
contains original references and paths; publish a separately reviewed summary.
"""
from __future__ import annotations
import argparse
from copy import deepcopy
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ""):
    sys.path.insert(0, str(ROOT))

from hepta import hia_module_compiler_v9_producer as module
from hepta.hia_agent_store import wire
from hepta.hia_compiler_object_service import (
    PROFILE, EXPORTS, compiler_object_service_scope, digest, require, _json,
)
from hepta.hia_program_selfhost import _OutputDirectory, _read

SCHEMA = "hepta.audit.fixed-current-compiler-object-service-qualification.v1"
ISSUER_SCHEMA = "hepta.audit.current-v9-module-installed-worker-local.v1"
ISSUER_STATUS = "ACTUAL_INSTALLED_CURRENT_V9_MODULE_WORKER_TOOL_PATH_PASS"
ISSUER_SCRIPT = "experiments/hia_compiler_modules_v9_worker/run_worker_qualification.py"
M0_ISSUER_PROFILE = module.WORKER_PROFILE
M3_JSON_ISSUER_PROFILE = "module-built-classic-v9-generational-native-json-core-object-development-v1"
ISSUER_PROFILES = (M0_ISSUER_PROFILE, M3_JSON_ISSUER_PROFILE)


def issuer_contract(issuer_profile):
    """Select one complete original issuer without reinterpreting its report."""
    require(type(issuer_profile) is str and issuer_profile in ISSUER_PROFILES,
            "an explicit supported original issuer profile is required")
    if issuer_profile == M0_ISSUER_PROFILE:
        return ISSUER_SCHEMA, ISSUER_STATUS
    return ("hepta.audit.current-v9-generation-native-json-core-installed-worker-local.v1",
            "ACTUAL_INSTALLED_CURRENT_V9_GENERATION_NATIVE_JSON_CORE_WORKER_TOOL_PATH_PASS")


def issuer_scope(issuer_profile, manifest, manifest_sha256):
    issuer_contract(issuer_profile)
    if issuer_profile == M0_ISSUER_PROFILE:
        return module.module_compiler_v9_scope(manifest, manifest_sha256)
    from hepta import hia_module_compiler_v9_generation_json_producer as policy
    require(policy.WORKER_PROFILE == issuer_profile, "selected producer profile changed")
    return policy.module_compiler_v9_generation_json_scope(manifest, manifest_sha256)


def check_issuer_binding(producer, report, expected_commit, issuer_profile):
    """Rebind the selected live producer to every original outer installation."""
    issuer_contract(issuer_profile)
    if issuer_profile == M0_ISSUER_PROFILE:
        require(producer.module_selection.proof["head"] == expected_commit,
                "actual M0 installation belongs to a different source commit")
        return
    require(producer.module_selection.checkout["head"] == expected_commit,
            "actual M3 installation belongs to a different source commit")
    identities = (
        ("generation_installation", producer.module_selection.identity()),
        ("native_core_installation", producer.composition.identity()),
        ("native_json_installation", producer.json_composition.identity()),
    )
    require(all(type(report.get(key)) is dict and wire(report[key]) == wire(value)
                for key, value in identities),
            "original M3, Core or JSON installation identity changed")

QUALIFIED_SOURCE_FILES = (
    "hepta/hia_compiler_object_service.py",
    "tools/hia_compiler_object_child.py",
    "tools/qualify_hia_compiler_object_service.py",
    "tests/test_hia_compiler_object_service.py",
    "tests/test_hia_compiler_object_service_qualification.py",
    "tests/test_hia_compiler_object_service_m3_qualification.py",
)


def physical(value):
    return (value.st_dev, value.st_ino, value.st_size, value.st_mtime_ns,
            value.st_ctime_ns, value.st_mode)


def _git(*arguments):
    return subprocess.check_output(
        ["git", "--no-replace-objects", *map(str, arguments)], cwd=ROOT)


def source_snapshot(expected_commit):
    """Bind all raw Git bytes/modes and stable physical identities, not a subset."""
    from tools.hia_core_source_identity import _source_state, _digest_file
    require(Path(_git("rev-parse", "--show-toplevel").decode().strip()).resolve() == ROOT,
            "qualification requires its own source checkout")
    git_directory = Path(_git("rev-parse", "--absolute-git-dir").decode().strip())
    common = Path(_git("rev-parse", "--git-common-dir").decode().strip())
    common = (ROOT / common).resolve() if not common.is_absolute() else common.resolve()
    for directory in {git_directory, common}:
        require(not (directory / "objects/info/alternates").exists(),
                "object alternates are not permitted")
        require(not any((directory / "objects/pack").glob("*.promisor")),
                "promisor objects are not permitted")
    config = _git("config", "--local", "--list", "-z").decode()
    require(not re.search(
        r"(?:^|\x00)(?:extensions\.partialclone|remote\.[^\n]+\.(?:promisor|partialclonefilter))\n",
        config, re.I), "a complete non-promisor checkout is required")
    state = _source_state()
    require(state["head"] == expected_commit and not state["status"],
            "exact clean source commit required")
    rows, total = [], 0
    for name, expected_sha256 in sorted(state["files"].items()):
        path = ROOT / name
        before = path.lstat()
        actual = _digest_file(path)
        after = path.lstat()
        require(physical(before) == physical(after) and actual == expected_sha256,
                "source changed between raw Git identity and physical capture")
        rows.append((name, actual, physical(after)))
        total += after.st_size
    require(_git("rev-parse", "HEAD").decode().strip() == expected_commit
            and not _git("status", "--porcelain", "--untracked-files=all"),
            "source changed during complete physical capture")
    require(all(name in state["files"] for name in QUALIFIED_SOURCE_FILES),
            "all compiler service and qualification files must be committed")
    return {"head": expected_commit, "tree": state["tree"],
            "tracked_files": len(rows), "tracked_bytes": total,
            "tracked_content_sha256": digest(wire(state["files"])),
            "physical_and_bytes_sha256": digest(wire(rows)),
            "qualified_sources": {name: state["files"][name] for name in QUALIFIED_SOURCE_FILES}}


def pairs(items):
    result = {}
    for key, value in items:
        require(key not in result, "duplicate issuer record field")
        result[key] = value
    return result


def extract_issuer(report, manifest_pin, *, issuer_profile=M0_ISSUER_PROFILE):
    """Read original returned references, never synthesize an artifact receipt."""
    issuer_schema, issuer_status = issuer_contract(issuer_profile)
    require(type(report) is dict and report.get("schema") == issuer_schema
            and report.get("status") == issuer_status
            and report.get("manifest_sha256") == manifest_pin
            and type(report.get("checks")) is dict and report["checks"]
            and all(value is True for value in report["checks"].values()),
            "completed selected original Worker qualification and exact manifest pin required")
    scope = report.get("scope", {})
    expected_scope = {"actual_installed_worker": True, "rust_mcp_exercised": False,
        "ssh_exercised": False, "generated_object_invocations": 0,
        "full_cold_qualification_passed": False, "default_selected": False,
        "object_only": True, "copied_state_restores_physical_custody": False,
        "local_worker_owner_seconds": 45, "frozen_context_total_wall_ms": 600000,
        "frozen_context_native_wall_ms": 10000,
        "native_compiler_uses_remaining_context_deadline": True, "cleanup_seconds": 3}
    require(all(type(scope.get(key)) is type(value) and scope[key] == value
                for key, value in expected_scope.items()),
            "original object-only Worker limits or scope differ")
    profile = report.get("local_observer_profile", {})
    require(profile.get("schema") == "hepta.audit.local-owned-module-worker-profile.v1"
            and profile.get("profile") == issuer_profile
            and profile.get("module_manifest_sha256") == manifest_pin
            and wire(profile.get("installation")) == wire(report.get("installation")),
            "original issuer profile or installation differs")
    complete = report.get("complete_compiler", {})
    required = {"source_sha256": module.SOURCE_SHA, "functions": 126, "blocks": 1520,
        "operations": 8057, "all_original_function_bodies_retained": True,
        "explicit_exports_added_to_positive_input": False,
        "complete_compiler_object_emitted": True, "fresh_worker_request_replay_equal": True,
        "context_workload_only": True, "context_helper": "f66", "native_target_executions": 0,
        "full_compiler_execution_claimed": False, "compiler_entry_f0_exported": False}
    require(all(type(complete.get(key)) is type(value) and complete[key] == value
                for key, value in required.items())
            and complete.get("implicit_scalar_exports") == list(EXPORTS),
            "original complete compiler subject or no-execution observation differs")
    refusal = complete.get("borrowed_export_refusal", {})
    require(refusal.get("status") == "rejected"
            and refusal.get("error", {}).get("code") == "E_HIA_TYPE"
            and refusal["error"].get("phase") == "core_verification"
            and refusal["error"].get("message") == "E_HIA_TYPE: public exports cannot carry resource descriptors",
            "the original borrowed-f0 refusal must remain present")
    emitted, candidate = complete.get("emission"), complete.get("candidate")
    require(type(emitted) is dict and type(candidate) is dict
            and emitted.get("candidate") == candidate
            and candidate.get("sha256") == complete.get("canonical_core_sha256")
            and emitted.get("native_artifact", {}).get("sha256") == complete.get("object_sha256"),
            "original emitted object does not match the complete compiler subject")
    records, workers = report.get("tool_calls"), report.get("worker_calls")
    # The original harness has one discovery Worker and one direct injected-
    # administrator-field refusal outside ToolClient.records. Do not infer
    # worker indices from tool indices.
    require(type(records) is list and type(workers) is list and len(workers) == len(records) + 2
            and workers[0].get("name") == "installation-manifest",
            "original tool/Worker observation denominator differs")
    matches = [(index, row) for index, row in enumerate(records)
               if row.get("tool") == "hia_emit"
               and row.get("arguments", {}).get("candidate") == candidate
               and row.get("response", {}).get("status") == "completed"
               and wire(row["response"].get("result")) == wire(emitted)]
    require(len(matches) == 2
            and wire(matches[0][1]["arguments"]) == wire(matches[1][1]["arguments"])
            and wire(matches[0][1]["response"]) == wire(matches[1][1]["response"]),
            "two original equal emission/replay observations required")
    arguments = matches[0][1]["arguments"]
    require(arguments.get("output_kind") == "object"
            and arguments.get("codegen", {}).get("kind") == "canonical"
            and "context" in arguments, "original canonical object emission required")
    body = {"schema": "hia-agent-worker-request-v1", "tool": "hia_emit",
        "arguments": arguments, "profile_sha256": digest(wire(profile)),
        "catalog_sha256": report["installation"]["catalog_sha256"]}
    original_request = {**body, "request_sha256": digest(wire(body))}
    stdin_sha = digest(wire(original_request))
    worker_indices = [index for index, row in enumerate(workers)
                      if row.get("name") == "hia_emit" and row.get("stdin_sha256") == stdin_sha]
    require(len(worker_indices) == 2, "both original emission Worker inputs must be retained")
    return {"references": {"context": deepcopy(arguments["context"]), "candidate": deepcopy(candidate),
                "native_artifact": deepcopy(emitted["native_artifact"]),
                "build_receipt": deepcopy(emitted["build_receipt"])},
            "tool_indices": [index for index, _ in matches], "worker_indices": worker_indices,
            "installation": deepcopy(report["installation"]),
            "observer_profile": deepcopy(profile),
            "object_sha256": complete["object_sha256"],
            "canonical_core_sha256": complete["canonical_core_sha256"]}


def check_issuer_owner(owner):
    cleanup = owner.get("cleanup", {})
    require(owner.get("status") == "OWNED_PROCESS_COMPLETED"
            and type(owner.get("returncode")) is int and owner["returncode"] == 0
            and owner.get("exit_observed_before_deadline") is True and owner.get("timed_out") is False
            and type(owner.get("qualification_seconds")) is int and owner["qualification_seconds"] == 45
            and type(owner.get("cleanup_seconds")) is int and owner["cleanup_seconds"] == 3
            and cleanup.get("complete") is True and cleanup.get("observed_echild") is True
            and cleanup.get("leader_reaped") is True and cleanup.get("remaining_direct_children") == []
            and cleanup.get("errors") == [], "original issuer owner or cleanup is incomplete")


def capture_emissions(report, subject, folder, take):
    retained = []
    for index, worker_index in zip(subject["tool_indices"], subject["worker_indices"], strict=True):
        tool = report["tool_calls"][index]
        row = report["worker_calls"][worker_index]
        require(row.get("name") == "hia_emit" and row.get("directory") == "worker-%03d" % worker_index,
                "original emission belongs to another Worker observation")
        where = folder / row["directory"]
        owner_raw = take(where / "owner.json", 1 << 20)
        owner = json.loads(owner_raw, object_pairs_hook=pairs)
        returned = row.get("owner")
        # run_owned validates the persisted receipt, then adds exactly these
        # two return-envelope fields without rewriting owner.json.
        derived = {"supervisor_returncode": 0, "receipt_sha256": digest(owner_raw)}
        require(type(owner) is dict and type(returned) is dict
                and not (set(owner) & set(derived))
                and type(returned.get("supervisor_returncode")) is int
                and returned["supervisor_returncode"] == 0
                and returned.get("receipt_sha256") == derived["receipt_sha256"],
                "original issuer owner return envelope differs")
        require(wire({**owner, **derived}) == wire(returned), "original issuer owner file differs")
        check_issuer_owner(owner)
        request_raw = take(where / "stdin.bin", 8 << 20)
        require(digest(request_raw) == row["stdin_sha256"], "original issuer request bytes differ")
        request = json.loads(request_raw, object_pairs_hook=pairs)
        require(request.get("schema") == "hia-agent-worker-request-v1"
                and request.get("tool") == "hia_emit"
                and wire(request.get("arguments")) == wire(tool["arguments"])
                and request.get("profile_sha256") == digest(wire(subject["observer_profile"]))
                and request.get("catalog_sha256") == subject["installation"]["catalog_sha256"]
                and request.get("request_sha256") == digest(wire({
                    key: value for key, value in request.items() if key != "request_sha256"})),
                "original issuer request envelope differs")
        response_raw = take(where / "stdout.raw", 8 << 20)
        require(digest(response_raw) == row["stdout_sha256"], "original issuer response bytes differ")
        response = json.loads(response_raw, object_pairs_hook=pairs)
        require(response.get("schema") == "hia-agent-worker-report-v1" and response.get("complete") is True
                and all(response.get(key) == request[key] for key in (
                    "tool", "request_sha256", "profile_sha256", "catalog_sha256"))
                and all(response.get(key + "_sha256") == subject["installation"][key + "_sha256"]
                        for key in ("worker", "backend"))
                and wire(response.get("response")) == wire(tool["response"]),
                "original issuer response envelope differs")
        retained.append({"tool_index": index, "worker_directory": row["directory"],
            "request_sha256": digest(request_raw), "response_sha256": digest(response_raw),
            "owner_sha256": digest(owner_raw)})
    return retained


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--expected-commit", required=True)
    parser.add_argument("--operator-profile", required=True, choices=(PROFILE,))
    parser.add_argument("--issuer-profile", choices=ISSUER_PROFILES, default=M0_ISSUER_PROFILE)
    parser.add_argument("--module-manifest", required=True, type=Path)
    parser.add_argument("--module-manifest-sha256", required=True)
    parser.add_argument("--issuer-report", required=True, type=Path)
    parser.add_argument("--issuer-report-sha256", required=True)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args(argv)
    require(sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize,
            "use isolated assertion-enabled Python -I -B")
    require(not any(key.startswith(("HEPTA_", "HIA_")) for key in os.environ),
            "ambient HIA selectors are not an operator selection")
    require(re.fullmatch("[0-9a-f]{40}", args.expected_commit) is not None
            and all(re.fullmatch("[0-9a-f]{64}", value) is not None for value in (
                args.module_manifest_sha256, args.issuer_report_sha256)), "exact source and original pins required")
    for path in (args.module_manifest, args.issuer_report):
        require(path.is_absolute() and path == path.resolve(strict=True) and path.is_file(),
                "canonical existing original input required")
    output = args.output
    require(output.is_absolute() and output.parent.resolve(strict=True) == output.parent
            and ".." not in output.parts and not os.path.lexists(output)
            and not output.is_relative_to(ROOT) and not output.is_relative_to(args.issuer_report.parent)
            and not output.is_relative_to(args.module_manifest.parent),
            "fresh canonical output outside source and original issuer/installation required")
    os.umask(0o077)
    output.mkdir(mode=0o700)
    directory = _OutputDirectory(output)
    record = {"schema": SCHEMA, "status": "HOLD", "expected_commit": args.expected_commit,
        "operator_profile": PROFILE, "issuer_profile": args.issuer_profile,
        "issuer_report_sha256": args.issuer_report_sha256,
        "module_manifest_sha256": args.module_manifest_sha256,
        "new_target_calls_expected": 6, "consumer_result": None,
        "rust_mcp_exercised": False, "ssh_exercised": False,
        "ordinary_execute_or_adopt_enabled": False, "default_worker_changed": False,
        "mapping_observation": "mprotect returned zero plus pre/post bytes; no independent mapping-table audit",
        "source_and_issuer_rechecked": False, "scope_exit_completed": False}
    captures = []
    def take(path, limit):
        captured = _read(path, limit)
        captures.append((captured, limit))
        return captured.raw
    started = time.monotonic_ns()
    try:
        before = source_snapshot(args.expected_commit)
        _json(output / "source-before.json", before)
        report_raw = take(args.issuer_report, 64 << 20)
        require(digest(report_raw) == args.issuer_report_sha256, "original issuer report pin differs")
        require(digest(take(args.module_manifest, 65536)) == args.module_manifest_sha256,
                "original module manifest pin differs")
        report = json.loads(report_raw, object_pairs_hook=pairs)
        require(report.get("harness_sha256") == digest(take(ROOT / ISSUER_SCRIPT, 1 << 20)),
                "original Worker harness is not the current complete source")
        subject = extract_issuer(report, args.module_manifest_sha256, issuer_profile=args.issuer_profile)
        state = args.issuer_report.parent / "agent-state"
        inputs = args.issuer_report.parent / "inputs"
        require(subject["observer_profile"]["state_root"] == str(state)
                and state.is_dir() and state.resolve(strict=True) == state
                and inputs.is_dir() and inputs.resolve(strict=True) == inputs,
                "original issuer state and artifact roots cannot be relocated")
        record["issuer_emissions"] = capture_emissions(report, subject, args.issuer_report.parent, take)
        record["original_subject"] = subject
        _json(output / "start.json", record)
        from hepta.hia_agent_service import HIAAgentService
        with issuer_scope(args.issuer_profile, args.module_manifest, args.module_manifest_sha256) as producer:
            check_issuer_binding(producer, report, args.expected_commit, args.issuer_profile)
            actual = HIAAgentService(state, artifact_roots=(inputs,))
            try:
                require(wire(actual.identities) == wire(subject["installation"]),
                        "original issuer installation identity changed")
                with compiler_object_service_scope(actual, operator_profile=args.operator_profile,
                                                    **subject["references"]) as selected:
                    record["consumer_result"] = selected.run_fixed_chain(output / "chain")
            finally:
                actual.close()
        record["scope_exit_completed"] = True
        after = source_snapshot(args.expected_commit)
        _json(output / "source-after.json", after)
        require(before == after and all(_read(item.path, limit) == item for item, limit in captures),
                "source or original issuer physical custody changed")
        record["source_and_issuer_rechecked"] = True
        require(record["consumer_result"]["status"] == "PASS"
                and record["consumer_result"]["target_call_count"] == 6,
                "complete finite consumer denominator did not pass")
        record["status"] = "FIXED_CURRENT_COMPILER_OBJECT_SERVICE_QUALIFIED"
    except BaseException as error:
        record["error"] = {"type": type(error).__name__, "message": str(error)}
        raise
    finally:
        record["elapsed_ns"] = time.monotonic_ns() - started
        try:
            directory.check()
            _json(directory.anchor / "qualification.json", record)
        finally:
            directory.close()
    print(json.dumps({"status": record["status"], "new_target_calls": 6,
                      "scope_exit_completed": record["scope_exit_completed"]}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
