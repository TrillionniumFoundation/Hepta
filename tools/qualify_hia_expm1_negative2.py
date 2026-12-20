"""Compare one additive expm1[-2,0] HIA image with exact word/real oracles.

This is a future qualification entry, not an owner, allocation or dispatch.
It reuses the unchanged finite-compiler admission and original native child.
It does not invoke HCSN, a model, a Rust/Torch/libm forward or a paired producer.
"""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path
import platform
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
if __package__ in {None, ""}:
    sys.path.insert(0, str(ROOT))

from hepta.hia_agent_assembly import assemble_program
from tools import qualify_hia_finite_f64 as original
from tools.hia_expm1_negative2_reference import (
    boundary_words, rejected_words, check_observed,
)

native = original.native
SOURCE = ROOT / "examples/hia_f64/expm1_negative2_v1.hepta"
OWN_SOURCE_PATHS = (
    "examples/hia_f64/expm1_negative2_v1.hepta",
    "tools/hia_expm1_negative2_reference.py",
    "tools/qualify_hia_expm1_negative2.py",
)
SCHEMA = "hepta.hia.expm1-negative2-native-observation.v1"


def digest(raw):
    return sha256(raw).hexdigest()


def source_snapshot():
    return {p: {"bytes": len(raw), "sha256": digest(raw)}
            for p in OWN_SOURCE_PATHS
            for raw in (original.read_regular(ROOT / p),)}


