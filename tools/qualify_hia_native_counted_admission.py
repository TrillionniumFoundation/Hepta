"""Qualify actual native admission and the same original counted proof gate.

The public entry owns one 900-second process containing both phases. It never
accepts an imported proof receipt in place of the original kernel qualification.
The internal phase alone records pending-owner evidence, never a passing gate.
"""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path
import stat
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
if __package__ in {None, ""}:
    sys.path.insert(0, str(ROOT))

from hepta.clang_capture import run_bounded
from tools.hia_capability_trace import canonical, identity, require, selected_reference_checker
from tools import hia_native_counted_admission as bridge
from tools import qualify_hia_counted_call_cfg as original
from tools.qualify_hia_observed_complete import SCALAR_RETURN_CASE
from tools.qualify_hia_capability_trace import checkout_identity, file_digest, write_json

SCHEMA = "hepta.hia.native-counted-admission-qualification.v1"
WHOLE_SECONDS = 900
MAX_STREAM = 1 << 20
SELECTION_KEYS = frozenset({"owner_profile", "lowering_manifest", "lowering_manifest_sha256",
    "container_manifest", "container_manifest_sha256", "core_admission_manifest",
    "core_admission_manifest_sha256"})
SOURCE_FILES = tuple(sorted(set(original.SOURCE_FILES) | {
    "tools/hia_native_counted_admission.py", "tools/qualify_hia_native_counted_admission.py",
    "tests/test_hia_native_counted_admission.py", "tests/test_hia_core_arm64_composition_native.py",
    "examples/hia_bootstrap/core_admission.hepta",
    "examples/hia_bootstrap/arm64_scalar_lowering.hepta",
    "examples/hia_bootstrap/arm64_object_container.hepta"}))


def read_regular(path, limit):
    path = Path(path)
    before = path.lstat()
    require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1 and before.st_size <= limit,
            "one bounded ordinary file required: " + str(path))
    raw = path.read_bytes()
    after = path.lstat()
    stamp = lambda value: (value.st_dev, value.st_ino, value.st_size, value.st_mtime_ns, value.st_ctime_ns)
    require(stamp(before) == stamp(after) and len(raw) == before.st_size,
            "qualification input changed while reading: " + str(path))
    return raw


def selection(raw):
    from hepta.hia_native_helpers import _decode
    value = _decode(raw)
    require(type(value) is dict and set(value) == SELECTION_KEYS
            and value["owner_profile"] == bridge.OWNER_PROFILE,
            "explicit original three-owner selection document required")
    return tuple(value[key] for key in ("owner_profile", "lowering_manifest",
        "lowering_manifest_sha256", "container_manifest", "container_manifest_sha256",
        "core_admission_manifest", "core_admission_manifest_sha256"))


def original_inputs():
    return tuple(("case_" + str(index) if index < 2 else "scalar_return", path, path.read_bytes())
                 for index, path in enumerate((*original.CASES, SCALAR_RETURN_CASE)))


def _phase(lean, output, expected_head, selected_path):
    started = time.monotonic()
    output = Path(output).resolve(strict=True)
    require(sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode,
            "original isolated Python -I -S -B phase required")
    selected_reference_checker()
    sources = {name: file_digest(ROOT / name) for name in SOURCE_FILES}
    checkout = checkout_identity(expected_head, required_sources=SOURCE_FILES)
    selection_raw = read_regular(selected_path, 65536)
    selected = selection(selection_raw)
    inputs = original_inputs()
    report = {"schema": SCHEMA, "profile": bridge.PROFILE, "status": "started",
        "ok": False, "expected_head": expected_head, "source_checkout": checkout,
        "source_identity": sources, "selection_document": identity(selection_raw),
        "whole_gate_seconds": WHOLE_SECONDS, "cases": [],
        "claims": {"same_original_core_native_admitted_and_kernel_checked": False,
            "native_checker_general_refinement_proved": False,
            "reference_trace_is_independent_additional_premise": True,
            "native_refusal_falls_back_to_reference": False,
            "native_lowering_or_arm_target_executed": False,
            "receipt_authorizes_execution": False}}
    write_json(output / "phase-report.json", report)
    try:
        prepared = []
        for label, path, raw in inputs:
            trace, admission = bridge.capture(raw, selected)
            folder = output / label
            folder.mkdir(exist_ok=False)
            write_json(folder / "native-admission.json", admission)
            write_json(folder / "counted-observation.json", trace)
            report["cases"].append({"label": label, "source_path": str(path.relative_to(ROOT)),
                "source": identity(raw), "canonical_core": admission["canonical_core"],
                "native_admission": identity((folder / "native-admission.json").read_bytes()),
                "counted_observation": identity((folder / "counted-observation.json").read_bytes()),
                "proof_input_binding": admission["proof_input_binding"]})
            prepared.append((trace, admission))
            write_json(output / "phase-report.json", report)
        require(original_inputs() == inputs, "original proof inputs changed after native admission")
        # This is the unchanged complete gate, including all original cases,
        # controls, 60-second complete-case and two-MiB source limits. The
        # enclosing process's one 900-second deadline also includes native work.
        gate = original.qualify(lean, output / "original-counted", expected_head=expected_head)
        require(gate["ok"] and gate["status"] == "passed" and gate["expected_head"] == expected_head,
                "original counted gate did not pass this exact head")
        gate_raw = read_regular(output / "original-counted/report.json", 8 << 20)
        require(json.loads(gate_raw) == gate, "original counted report changed")
        require(original_inputs() == inputs, "original proof inputs changed during kernel qualification")
        original_cases = gate["observed_heap"]["cases"]
        require([row["label"] for row in original_cases] == [row[0] for row in inputs],
                "original complete heap case inventory changed")
        for row, original_case, (trace, admission), (_, _, raw) in zip(
                report["cases"], original_cases, prepared, inputs, strict=True):
            regenerated = bridge.counted.capture(raw)
            require(canonical(regenerated) == canonical(trace), "source-bound counted trace changed")
            require(bridge.bind_trace(admission, regenerated) == row["proof_input_binding"],
                    "native input binding changed during the original gate")
            require(original_case["source"] == row["source"],
                    "native admission and original kernel case have different Core")
            row["original_complete_case"] = original_case
        for relative, pin in gate["retained_files"].items():
            path = output / "original-counted" / relative
            require(not Path(relative).is_absolute() and ".." not in Path(relative).parts,
                    "original retained path differs")
            require(path.stat().st_size == pin["bytes"] and file_digest(path) == pin["sha256"],
                    "original retained bytes changed: " + relative)
        require(read_regular(selected_path, 65536) == selection_raw,
                "native owner selection document changed")
        require({name: file_digest(ROOT / name) for name in SOURCE_FILES} == sources
                and checkout_identity(expected_head, required_sources=SOURCE_FILES) == checkout,
                "native counted qualification source changed")
        selected_reference_checker()
        require(time.monotonic() - started < WHOLE_SECONDS, "original whole gate budget expired")
        report.update(status="kernel_checked_pending_original_owner", original_report=identity(gate_raw),
            original_retained_file_count=len(gate["retained_files"]), elapsed_seconds=time.monotonic() - started)
    except BaseException as error:
        report.update(status="failed", elapsed_seconds=time.monotonic() - started,
            error={"type": type(error).__name__, "message": str(error)})
        write_json(output / "phase-report.json", report)
        raise
    write_json(output / "phase-report.json", report)
    return report


