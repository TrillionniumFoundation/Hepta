"""Run a new frozen commit's source-only SIMD selector CI episode.

This developer control runner does not resume or replace local session 7341.
It interprets checked HIA in the existing Core VM and compares emitted x86
bytes as data. It grants no native execution, package, proof or study authority.
"""
from __future__ import annotations

import argparse
from contextlib import redirect_stdout, redirect_stderr
import ctypes  # Host buffer support is loaded before the target-load prohibition.
import hashlib
import io
import json
import os
from pathlib import Path
import re
import resource
import sys
import time
import traceback
import unittest

ROOT = Path(__file__).resolve().parents[1]
SOURCE_MANIFEST = ROOT / "docs/evidence/hia-native-sse2-selection-20261204/SOURCE-PINS.json"
EXPECTED_TESTS = 26


def pin(path):
    raw = path.read_bytes()
    return {"path": str(path.relative_to(ROOT)), "bytes": len(raw),
            "sha256": hashlib.sha256(raw).hexdigest()}


def source_pins():
    paths = set()
    for directory in ("hepta", "tools", "tests"):
        paths.update((ROOT / directory).rglob("*.py"))
    paths.update((ROOT / "tools").rglob("*.S"))
    paths.update((ROOT / "examples").rglob("*.hepta"))
    paths.add(SOURCE_MANIFEST)
    paths.add(ROOT / ".github/workflows/hia-native-sse2-selection-source.yml")
    return [pin(path) for path in sorted(paths)]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error("a new original CI output directory is required")
    args.output.mkdir(mode=0o700, parents=True)
    resource.setrlimit(resource.RLIMIT_AS, (512 << 20, 512 << 20))
    resource.setrlimit(resource.RLIMIT_CPU, (120, 120))
    sys.path.insert(0, str(ROOT))
    if any(key.startswith("HEPTA_HIA_") and value for key, value in os.environ.items()):
        raise RuntimeError("selected/native HIA environment is outside these pure controls")
    expected = os.environ.get("GITHUB_SHA", "")
    actual = (ROOT / ".git/HEAD").read_text(encoding="ascii").strip()
    if not re.fullmatch("[0-9a-f]{40}", expected) or actual != expected:
        raise RuntimeError("CI must check out the exact detached candidate commit")
    if not os.environ.get("GITHUB_RUN_ID", "").isdigit() or os.environ.get("GITHUB_RUN_ATTEMPT") != "1":
        raise RuntimeError("a distinct original GitHub CI identity is required")

    from hepta.hia_default_native_pin import RELEASE_PIN
    if RELEASE_PIN is not None:
        raise RuntimeError("this source-only control requires the original unselected package state")

    events = []
    def prohibit_target_execution(event, arguments):
        prohibited = {"subprocess.Popen", "os.system", "os.exec", "os.posix_spawn",
                      "os.fork", "os.forkpty", "ctypes.dlopen",
                      "socket.connect", "socket.connect_ex", "socket.getaddrinfo"}
        if event in prohibited:
            events.append({"event": event, "rejected": True})
            raise RuntimeError("source-only CI may not spawn, load a native target, or contact a provider")
    sys.addaudithook(prohibit_target_execution)

    stdout, stderr = io.StringIO(), io.StringIO()
    before, after, calls, imports, exceptions = [], [], [], [], []
    result = None
    start = time.monotonic_ns()
    try:
        before = source_pins()
        by_path = {row["path"]: row for row in before}
        declared = json.loads(SOURCE_MANIFEST.read_text(encoding="utf-8"))
        if declared["base_commit"] != "2a03549ad6e9a6bf616a182b3888d10bdb2e134b":
            raise RuntimeError("selector candidate source baseline differs")
        for row in declared["files"]:
            observed = by_path.get(row["path"])
            expected_pin = {key: row[key] for key in ("path", "bytes", "sha256")}
            if observed != expected_pin:
                raise RuntimeError("candidate source differs: " + row["path"])
        with redirect_stdout(stdout), redirect_stderr(stderr):
            from tests import test_hia_native_simd_selector as controls
            suite = unittest.defaultTestLoader.loadTestsFromModule(controls)
            if suite.countTestCases() != EXPECTED_TESTS:
                raise RuntimeError("registered finite control denominator differs")
            result = unittest.TextTestRunner(stream=stderr, verbosity=2).run(suite)
            calls = list(controls.CALLS)
        for name, module in sorted(sys.modules.items()):
            location = getattr(module, "__file__", None)
            if not location:
                continue
            path = Path(location).resolve()
            if path.is_relative_to(ROOT) and path.suffix == ".py":
                relative = str(path.relative_to(ROOT))
                if relative not in by_path:
                    raise RuntimeError("executing source was outside the captured source inventory: " + relative)
                imports.append({"module": name, **by_path[relative]})
        after = source_pins()
    except BaseException as exc:
        exceptions.append({"type": type(exc).__name__, "message": str(exc),
                           "traceback": traceback.format_exc()})
        if before:
            try:
                after = source_pins()
            except BaseException as read_error:
                exceptions.append({"type": type(read_error).__name__, "message": str(read_error),
                                   "operation": "final source readback"})
    end = time.monotonic_ns()
    passed = bool(result is not None and result.testsRun == EXPECTED_TESTS
                  and result.wasSuccessful() and not result.skipped
                  and before and before == after and not events and not exceptions)
    record = {
        "schema": "hepta.hia.native-simd-selector-ci-controls.v1",
        "episode_kind": "first CI of this frozen candidate commit",
        "scope": "developer Core reference VM and byte comparisons only",
        "github": {key: os.environ.get(key) for key in (
            "GITHUB_SHA", "GITHUB_RUN_ID", "GITHUB_RUN_ATTEMPT", "GITHUB_JOB",
            "GITHUB_REF", "GITHUB_EVENT_NAME", "RUNNER_OS", "RUNNER_ARCH")},
        "actual_detached_head": actual,
        "original_local_session": {"id": 7341, "status": "UNKNOWN",
                                   "resumed": False, "replaced": False},
        "expected_tests": EXPECTED_TESTS,
        "tests": result.testsRun if result is not None else None,
        "failures": len(result.failures) if result is not None else None,
        "errors": len(result.errors) if result is not None else None,
        "skips": len(result.skipped) if result is not None else None,
        "passed": passed, "stdout": stdout.getvalue(), "stderr": stderr.getvalue(),
        "exceptions": exceptions, "blocked_operations": events,
        "source_before": before, "source_after": after, "sources_stable": bool(before and before == after),
        "loaded_repository_sources": imports, "vm_calls": calls,
        "control_process_interval": {"start_ns": start, "end_ns": end, "wall_ns": end - start,
                                     "includes_final_serialization_or_process_exit": False},
        "limits": {"address_space_bytes": 512 << 20, "cpu_seconds": 120,
                   "workflow_wall_seconds": 120, "workflow_cleanup_seconds": 3},
        "native_or_provider_dispatches": 0,
        "whole_native_pipeline_qualified": False, "installed_package_qualified": False,
        "complete_economic_cost": None,
        "unsettled": ["native producer/compiler/linker/prover execution",
                      "original caller final serialization and terminal coverage",
                      "actual installed candidate package and original study evidence"],
    }
    for name, content in (("CONTROL.json", json.dumps(record, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n"),
                          ("CONTROL.stdout", stdout.getvalue()), ("CONTROL.stderr", stderr.getvalue())):
        with (args.output / name).open("x", encoding="utf-8") as target:
            target.write(content)
    print(json.dumps({"report": str(args.output / "CONTROL.json"), "passed": passed,
                      "tests": record["tests"], "source_count": len(before), "vm_calls": len(calls),
                      "actual_detached_head": actual, "original_session_7341": "UNKNOWN"}, sort_keys=True))
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
