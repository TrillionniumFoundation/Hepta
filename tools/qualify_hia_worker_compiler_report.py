"""Qualify native selected Emit receipt ports using actual compiler products."""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import struct
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ""):
    sys.path.insert(0, str(ROOT))


def pin(raw):
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}


def qualify(output, executables, prerequisite):
    from tools import generate_hia_worker_compiler_report as owner
    from tools import generate_hia_worker_compiler_receipts as receipts
    from tools.build_hia_source_build import _check_pack_output
    from tools.generate_hia_mcp_stdio_packer import template, SOURCE as STDIO_SOURCE, MAGIC as STDIO_MAGIC, ARTIFACT_DIAGNOSTIC_MODE
    from tools.qualify_hia_selfhost import compile_stage, invoke
    if not __debug__:
        raise ValueError("native assertions must remain enabled")
    prerequisite = Path(prerequisite).resolve(strict=True)
    output = Path(output).absolute()
    executables = Path(executables).absolute()
    if output.exists() or executables.exists() or output.is_relative_to(ROOT) or executables.is_relative_to(ROOT):
        raise ValueError("choose new evidence and executable directories outside the checkout")
    prior_raw = (prerequisite / "report.json").read_bytes()
    prior = json.loads(prior_raw)
    if not prior.get("passed") or not prior.get("actual_native_compilation_qualified"):
        raise ValueError("a complete native immutable compiler prerequisite is required")
    for name, expected in prior["inputs"].items():
        if pin((ROOT / name).read_bytes()) != expected:
            raise ValueError("prerequisite source differs: " + name)
    compiler = Path(prior["compiler"]["path"])
    if pin(compiler.read_bytes()) != {key: prior["compiler"][key] for key in ("bytes", "sha256")}:
        raise ValueError("actual B3 compiler differs")
    sources = (owner.SOURCE, *receipts.SOURCES.values(),
        STDIO_SOURCE, "tools/generate_hia_mcp_stdio_packer.py",
        "tools/generate_hia_worker_compiler_report.py", "tools/generate_hia_worker_compiler_receipts.py",
        "tools/qualify_hia_worker_compiler_report.py", "tests/test_hia_worker_compiler_report.py")
    before = {name: pin((ROOT / name).read_bytes()) for name in sources}
    report = {"schema": "hepta.hia.native-worker-compiler-receipts.v1", "passed": False,
        "scope": "SELECTED_COMPILER_MEASURED_NATIVE_RECEIPT_PORTS", "inputs": before,
        "prerequisite_report": {"path": str(prerequisite / "report.json"), **pin(prior_raw)},
        "prerequisite_actual_bytes_rechecked": True, "fresh_bootstrap_performed": False,
        "compiler": prior["compiler"], "installed_selection_binding_qualified": False,
        "whole_native_worker_qualified": False, "whole_native_delivery_qualified": False,
        "shared_delivery_qualified": False}
    output.mkdir(mode=0o700)
    executables.mkdir(mode=0o700)
    started = time.monotonic_ns()
    def save():
        (output / "report.json").write_text(json.dumps(report, sort_keys=True, indent=2) + "\n")
    save()
    try:
        images = {}
        binaries = {}
        packer, _ = compile_stage(output, "stdio-packer", compiler, (ROOT / STDIO_SOURCE).read_bytes(), output_extension=".flat")
        repeated, _ = compile_stage(output, "stdio-packer-repeat", compiler, (ROOT / STDIO_SOURCE).read_bytes(), output_extension=".flat")
        if packer.read_bytes() != repeated.read_bytes():
            raise AssertionError("native Worker stdio packer changed between compilations")
        images["stdio-packer"] = pin(packer.read_bytes())
        prefix, call = template(ARTIFACT_DIAGNOSTIC_MODE)
        for name, source in (("report", owner.SOURCE), *receipts.SOURCES.items()):
            a, _ = compile_stage(output, name, compiler, (ROOT / source).read_bytes(), output_extension=".flat")
            b, _ = compile_stage(output, name + "-repeat", compiler, (ROOT / source).read_bytes(), output_extension=".flat")
            raw = a.read_bytes()
            if raw != b.read_bytes():
                raise AssertionError("repeated native compilation differs: " + name)
            images[name] = pin(raw)
            frame = struct.pack("<2Q", STDIO_MAGIC, ARTIFACT_DIAGNOSTIC_MODE) + raw
            observed, packed = invoke(output, name + "-filter", packer, frame)
            binary = _check_pack_output(observed, packed, artifact=packer.read_bytes(), source=frame)
            expected = bytearray(prefix + raw)
            struct.pack_into("<2Q", expected, 96, len(expected), len(expected))
            struct.pack_into("<i", expected, call, len(prefix) - call - 4)
            if binary != expected:
                raise AssertionError("complete native receipt filter differs: " + name)
            executable = executables / ("hia-worker-compiler-" + name)
            executable.write_bytes(binary)
            executable.chmod(0o500)
            binaries[name] = {"path": str(executable), **pin(binary)}
        parts = {"prerequisite_directory": str(prerequisite), "images": images, "executables": binaries,
            "source_sha256": {name: value["sha256"] for name, value in before.items()}}
        (output / "parts.json").write_text(json.dumps(parts, sort_keys=True, indent=2) + "\n")
        env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", HIA_TEST_WORKER_COMPILER_BOUND=str(prerequisite),
            HIA_TEST_WORKER_COMPILER_REPORT=str(output))
        observed = subprocess.run([sys.executable, "-B", "tools/run_hia_unittest_gate.py",
            "tests.test_hia_worker_compiler_report"], cwd=ROOT, env=env, capture_output=True, timeout=180)
        (output / "tests.stdout").write_bytes(observed.stdout)
        (output / "tests.stderr").write_bytes(observed.stderr)
        report.update(images=images, executables=binaries, tests={"returncode": observed.returncode,
            "wall_limit_seconds": 180, "stdout": pin(observed.stdout), "stderr": pin(observed.stderr)})
        if observed.returncode:
            raise AssertionError(observed.stderr.decode(errors="replace")[-12000:])
        if before != {name: pin((ROOT / name).read_bytes()) for name in sources}:
            raise AssertionError("receipt sources changed during qualification")
        report.update(passed=True, actual_selected_compiler_products_observed=True,
            strict_native_receipt_qualified=True, complete_packed_elf_comparison=True, source_inputs_unchanged=True)
    finally:
        report["elapsed_ns"] = time.monotonic_ns() - started
        save()
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--executables", required=True, type=Path)
    parser.add_argument("--prerequisite", required=True, type=Path)
    args = parser.parse_args()
    result = qualify(args.output, args.executables, args.prerequisite)
    print(json.dumps({key: result[key] for key in ("passed", "scope", "strict_native_receipt_qualified",
        "installed_selection_binding_qualified", "whole_native_worker_qualified")}, sort_keys=True))
