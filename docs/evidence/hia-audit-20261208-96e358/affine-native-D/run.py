"""Actual v95 B3 affine ABI comparison; finite evidence, no language-wide claim."""
from __future__ import annotations
import argparse
import base64
import csv
from datetime import datetime, timezone
from hashlib import sha256
import io
import json
import os
from pathlib import Path
import platform
import random
import shutil
import statistics
import subprocess
import sys
import time

EXPECTED_HEAD = "d5e29598a4834e65e283099c20b3cfb6cb69c0e2"
EXPECTED_B3 = "0cd520f5960a879313d4f93c760b00db5ca73988d41b30b1cc4ee8c66014dad2"
EXPECTED_COLD = "036677d25fe6d5e14fde0b375a50dc266d20684641db17d63823e440b3ad5f29"


def pin(path):
    raw = Path(path).read_bytes()
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--compiler", type=Path, required=True)
    parser.add_argument("--cold", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--rustc", type=Path)
    parser.add_argument("--rust-sysroot", type=Path)
    args = parser.parse_args()
    source = args.source.resolve()
    out = args.output.resolve()
    out.mkdir(mode=0o700, parents=True, exist_ok=False)
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(source))
    commands = []

    def write(name, value):
        (out / name).write_text(json.dumps(value, indent=2, sort_keys=True) + "\n")

    def command(argv, timeout=60, cwd=out):
        started = time.monotonic_ns()
        result = subprocess.run([str(x) for x in argv], cwd=cwd, capture_output=True,
                                text=True, timeout=timeout)
        commands.append({"argv": [str(x) for x in argv], "elapsed_ns": time.monotonic_ns()-started,
                         "returncode": result.returncode, "stdout": result.stdout, "stderr": result.stderr})
        write("commands.private.json", commands)
        result.check_returncode()
        return result.stdout

    assert command(["git", "rev-parse", "HEAD"], cwd=source).strip() == EXPECTED_HEAD
    assert not command(["git", "status", "--porcelain", "--untracked-files=no"], cwd=source).strip()
    assert pin(args.compiler)["sha256"] == EXPECTED_B3
    assert pin(args.cold)["sha256"] == EXPECTED_COLD
    from tools.qualify_hia_selfhost import compile_stage
    from hepta.hia_agent_assembly import assemble_program
    from hepta.hia_program import execute_program
    pinned_paths = ["tools/qualify_hia_selfhost.py", "tools/hia_selfhost_child.py",
                    "hepta/hia_agent_assembly.py", "hepta/hia_program.py",
                    "hepta/hia_program_runtime.py"]
    before = {p: pin(source / p) for p in pinned_paths}
    started_at = datetime.now(timezone.utc).isoformat()
    driver_source = Path(__file__).with_name("driver.c")
    shutil.copyfile(driver_source, out / "driver.c")
    variants = []
    for label, body in (
        ("hia_add_native_B3", "  twice:u8 = int.add.wrap(x,x)\n  triple:u8 = int.add.wrap(twice,x)\n"),
        ("hia_mul_native_B3", "  factor:u8 = const() {\"value\":3}\n  triple:u8 = int.mul.wrap(x,factor)\n"),
    ):
        assembly = ("hia-asm.v1 hepta.hia.program.v9 affine_native\nexports(affine)\n"
                    "fn affine(x:u8) -> (u8) effects() entry(start)\nblock start(x:u8)\n"
                    + body + "  one:u8 = const() {\"value\":1}\n"
                    "  answer:u8 = int.add.wrap(triple,one)\n  ret(answer)\nend\n").encode()
        (out / (label + ".hepta")).write_bytes(assembly)
        program = assemble_program(assembly)
        write(label + ".core.json", program.as_dict())
        for value in range(256):
            observed = execute_program(program, "affine", [value])
            assert observed["status"] == "returned" and observed["values"] == [(3*value+1) & 255]
        obj, receipt = compile_stage(out, label, args.compiler, assembly, output_extension=".o")
        shared = out / (label + ".so")
        command(["ld", "-shared", "-z", "defs", "-z", "noexecstack", "-z", "relro", "-z", "now",
                 "--build-id=none", obj.name, "-o", shared.name])
        disassembly = command(["objdump", "-d", "--disassemble=affine", shared.name])
        (out / (label + ".disassembly.txt")).write_text(disassembly)
        variants.append({"label": label, "artifact": shared.name, "artifact_pin": pin(shared),
                         "object_pin": pin(obj), "assembly_pin": pin(out / (label + ".hepta")),
                         "emission_owner": "actual fresh-cold HIA B3", "compiler_pin": pin(args.compiler),
                         "compiler_observation_pin": pin(out / (label + ".receipt.json")),
                         "independent_final_machine_refinement_performed": False})
    cpp = '#include <cstdint>\nextern "C" std::uint8_t affine(std::uint8_t x) { return static_cast<std::uint8_t>(3u*static_cast<unsigned>(x)+1u); }\n'
    (out / "affine.cpp").write_text(cpp)
    cpp_flags = ["-std=c++20", "-O3", "-flto", "-march=x86-64", "-mtune=generic", "-fPIC", "-shared", "-fno-exceptions", "-fno-rtti", "-Wl,--build-id=none"]
    command(["g++", *cpp_flags, "affine.cpp", "-o", "cpp_gcc_o3_lto.so"])
    variants.append({"label": "cpp_gcc_o3_lto", "artifact": "cpp_gcc_o3_lto.so", "artifact_pin": pin(out / "cpp_gcc_o3_lto.so"), "flags": cpp_flags})
    (out / "cpp_gcc_o3_lto.disassembly.txt").write_text(command(["objdump", "-d", "--disassemble=affine", "cpp_gcc_o3_lto.so"]))
    rust_version = None
    if args.rustc:
        rust = '#![no_std]\n#[no_mangle]\npub extern "C" fn affine(x: u8) -> u8 { x.wrapping_mul(3).wrapping_add(1) }\n#[panic_handler]\nfn panic(_: &core::panic::PanicInfo) -> ! { loop {} }\n'
        (out / "affine.rs").write_text(rust)
        rust_flags = ["--crate-type", "cdylib", "--edition", "2021", "-C", "opt-level=3", "-C", "lto=fat", "-C", "codegen-units=1", "-C", "panic=abort", "-C", "target-cpu=x86-64", "-C", "link-arg=-Wl,--build-id=none"]
        sysroot = ["--sysroot", str(args.rust_sysroot)] if args.rust_sysroot else []
        rust_version = command([args.rustc, *sysroot, "--version", "--verbose"])
        command([args.rustc, *sysroot, *rust_flags, "affine.rs", "-o", "rust_o3_lto.so"])
        variants.append({"label": "rust_o3_lto", "artifact": "rust_o3_lto.so", "artifact_pin": pin(out / "rust_o3_lto.so"), "flags": rust_flags})
        (out / "rust_o3_lto.disassembly.txt").write_text(command(["objdump", "-d", "--disassemble=affine", "rust_o3_lto.so"]))
    command(["gcc", "-O3", "-std=c11", "driver.c", "-ldl", "-o", "driver"])
    cpus = sorted(os.sched_getaffinity(0))
    cpu = cpus[-1]
    os.sched_setaffinity(0, {cpu})
    raw = command([out / "driver", *[str(out / v["artifact"]) for v in variants]], timeout=120)
    (out / "measurements.csv").write_text(raw)
    rows = list(csv.DictReader(io.StringIO(raw)))
    assert len(rows) == 31 * len(variants)
    by_round = {i: {} for i in range(31)}
    for row in rows:
        r, v, calls = int(row["round"]), int(row["variant"]), int(row["calls"])
        assert calls == 2000000 and v not in by_round[r]
        by_round[r][v] = int(row["elapsed_ns"]) / calls
        # Compute a complete orbit in the independently specified u8 map.
        initial = (r*7+5) & 255
        orbit = [initial]
        value = (3*initial+1) & 255
        while value != initial:
            assert value not in orbit and len(orbit) < 256
            orbit.append(value)
            value = (3*value+1) & 255
        assert int(row["result"]) == orbit[calls % len(orbit)]
    cpp_index = next(i for i,v in enumerate(variants) if v["label"] == "cpp_gcc_o3_lto")
    rng = random.Random(729412)
    for i, v in enumerate(variants):
        values = [by_round[r][i] for r in range(31)]
        ratios = [by_round[r][i] / by_round[r][cpp_index] for r in range(31)]
        boot = sorted(statistics.median(rng.choices(ratios, k=31)) for _ in range(10000))
        v.update(median_ns_per_call=statistics.median(values), min_ns_per_call=min(values), max_ns_per_call=max(values),
                 paired_median_ratio_to_cpp=statistics.median(ratios), paired_ratio_bootstrap_95_percent=[boot[249], boot[9749]])
    after = {p: pin(source / p) for p in pinned_paths}
    assert before == after and pin(args.compiler)["sha256"] == EXPECTED_B3
    assert not command(["git", "status", "--porcelain", "--untracked-files=no"], cwd=source).strip()
    report = {"schema": "hia-audit.actual-native-affine-abi.v1", "passed_finite_semantics": True,
              "source_commit": EXPECTED_HEAD, "source_stable": True, "source_pins_before": before, "source_pins_after": after,
              "compiler": pin(args.compiler), "cold": pin(args.cold), "started_at": started_at,
              "finished_at": datetime.now(timezone.utc).isoformat(), "semantic_domain": "affine(x)=(3*x+1) modulo 256; all 256 inputs for every actual loaded image",
              "timing_protocol": {"rounds": 31, "calls_per_variant_round": 2000000, "warmup_calls": 200000,
                                  "order": "deterministically shuffled each round with seed 764391", "clock": "CLOCK_MONOTONIC_RAW",
                                  "driver": "same unresolved function-pointer ABI call loop", "cpu_affinity": cpu},
              "environment": {"platform": platform.platform(), "python": platform.python_version(),
                              "g++": command(["g++", "--version"]).splitlines()[0], "gcc": command(["gcc", "--version"]).splitlines()[0],
                              "rustc": rust_version}, "variants": variants, "rust_comparison_performed": bool(args.rustc),
              "limitations": ["One scalar ABI microbenchmark, not whole programs or a universal language ranking.",
                              "Host CPU pinned but not reserved; frequency and co-tenancy are uncontrolled.",
                              "Both HIA sources use the current B3 canonical lowering, with explicit source-level add/mul alternatives.",
                              "The independent VM and loaded images exhaustively cover u8 inputs; no complete ISA/compiler proof is claimed.",
                              "Search, model, build, proof, installation and cold-start costs are excluded from per-call timing.",
                              "The Python observation harness invokes the actual native HIA compiler; GNU ld links its produced ELF object."]}
    write("OBSERVED.json", report)
    binaries = {p.name: {**pin(p), "base64": base64.b64encode(p.read_bytes()).decode()} for p in out.iterdir() if p.suffix in (".o", ".so") or p.name == "driver"}
    write("artifacts-base64.json", binaries)
    print(json.dumps({"passed_finite_semantics": True, "variants": variants, "report": str(out / "OBSERVED.json")}, indent=2), flush=True)


if __name__ == "__main__":
    main()
