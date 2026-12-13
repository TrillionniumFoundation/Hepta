"""Qualify native selected entry, capsule and Discovery data owners.

This uses a real immutable compiler prerequisite and an independently installed
Worker baseline. It does not qualify a newly installed public selected Worker.
"""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ""):
    sys.path.insert(0, str(ROOT))


def pin(raw):
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}


def qualify(output, prerequisite, installed_entry):
    from tools import generate_hia_worker_compiler_discovery as discovery
    from tools import generate_hia_worker_compiler_capsule as capsule
    from tools import generate_hia_worker_compiler_install_entry as entry
    from tools.generate_hia_installed_worker_entry import SOURCE as ORIGINAL_ENTRY
    from tools.generate_hia_readonly_worker_capsule import FULL_SOURCE
    from tools.qualify_hia_selfhost import compile_stage
    if not __debug__:
        raise ValueError("native assertions must remain enabled")
    output = Path(output).absolute()
    prerequisite = Path(prerequisite).resolve(strict=True)
    installed_entry = Path(installed_entry).resolve(strict=True)
    if output.exists() or output.is_relative_to(ROOT):
        raise ValueError("choose a new evidence directory outside the checkout")
    prior_raw = (prerequisite / "report.json").read_bytes()
    prior = json.loads(prior_raw)
    if not prior.get("passed") or not prior.get("actual_native_compilation_qualified"):
        raise ValueError("a complete actual immutable compiler prerequisite is required")
    for name, expected in prior["inputs"].items():
        if pin((ROOT / name).read_bytes()) != expected:
            raise ValueError("prerequisite source differs: " + name)
    compiler = Path(prior["compiler"]["path"])
    compiler_pin = {key: prior["compiler"][key] for key in ("bytes", "sha256")}
    if pin(compiler.read_bytes()) != compiler_pin:
        raise ValueError("actual B3 compiler differs")
    baseline = installed_entry.read_bytes()
    if baseline[:4] != b"\x7fELF" or not 176 <= len(baseline) <= 1048576:
        raise ValueError("an actual installed native Worker entry is required")
    compiled = {**discovery.SOURCES, **capsule.SOURCES,
                "entry-config": entry.SOURCE, "entry-policy": ORIGINAL_ENTRY,
                "ordinary-authority": FULL_SOURCE}
    names = (*dict.fromkeys(compiled.values()),
        "tools/generate_hia_worker_compiler_discovery.py",
        "tools/generate_hia_worker_compiler_capsule.py",
        "tools/generate_hia_worker_compiler_install_entry.py",
        "tools/qualify_hia_worker_compiler_discovery.py",
        "tests/test_hia_worker_compiler_discovery.py",
        "tests/test_hia_worker_compiler_install_entry.py")
    before = {name: pin((ROOT / name).read_bytes()) for name in names}
    output.mkdir(mode=0o700)
    started = time.monotonic_ns()
    report = {
        "schema": "hepta.hia.native-worker-compiler-discovery.v1", "passed": False,
        "scope": "SELECTED_COMPILER_INSTALLATION_DATA_AND_DISCOVERY",
        "inputs": before, "compiler": prior["compiler"],
        "prerequisite_report": {"path": str(prerequisite / "report.json"), **pin(prior_raw)},
        "installed_baseline_entry": {"path": str(installed_entry), **pin(baseline)},
        "fresh_bootstrap_performed": False, "prerequisite_actual_bytes_rechecked": True,
        "installed_public_worker_qualified": False, "shared_delivery_qualified": False,
        "selected_reemission_proof_qualified": False,
        "whole_native_worker_qualified": False, "whole_native_delivery_qualified": False,
    }

    def save():
        (output / "report.json").write_text(json.dumps(report, sort_keys=True, indent=2) + "\n")

    save()
    try:
        images = {}
        for kind, source in compiled.items():
            a, _ = compile_stage(output, kind, compiler, (ROOT / source).read_bytes(), output_extension=".flat")
            b, _ = compile_stage(output, kind + "-repeat", compiler, (ROOT / source).read_bytes(), output_extension=".flat")
            if a.read_bytes() != b.read_bytes():
                raise AssertionError("repeated native compilation differs: " + kind)
            images[kind] = pin(a.read_bytes())
        parts = {"images": images, "sources": {name: value["sha256"] for name, value in before.items()},
                 "installed_entry": report["installed_baseline_entry"]}
        (output / "parts.json").write_text(json.dumps(parts, sort_keys=True, indent=2) + "\n")
        env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1",
            HIA_TEST_WORKER_COMPILER_DISCOVERY=str(output),
            HIA_TEST_WORKER_COMPILER_INSTALL_ENTRY=str(output),
            HIA_TEST_WORKER_COMPILER_BOUND=str(prerequisite))
        result = subprocess.run([sys.executable, "-B", "tools/run_hia_unittest_gate.py",
            "tests.test_hia_worker_compiler_discovery", "tests.test_hia_worker_compiler_install_entry"],
            cwd=ROOT, env=env, capture_output=True, timeout=180)
        (output / "tests.stdout").write_bytes(result.stdout)
        (output / "tests.stderr").write_bytes(result.stderr)
        report.update(images=images, tests={"returncode": result.returncode, "wall_limit_seconds": 180,
            "stdout": pin(result.stdout), "stderr": pin(result.stderr)})
        if result.returncode:
            raise AssertionError(result.stderr.decode(errors="replace")[-12000:])
        if (before != {name: pin((ROOT / name).read_bytes()) for name in names}
                or installed_entry.read_bytes() != baseline or pin(compiler.read_bytes()) != compiler_pin
                or (prerequisite / "report.json").read_bytes() != prior_raw):
            raise AssertionError("selected source or baseline changed during qualification")
        report.update(passed=True, selected_entry_argv_qualified=True,
            selected_capsule_producer_binding_qualified=True, selected_discovery_qualified=True,
            actual_selected_compiler_products_observed=True, source_inputs_unchanged=True)
    finally:
        report["elapsed_ns"] = time.monotonic_ns() - started
        save()
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--prerequisite", required=True, type=Path)
    parser.add_argument("--installed-entry", required=True, type=Path)
    args = parser.parse_args()
    report = qualify(args.output, args.prerequisite, args.installed_entry)
    print(json.dumps({key: report[key] for key in ("passed", "scope", "selected_entry_argv_qualified",
        "selected_capsule_producer_binding_qualified", "selected_discovery_qualified",
        "installed_public_worker_qualified", "whole_native_worker_qualified")}, sort_keys=True))
