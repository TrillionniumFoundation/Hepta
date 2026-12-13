"""Qualify the native file-capture lifecycle for an explicit Worker compiler.

Fresh bootstrap and a real Core JSON compiler precede the native capture gate.
This component never executes the selected compiler and cannot qualify Worker
business, installed profile binding, or the whole native distribution.
"""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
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
    from tools import generate_hia_worker_compiler_capture as capture
    from tools import generate_hia_worker_compiler_selection as selection
    from tools.qualify_hia_worker_compiler_selection import qualify as qualify_selection
    from tools.qualify_hia_selfhost import compile_stage, invoke
    from tools.build_hia_source_build import _check_pack_output

    if not __debug__:
        raise ValueError("native assertions must remain enabled")
    output = Path(output).absolute()
    if output.exists() or output.is_relative_to(ROOT):
        raise ValueError("select a new evidence directory outside the checkout")
    output.mkdir(mode=0o700)
    inputs = (*selection.SOURCE_FILES, selection.SOURCE, capture.SOURCE, capture.PACKER_SOURCE,
              "examples/hia_bootstrap/sha256_stream.hepta",
              "tools/hia_worker_config_bind_syscalls.S",
              "tools/generate_hia_worker_compiler_capture.py",
              "tools/generate_hia_worker_compiler_selection.py",
              "tests/test_hia_worker_compiler_capture.py",
              "tests/test_hia_worker_compiler_selection.py",
              "tools/qualify_hia_worker_compiler_capture.py")
    before = {name: pin((ROOT / name).read_bytes()) for name in inputs}
    report = {"schema": "hepta.hia.native-worker-compiler-capture-component.v1",
              "scope": "CANONICAL_COMPILER_OWNED_CAPTURE_AND_FRESH_READBACK",
              "passed": False, "inputs": before, "file_capture_lifecycle_qualified": False,
              "selected_compiler_execution_qualified": False,
              "installed_selection_binding_qualified": False,
              "whole_native_worker_qualified": False, "whole_native_delivery_qualified": False,
              "historical_qualification_reused": False}
    started = time.monotonic_ns()

    def save():
        pending = output / "report.pending.json"
        pending.write_text(json.dumps(report, sort_keys=True, indent=2) + "\n")
        pending.replace(output / "report.json")

    save()
    try:
        selected_output = output / "selection-qualification"
        selected = qualify_selection(selected_output)
        if selected["passed"] is not True:
            raise AssertionError("fresh native selection admission did not qualify")
        report["selection_qualification"] = pin((selected_output / "report.json").read_bytes())
        compiler = Path(selected["compiler"]["path"])
        report["compiler"] = selected["compiler"]
        built = {}
        for label, name in (("capture", capture.SOURCE), ("sha", "examples/hia_bootstrap/sha256_stream.hepta"),
                            ("packer", capture.PACKER_SOURCE)):
            image, _ = compile_stage(output, label, compiler, (ROOT / name).read_bytes(), output_extension=".flat")
            built[label] = image.read_bytes()
        built["selection"] = (selected_output / "selection.flat").read_bytes()
        packet = struct.pack("<8s3Q", capture.PACKER_MAGIC,
                             *(len(built[name]) for name in ("capture", "selection", "sha")))
        packet += b"".join(built[name] for name in ("capture", "selection", "sha"))
        meta, raw = invoke(output, "pack-capture", output / "packer.flat", packet, capacity=1 << 20)
        actual = _check_pack_output(meta, raw, artifact=built["packer"], source=packet, capacity=1 << 20)
        executable = output / "hia-worker-compiler-capture"
        executable.write_bytes(actual); executable.chmod(0o500)
        for name in ("hia-core-json", "compiler-manifest.json"):
            shutil.copyfile(selected_output / name, output / name)
            (output / name).chmod(0o500 if name == "hia-core-json" else 0o400)
        parts = {"capture_sha256": sha256(actual).hexdigest(),
                 "source_sha256": {name: before[name]["sha256"]
                                    for name in (selection.SOURCE, capture.SOURCE, capture.PACKER_SOURCE)}}
        (output / "parts.json").write_text(json.dumps(parts, sort_keys=True, indent=2) + "\n")
        report.update(capture_executable=pin(actual), stages={name: pin(raw) for name, raw in built.items()},
                      selected_compiler=pin((output / "hia-core-json").read_bytes()))
        save()
        environment = dict(os.environ, PYTHONDONTWRITEBYTECODE="1",
                           HIA_TEST_WORKER_COMPILER_CAPTURE=str(output))
        run = subprocess.run([sys.executable, "-B", "tools/run_hia_unittest_gate.py",
                              "tests.test_hia_worker_compiler_capture"], cwd=ROOT,
                             env=environment, capture_output=True, timeout=180)
        (output / "tests.stdout").write_bytes(run.stdout)
        (output / "tests.stderr").write_bytes(run.stderr)
        report["tests"] = {"returncode": run.returncode, "wall_limit_seconds": 180,
                           "stdout": pin(run.stdout), "stderr": pin(run.stderr)}
        if run.returncode:
            raise AssertionError(run.stderr.decode(errors="replace")[-8000:])
        if {name: pin((ROOT / name).read_bytes()) for name in inputs} != before:
            raise AssertionError("capture source changed during execution")
        report.update(passed=True, file_capture_lifecycle_qualified=True, source_inputs_unchanged=True)
    finally:
        report["elapsed_ns"] = time.monotonic_ns() - started
        save()
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    result = qualify(parser.parse_args().output)
    print(json.dumps({name: result[name] for name in ("passed", "scope", "capture_executable",
        "file_capture_lifecycle_qualified", "selected_compiler_execution_qualified",
        "whole_native_worker_qualified")}, sort_keys=True))


if __name__ == "__main__":
    main()
