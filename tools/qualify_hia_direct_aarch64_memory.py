#!/usr/bin/env python3
"""Run the direct owned-memory AArch64 profile on native Linux AArch64.

The retained scalar qualifier is a separate unchanged required workflow.
This lane adds the shipping SHA workload, owned memory, v9 words, multiword
internal calls, kernel byte readback and fresh installed process replay.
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

SCALAR_BASELINE = "ea7267ecb04888a06ce5de16ff251bc8de6081d7"
SCALAR_FILES = {
    ".github/workflows/hia-direct-aarch64.yml": "754d45323e84f04bcccd9ad1bad2eeed304903fad9944e25e9fd4ddb2e9fbd3f",
    "docs/HIA_DIRECT_AARCH64_SCALAR.md": "4e42a9cb70ddb056d5fcdde1c8b1875d04e92d32da48fc2c15f56465455f440a",
    "evidence/hia-direct-aarch64-darwin-20261202/encoder-diagnostic.json": "cc2eee363c2ffeea63d638a912feffc382908db81ad234e641c2d92a8887aaae",
    "evidence/hia-direct-aarch64-darwin-20261202/encoder_diagnostic.py": "42f72726efef05a0b2cb045a1f3eb1e84529f4347b4580780b2d792426c953d1",
    "hepta/hia_aarch64_elf.py": "f565bc32405851811cfe3600e7f834a3c8f249cc6f07904f0a018c924052a718",
    "hepta/hia_machine_aarch64.py": "b1b09835ca7e0ca71e6e5699b84cc73fdd75c138e200fd7ec22903ed39e3b157",
    "hepta/hia_machine_aarch64_elf.py": "a81021c15eeecfad9536c8e1d35620daafefaf1912eec39381aee39395af3ce9",
    "hepta/hia_program_aarch64_native.py": "0956c51d42db7eee7985ebfb90050f12ec98b7867465f1d5d86135e7def4c65c",
    "tests/test_hia_program_aarch64_native.py": "5d05200502baf22aab58b71783050b2b89371b3d67415721d30df7644df25e37",
    "tools/qualify_hia_direct_aarch64.py": "b9e0dc25c045451772267c6ddd4cab3f637ecfbbb2907a778344967921a9b5be",
}


def _git(*args):
    result = subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, timeout=15)
    if result.returncode:
        raise RuntimeError("exact source identity unavailable: " + result.stderr.strip())
    return result.stdout.strip()


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--executor", choices=("native",), default="native")
    args = parser.parse_args(argv)
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    report = {
        "schema": "hepta.hia.direct-aarch64-owned-memory-qualification.v1",
        "status": "FAIL", "target": "aarch64-unknown-linux-gnu",
        "profile": "hepta.hia.program.direct-aarch64-linux-owned-memory.v1",
        "scalar_baseline_commit": SCALAR_BASELINE,
        "executor": {"kind": "native-linux-aarch64", "node": platform.node(),
                     "platform": platform.platform(), "machine": platform.machine(),
                     "python": sys.version, "runner_name": os.environ.get("RUNNER_NAME"),
                     "runner_environment": os.environ.get("RUNNER_ENVIRONMENT"),
                     "github_run_id": os.environ.get("GITHUB_RUN_ID"),
                     "github_run_attempt": os.environ.get("GITHUB_RUN_ATTEMPT")},
        "claims": {"llvm_codegen_used": False, "assembler_used_for_emission": False,
                   "external_linker_used": False, "emulator_used": False,
                   "complete_core_backend": False, "self_hosted_arm_compiler": False,
                   "named_physical_device_qualified": False, "mobile_target_qualified": False,
                   "network_recovery_qualified": False, "whole_native_delivery_qualified": False,
                   "whole_backend_refinement_proved": False, "performance_advantage_proved": False},
        "child_limits": {"cpu_seconds": 2, "address_space_bytes": 256 << 20, "wall_seconds": 3},
    }
    log = io.StringIO()
    try:
        if platform.system() != "Linux" or platform.machine().lower() not in {"aarch64", "arm64"}:
            raise RuntimeError("native Linux AArch64 is required; no emulator or foreign-host fallback")
        with Path("/proc/self/exe").open("rb") as stream:
            executable = stream.read(64)
        if executable[:4] != b"\x7fELF" or struct.unpack_from("<H", executable, 18)[0] != 183:
            raise RuntimeError("the executing Python ELF is not AArch64")
        (output / "cpuinfo.txt").write_bytes(Path("/proc/cpuinfo").read_bytes())
        report["executor"]["python_elf_machine"] = 183
        report["executor"]["cpuinfo_sha256"] = sha256((output / "cpuinfo.txt").read_bytes()).hexdigest()
        report["source"] = {"commit": _git("rev-parse", "HEAD"), "tree": _git("rev-parse", "HEAD^{tree}"),
                            "clean_before": not bool(_git("status", "--porcelain", "--untracked-files=all"))}
        if not report["source"]["clean_before"]:
            raise RuntimeError("qualification requires a clean exact source tree")
        observed_scalar = {p: sha256((ROOT / p).read_bytes()).hexdigest() for p in SCALAR_FILES}
        report["source"]["retained_scalar_sha256"] = observed_scalar
        if observed_scalar != SCALAR_FILES:
            raise RuntimeError("the retained scalar implementation, controls or workflow changed")
        files = ("hepta/hia_machine_aarch64_memory.py", "hepta/hia_program_aarch64_memory.py",
                 "tests/test_hia_program_aarch64_memory.py", "tools/qualify_hia_direct_aarch64_memory.py",
                 "tests/test_hia_core_workspace_pipeline.py", "tools/hia_word_memory_cases.py",
                 "examples/hia_bootstrap/sha256.hepta", "tools/generate_hia_sha256.py",
                 "tools/generate_hia_cli_discovery_json.py")
        report["source"]["files_sha256"] = {
            name: sha256((ROOT / name).read_bytes()).hexdigest() for name in files}
        os.environ["HEPTA_HIA_DIRECT_AARCH64_MEMORY_EVIDENCE"] = str(output)
        import tests.test_hia_program_aarch64_memory as controls
        suite = unittest.defaultTestLoader.loadTestsFromModule(controls)
        result = unittest.TextTestRunner(stream=log, verbosity=2).run(suite)
        report["tests"] = {"run": result.testsRun, "failures": len(result.failures),
                           "errors": len(result.errors), "skipped": len(result.skipped)}
        records = controls.RECORDS
        report["observations"] = {
            "kernel_elf": sum(r["kind"] == "kernel-elf" for r in records),
            "kernel_traps": sum(r.get("trapped", False) for r in records),
            "complete_sha256": sum(r["kind"] == "complete-sha256" for r in records),
            "installed_native_processes": sum(r["kind"] == "installed-native-abi-replay" for r in records),
            "installed_abi_sha256_calls": sum(len(r["results"]) * 4 for r in records if r["kind"] == "installed-native-abi-replay"),
            "corrupt_installed_image_refusals": sum(r["kind"] == "installed-corrupt-image-refusal" for r in records),
            "kernel_loaded_segments": sum(r["kind"] == "kernel-loaded-segments" for r in records),
            "actual_owned_map_custody": sum(r["kind"] == "actual-owned-map-custody" for r in records),
        }
        if not result.wasSuccessful() or result.skipped or result.testsRun != 12:
            raise RuntimeError("all twelve owned-memory controls must execute and pass without skips")
        required = {"complete_sha256": 22, "installed_native_processes": 5,
                    "installed_abi_sha256_calls": 220, "corrupt_installed_image_refusals": 1,
                    "kernel_loaded_segments": 2, "actual_owned_map_custody": 2}
        if any(report["observations"][key] != value for key, value in required.items()):
            raise RuntimeError("complete business, process, allocation or loaded-byte evidence is absent")
        if report["observations"]["kernel_elf"] < 200 or report["observations"]["kernel_traps"] < 30:
            raise RuntimeError("native opcode or trap controls are incomplete")
        report["source"]["clean_after"] = not bool(_git("status", "--porcelain", "--untracked-files=all"))
        if not report["source"]["clean_after"]:
            raise RuntimeError("source tree changed during qualification")
        report["status"] = "PASS"
    except Exception as error:
        report["error"] = type(error).__name__ + ": " + str(error)
    finally:
        text = log.getvalue()
        (output / "unittest.log").write_text(text); print(text, end="")
        (output / "qualification.json").write_text(json.dumps(report, sort_keys=True, indent=2) + "\n")
        print(json.dumps(report, sort_keys=True))
    return 0 if report["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
