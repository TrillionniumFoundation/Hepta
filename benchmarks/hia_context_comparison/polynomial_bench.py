"""Same compiled inputs and scalar ABI for unchanged and rewritten polynomials."""
from hashlib import sha256
from pathlib import Path
import ctypes
import json
import os
import platform
import random
import statistics
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from agent_pair import HEPTA, digest, require, plan_for
from polynomial_rewrite import prepare, horner, render, reduce_expression

U8 = ctypes.c_uint8
Function = ctypes.CFUNCTYPE(U8, U8)
N = 250000
ROUNDS = 24


def source(language, coefficients):
    if language == "cpp":
        lines = ['#include <cstdint>', 'extern "C" std::uint8_t transform(std::uint8_t x) {',
                 f'  std::uint8_t y = {coefficients[0]};']
        lines += [f'  y = static_cast<std::uint8_t>(y*x+{k});' for k in coefficients[1:]]
        return "\n".join(lines + ['  return y;', '}', ''])
    require(language == "rust", "language")
    lines = ['#[no_mangle]', 'pub extern "C" fn transform(x: u8) -> u8 {',
             f'  let mut y: u8 = {coefficients[0]};']
    lines += [f'  y = y.wrapping_mul(x).wrapping_add({k});' for k in coefficients[1:]]
    return "\n".join(lines + ['  y', '}', ''])


def build(out, details):
    from hepta.hia_agent_assembly import assemble_program
    from hepta.hia_program_native import emit_program_machine, compile_program_machine
    tools = {"cpp": ["g++", "-O3", "-std=c++17", "-fPIC", "-shared"],
             "rust": ["rustc", "--edition=2021", "--crate-type=cdylib", "-C", "opt-level=3",
                      "-C", "panic=abort"], "driver": ["gcc", "-O3", "-std=c11", "-fPIC", "-shared"]}
    versions = {k: subprocess.check_output([v[0], "--version"], text=True).splitlines()[0]
                for k, v in tools.items()}
    versions["linker"] = subprocess.check_output(["ld", "--version"], text=True).splitlines()[0]
    subprocess.run(tools["driver"] + ["driver_u8.c", "-o", str(out / "driver.so")], cwd=HERE, check=True)
    products = {}
    for label, coefficients in (("long", list(range(7, 56))), ("short", reduce_expression())):
        program = assemble_program(render(coefficients))
        require(program.sha256 == details["baseline_core" if label == "long" else "candidate_core"], "program")
        for arm in ("canonical", "explicit", "cpp", "rust"):
            key = label + "_" + arm
            target = out / (key + ".so")
            facts = {}
            if arm in ("cpp", "rust"):
                path = out / (key + (".cpp" if arm == "cpp" else ".rs"))
                path.write_text(source(arm, coefficients))
                subprocess.run([*tools[arm], path.name, "-o", target.name], cwd=out, check=True, timeout=90)
                facts["source_sha256"] = digest(path.read_bytes())
            else:
                plan = None if arm == "canonical" else plan_for(program.sha256, len(coefficients) - 1)
                image = emit_program_machine(program, machine_plan=plan)
                compile_program_machine(image, program=program, output=target, machine_plan=plan, linker="ld")
                facts.update(core_sha256=program.sha256, text_bytes=len(image.text_bytes),
                             object_sha256=image.sha256, object_bytes=len(image.object_bytes))
            products[key] = dict(facts, sha256=digest(target.read_bytes()), library_bytes=target.stat().st_size)
    return tools, versions, products


def run(root, out, seed):
    require(platform.system() == "Linux" and platform.machine() == "x86_64", "Linux x86-64")
    details = prepare(root)
    out.mkdir(mode=0o700, exist_ok=False)
    tools, versions, products = build(out, details)
    cpu = min(os.sched_getaffinity(0))
    os.sched_setaffinity(0, {cpu})
    driver = ctypes.CDLL(str(out / "driver.so"))
    measure = driver.measure_u8
    measure.argtypes = (Function, U8, ctypes.c_uint32, ctypes.POINTER(U8))
    measure.restype = ctypes.c_uint64
    expected = bytes(horner(list(range(7, 56)), x) for x in range(256))
    handles = {name: ctypes.CDLL(str(out / (name + ".so"))) for name in products}
    functions = {name: Function(("transform", lib)) for name, lib in handles.items()}
    value = U8()
    for key, fn in functions.items():
        require(bytes(fn(x) for x in range(256)) == expected, key)
        measure(fn, 7, N // 10, ctypes.byref(value))
    rng = random.Random(seed)
    rows = []
    for _ in range(ROUNDS // len(functions)):
        order = list(functions)
        rng.shuffle(order)
        for offset in rng.sample(range(len(order)), len(order)):
            sequence = order[offset:] + order[:offset]
            start = rng.randrange(256)
            oracle = start
            for i in range(N):
                oracle = expected[(oracle + i) & 255]
            elapsed = {}
            for name in sequence:
                duration = measure(functions[name], start, N, ctypes.byref(value))
                require(duration > 0 and value.value == oracle, name + " dependent chain")
                elapsed[name] = duration
            rows.append({"seed": start, "order": sequence, "ns": elapsed, "last": oracle})
    report = {"hepta": HEPTA, "versions": versions, "commands": tools, "cpu": cpu, "seed": seed,
              "sources": {f: digest((HERE / f).read_bytes()) for f in
                         ("polynomial_bench.py", "polynomial_rewrite.py", "agent_pair.py", "driver_u8.c")},
              "products": products, "cases_per_arm": len(expected), "outputs_sha256": digest(expected),
              "calls_per_sample": N, "samples": rows, "metric": "ns per dependent indirect C ABI call"}
    print(json.dumps(report, sort_keys=True, indent=2))
    print({k: round(statistics.median(r["ns"][k] for r in rows) / N, 3) for k in functions}, file=sys.stderr)


if __name__ == "__main__":
    run(Path(sys.argv[1]), Path(sys.argv[2]).resolve(), int(sys.argv[3]))
