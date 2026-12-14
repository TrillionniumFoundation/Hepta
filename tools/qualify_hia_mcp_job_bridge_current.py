"""Replay pending-state controls after a fresh current-source B0/B1/B2/B3.

This observes private native component fixtures. It does not launch an original
job, contact its host, mutate an owner, or qualify the complete cold/service.
The retained baseline assertion must fail before the repaired controls pass.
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

BASE = "85a66ead02ef996a2988be86e8522a2afe434549"
BASELINES = {
    "status": {"bytes": 154090, "sha256": "1064b7154d5ba03c5167437ddaaeb0d2f857ed8bc2b3c513b4faeab2e9eff68d"},
    "process": {"bytes": 144142, "sha256": "52f050bfcc2ec7e87a20cdc5be9b0459205b391b5f8a332abb15985bffdbca04"},
}
VERSIONED_BASE = "f22f2c5b5552c1bc8b56062ef4668ef4a6d4e39d"
VERSIONED_SOURCE = "examples/hia_bootstrap/mcp_jobs_v1_bridge_process.hepta"
VERSIONED_BASELINE = {"bytes": 249916,
    "sha256": "326811706c4fe5cdcc79913103c8c276dc60de8109a55973baec12013692c4f7"}
PARTS = {
    "status": "mcp_job_bridge_status", "process": "mcp_job_bridge_process",
    "result": "mcp_job_bridge_result", "json": "mcp_job_bridge_json",
    "terminal": "job_terminal_receipt", "canonical": "mcp_canonical",
    "report": "mcp_terminal_admission", "schema": "agent_response_schema",
    "worker-prepare": "worker_prepare", "filter-packer": "native_filter_packer",
}
OBSERVER_INPUTS = (
    "tools/qualify_hia_mcp_job_bridge_current.py",
    "tests/test_hia_mcp_job_bridge_status.py",
    "tests/fixtures/hia_mcp_missing_owner_observation.json",
    VERSIONED_SOURCE,
    "examples/hia_bootstrap/mcp_jobs_v1_bridge_result.hepta",
)


def pin(raw):
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}


def qualify(output):
    if not __debug__:
        raise ValueError("component qualification requires enabled assertions")
    from tools.qualify_hia_current_verified_record_bootstrap import bootstrap, CURRENT_COMPILER, PROFILE as RECORD_SOURCE_PROFILE
    from tools.qualify_hia_selfhost import compile_stage, invoke, source_manifest
    from tools.build_hia_source_build import _check_pack_output

    output = Path(output).absolute()
    if output.exists() or output.is_symlink() or output.is_relative_to(ROOT):
        raise ValueError("use a new evidence directory outside the source checkout")
    def inputs():
        return {**source_manifest(), **{name: pin((ROOT / name).read_bytes())["sha256"]
                                       for name in OBSERVER_INPUTS}}
    source_before = inputs()
    output.mkdir(mode=0o700)
    records = {}
    report = {"schema": "hepta.hia.current-mcp-pending-component.v1", "passed": False,
        "scope": "FRESH_CURRENT_COMPILER_NATIVE_PENDING_COMPONENT", "baseline_commit": BASE,
        "source_before": source_before, "parts": records, "processes": [],
        "original_job_executed": False, "original_owner_mutated": False,
        "whole_cold_qualified": False, "whole_service_qualified": False,
        "whole_native_delivery_qualified": False}
    started = time.monotonic_ns()

    def save():
        pending = output / "report.pending.json"
        pending.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
        pending.replace(output / "report.json")

    def command(label, argv, environment, timeout):
        began = time.monotonic_ns()
        result = subprocess.run(argv, cwd=ROOT, env=environment, capture_output=True, timeout=timeout)
        (output / (label + ".stdout")).write_bytes(result.stdout)
        (output / (label + ".stderr")).write_bytes(result.stderr)
        report["processes"].append({"label": label, "argv": list(map(str, argv)),
            "returncode": result.returncode, "wall_limit_seconds": timeout,
            "elapsed_ns": time.monotonic_ns() - began,
            "stdout": pin(result.stdout), "stderr": pin(result.stderr)})
        save()
        return result

    def unchanged():
        actual = inputs()
        if actual != source_before:
            raise AssertionError("component source bytes changed during execution")

    save()
    try:
        compiler = bootstrap(output / "compiler", source_profile=RECORD_SOURCE_PROFILE)
        assert pin(compiler.read_bytes()) == CURRENT_COMPILER
        report["compiler"] = pin(compiler.read_bytes())
        report["fresh_compiler_report"] = pin((output / "compiler/report.json").read_bytes())
        for label, module in PARTS.items():
            relative = "examples/hia_bootstrap/" + module + ".hepta"
            raw = (ROOT / relative).read_bytes()
            image, receipt = compile_stage(output, label, compiler, raw, output_extension=".flat")
            records[label] = {"source": relative, "source_sha256": pin(raw)["sha256"],
                "flat_bytes": image.stat().st_size, "flat_sha256": receipt["produced_sha256"]}
            save()
        for label, expected in BASELINES.items():
            relative = "examples/hia_bootstrap/mcp_job_bridge_" + label + ".hepta"
            raw = subprocess.check_output(["git", "--no-replace-objects", "show", BASE + ":" + relative],
                                          cwd=ROOT, timeout=60)
            assert pin(raw) == expected
            image, receipt = compile_stage(output, "baseline-" + label, compiler, raw, output_extension=".flat")
            records["baseline-" + label] = {"source": relative, "source_git": BASE,
                "source_sha256": expected["sha256"], "flat_bytes": image.stat().st_size,
                "flat_sha256": receipt["produced_sha256"]}
            save()
        (output / "parts.json").write_text(json.dumps(records, indent=2, sort_keys=True) + "\n")
        versioned = output / "v1-process"
        versioned.mkdir(mode=0o700)
        original = subprocess.check_output([
            "git", "--no-replace-objects", "show", VERSIONED_BASE + ":" + VERSIONED_SOURCE],
            cwd=ROOT, timeout=60)
        assert pin(original) == VERSIONED_BASELINE
        (versioned / "original.hepta").write_bytes(original)
        versioned_records = {}
        report["versioned_parts"] = versioned_records
        report["versioned_baseline_commit"] = VERSIONED_BASE
        for label, raw in (
                ("original", original),
                ("regenerated", (ROOT / VERSIONED_SOURCE).read_bytes()),
                ("result", (ROOT / "examples/hia_bootstrap/mcp_jobs_v1_bridge_result.hepta").read_bytes())):
            image, receipt = compile_stage(versioned, label, compiler, raw, output_extension=".flat")
            versioned_records[label] = {"source_sha256": pin(raw)["sha256"],
                "flat_bytes": image.stat().st_size, "flat_sha256": receipt["produced_sha256"]}
            save()
        (versioned / "parts.json").write_text(json.dumps(versioned_records, indent=2, sort_keys=True) + "\n")
        body = (output / "worker-prepare.flat").read_bytes()
        packet = struct.pack("<8sQ", b"HIAFLT01", len(body)) + body
        meta, raw = invoke(output, "worker-prepare-filter", output / "filter-packer.flat", packet,
                           capacity=1 << 20)
        image = _check_pack_output(meta, raw, artifact=(output / "filter-packer.flat").read_bytes(),
                                  source=packet, capacity=1 << 20)
        assert image.startswith(b"\x7fELF") and image.endswith(body)
        worker = output / "hia-worker-prepare"
        worker.write_bytes(image)
        worker.chmod(0o500)
        report["fresh_worker_prepare"] = pin(image)
        environment = dict(os.environ, PYTHONDONTWRITEBYTECODE="1",
            HIA_TEST_MCP_STATUS_NATIVE=str(output), HIA_TEST_WORKER_PREPARE_EXE=str(worker),
            HIA_TEST_MCP_V1_PROCESS_NATIVE=str(versioned))
        baseline = """import json
