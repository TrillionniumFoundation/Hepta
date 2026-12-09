"""Build four affine artifacts by the admitted native B3, with no hosted emission.

Run in a complete, clean, exact source checkout. The native compiler and its
original cold admission stay separate from the later machine timing host.
"""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import time
import traceback


def pin(raw):
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}


def write_json(path, value):
    raw = (json.dumps(value, sort_keys=True, indent=2) + "\n").encode()
    with path.open("xb") as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())
    return pin(raw)


def source_bytes(abi, multiplication):
    if abi == "scalar":
        header = (
            "hia-asm.v1 hepta.hia.program.v8 affine_scalar_benchmark\n"
            "exports(affine)\n"
            "fn affine(x:u8) -> (u8) effects() entry(start)\n"
            "block start(x:u8)\n"
        )
        tail = "  ret(answer)\nend\n"
    else:
        header = (
            "hia-asm.v1 hepta.hia.program.v8 selfhost\n"
            "fn f0(s:readbuf,o:mutbuf,w:mutbuf) -> (u32) effects(read,write,trap) entry(start)\n"
            "block start(s:readbuf,o:mutbuf,w:mutbuf)\n"
            '  zero:usize = const() {"value":0}\n'
            "  x:u8 = buffer.load(s,zero)\n"
        )
        tail = (
            "  _ = buffer.store(o,zero,answer)\n"
            '  result:u32 = int.cast(answer) {"mode":"wrap"}\n'
            "  ret(result)\nend\n"
        )
    if multiplication:
        arithmetic = (
            '  factor:u8 = const() {"value":3}\n'
            "  product:u8 = int.mul.wrap(x,factor)\n"
            '  one:u8 = const() {"value":1}\n'
            "  answer:u8 = int.add.wrap(product,one)\n"
        )
    else:
        arithmetic = (
            "  twice:u8 = int.add.wrap(x,x)\n"
            "  triple:u8 = int.add.wrap(twice,x)\n"
            '  one:u8 = const() {"value":1}\n'
            "  answer:u8 = int.add.wrap(triple,one)\n"
        )
    return (header + arithmetic + tail).encode("ascii")


