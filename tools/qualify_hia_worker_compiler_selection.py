"""Build fresh HIA compiler-selection admission and execute its original domain.

This gate qualifies a pure byte-admission component. It does not stand in for
file capture, compiler process custody, native Worker business, or a release.
"""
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


def qualify(output):
    from hepta.hia_program_selfhost import manifest_value
    from tools import generate_hia_worker_compiler_selection as selection
    from tools.generate_hia_core_json_cli import MAGIC
    from tools.qualify_hia_current_verified_record_bootstrap import bootstrap, PROFILE as RECORD_SOURCE_PROFILE
    from tools.qualify_hia_selfhost import compile_stage, invoke
    from tools.build_hia_source_build import _check_pack_output

    if not __debug__:
        raise ValueError("native assertions must remain enabled")
    output = Path(output).absolute()
    if output.exists() or output.is_relative_to(ROOT):
        raise ValueError("select a new evidence directory outside the checkout")
    output.mkdir(mode=0o700)
    inputs = (*selection.SOURCE_FILES, selection.SOURCE,
        "tools/generate_hia_worker_compiler_selection.py",
        "tests/test_hia_worker_compiler_selection.py",
        "tools/qualify_hia_worker_compiler_selection.py")
    before = {name: pin((ROOT / name).read_bytes()) for name in inputs}
    report = {"schema": "hepta.hia.native-worker-compiler-selection-component.v1",
        "scope": "CANONICAL_COMPILER_CAPTURED_BYTE_ADMISSION",
        "passed": False, "inputs": before,
        "file_capture_lifecycle_qualified": False, "whole_native_worker_qualified": False,
        "whole_native_delivery_qualified": False, "historical_qualification_reused": False}
    started = time.monotonic_ns()

    def save():
        pending = output / "report.pending.json"
        pending.write_text(json.dumps(report, sort_keys=True, indent=2) + "\n")
        pending.replace(output / "report.json")

    save()
    try:
        compiler = bootstrap(output / "compiler", source_profile=RECORD_SOURCE_PROFILE)
        report["compiler"] = {"path": str(compiler), **pin(compiler.read_bytes())}
        image, receipt = compile_stage(output, "selection", compiler,
            (ROOT / selection.SOURCE).read_bytes(), output_extension=".flat")
        frontend, _ = compile_stage(output, "frontend", compiler,
            (ROOT / "examples/hia_bootstrap/core_json_frontend.hepta").read_bytes())
        packer, _ = compile_stage(output, "packer", compiler,
            (ROOT / "examples/hia_bootstrap/core_json_cli_packer.hepta").read_bytes())
        front, code = frontend.read_bytes(), compiler.read_bytes()
        packet = struct.pack("<4Q", MAGIC, len(front), len(code), 1) + front + code
        meta, raw = invoke(output, "pack-actual-compiler", packer, packet, capacity=1 << 20)
        actual = _check_pack_output(meta, raw, artifact=packer.read_bytes(), source=packet, capacity=1 << 20)
        executable = output / "hia-core-json"
        executable.write_bytes(actual)
        executable.chmod(0o500)
        manifest = manifest_value(executable,
            compiler_sha256=sha256(code).hexdigest(), frontend_sha256=sha256(front).hexdigest(),
            packer_sha256=sha256(packer.read_bytes()).hexdigest(),
            source_sha256={name: before[name]["sha256"] for name in selection.SOURCE_FILES},
            cold_report_sha256=None)
        manifest_raw = json.dumps(manifest, sort_keys=True, separators=(",", ":")).encode()
        (output / "compiler-manifest.json").write_bytes(manifest_raw)
        parts = {"selection_sha256": receipt["produced_sha256"],
                 "selection_source_sha256": before[selection.SOURCE]["sha256"]}
        (output / "parts.json").write_text(json.dumps(parts, sort_keys=True, indent=2) + "\n")
        report.update(selection=pin(image.read_bytes()), selected_compiler=pin(actual),
                      selected_manifest=pin(manifest_raw))
        save()
        environment = dict(os.environ, PYTHONDONTWRITEBYTECODE="1",
                           HIA_TEST_WORKER_COMPILER_SELECTION=str(output))
        run = subprocess.run([sys.executable, "-B", "tools/run_hia_unittest_gate.py",
                              "tests.test_hia_worker_compiler_selection"], cwd=ROOT,
                             env=environment, capture_output=True, timeout=180)
        (output / "tests.stdout").write_bytes(run.stdout)
        (output / "tests.stderr").write_bytes(run.stderr)
        report["tests"] = {"returncode": run.returncode, "wall_limit_seconds": 180,
                           "stdout": pin(run.stdout), "stderr": pin(run.stderr)}
        if run.returncode:
            raise AssertionError(run.stderr.decode(errors="replace")[-8000:])
        if {name: pin((ROOT / name).read_bytes()) for name in inputs} != before:
            raise AssertionError("selection component source changed during execution")
        report.update(passed=True, source_inputs_unchanged=True)
    finally:
        report["elapsed_ns"] = time.monotonic_ns() - started
        save()
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    result = qualify(parser.parse_args().output)
    print(json.dumps({name: result[name] for name in ("passed", "scope", "compiler",
        "file_capture_lifecycle_qualified", "whole_native_worker_qualified")}, sort_keys=True))


if __name__ == "__main__":
    main()
