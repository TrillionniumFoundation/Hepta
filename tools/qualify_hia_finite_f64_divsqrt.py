"""Execute finite F64 div/sqrt through one explicitly built native HIA compiler.

The original stdlib-only child observes every native call. No case is skipped,
no Python floating-point oracle substitutes for machine execution, and failure
stops the run. This finite qualification does not qualify a full state encoder,
NDU objective, paired evaluation producer, service, or any model improvement.
"""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path
import platform
import signal
import sys

ROOT = Path(__file__).resolve().parents[1]
if __package__ in {None, ""}:
    sys.path.insert(0, str(ROOT))

from hepta.hia_agent_assembly import assemble_program, render_assembly
from hepta.hia_program import HIAProgramRejected
from tools import qualify_hia_selfhost as native
from tools.build_hia_selfhost_f64_divsqrt import SCHEMA as BUILD_SCHEMA, STATUS as BUILD_STATUS
from tools.build_hia_selfhost_keyword_bundle import require_cold, inspect_bundle
from tools.generate_hia_f64_readout import document as readout_document
from tools.generate_hia_selfhost_f64_divsqrt import SOURCE_PATHS
from tools.hia_finite_f64_divsqrt_contract import PROFILE, read_regular, snapshot
from tests.test_hia_finite_f64 import (
    ADD_CASES, MUL_CASES, MAX_FINITE, SIGN, readout_fixtures, readout_payload,
)

from tests.test_hia_finite_f64_divsqrt import DIV_CASES, SQRT_CASES

SCHEMA = "hepta.hia.finite-f64-div-sqrt-native-qualification.v1"
INVALID = 0xffffffff


def digest(raw):
    return sha256(raw).hexdigest()


def local_artifact(directory, name):
    if type(name) is not str or Path(name).name != name or name in {"", ".", ".."}:
        raise ValueError("single direct build artifact name required")
    return Path(directory) / name


def build_snapshot(directory):
    names = sorted(path.name for path in directory.iterdir())
    if len(names) > 256:
        raise ValueError("unexpected finite-build artifact count")
    result = {}
    for name in names:
        path = local_artifact(directory, name)
        if path.lstat().st_size > 4 << 20:
            raise ValueError("unexpected finite-build artifact size")
        result[name] = digest(read_regular(path))
    if sorted(path.name for path in directory.iterdir()) != names:
        raise ValueError("build artifact directory changed during observation")
    return result


def require_build(path):
    path = Path(path)
    raw = read_regular(path)
    record = json.loads(raw)
    if (type(record) is not dict or record.get("schema") != BUILD_SCHEMA
            or record.get("status") != BUILD_STATUS or record.get("profile") != PROFILE
            or record.get("source_manifest") != snapshot()
            or record.get("finite_arithmetic_qualified") is not False
            or record.get("successor_bundle_identical") is not True
            or record.get("classic_successor_identical") is not True
            or set(record.get("components", {})) != set(SOURCE_PATHS)):
        raise ValueError("complete current finite compiler build required")
    compiler = Path(record["bootstrap_compiler_path"])
    cold_report = Path(record["cold_report_path"])
    _, compiler_raw, cold_raw = require_cold(compiler, cold_report)
    if (digest(compiler_raw) != record["bootstrap_compiler_sha256"]
            or digest(cold_raw) != record["cold_report_sha256"]):
        raise ValueError("finite compiler predecessor identity changed")
    directory = path.parent
    pinned = {}
    for key, row in record["components"].items():
        image = read_regular(local_artifact(directory, row["image_path"]))
        successor = read_regular(local_artifact(directory, row["successor_path"]))
        if (row.get("source_path") != SOURCE_PATHS[key]
                or row.get("source_sha256") != digest(read_regular(ROOT / SOURCE_PATHS[key]))
                or type(row.get("image_bytes")) is not int or len(image) != row["image_bytes"]
                or digest(image) != row.get("image_sha256") or image != successor
                or row.get("successor_image_identical") is not True):
            raise ValueError("finite component binding differs")
        pinned[key] = image
    bundle = local_artifact(directory, record["bundle_path"])
    bundle_raw = read_regular(bundle)
    if (digest(bundle_raw) != record["bundle_sha256"]
            or type(record["bundle_bytes"]) is not int or len(bundle_raw) != record["bundle_bytes"]
            or read_regular(local_artifact(directory, record["successor_bundle_path"])) != bundle_raw
            or read_regular(local_artifact(directory, record["classic_successor_path"])) != compiler_raw):
        raise ValueError("finite bundle or unchanged-classic reproduction differs")
    if inspect_bundle(bundle_raw, pinned["initializer"], pinned["semantic"]) != record["bundle_inspection"]:
        raise ValueError("finite compiler adapter composition differs")
    if read_regular(path) != raw:
        raise ValueError("finite build record changed during read")
    return record, bundle, raw