def git_identity(root):
    env = {k: v for k, v in os.environ.items() if not k.startswith(("GIT_", "PYTHON"))}
    env.update(GIT_NO_LAZY_FETCH="1", GIT_TERMINAL_PROMPT="0", GIT_OPTIONAL_LOCKS="0")
    def call(*args):
        return subprocess.check_output(
            ["/usr/bin/git", "--no-replace-objects", "-C", str(root), *args],
            env=env, timeout=30).decode().strip()
    return {"head": call("rev-parse", "HEAD"), "tree": call("rev-parse", "HEAD^{tree}"),
            "status": call("status", "--porcelain=v1", "--untracked-files=no")}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", required=True, type=Path)
    parser.add_argument("--expected-head", required=True)
    parser.add_argument("--expected-tree", required=True)
    parser.add_argument("--cold-report", required=True, type=Path)
    parser.add_argument("--cold-report-sha256", required=True)
    parser.add_argument("--compiler-sha256", required=True)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    assert sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize
    root = args.source.resolve(strict=True)
    cold = args.cold_report.resolve(strict=True)
    output = args.output.absolute()
    if output.is_relative_to(root):
        raise ValueError("benchmark evidence must be outside the frozen source checkout")
    expected = {"head": args.expected_head, "tree": args.expected_tree, "status": ""}
    if git_identity(root) != expected:
        raise ValueError("complete native benchmark source identity differs")
    for key in list(os.environ):
        if key.startswith("HEPTA_HIA_"):
            del os.environ[key]
    cold_raw = cold.read_bytes()
    if sha256(cold_raw).hexdigest() != args.cold_report_sha256:
        raise ValueError("cold report differs from the fixed benchmark input")
    sys.path.insert(0, str(root))
    from tools.hia_cold_compiler import compiler_from_cold_report, read_cold_build_inputs
    from tools.qualify_hia_selfhost import compile_stage, release_compiler_calls
    compiler = compiler_from_cold_report(cold)
    admitted = read_cold_build_inputs(cold)
    if (not admitted.native or admitted.source_head != args.expected_head
            or admitted.report["status"] != "NATIVE_COLD_SELFHOST_REPLAY_PASS"
            or compiler != admitted.compiler
            or sha256(admitted.compiler_bytes).hexdigest() != args.compiler_sha256):
        raise ValueError("matching current native compiler admission is incomplete")
    output.mkdir(mode=0o700, exist_ok=False)
    report = {
        "schema": "hia-audit.native-affine-artifacts.v1", "passed": False,
        "source_before": expected, "source_after": None,
        "compiler": {"path": str(compiler), **pin(admitted.compiler_bytes)},
        "cold_report": {"path": str(cold), **pin(cold_raw)},
        "native_original_admission_apis_passed": True,
        "source_manifest_members": len(admitted.sources),
        "producer": {"path": str(Path(__file__).resolve()), **pin(Path(__file__).read_bytes())},
        "python": sys.version, "artifacts": [],
        "semantic_domain": "u8 affine x -> (3*x+1) mod 256; buffer input/output valid and disjoint",
        "machine_plan_selection": "canonical native B3 compile_stage input; no explicit v2/v3/v4 plan applied",
        "language_wide_performance_claimed": False,
        "independent_actual_machine_proof_performed": False,
        "performance_measurements_executed": False,
        "whole_language_selfhosting_claimed": False,
    }
    write_json(output / "admission.json", report)
    started = time.monotonic_ns()
    try:
        with release_compiler_calls(cold_raw):
            for abi in ("scalar", "buffer"):
                for multiplication in (False, True):
                    label = "hia_" + abi + ("_mul" if multiplication else "_add")
                    raw = source_bytes(abi, multiplication)
                    folder = output / label
                    folder.mkdir(mode=0o700)
                    source = folder / "input.hia"
                    source.write_bytes(raw)
                    beginning = time.monotonic_ns()
                    image, receipt = compile_stage(
                        folder, "native-build", compiler, raw,
                        output_extension=".o" if abi == "scalar" else ".flat")
                    generated = image.read_bytes()
                    if (receipt["forbidden_compiler_modules_loaded"] != []
                            or receipt["status"] != "returned"
                            or receipt["abi_status"] != 0
                            or receipt["produced_sha256"] != sha256(generated).hexdigest()
                            or receipt["input_sha256"] != sha256(raw).hexdigest()
                            or receipt["artifact_sha256"] != args.compiler_sha256):
                        raise ValueError("native compiler observation does not match the selected input")
                    if abi == "scalar" and (generated[:4] != b"\x7fELF"
                                           or generated[16:20] != b"\x01\x00\x3e\x00"):
                        raise ValueError("scalar compiler output is not an x86-64 relocatable ELF")
                    receipt_path = folder / "native-build.receipt.json"
                    row = {
                        "label": label, "abi": abi,
                        "kind": "elf-object" if abi == "scalar" else "flat",
                        "symbol": "affine" if abi == "scalar" else "entry0",
                        "path": image.relative_to(output).as_posix(), **pin(generated),
                        "source": {"path": source.relative_to(output).as_posix(), **pin(raw)},
                        "receipt": {"path": receipt_path.relative_to(output).as_posix(),
                                    **pin(receipt_path.read_bytes())},
                        "native_compile_receipt": receipt,
                        "build_wall_ns": time.monotonic_ns() - beginning,
                    }
                    report["artifacts"].append(row)
                    write_json(output / (label + ".completed.json"), row)
                    print(json.dumps({"native_artifact_built": label, "bytes": len(generated)}), flush=True)
        admitted.unchanged()
        if cold.read_bytes() != cold_raw or git_identity(root) != expected:
            raise ValueError("native source/compiler/cold report changed during artifact construction")
        for row in report["artifacts"]:
            for record in (row, row["source"], row["receipt"]):
                if pin((output / record["path"]).read_bytes()) != {k: record[k] for k in ("bytes", "sha256")}:
                    raise ValueError("constructed benchmark input changed before publication")
        report.update(passed=True, source_after=expected, build_wall_ns=time.monotonic_ns() - started)
        write_json(output / "native-artifacts.json", report)
        print(json.dumps({"passed": True, "manifest": str(output / "native-artifacts.json"),
                          "manifest_pin": pin((output / "native-artifacts.json").read_bytes())}), flush=True)
    except BaseException:
        report.update(error=traceback.format_exc(), build_wall_ns=time.monotonic_ns() - started)
        write_json(output / "failed-build.json", report)
        raise


if __name__ == "__main__":
    main()
