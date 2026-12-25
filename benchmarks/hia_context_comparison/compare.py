"""Linux x86-64, fixed scalar ABI. Run in a fresh process on a quiet host."""
from __future__ import annotations

import argparse
import ctypes
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import random
import statistics
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_machine_plan import MACHINE_V5, validate_plan
from hepta.hia_program_native import compile_program_machine, emit_program_machine

MASK = (1 << 64) - 1
U64 = ctypes.c_uint64
U64_FN = ctypes.CFUNCTYPE(U64, U64)
ARMS = ("canonical", "v5", "specialized", "cpp", "rust")
CALLS = {"add7": 2000000, "quadratic": 1200000, "iterate": 100000}
ROUNDS = 20


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def oracle(name, x):
    if name == "add7":
        return (x + 7) & MASK
    for _ in range({"quadratic": 1, "iterate": 32}[name]):
        x = (x * x + 7) & MASK
    return x


def specialization(text):
    # A separate, deliberately authored source for the known 32-trip workload.
    prefix = text[:text.index("  rounds:u64")]
    rows = ["  seven:u64 = const 7"]
    prev = "x"
    for i in range(32):
        rows.extend([f"  sq{i}:u64 = int.mul.wrap({prev},{prev})",
                     f"  y{i}:u64 = int.add.wrap(sq{i},seven)"])
        prev = f"y{i}"
    return prefix + "\n".join(rows) + f"\n  ret({prev})\nend\n"


def authored_plan(program, specialized):
    registers = {"add7": {"x": "r8", "answer": "r9"},
                 "quadratic": {"x": "r8", "squared": "r9", "answer": "r8"}}
    if specialized:
        registers["iterate"] = {"x": "r8", "seven": "r12",
                                **{f"sq{i}": "r9" for i in range(32)},
                                **{f"y{i}": "r8" for i in range(32)}}
    else:
        registers["iterate"] = {
            "x": "r8", "rounds": "r9", "value": "r8", "count": "r9",
            "square": "r12", "next": "r8", "remaining": "r12", "again": "r9",
            "answer": "r8",
        }
    return validate_plan(program, {
        "schema": MACHINE_V5, "core_sha256": program.sha256, "block_order": {},
        "function_order": list(CALLS), "function_alignment": 1,
        "scratch_registers": {"r10": "r10", "r11": "r11"},
        "instruction_selection": {"move_immediate": "mov32_if_exact",
                                  "alu_immediate": "imm8_if_exact", "scalar_select": "cmov_scalar"},
        "value_registers": registers,
    })


def compile_all(out):
    builds = {}
    raw = (HERE / "kernels.hepta").read_text()
    for arm in ARMS[:3]:
        started = time.monotonic_ns()
        text = specialization(raw) if arm == "specialized" else raw
        program = assemble_program(text)
        plan = None if arm == "canonical" else authored_plan(program, arm == "specialized")
        image = emit_program_machine(program, machine_plan=plan)
        path = out / (arm + ".so")
        compile_program_machine(image, program=program, output=path, linker="ld", machine_plan=plan)
        builds[arm] = {"build_ns": time.monotonic_ns() - started,
                       "core_sha256": program.sha256, "plan": plan,
                       "implementation_sha256": image.implementation_sha256,
                       "object_sha256": image.sha256, "producer_text_bytes": len(image.text_bytes),
                       "sha256": digest(path), "frame_bytes": dict(image.function_frames)}
    commands = {
        "cpp": ["g++", "-O3", "-std=c++17", "-fPIC", "-shared", "kernels.cpp"],
        "rust": ["rustc", "--edition=2021", "-C", "opt-level=3", "-C", "panic=abort",
                 "--crate-type=cdylib", "kernels.rs"],
        "driver": ["gcc", "-O3", "-std=c11", "-fPIC", "-shared", "driver.c"],
    }
    for arm, command in commands.items():
        path = out / (arm + ".so")
        version = subprocess.check_output([command[0], "--version"], text=True).splitlines()[0]
        started = time.monotonic_ns()
        subprocess.run([*command, "-o", str(path)], cwd=HERE, timeout=90, check=True)
        builds[arm] = {"build_ns": time.monotonic_ns() - started,
                       "version": version, "command": command, "sha256": digest(path)}
    return builds


def run(out):
    if platform.system() != "Linux" or platform.machine() != "x86_64":
        raise RuntimeError("Linux x86-64 required")
    if any(name.startswith("HEPTA_HIA_") for name in os.environ):
        raise RuntimeError("use a clean default producer environment")
    out.mkdir(parents=True, exist_ok=False, mode=0o700)
    paths = [HERE / name for name in ("kernels.hepta", "kernels.cpp", "kernels.rs", "compare.py", "driver.c")]
    sources = {p.name: digest(p) for p in paths}
    builds = compile_all(out)
    if builds["canonical"]["core_sha256"] != builds["v5"]["core_sha256"]:
        raise RuntimeError("plan comparison changed Core")
    cpu = min(os.sched_getaffinity(0))
    os.sched_setaffinity(0, {cpu})
    libraries = {name: ctypes.CDLL(str(out / (name + ".so"))) for name in builds}
    measure = libraries["driver"].measure
    measure.argtypes, measure.restype = [U64_FN, U64, U64, ctypes.POINTER(U64)], U64
    generator = random.Random(62649)
    cases = [0, 1, 7, 1 << 32, 1 << 63, MASK - 6, MASK - 1, MASK]
    cases.extend(generator.getrandbits(64) for _ in range(1016))
    report = {"schema": "hia.context-comparison.v1", "sources": sources, "builds": builds,
              "cpu": cpu, "machine": platform.machine(), "python": platform.python_version(),
              "input_cases_per_arm_and_function": len(cases), "rounds": ROUNDS, "workloads": {},
              "scope": "one host, dependent C ABI calls, synthetic unsigned arithmetic",
              "whole_program_equivalence_proved": False, "agent_cost_measured": False}
    for name, calls in CALLS.items():
        functions = {arm: U64_FN((name, libraries[arm])) for arm in ARMS}
        for x in cases:
            expected = oracle(name, x)
            for arm, function in functions.items():
                if function(x) != expected:
                    raise RuntimeError(f"result mismatch {name} {arm} {x}")
        result = U64()
        for function in functions.values():
            measure(function, 23, calls // 10, ctypes.byref(result))
        samples = []
        for i in range(ROUNDS):
            seed = generator.getrandbits(64)
            order = list(ARMS if (i // len(ARMS)) % 2 == 0 else reversed(ARMS))
            shift = i % len(order)
            order = order[shift:] + order[:shift]
            sample = {"seed": seed, "order": order, "ns": {}, "outputs": {}}
            for arm in order:
                elapsed = measure(functions[arm], seed, calls, ctypes.byref(result))
                sample["ns"][arm] = elapsed
                sample["outputs"][arm] = result.value
            if len(set(sample["outputs"].values())) != 1:
                raise RuntimeError(f"timed outputs differ {name} {i}")
            samples.append(sample)
        medians = {arm: statistics.median(row["ns"][arm] for row in samples) / calls for arm in ARMS}
        report["workloads"][name] = {"calls_per_sample": calls, "median_ns_per_call": medians,
                                      "samples": samples}
        print(name, medians, flush=True)
    if any(digest(p) != sources[p.name] for p in paths):
        raise RuntimeError("source changed")
    if any(digest(out / (arm + ".so")) != build["sha256"] for arm, build in builds.items()):
        raise RuntimeError("artifact changed")
    (out / "report.json").write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    run(parser.parse_args().output.resolve())