def word_program(operation):
    if operation not in {"copy", "add", "mul", "div", "sqrt"}:
        raise ValueError("fixed finite fixture operation required")
    body = [
        "hia-asm.v1 hepta.hia.program." + ("v11" if operation in {"div", "sqrt"} else "v10")
        + " finite_word_" + operation,
        "fn f0(v0:readbuf,v1:mutbuf,v2:mutbuf) -> (u32) effects(read,write,trap) entry(b0)",
        "block b0(v0:readbuf,v1:mutbuf,v2:mutbuf)",
        '  v3:usize = const() {"value":0}',
        "  v4:u64 = buffer.load.u64.le(v0,v3)",
        "  v5:f64 = f64.from_bits.checked(v4)",
    ]
    if operation == "copy":
        # A function named f64 is still an ordinary exact identifier in name
        # position. Exercise private F64 arguments/results and a CFG edge.
        body += ['  v6:f64 = call(v5) {"function":"f64"}']
    elif operation == "sqrt":
        body += ["  v6:f64 = f64.sqrt.rne.checked(v5)"]
    else:
        body += [
            '  v9:usize = const() {"value":8}',
            "  v10:u64 = buffer.load.u64.le(v0,v9)",
            "  v11:f64 = f64.from_bits.checked(v10)",
            "  v6:f64 = f64." + operation + ".rne.checked(v5,v11)",
        ]
    body += [
        "  v7:u64 = f64.to_bits(v6)",
        "  _ = buffer.store.u64.le(v1,v3,v7)",
        '  v8:u32 = const() {"value":0}',
        "  ret(v8)", "end",
    ]
    if operation == "copy":
        body += [
            "fn f64(v0:f64) -> (f64) effects() entry(b0)",
            "block b0(v0:f64)", "  jump b1(v0)",
            "block b1(v1:f64)", "  ret(v1)", "end",
        ]
    return ("\n".join(body) + "\n").encode("ascii")


def refusal_sources():
    source = word_program("add").decode("ascii")
    rows = {
        "v8-type-and-op-refused": source.replace("hepta.hia.program.v10", "hepta.hia.program.v8", 1),
        "v9-type-and-op-refused": source.replace("hepta.hia.program.v10", "hepta.hia.program.v9", 1),
        "missing-trap": source.replace("effects(read,write,trap)", "effects(read,write)", 1),
        "from-bits-output-type": source.replace("v5:f64 = f64.from_bits.checked(v4)", "v5:u64 = f64.from_bits.checked(v4)", 1),
        "from-bits-input-type": source.replace("f64.from_bits.checked(v4)", "f64.from_bits.checked(v3)", 1),
        "to-bits-output-type": source.replace("v7:u64 = f64.to_bits(v6)", "v7:f64 = f64.to_bits(v6)", 1),
        "arithmetic-input-type": source.replace("f64.add.rne.checked(v5,v11)", "f64.add.rne.checked(v5,v10)", 1),
        "implicit-int-cast": source.replace("f64.from_bits.checked(v4)", 'int.cast(v4) {"mode":"wrap"}', 1),
        "f64-literal": source.replace("f64.from_bits.checked(v4)", 'const() {"value":0}', 1),
        "keyword-suffix": source.replace("f64.add.rne.checked(", "f64.add.rne.checked_extra(", 1),
        "schema-suffix": source.replace("hepta.hia.program.v10", "hepta.hia.program.v10x", 1),
        "public-f64-abi": (
            "hia-asm.v1 hepta.hia.program.v10 finite_public\nexports(f0)\n"
            "fn f0(v0:f64) -> (f64) effects() entry(b0)\n"
            "block b0(v0:f64)\n  ret(v0)\nend\n"
        ),
    }
    copy_source = word_program("copy").decode("ascii")
    old_tail = "  jump b1(v0)\nblock b1(v1:f64)\n  ret(v1)"
    for operation in ("add", "mul"):
        rows["private-" + operation + "-missing-trap"] = copy_source.replace(
            old_tail, "  v1:f64 = f64." + operation + ".rne.checked(v0,v0)\n  ret(v1)", 1)
    rows["private-from-bits-missing-trap"] = copy_source.replace(
        'call(v5) {"function":"f64"}', 'call(v4) {"function":"f64"}', 1
    ).replace(
        "fn f64(v0:f64) -> (f64) effects() entry(b0)\nblock b0(v0:f64)\n" + old_tail,
        "fn f64(v0:u64) -> (f64) effects() entry(b0)\nblock b0(v0:u64)\n"
        "  v1:f64 = f64.from_bits.checked(v0)\n  ret(v1)", 1)
    div_source = word_program("div").decode("ascii")
    sqrt_source = word_program("sqrt").decode("ascii")
    rows.update({
        "v10-division-refused": div_source.replace("hepta.hia.program.v11", "hepta.hia.program.v10", 1),
        "v10-square-root-refused": sqrt_source.replace("hepta.hia.program.v11", "hepta.hia.program.v10", 1),
        "division-arity": div_source.replace("f64.div.rne.checked(v5,v11)", "f64.div.rne.checked(v5)", 1),
        "square-root-arity": sqrt_source.replace("f64.sqrt.rne.checked(v5)", "f64.sqrt.rne.checked(v5,v5)", 1),
        "division-missing-trap": copy_source.replace("hepta.hia.program.v10", "hepta.hia.program.v11", 1).replace(
            old_tail, "  v1:f64 = f64.div.rne.checked(v0,v0)\n  ret(v1)", 1),
        "square-root-missing-trap": copy_source.replace("hepta.hia.program.v10", "hepta.hia.program.v11", 1).replace(
            old_tail, "  v1:f64 = f64.sqrt.rne.checked(v0)\n  ret(v1)", 1),
    })
    return {name: raw.encode("ascii") for name, raw in rows.items()}


