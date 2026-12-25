"""Explicit fixed-workload u64 leaf experiment. No installed service or release authority."""
from __future__ import annotations

import argparse
import ctypes
from hashlib import sha256
from io import BytesIO
import json
import os
from pathlib import Path
import platform
import random
import statistics
import subprocess
import time

from elftools.elf.elffile import ELFFile
import z3

import compare as ref
from prove import evaluate, query, require
from hepta.hia_machine_elf import write_elf_object
from hepta.hia_machine_x64 import Code
from hepta.hia_safe_core_x64 import decode


# The Agent supplies one action per nonconstant op. This is a preselected
# accumulator layout. There is no search, default substitution or spill path.
PLANS = {"add7": ["lea_argument"],
         "quadratic": ["copy_and_square", "add_immediate"],
         "iterate": ["copy_and_square", "add_immediate"] + ["square", "add_immediate"] * 31}


def generate(fn, actions):
    require(len(fn["blocks"]) == 1 and not fn["effects"] and fn["returns"] == ["u64"],
            "one pure leaf required")
    require(fn["params"] == [{"name": "x", "type": "u64"}], "unexpected parameter")
    block, = fn["blocks"]
    require(block["id"] == fn["entry"] and block["params"] == fn["params"], "entry mismatch")
    code = Code(alu_immediate="imm8_if_exact")
    location, constants, index = None, {}, 0
    for row in block["ops"]:
        out, = row["out"]
        require(out["type"] == "u64", "u64 only")
        args = row["args"]
        if row["op"] == "const":
            number = row["attrs"]["value"]
            require(type(number) is int and 0 <= number < 128, "unsigned small constant required")
            constants[out["name"]] = number
            continue
        require(index < len(actions), "missing action")
        action = actions[index]
        index += 1
        if action in ("lea_argument", "add_immediate"):
            require(row["op"] == "int.add.wrap" and args[1] in constants, "add/constant required")
            if action == "lea_argument":
                require(args[0] == "x", "argument required")
                code.lea("rax", "rdi", constants[args[1]])
            else:
                require(args[0] == location, "stale accumulator")
                code.alu_imm("add", "rax", constants[args[1]])
        elif action in ("square", "copy_and_square"):
            source = "x" if action == "copy_and_square" else location
            require(row["op"] == "int.mul.wrap" and args == [source, source], "wrong multiply")
            if action == "copy_and_square":
                code.mov_rr("rax", "rdi")
            code.imul("rax", "rax")
        else:
            raise ValueError("unknown action")
        location = out["name"]
    require(index == len(actions) and block["term"] == {"op": "ret", "values": [location]},
            "plan/return mismatch")
    code.ret()
    return bytes(code.data)


def model(code, x):
    # Decode the actual function body with the independent Safe Core decoder.
    # No branches, calls, memory accesses, flag reads or nonvolatile writes.
    instructions = list(decode(code).values())
    require(1 < len(instructions) <= 68 and instructions[-1].op == "ret", "bad return")
    rax = None
    for ins in instructions[:-1]:
        if ins.op == "mov" and ins.args == (0, 7):
            rax = x
        elif ins.op == "lea" and ins.args[:2] == (0, 7):
            rax = x + ins.args[-1]
        elif ins.op == "imul" and ins.args == (0, 0) and rax is not None:
            rax = rax * rax
        elif ins.op == "immediate_alu" and ins.args[:2] == ("add", 0) and rax is not None:
            rax = rax + ins.args[-1]
        else:
            raise ValueError("outside the fixed no-memory register subset")
    require(rax is not None, "return register missing")
    return rax, len(instructions)


def certify(raw, obj, canonical, specialized):
    elf = ELFFile(BytesIO(raw))
    require(elf["e_type"] == "ET_DYN" and elf["e_machine"] == "EM_X86_64", "wrong image")
    section = elf.get_section_by_name(".text")
    text = section.data()
    require(text == ELFFile(BytesIO(obj)).get_section_by_name(".text").data(), "text changed")
    require(all(s["sh_size"] == 0 for s in elf.iter_sections()
                if s["sh_type"] in {"SHT_REL", "SHT_RELA", "SHT_RELR"}), "relocation unexpected")
    require(not any((s["p_flags"] & 3) == 3 for s in elf.iter_segments()), "writable code")
    require(not any(s.name in (".init", ".fini", ".init_array", ".fini_array")
                    for s in elf.iter_sections()), "initialization outside model")
    dyn = elf.get_section_by_name(".dynsym")
    x = z3.BitVec("leaf_input", 64)
    rows, position = {}, 0
    for original, changed in zip(canonical["functions"], specialized["functions"], strict=True):
        name = original["name"]
        require(name == changed["name"] and name in PLANS, "symbol mismatch")
        symbol, = dyn.get_symbol_by_name(name)
        require(symbol["st_info"]["type"] == "STT_FUNC"
                and elf.get_section(symbol["st_shndx"]).name == ".text", "bad symbol")
        start = symbol["st_value"] - section["sh_addr"]
        end = start + symbol["st_size"]
        require(start == position and start < end <= len(text), "noncontiguous functions")
        position = end
        body = text[start:end]
        machine_value, count = model(body, x)
        outcomes = [query(machine_value, evaluate(fn, x)[0]) for fn in (original, changed)]
        require(outcomes == ["unsat", "unsat"], "difference or unknown")
        rows[name] = {"offset": start, "size": len(body), "instructions": count,
                      "text_sha256": sha256(body).hexdigest(), "different_return": outcomes}
    require(position == len(text) and set(rows) == set(PLANS), "missing text")
    return rows


