"""Matched, interleaved timing of five out-of-line implementations on Linux x86-64."""
from __future__ import annotations

from contextlib import ExitStack
import argparse
import ctypes
import _ctypes
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import random
from statistics import median, quantiles
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))

from hepta.hia_agent_assembly import assemble_program
from hepta.hia_machine_plan import MACHINE_V5
from hepta.hia_native_differential import _pin_native_artifact
from hepta.hia_program import execute_program
from hepta.hia_program_native import compile_program_machine, emit_program_machine
from hepta.hia_safe_core import ARTIFACT_OBLIGATIONS, validate_safe_core_artifact
from hepta.hia_safe_core_leaf_elf import LEAF_LAYOUT
from hepta.hia_safe_core_loaded import bind_loaded_safe_core_artifact
from hepta.hia_scalar_leaf import PLAN_SCHEMA_V2, PROFILE_V2, build_verified_scalar_leaf, emit_scalar_leaf
from tools.qualify_hia_machine_registers import explicit_plan

CASES = ("offset", "affine", "mix")
METHODS = ("direct", "v5", "leaf_v2", "rust", "cpp")
RUST = ["--edition=2021", "--crate-type=lib", "--emit=obj", "-Copt-level=3", "-Ctarget-cpu=x86-64",
        "-Cpanic=abort", "-Crelocation-model=pic", "-Ccodegen-units=1"]
CPP = ["-std=c++17", "-O3", "-march=x86-64", "-mtune=generic", "-fPIC", "-c"]
SHARED = ["-m", "elf_x86_64", "-shared", "-z", "defs", "-z", "noexecstack",
          "-z", "relro", "-z", "now", "--build-id=none", "--hash-style=both"]
U64 = ctypes.c_uint64


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def run(*args):
    return subprocess.run(args, check=True, cwd=HERE, text=True, stdout=subprocess.PIPE,
                          timeout=60).stdout


def plans(program):
    # These three fixed programs alternate one literal and one binary operation.
    # Use three non-overlapping value registers, including the input at index 0.
    ops = program.as_dict()["functions"][0]["blocks"][0]["ops"]
    names = ["x"] + [op["out"][0]["name"] for op in ops]
    registers = {name: ("r8", "r9", "rdx")[i % 3] for i, name in enumerate(names)}
    v5 = {name: "r12" if reg == "rdx" else reg for name, reg in registers.items()}
    plan = explicit_plan(program, {"calculate": v5}, compact=True)
    plan["schema"] = MACHINE_V5
    forms, constants = {}, {}
    for literal, op in zip(ops[::2], ops[1::2], strict=True):
        name = literal["out"][0]["name"]
        require(literal["op"] == "const" and op["args"][1] == name, "unreviewed operation order")
        multiply = op["op"] == "int.mul.wrap"
        constants[name] = "materialize64" if multiply else "embedded_only"
        immediate = "rhs_simm8" if literal["attrs"]["value"] <= 127 else "rhs_simm32"
        forms[op["out"][0]["name"]] = "register" if multiply else immediate
    leaf = {"schema": PLAN_SCHEMA_V2, "profile": PROFILE_V2, "core_sha256": program.sha256,
            "value_registers": registers, "constant_forms": constants, "operation_forms": forms}
    return {"direct": None, "v5": plan, "leaf_v2": leaf}


def build(method, case, path, program, plan):
    if method in ("rust", "cpp"):
        obj = path.with_suffix(".o")
        if method == "rust":
            run("rustc", *RUST, "--cfg", case, "kernel.rs", "-o", obj)
        else:
            run("g++", *CPP, "-D" + case.upper(), "kernel.cpp", "-o", obj)
        run("ld", *SHARED, obj, "-o", path)
        return None, None, None
    if method == "leaf_v2":
        image = emit_scalar_leaf(program, machine_plan=plan)
        receipt = build_verified_scalar_leaf(program, path, machine_plan=plan)
        validation, layout = receipt["validation"], LEAF_LAYOUT
    else:
        image = emit_program_machine(program, machine_plan=plan)
        compile_program_machine(image, program=program, output=path, linker="ld", machine_plan=plan)
        validation = validate_safe_core_artifact(program, image.object_bytes, path.read_bytes())
        layout = None
    require(validation["ok"] and validation["complete"] and validation["core_sha256"] == program.sha256
            and tuple((r["name"], r["result"]) for r in validation["obligations"]) == ARTIFACT_OBLIGATIONS,
            "incomplete Safe Core proof")
    return image.object_bytes, validation, layout


def load(method, case, work, program, plan, stack):
    path = work / (method + ".so")
    obj, proof, layout = build(method, case, path, program, plan)
    binary, _, fd = _pin_native_artifact(path)
    stack.callback(os.close, fd)
    library = ctypes.CDLL(f"/proc/self/fd/{fd}", mode=os.RTLD_LOCAL | os.RTLD_NOW)
    stack.callback(_ctypes.dlclose, library._handle)
    fn = library.calculate
    fn.argtypes, fn.restype = [U64], U64
    text = path.with_suffix(".text")
    run("objcopy", "-O", "binary", "--only-section=.text", path, text)
    data = text.read_bytes()
    require(data and binary == path.read_bytes(), "ELF text capture differs")
    row = {"text_bytes": len(data), "text_sha256": sha256(data).hexdigest(),
           "image_sha256": sha256(binary).hexdigest()}

    def observe():
        live = bind_loaded_safe_core_artifact(obj, binary, "calculate", fd, fn, artifact_layout=layout)
        require(live["image_binding"] == proof["image_binding"], "proof and loaded bytes differ")
        return live

    if proof is not None:
        row["smt_profile"] = proof["profile"]
        row["obligations"] = [r["result"] for r in proof["obligations"]]
        row["plan"] = plan
        before = observe()

        def recheck():
            require(observe() == before, "loaded mapping changed")
            row["matched_live_mapping_before_and_after"] = True

        stack.callback(recheck)
    return fn, row