def qualify(lean, output, expected_head, selected_path):
    output = Path(output).absolute()
    require(not output.exists() and not output.is_symlink()
            and not output.resolve().is_relative_to(ROOT), "new output outside source required")
    output.mkdir(parents=True, exist_ok=False)
    selected_reference_checker()
    selection_raw = read_regular(selected_path, 65536)
    selection(selection_raw)
    script = ROOT / "tools/qualify_hia_native_counted_admission.py"
    script_before = script.read_bytes()
    command = [sys.executable, "-I", "-S", "-B", str(script), "--owned-phase",
        "--lean", str(Path(lean).resolve(strict=True)), "--output-directory", str(output),
        "--expected-head", expected_head, "--owner-selection", str(Path(selected_path).resolve(strict=True))]
    started = time.monotonic()
    record = {"schema": SCHEMA, "profile": bridge.PROFILE, "status": "started", "ok": False,
        "expected_head": expected_head, "whole_gate_seconds": WHOLE_SECONDS,
        "original_command": command, "automatic_retry": False, "receipt_authorizes_execution": False}
    out = err = b""
    try:
        process = run_bounded(command, cwd=output, timeout=WHOLE_SECONDS,
            _deadline=started + WHOLE_SECONDS, stdout_limit=MAX_STREAM, stderr_limit=MAX_STREAM)
        out = process.raw_stdout if process.raw_stdout is not None else process.stdout.encode()
        err = process.raw_stderr if process.raw_stderr is not None else process.stderr.encode()
        record["returncode"] = process.returncode
        require(process.returncode == 0 and time.monotonic() - started <= WHOLE_SECONDS,
                "original owned native/proof process did not succeed within 900 seconds")
        phase_raw = read_regular(output / "phase-report.json", 8 << 20)
        phase = json.loads(phase_raw)
        require(phase["schema"] == SCHEMA and phase["expected_head"] == expected_head
                and phase["status"] == "kernel_checked_pending_original_owner" and not phase["ok"],
                "original native/proof phase is not awaiting its process terminal")
        require(read_regular(selected_path, 65536) == selection_raw and script.read_bytes() == script_before,
                "original owner configuration or implementation changed")
        record.update(status="passed", ok=True, phase_report=identity(phase_raw),
            same_original_core_native_admitted_and_kernel_checked=True,
            native_checker_general_refinement_proved=False)
    except BaseException as error:
        record.update(status="failed", error={"type": type(error).__name__, "message": str(error)},
            capture_code=getattr(error, "code", None), capture_error=getattr(error, "capture_error", None))
        failure = getattr(error, "capture", None)
        if failure is not None:
            out, err = failure.stdout, failure.stderr
            record.update(returncode=failure.returncode, stdout_total_bytes=failure.stdout_total_bytes,
                          stderr_total_bytes=failure.stderr_total_bytes)
    finally:
        for name, raw in (("stdout", out), ("stderr", err)):
            (output / (name + ".bin")).write_bytes(raw)
            record[name] = identity(raw)
        record["elapsed_seconds"] = time.monotonic() - started
        write_json(output / "report.json", record)
    return record


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lean", required=True)
    parser.add_argument("--output-directory", required=True)
    parser.add_argument("--expected-head", required=True)
    parser.add_argument("--owner-selection", required=True)
    parser.add_argument("--owned-phase", action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.owned_phase:
        result = _phase(args.lean, args.output_directory, args.expected_head, args.owner_selection)
        print(json.dumps({"status": result["status"], "expected_head": args.expected_head}))
        return 0
    result = qualify(args.lean, args.output_directory, args.expected_head, args.owner_selection)
    print(json.dumps({key: result[key] for key in ("status", "ok", "expected_head")}, sort_keys=True))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
