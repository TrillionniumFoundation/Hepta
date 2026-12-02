#!/usr/bin/env python3
"""Qualify the direct scalar AArch64 backend on actual Linux AArch64.

This command refuses x86/QEMU-user masquerading, rejects skipped controls, and
retains failed observations. It does not authorize a mobile target, a complete
Core backend, a self-hosted ARM compiler, or a refinement/performance claim.
"""
from __future__ import annotations

import argparse
from hashlib import sha256
import io
import json
import os
from pathlib import Path
import platform
import struct
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def _git(*args):
    result = subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, timeout=15)
    if result.returncode:
        raise RuntimeError("source identity unavailable: " + result.stderr.strip())
    return result.stdout.strip()


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--executor", choices=("native",), default="native")
    args = parser.parse_args(argv)
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    report = {
        "schema": "hepta.hia.direct-aarch64-qualification.v1", "status": "FAIL",
        "target": "aarch64-unknown-linux-gnu",
        "profile": "hepta.hia.program.direct-aarch64-linux-scalar.v1",
        "executor": {"kind": "native-linux-aarch64", "node": platform.node(),
                     "platform": platform.platform(), "machine": platform.machine(),
                     "python": sys.version, "runner_name": os.environ.get("RUNNER_NAME"),
                     "runner_environment": os.environ.get("RUNNER_ENVIRONMENT"),
                     "github_run_id": os.environ.get("GITHUB_RUN_ID"),
                     "github_run_attempt": os.environ.get("GITHUB_RUN_ATTEMPT")},
        "claims": {"llvm_codegen_used": False, "assembler_used_for_emission": False,
                   "external_linker_used": False, "emulator_used": False,
                   "complete_core_backend": False, "self_hosted_arm_compiler": False,
                   "mobile_target_qualified": False, "network_recovery_qualified": False,
                   "whole_backend_refinement_proved": False, "performance_advantage_proved": False},
        "child_limits": {"cpu_seconds": 2, "address_space_bytes": 256 << 20, "wall_seconds": 3},
    }
    result = None
    log = io.StringIO()
    try:
        if platform.system() != "Linux" or platform.machine().lower() not in {"aarch64", "arm64"}:
            raise RuntimeError("native Linux AArch64 is required; no emulator or foreign-host fallback")
        with Path("/proc/self/exe").open("rb") as stream:
            executable = stream.read(64)
        if executable[:4] != b"\x7fELF" or struct.unpack_from("<H", executable, 18)[0] != 183:
            raise RuntimeError("the executing Python ELF is not native AArch64")
        report["source"] = {"commit": _git("rev-parse", "HEAD"), "tree": _git("rev-parse", "HEAD^{tree}"),
                            "clean_before": not bool(_git("status", "--porcelain", "--untracked-files=all"))}
        if not report["source"]["clean_before"]:
            raise RuntimeError("qualification requires a clean exact source tree")
        files = ("hepta/hia_machine_aarch64.py", "hepta/hia_machine_aarch64_elf.py",
                 "hepta/hia_program_aarch64_native.py", "hepta/hia_aarch64_elf.py",
                 "tests/test_hia_program_aarch64_native.py", "tools/qualify_hia_direct_aarch64.py")
        report["source"]["files_sha256"] = {
            name: sha256((ROOT / name).read_bytes()).hexdigest() for name in files}
        os.environ["HEPTA_HIA_DIRECT_AARCH64_EVIDENCE"] = str(output)
        import tests.test_hia_program_aarch64_native as controls
        suite = unittest.defaultTestLoader.loadTestsFromModule(controls)
        result = unittest.TextTestRunner(stream=log, verbosity=2).run(suite)
        report["tests"] = {"run": result.testsRun, "failures": len(result.failures),
                           "errors": len(result.errors), "skipped": len(result.skipped)}
        report["observations"] = {
            "total": len(controls.RECORDS),
            "native_abi": sum(r["kind"] == "native-abi" for r in controls.RECORDS),
            "kernel_elf": sum(r["kind"] == "kernel-elf" for r in controls.RECORDS),
            "kernel_traps": sum(r.get("trapped", False) for r in controls.RECORDS),
            "kernel_loaded_segments": sum(r["kind"] == "kernel-loaded-segments" for r in controls.RECORDS),
        }
        if not result.wasSuccessful() or result.skipped or result.testsRun < 10:
            raise RuntimeError("every original direct AArch64 control must execute and pass")
        if not report["observations"]["kernel_loaded_segments"]:
            raise RuntimeError("actual kernel-loaded-byte observation is absent")
        report["source"]["clean_after"] = not bool(_git("status", "--porcelain", "--untracked-files=all"))
        if not report["source"]["clean_after"]:
            raise RuntimeError("source tree changed during qualification")
        report["status"] = "PASS"
    except Exception as error:
        report["error"] = type(error).__name__ + ": " + str(error)
    finally:
        text = log.getvalue()
        (output / "unittest.log").write_text(text)
        print(text, end="")
        (output / "qualification.json").write_text(json.dumps(report, sort_keys=True, indent=2) + "\n")
        print(json.dumps(report, sort_keys=True))
    return 0 if report["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
