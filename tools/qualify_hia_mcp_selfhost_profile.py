"""Build and execute current HIA MCP producer selection components.

This is a component gate. The retained config is an explicit historical refusal
control; the original native Worker business and release gates remain separate.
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
import traceback

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ""):
    sys.path.insert(0, str(ROOT))

PARTS = {
    "configuration": "mcp_service_config", "provider": "mcp_job_bridge_provider",
    "report": "mcp_terminal_admission", "json": "mcp_job_bridge_json",
    "sha": "sha256_stream", "worker-prepare": "worker_prepare",
    "filter-packer": "native_filter_packer",
}
AUTHORS = (
    "tools/generate_hia_mcp_service_config.py", "tools/generate_hia_mcp_job_bridge_common.py",
    "tools/generate_hia_mcp_job_bridge_provider.py", "tools/generate_hia_mcp_terminal.py",
    "tests/test_hia_mcp_selfhost_profile.py", "tests/test_hia_mcp_selfhost_native.py",
    "tests/test_hia_mcp_selfhost_reference.py",
    "tools/qualify_hia_mcp_selfhost_profile.py",
)
RETAINED = "tests/fixtures/hia_mcp_environment_c379/tools/generate_hia_mcp_service_config.py"


def pin(raw):
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}


def qualify(output):
    from tools.qualify_hia_current_verified_record_bootstrap import bootstrap, PROFILE as RECORD_SOURCE_PROFILE
    from tools.qualify_hia_selfhost import compile_stage, invoke
    from tools.build_hia_source_build import _check_pack_output
    from tests.test_hia_mcp_service_environment import load_author

    if not __debug__:
        raise ValueError("component assertions must remain enabled")
    output = Path(output).absolute()
    if output.exists() or output.is_relative_to(ROOT):
        raise ValueError("select a new evidence directory outside the checkout")
    output.mkdir(mode=0o700)
    started = time.monotonic_ns()
    inputs = (*AUTHORS, RETAINED,
              *("examples/hia_bootstrap/" + value + ".hepta" for value in PARTS.values()))
    before = {name: pin((ROOT / name).read_bytes()) for name in inputs}
    report = {"schema": "hepta.hia.current-mcp-selfhost-component.v1", "passed": False,
              "scope": "CURRENT_NATIVE_MCP_PRODUCER_SELECTION_COMPONENT",
              "inputs": before, "parts": {}, "whole_cold_qualified": False,
              "whole_service_qualified": False, "whole_native_worker_qualified": False,
              "whole_native_delivery_qualified": False, "historical_qualification_reused": False}

    def save():
        temporary = output / "report.pending.json"
        temporary.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
        temporary.replace(output / "report.json")

    save()
    try:
        compiler = bootstrap(output / "compiler", source_profile=RECORD_SOURCE_PROFILE)
        report["compiler"] = {"path": str(compiler), **pin(compiler.read_bytes())}
        images = {}
        for name, module in PARTS.items():
            relative = "examples/hia_bootstrap/" + module + ".hepta"
            body = (ROOT / relative).read_bytes()
            path, receipt = compile_stage(output, name, compiler, body, output_extension=".flat")
            images[name] = path
            report["parts"][name] = {"source": relative, "source_sha256": pin(body)["sha256"],
                                     "flat_sha256": receipt["produced_sha256"], "flat_bytes": path.stat().st_size}
            save()
        retained = load_author("retained_mcp_selfhost_refusal", ROOT / RETAINED).render().encode()
        path, receipt = compile_stage(output, "retained-configuration", compiler, retained, output_extension=".flat")
        report["parts"]["retained-configuration"] = {
            "source": RETAINED, "source_sha256": pin((ROOT / RETAINED).read_bytes())["sha256"],
            "authored_sha256": pin(retained)["sha256"], "flat_sha256": receipt["produced_sha256"],
            "flat_bytes": path.stat().st_size}
        packet = struct.pack("<8sQ", b"HIAFLT01", images["worker-prepare"].stat().st_size) + images["worker-prepare"].read_bytes()
        meta, raw = invoke(output, "pack-worker-prepare", images["filter-packer"], packet, capacity=1 << 20)
        executable = _check_pack_output(meta, raw, artifact=images["filter-packer"].read_bytes(),
                                       source=packet, capacity=1 << 20)
        worker = output / "hia-worker-prepare"
        worker.write_bytes(executable)
        worker.chmod(0o500)
        report["worker_prepare"] = pin(executable)
        (output / "parts.json").write_text(json.dumps(report["parts"], sort_keys=True, indent=2) + "\n")
        save()
        environment = dict(os.environ, PYTHONDONTWRITEBYTECODE="1",
                           HIA_TEST_MCP_SELFHOST_NATIVE=str(output))
        report["tests"] = {}
        for label, module in (("native-components", "tests.test_hia_mcp_selfhost_native"),
                              ("reference-business", "tests.test_hia_mcp_selfhost_reference")):
            run = subprocess.run([sys.executable, "-B", "tools/run_hia_unittest_gate.py", module],
                                 cwd=ROOT, env=environment, capture_output=True, timeout=180)
            (output / (label + ".stdout")).write_bytes(run.stdout)
            (output / (label + ".stderr")).write_bytes(run.stderr)
            report["tests"][label] = {"returncode": run.returncode, "wall_limit_seconds": 180,
                                      "stdout": pin(run.stdout), "stderr": pin(run.stderr)}
            save()
            if run.returncode:
                raise AssertionError(run.stderr.decode(errors="replace")[-8000:])
        if {name: pin((ROOT / name).read_bytes()) for name in inputs} != before:
            raise AssertionError("component source inputs changed during execution")
        report.update(passed=True, source_inputs_unchanged=True)
    except BaseException:
        report["error"] = traceback.format_exc()
        raise
    finally:
        report["elapsed_ns"] = time.monotonic_ns() - started
        save()
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    result = qualify(parser.parse_args().output)
    print(json.dumps({key: result[key] for key in ("passed", "scope", "compiler",
                     "whole_native_worker_qualified", "whole_native_delivery_qualified")}, sort_keys=True))


if __name__ == "__main__":
    main()