def runner(work):
    path = work / "timer.so"
    run("gcc", "-O3", "-std=gnu11", "-shared", "-fPIC", "runner.c", "-o", path)
    lib = ctypes.CDLL(str(path))
    lib.check.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_uint8)]
    lib.check.restype = ctypes.c_int
    lib.elapsed.argtypes = [ctypes.c_void_p, U64, U64, ctypes.POINTER(U64)]
    lib.elapsed.restype = ctypes.c_int64
    return lib


def orders(rounds, seed):
    # Balance position and immediate predecessor in each ten-round group.
    rng = random.Random(seed)
    for _ in range(rounds // 10):
        base = list(METHODS)
        rng.shuffle(base)
        block = []
        for shift in range(5):
            row = [base[(shift + i) % 5] for i in (0, 1, 4, 2, 3)]
            block.extend((row, row[::-1]))
        rng.shuffle(block)
        yield from block


def summary(values):
    q1, _, q3 = quantiles(values, n=4, method="inclusive")
    return {"median": median(values), "q1": q1, "q3": q3}


def measure(timer, functions, expected, count, rounds, seed):
    array = (ctypes.c_uint8 * 256)(*expected)
    for method, fn in functions.items():
        mismatch = timer.check(fn, array)
        require(mismatch == 0, f"{method} disagreed with Core at case {mismatch}")
    expected_sum = sum(expected) * (count // 256)
    checksum = U64()

    def timed(method, salt):
        ns = timer.elapsed(functions[method], count, salt, ctypes.byref(checksum))
        require(ns > 0 and checksum.value == expected_sum, "timer or batch checksum failed")
        return ns

    for method in METHODS:
        timed(method, 0)
    samples = []
    for i, order in enumerate(orders(rounds, seed)):
        salt = (i * 71 + seed) & 255
        samples.append({"order": order, "salt": salt, "ns": {m: timed(m, salt) for m in order}})
    stats = {}
    for m in METHODS:
        stats[m] = {"ns_per_call": summary([s["ns"][m] / count for s in samples]),
                    "paired_time_ratios": {
                        ref: summary([s["ns"][m] / s["ns"][ref] for s in samples])
                        for ref in ("cpp", "rust", "direct") if ref != m}}
    return {"stats": stats, "batch_checksum": expected_sum, "samples": samples}


def compare(case, count, rounds, seed):
    source = (HERE / (case + ".hepta")).read_bytes()
    program = assemble_program(source)
    choices = plans(program)
    expected = [execute_program(program, "calculate", [x])["result"] for x in range(256)]
    functions, images = {}, {}
    with TemporaryDirectory() as folder, ExitStack() as stack:
        work = Path(folder).resolve()
        timer = runner(work)
        for method in METHODS:
            functions[method], images[method] = load(method, case, work, program, choices.get(method), stack)
        result = measure(timer, functions, expected, count, rounds, seed)
    return {"core_sha256": program.sha256, "images": images, "checks_per_image": 1024, **result}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cpu", type=int)
    parser.add_argument("--calls", type=int, default=2**20)
    parser.add_argument("--rounds", type=int, default=30)
    parser.add_argument("--seed", type=int, default=617)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    require(platform.system() == "Linux" and platform.machine() == "x86_64", "need Linux x86-64")
    require(256 <= args.calls <= 2**28 and args.calls % 256 == 0, "calls must be a bounded multiple of 256")
    require(10 <= args.rounds <= 1000 and args.rounds % 10 == 0, "rounds must be a multiple of 10")
    affinity = os.sched_getaffinity(0)
    cpu = min(affinity) if args.cpu is None else args.cpu
    require(cpu in affinity, "CPU is outside allowed affinity")
    require(not args.output.exists(), "choose a fresh output file")
    report = {"schema": "hia.scalar-comparison.v1", "calls_per_batch": args.calls,
              "rounds": args.rounds, "seed": args.seed, "cpu": cpu,
              "cpu_model": next((v.split(":", 1)[1].strip() for v in Path("/proc/cpuinfo")
                                 .read_text().splitlines() if v.startswith("model name")), "unknown"),
              "tools": {exe: run(exe, "--version").splitlines()[0]
                        for exe in ("rustc", "g++", "gcc", "ld", "objcopy")},
              "flags": {"rustc": RUST, "g++": CPP, "link_baselines": SHARED},
              "sources": {f: sha256((HERE / f).read_bytes()).hexdigest()
                          for f in ["compare.py", "runner.c", "kernel.cpp", "kernel.rs",
                                    *[case + ".hepta" for case in CASES]]},
              "cases": {}}
    try:
        os.sched_setaffinity(0, {cpu})
        require(os.sched_getaffinity(0) == {cpu}, "single CPU affinity required")
        for case in CASES:
            row = report["cases"][case] = compare(case, args.calls, args.rounds, args.seed)
            for method, fields in row["stats"].items():
                timing = fields["ns_per_call"]
                print(f"{case:7s} {method:7s} {row['images'][method]['text_bytes']:4d} B "
                      f"{timing['median']:.3f} [{timing['q1']:.3f}, {timing['q3']:.3f}] ns/call")
    finally:
        os.sched_setaffinity(0, affinity)
    with args.output.open("x", encoding="utf-8") as stream:
        json.dump(report, stream, sort_keys=True, indent=2)
        stream.write("\n")


if __name__ == "__main__":
    main()