def require_returned(result, expected):
    if (result.get("status") != "returned" or type(result.get("abi_status")) is not int
            or result["abi_status"] != 0 or type(result.get("core_u32")) is not int
            or result["core_u32"] != expected or result.get("source_unchanged") is not True
            or result.get("forbidden_compiler_modules_loaded") != []):
        raise AssertionError(result)


def require_sigill(result, output, initial):
    shared = result.get("shared_output_observation", {})
    if (result.get("status") != "child_failed"
            or type(result.get("returncode")) is not int or result["returncode"] != -signal.SIGILL
            or shared.get("available") is not True or shared.get("unchanged") is not True
            or output != initial):
        raise AssertionError(result)


def qualify(build_path, output):
    if platform.system() != "Linux" or platform.machine().lower() not in {"x86_64", "amd64"}:
        raise ValueError("this finite native profile requires Linux x86-64")
    if native.NATIVE_OBSERVER is not None:
        raise ValueError("this qualifier requires the original stdlib child observation format")
    record, compiler, build_raw = require_build(build_path)
    before = snapshot()
    build_before = build_snapshot(Path(build_path).parent)
    compiler_raw = read_regular(compiler)
    output = Path(output)
    output.mkdir(mode=0o700, parents=False, exist_ok=False)
    observations = []
    images = {}
    programs = {name: word_program(name) for name in ("copy", "add", "mul", "div", "sqrt")}
    programs["readout"] = read_regular(ROOT / "examples/hia_f64/hcsn_readout_v1.hepta")
    if programs["readout"] != render_assembly(readout_document()).encode("utf-8"):
        raise ValueError("fixed readout differs from original author")
    for name, source in programs.items():
        # Independent host admission precedes the native compiler. The host
        # does not emit, rewrite or repair the successor's machine code.
        checked = assemble_program(source)
        image, receipt = native.compile_stage(output, "compile-" + name, compiler, source)
        images[name] = image
        observations.append({"kind": "compile", "case": name, "core_sha256": checked.sha256,
                             "native": receipt})

    def success(name, image, payload, expected_output, status=0, *, capacity=None, scratch=0):
        size = len(expected_output) if capacity is None else capacity
        result, actual = native.invoke(
            output, name, image, payload, capacity=size, workspace_size=scratch,
            output_initial=bytes([0xa5]) * size,
        )
        require_returned(result, status)
        if actual != expected_output:
            raise AssertionError((name, actual.hex(), expected_output.hex()))
        observations.append({"kind": "returned", "case": name, "native": result,
                             "expected_sha256": digest(expected_output),
                             "actual_sha256": digest(actual), "output_bytes": len(actual)})

    def trapped(name, image, payload, size):
        initial = bytes([0xa5]) * size
        result, actual = native.invoke(
            output, name, image, payload, capacity=size, workspace_size=0,
            output_initial=initial, observe_trap_writes=True,
        )
        require_sigill(result, actual, initial)
        if read_regular(output / (name + ".input.bin")) != payload:
            raise AssertionError("trap witness input file changed")
        observations.append({"kind": "sigill-output-unchanged", "case": name, "native": result,
                             "abnormal_exit_source_memory_observed": False})

    for number, word in enumerate((0, SIGN, 1, SIGN | 1, 0x000fffffffffffff,
                                   0x0010000000000000, MAX_FINITE, SIGN | MAX_FINITE)):
        success("copy-" + str(number), images["copy"], word.to_bytes(8, "little"),
                word.to_bytes(8, "little"))
    for name, cases in (("add", ADD_CASES), ("mul", MUL_CASES), ("div", DIV_CASES)):
        for number, (left, right, expected) in enumerate(cases):
            payload = left.to_bytes(8, "little") + right.to_bytes(8, "little")
            success(name + "-" + str(number), images[name], payload, expected.to_bytes(8, "little"))
    for number, (word, expected) in enumerate(SQRT_CASES):
        success("sqrt-" + str(number), images["sqrt"], word.to_bytes(8, "little"),
                expected.to_bytes(8, "little"))
    for name, operation, words in (
        ("positive-infinity", "copy", (0x7ff0000000000000,)),
        ("quiet-nan", "copy", (0x7ff8000000000001,)),
        ("addition-overflow", "add", (MAX_FINITE, MAX_FINITE)),
        ("multiplication-overflow", "mul", (MAX_FINITE, 0x4000000000000000)),
        ("division-zero", "div", (0x3ff0000000000000, 0)),
        ("division-overflow", "div", (MAX_FINITE, 0x3fe0000000000000)),
        ("square-root-negative", "sqrt", (0xbff0000000000000,)),
    ):
        trapped(name, images[operation], b"".join(word.to_bytes(8, "little") for word in words), 8)

    for name, payload, expected in readout_fixtures():
        success("readout-" + name, images["readout"], payload,
                b"".join(word.to_bytes(8, "little") for word in expected))
    valid = readout_payload([0] * 166, [0] * 8)
    success("readout-short-input", images["readout"], valid[:-1], bytes([0xa5]) * 80, 1)
    success("readout-wrong-header", images["readout"], bytes(8) + valid[8:], bytes([0xa5]) * 80, 2)
    success("readout-nonempty-scratch", images["readout"], valid, bytes([0xa5]) * 80, 1, scratch=1)
    words = [0] * 166
    words[0] = 0x7ff8000000000001
    trapped("readout-protected-core-nan", images["readout"], readout_payload(words, [0] * 8), 80)
    words = [0] * 166
    words[165] = MAX_FINITE
    words[85] = MAX_FINITE
    trapped("readout-late-output-nine-overflow", images["readout"],
            readout_payload(words, [0x3ff0000000000000] + [0] * 7), 80)

    for name, source in refusal_sources().items():
        try:
            assemble_program(source)
        except HIAProgramRejected:
            pass
        else:
            raise AssertionError("host Core accepted invalid finite fixture: " + name)
        result, actual = native.invoke(output, "reject-" + name, compiler, source, capacity=256)
        require_returned(result, INVALID)
        if result.get("output_unchanged") is not True or actual != bytes([0xa5]) * 256:
            raise AssertionError("refusal wrote output: " + name)
        observations.append({"kind": "compiler-refusal", "case": name, "native": result})

    if (snapshot() != before or read_regular(build_path) != build_raw
            or read_regular(compiler) != compiler_raw
            or build_snapshot(Path(build_path).parent) != build_before):
        raise ValueError("finite native qualification source/build custody changed")
    result = {
        "schema": SCHEMA, "status": "FINITE_F64_DIV_SQRT_NATIVE_QUALIFIED",
        "profile": PROFILE, "compiler_sha256": digest(compiler_raw),
        "build_sha256": digest(build_raw), "source_manifest": before,
        "build_artifact_manifest": build_before,
        "case_counts": {kind: sum(row["kind"] == kind for row in observations)
                        for kind in ("compile", "returned", "sigill-output-unchanged", "compiler-refusal")},
        "observations": observations,
        "source_and_build_unchanged": True,
        "qualified_scope": "finite bitcasts and separate RNE add/mul/div/sqrt; fixed feature-major bias-first readout only",
        "default_or_historical_profile_replaced": False, "all_input_correctness_proved": False,
        "hosted_json_selection_qualified": False, "whole_hcsn_forward": False,
        "paired_evaluation_producer": False, "durable_phase_cost_receipt": False,
        "model_quality_or_generalization": False, "model_queries": 0,
        "statistical_acceptance": False, "service_qualified": False,
    }
    path = output / "qualification.json"
    with path.open("x") as stream:
        stream.write(json.dumps(result, sort_keys=True, indent=2) + "\n")
    return path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--compiler-build", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    print(qualify(args.compiler_build.resolve(), args.output.resolve()))


if __name__ == "__main__":
    main()