def compile_leaf(out, base):
    start = time.monotonic_ns()
    raw = (ref.HERE / "kernels.hepta").read_text()
    canonical = ref.assemble_program(raw)
    specialized = ref.assemble_program(ref.specialization(raw))
    require(canonical.sha256 == base["canonical"]["core_sha256"]
            and specialized.sha256 == base["specialized"]["core_sha256"], "workload changed")
    original, changed = canonical.as_dict(), specialized.as_dict()
    text, symbols = bytearray(), []
    for fn in changed["functions"]:
        body = generate(fn, PLANS[fn["name"]])
        symbols.append({"name": fn["name"], "offset": len(text), "size": len(body), "global": True})
        text.extend(body)
    obj = write_elf_object(bytes(text), symbols, [])
    path = out / "leaf.so"
    (out / "leaf.o").write_bytes(obj)
    subprocess.run(["ld", "-shared", "-z", "noexecstack", "-z", "now", "-z", "relro",
                    "--build-id=none", "-o", path, out / "leaf.o"], check=True, timeout=20)
    build_time = time.monotonic_ns() - start
    raw = path.read_bytes()
    observation = certify(raw, obj, original, changed)
    proof_time = time.monotonic_ns() - start - build_time
    # Diagnostic negative controls never enter the loader.
    control = Code()
    control.lea("rax", "rdi", 8)
    control.ret()
    x = z3.BitVec("control_input", 64)
    require(query(model(bytes(control.data), x)[0], x + 7) == "sat", "wrong immediate undetected")
    try:
        generate(changed["functions"][1], ["copy_and_square", "square"])
    except ValueError:
        pass
    else:
        raise ValueError("invalid plan not refused")
    return {"object_sha256": sha256(obj).hexdigest(), "sha256": sha256(raw).hexdigest(),
            "producer_text_bytes": len(text), "build_ns": build_time,
            "certify_ns": proof_time, "bindings": observation, "plan": PLANS,
            "incorrect_immediate_sat": True, "invalid_plan_refused": True}


def run(out):
    require(platform.system() == "Linux" and platform.machine() == "x86_64", "Linux x86-64 only")
    require(not any(k.startswith("HEPTA_HIA_") for k in os.environ), "default producer required")
    out.mkdir(exist_ok=False, mode=0o700)
    paths = [ref.HERE / n for n in ("kernels.hepta", "kernels.cpp", "kernels.rs",
                                    "driver.c", "compare.py", "prove.py", "leaf_study.py")]
    hashes = {p.name: ref.digest(p) for p in paths}
    builds = ref.compile_all(out)
    builds["leaf"] = compile_leaf(out, builds)
    names = (*ref.ARMS, "leaf")
    cpu = min(os.sched_getaffinity(0))
    os.sched_setaffinity(0, {cpu})
    libraries = {}
    for arm, description in builds.items():
        filename = out / (arm + ".so")
        require(ref.digest(filename) == description["sha256"], "build drift")
        libraries[arm] = ctypes.CDLL(str(filename))
    fn, u64 = ref.U64_FN, ref.U64
    measure = libraries["driver"].measure
    measure.argtypes, measure.restype = [fn, u64, u64, ctypes.POINTER(u64)], u64
    rng = random.Random(62649)
    cases = [0, 1, 7, 1 << 32, 1 << 63, ref.MASK - 6, ref.MASK - 1, ref.MASK]
    cases.extend(rng.getrandbits(64) for _ in range(1016))
    report = {"schema": "hia.context-comparison.leaf-study.v1", "builds": builds,
              "cpu": cpu, "python": platform.python_version(), "solver": z3.get_version_string(),
              "machine": platform.machine(), "sources": hashes, "workloads": {},
              "rounds": 24, "input_cases_per_arm_and_function": len(cases),
              "production_backend_changed": False, "execution_authority": False,
              "whole_image_proved": False, "agent_cost_measured": False}
    for name, calls in ref.CALLS.items():
        funcs = {a: fn((name, libraries[a])) for a in names}
        expected = ELFFile(BytesIO((out / "leaf.so").read_bytes())).get_section_by_name(".text").data()
        span = builds["leaf"]["bindings"][name]
        body = expected[span["offset"]:span["offset"] + span["size"]]
        def check_loaded():
            require(ctypes.string_at(ctypes.cast(funcs["leaf"], ctypes.c_void_p), len(body)) == body,
                    "loaded function differs")
        check_loaded()
        result = u64()
        for function in funcs.values():
            for x in cases:
                require(function(x) == ref.oracle(name, x), "result mismatch")
            measure(function, 23, calls // 10, ctypes.byref(result))
        samples = []
        for i in range(report["rounds"]):
            order = list(names if i // 6 % 2 == 0 else reversed(names))
            order = order[i % 6:] + order[:i % 6]
            seed = rng.getrandbits(64)
            row = {"seed": seed, "order": order, "ns": {}, "outputs": {}}
            for arm in order:
                row["ns"][arm] = measure(funcs[arm], seed, calls, ctypes.byref(result))
                row["outputs"][arm] = result.value
            require(len(set(row["outputs"].values())) == 1, "timed outputs disagree")
            samples.append(row)
        check_loaded()
        medians = {a: statistics.median(r["ns"][a] for r in samples) / calls for a in names}
        report["workloads"][name] = {"calls_per_sample": calls, "samples": samples,
            "leaf_body_equal_before_after": True, "median_ns_per_call": medians}
        print(name, medians, flush=True)
    require(all(hashes[p.name] == ref.digest(p) for p in paths), "source drift")
    require(all(d["sha256"] == ref.digest(out / (a + ".so")) for a, d in builds.items()), "binary drift")
    (out / "report.json").write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    run(parser.parse_args().output.resolve())