def qualify(build_path, output):
    if platform.system() != "Linux" or platform.machine().lower() not in {"x86_64", "amd64"}:
        raise ValueError("the unchanged finite native child is Linux x86-64")
    if native.NATIVE_OBSERVER is not None:
        raise ValueError("the original stdlib native-child observer is required")
    build_path, output = Path(build_path).resolve(), Path(output).resolve()
    if output.is_relative_to(build_path.parent):
        raise ValueError("new observations must be outside the immutable compiler build")
    record, compiler, build_raw = original.require_build(build_path)
    protected_before = original.snapshot()
    build_before = original.build_snapshot(build_path.parent)
    compiler_before = original.read_regular(compiler)
    own_before = source_snapshot()
    source = original.read_regular(SOURCE)
    output.mkdir(mode=0o700, parents=False, exist_ok=False)
    rows, custody_errors = [], []
    failure = None
    stage = "host-admission"
    began_cpu, began_wall = time.process_time_ns(), time.monotonic_ns()
    image = None
    try:
        checked = assemble_program(source)
        if checked.as_dict().get("schema") != "hepta.hia.program.v10":
            raise AssertionError("explicit unchanged v10 source required")
        stage = "one-original-native-compile"
        image, receipt = native.compile_stage(
            output, "compile-expm1-negative2", compiler, source)
        rows.append({"kind": "compile", "native": receipt,
                     "core_sha256": checked.sha256})

        stage = "valid-word-boundaries"
        for number, word in enumerate(boundary_words()):
            payload = word.to_bytes(8, "little")
            result, actual = native.invoke(
                output, "valid-" + str(number), image, payload,
                capacity=8, workspace_size=0, output_initial=b"\xa5" * 8)
            original.require_returned(result, 0)
            if len(actual) != 8:
                raise AssertionError("complete native output word required")
            proof = check_observed(word, int.from_bytes(actual, "little"))
            rows.append({"kind": "valid-word", "native": result, "proof": proof})

        stage = "domain-refusals"
        for number, word in enumerate(rejected_words()):
            result, actual = native.invoke(
                output, "domain-" + str(number), image, word.to_bytes(8, "little"),
                capacity=8, workspace_size=0, output_initial=b"\xa5" * 8)
            original.require_returned(result, 2)
            if actual != b"\xa5" * 8 or result.get("output_unchanged") is not True:
                raise AssertionError("domain refusal published output")
            rows.append({"kind": "domain-refusal", "native": result,
                         "input_word_hex": format(word, "016x")})

        stage = "borrowed-frame-refusals"
        for name, payload, capacity, scratch in (
            ("short-input", bytes(7), 8, 0),
            ("long-input", bytes(9), 8, 0),
            ("short-output", bytes(8), 7, 0),
            ("nonempty-scratch", bytes(8), 8, 1),
        ):
            initial = b"\xa5" * capacity
            result, actual = native.invoke(
                output, name, image, payload, capacity=capacity,
                workspace_size=scratch, output_initial=initial)
            original.require_returned(result, 1)
            if actual != initial or result.get("output_unchanged") is not True:
                raise AssertionError("extent refusal published output")
            rows.append({"kind": "extent-refusal", "native": result})

        counts = {kind: sum(r["kind"] == kind for r in rows)
                  for kind in ("compile", "valid-word", "domain-refusal", "extent-refusal")}
        if counts != {"compile": 1, "valid-word": 22,
                      "domain-refusal": 12, "extent-refusal": 4}:
            raise AssertionError("complete predeclared call inventory required")
        stage = "complete-comparisons"
    except BaseException as exc:
        failure = {"stage": stage, "type": type(exc).__name__, "message": str(exc)[:2048]}
    finally:
        checks = (
            ("original-finite-sources", original.snapshot, protected_before),
            ("original-compiler-artifacts",
             lambda: original.build_snapshot(build_path.parent), build_before),
            ("compiler-record", lambda: original.read_regular(build_path), build_raw),
            ("compiler-image", lambda: original.read_regular(compiler), compiler_before),
            ("new-three-sources", source_snapshot, own_before),
        )
        for name, callback, expected in checks:
            try:
                if callback() != expected:
                    custody_errors.append({"item": name, "reason": "changed"})
            except BaseException as exc:
                custody_errors.append({"item": name, "reason": type(exc).__name__,
                                       "message": str(exc)[:1024]})
        result = {
            "schema": SCHEMA,
            "status": ("EXPM1_NEGATIVE2_NATIVE_WORD_AND_BOUND_OBSERVED"
                       if failure is None and not custody_errors else "FAILED"),
            "source_sha256": digest(source), "source_manifest": own_before,
            "original_source_manifest": protected_before,
            "build_sha256": digest(build_raw),
            "compiler_sha256": digest(compiler_before),
            "original_compiler_build_profile": record.get("profile"),
            "observations": rows, "failure": failure, "custody_errors": custody_errors,
            "self_cpu_ns_observed": time.process_time_ns() - began_cpu,
            "wall_ns_observed": time.monotonic_ns() - began_wall,
            "cpu_scope": "this process only; original native children and outer owner accounted separately",
            "planned_counts": {"compile": 1, "valid-word": 22,
                               "domain-refusal": 12, "extent-refusal": 4},
            "complete_original_native_invocations_if_successful": 39,
            "qualified_domain": "finite x in [-2,0], both signed zeros; one output f64le word",
            "absolute_real_expm1_bound": "2^-46 conditional on the declared separate-RNE semantics",
            "all_input_native_execution_proved": False,
            "libm_correct_rounding_or_bit_equality": False,
            "v11_div_sqrt_qualification": False,
            "full_166_word_core_native": False,
            "model_or_encoder_calls": 0,
            "paired_evaluation_producer": False,
            "NDU_or_quality_acceptance": False,
            "default_schema_or_owned_slot_authority_changed": False,
        }
        with (output / "RESULT.json").open("x", encoding="utf-8") as stream:
            stream.write(json.dumps(result, sort_keys=True, indent=2) + "\n")
    if failure is not None or custody_errors:
        raise RuntimeError("expm1 native comparison failed; original observations retained")
    return output / "RESULT.json"


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--compiler-build", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    args = p.parse_args()
    print(qualify(args.compiler_build, args.output))


if __name__ == "__main__":
    main()