from tests.test_hia_mcp_job_bridge_status import StatusNativeTests, Bridge, FIXTURE
StatusNativeTests.setUpClass()
bridge = Bridge(StatusNativeTests.images, StatusNativeTests.worker, baseline=True)
assert bridge.observation(FIXTURE.read_bytes()) == (5, 600)
result = bridge.response()
print(json.dumps(result, sort_keys=True), flush=True)
bridge.close()
assert result['status'] == 'unknown', 'MISSING_OWNER_MUST_NOT_BE_ACCEPTED'
"""
        (output / "baseline-assertion.py").write_text(baseline)
        old = command("baseline-assertion", [sys.executable, "-B", "-c", baseline], environment, 30)
        assert old.returncode == 1 and json.loads(old.stdout)["status"] == "accepted"
        assert b"AssertionError: MISSING_OWNER_MUST_NOT_BE_ACCEPTED" in old.stderr
        report["old_code_expected_assertion_failed"] = True
        current = command("native-regression", [sys.executable, "-B", "tools/run_hia_unittest_gate.py",
            "tests.test_hia_mcp_job_bridge_status", "tests.test_hia_worker_prepare"], environment, 120)
        assert current.returncode == 0, current.stderr.decode(errors="replace")[-6000:]
        unchanged()
        assert pin(compiler.read_bytes()) == CURRENT_COMPILER
        report.update(passed=True, source_inputs_unchanged=True,
                      current_pending_controls_passed=True, native_limits_changed=False)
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
    args = parser.parse_args()
    report = qualify(args.output)
    print(json.dumps({key: report[key] for key in ("passed", "scope", "compiler",
        "old_code_expected_assertion_failed", "current_pending_controls_passed",
        "whole_cold_qualified", "whole_service_qualified")}, sort_keys=True))


if __name__ == "__main__":
    main()
