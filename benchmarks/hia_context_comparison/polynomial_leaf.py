"""Explicit scalar code for a single checked u8 polynomial. Experimental only.

Compare the straight-line and even/odd plans on the exact same reduced Core.
Both plans use the direct HIA encoder. The small checker accepts a closed
integer subset with no memory operands, calls or control transfers before ret.
"""
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import ctypes
import json
import os
import platform
import random
import subprocess
import sys

from elftools.elf.elffile import ELFFile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import polynomial_bench as bench
from agent_pair import HEPTA, digest, require
from polynomial_rewrite import prepare, reduce_expression, render, horner


def code_for(program, mode, coefficients):
    from hepta.hia_machine_x64 import Code
    from hepta.hia_agent_assembly import assemble_program
    # Deliberately ineligible for arbitrary source. Reject any other Core.
    require(program.canonical_bytes == assemble_program(render(coefficients)).canonical_bytes
            and coefficients == reduce_expression() and len(coefficients) == 10, "fixed trace only")
    require(mode in ("chain", "split"), "explicit choice")
    code = Code(alu_immediate="imm8_if_exact")

    def step(accumulator, multiplier, constant):
        require(0 <= constant < 256, "byte coefficient")
        code.imul(accumulator, multiplier)
        code.alu_imm("add", accumulator, constant if constant < 128 else constant - 256)

    code.mov_imm("rax", coefficients[0])
    if mode == "chain":
        for term in coefficients[1:]:
            step("rax", "rdi", term)
    else:
        code.mov_imm("r8", coefficients[1])
        code.mov_rr("r9", "rdi")
        code.imul("r9", "rdi")
        for odd, even in zip(coefficients[2::2], coefficients[3::2], strict=True):
            step("rax", "r9", odd)
            step("r8", "r9", even)
        code.imul("rax", "rdi")
        code.add("rax", "r8")
    code.alu_imm("and", "rax", 255)
    code.ret()
    return bytes(code.data)


def check_instructions(text, program):
    from hepta.hia_safe_core_x64 import decode
    # The low byte projection commutes with addition and multiplication.
    # A register denotes a polynomial, constant term first. Intermediate
    # wrap modulo 2^64 preserves this same projection for arbitrary high bits.
    def plus(left, right):
        n = max(len(left), len(right))
        a, b = left + [0] * (n - len(left)), right + [0] * (n - len(right))
        return [(x + y) % 256 for x, y in zip(a, b, strict=True)]

    def times(left, right):
        items = [0] * (len(left) + len(right) - 1)
        require(len(items) <= 10, "out-of-profile degree")
        for i, a in enumerate(left):
            for j, b in enumerate(right):
                items[i+j] = (items[i+j] + a*b) % 256
        return items

    fn, = program.as_dict()["functions"]
    require(not fn["effects"] and fn["returns"] == ["u8"]
            and fn["params"] == [{"name": "x", "type": "u8"}], "pure byte input")
    block, = fn["blocks"]
    require(block["id"] == fn["entry"] and block["params"] == fn["params"], "entry")
    values = {"x": [0, 1]}
    for row in block["ops"]:
        out, = row["out"]
        require(out["type"] == "u8" and out["name"] not in values, "unique byte assignment")
        if row["op"] == "const":
            values[out["name"]] = [row["attrs"]["value"]]
        else:
            operator = {"int.add.wrap": plus, "int.mul.wrap": times}[row["op"]]
            values[out["name"]] = operator(*(values[arg] for arg in row["args"]))
    require(block["term"]["op"] == "ret", "ret")
    output, = block["term"]["values"]
    rows = list(decode(text).items())
    require(rows[0][0] == 0 and rows[-1][0] == len(text) - 1 and rows[-1][1].op == "ret"
            and rows[-2][1].op == "immediate_alu" and rows[-2][1].args == ("and", 0, 255),
            "masked return")
    regs = {7: [0, 1]}
    for offset, ins in rows[:-2]:
        args = ins.args
        if ins.op == "immediate_alu":
            op, dst, value = args
            require(op == "add" and -128 <= value < 128, "signed immediate")
            poly = plus(regs[dst], [value])
        else:
            dst, src = args
            if ins.op == "imm":
                poly = [src % 256]
            elif ins.op == "mov":
                poly = regs[src]
            elif ins.op == "imul":
                poly = times(regs[dst], regs[src])
            elif ins.op == "add":
                poly = plus(regs[dst], regs[src])
            else:
                raise ValueError("not in the leaf checker")
        require(dst in (0, 8, 9), "unexpected destination")
        regs[dst] = poly
    require(regs[0] == values[output], "wrong polynomial")
    return len(rows)


def leaf(out, key, mode, program, coefficients):
    from hepta.hia_machine_elf import write_elf_object
    text = code_for(program, mode, coefficients)
    symbols = [{"name": "transform", "offset": 0, "size": len(text), "global": True}]
    obj = write_elf_object(text, symbols, [])
    target = out / (key + ".so")
    source = out / (key + ".o")
    source.write_bytes(obj)
    subprocess.run(["ld", "-shared", "-z", "noexecstack", "-z", "now", "-z", "relro",
                    "--build-id=none", "-o", target, source], check=True, timeout=20)
    raw = target.read_bytes()
    elf = ELFFile(BytesIO(raw))
    require(elf["e_type"] == "ET_DYN" and elf["e_machine"] == "EM_X86_64", "shared")
    linked = elf.get_section_by_name(".text")
    symbol, = elf.get_section_by_name(".dynsym").get_symbol_by_name("transform")
    require(linked.data() == text == ELFFile(BytesIO(obj)).get_section_by_name(".text").data()
            and symbol["st_value"] == linked["sh_addr"] and symbol["st_size"] == len(text)
            and elf.get_section(symbol["st_shndx"]).name == ".text", "export")
    count = check_instructions(linked.data(), program)
    # Change a constant and require a semantic refusal, without executing it.
    altered = bytearray(text)
    altered[2] ^= 1
    try:
        check_instructions(bytes(altered), program)
    except ValueError as exc:
        require(str(exc) == "wrong polynomial", "semantic control")
    else:
        raise ValueError("bad coefficient was not detected")
    return text, {"sha256": digest(raw), "object_sha256": digest(obj), "text_sha256": digest(text),
                  "library_bytes": len(raw), "text_bytes": len(text), "instructions": count,
                  "coefficient_control_rejected": True, "core_sha256": program.sha256}



def high_level(language, values):
    lines = bench.source(language, values).splitlines()
    parts = [values[::2], values[1::2]]
    if language == "cpp":
        body = lines[:2] + ["  std::uint8_t z = static_cast<std::uint8_t>(x*x);"]
        for name, group in zip(["odd", "even"], parts, strict=True):
            body += [f"  std::uint8_t {name} = {group[0]};"]
            body += [f"  {name} = static_cast<std::uint8_t>({name}*z+{v});" for v in group[1:]]
        body += ["  return static_cast<std::uint8_t>(odd*x+even);", "}"]
    else:
        body = lines[:2] + ["  let z = x.wrapping_mul(x);"]
        for name, group in zip(["odd", "even"], parts, strict=True):
            body += [f"  let mut {name}: u8 = {group[0]};"]
            body += [f"  {name} = {name}.wrapping_mul(z).wrapping_add({v});" for v in group[1:]]
        body += ["  odd.wrapping_mul(x).wrapping_add(even)", "}"]
    return "\n".join(body) + "\n"


def run(root, out, seed):
    require(platform.system() == "Linux" and platform.machine() == "x86_64", "Linux x86-64")
    details = prepare(root)
    from hepta.hia_agent_assembly import assemble_program
    out.mkdir(mode=0o700, exist_ok=False)
    tools, versions, products = bench.build(out, details)
    coefficients = details["coefficients"]
    program = assemble_program(details["v2"])
    live = {}
    for choice in ("chain", "split"):
        key = "leaf_" + choice
        live[key], products[key] = leaf(out, key, choice, program, coefficients)
    for name in ("cpp", "rust"):
        key = "split_" + name
        src = out / (key + (".rs" if name == "rust" else ".cpp"))
        src.write_text(high_level(name, coefficients))
        target = out / (key + ".so")
        subprocess.run([*tools[name], src.name, "-o", target.name], cwd=out, check=True, timeout=90)
        products[key] = {"sha256": digest(target.read_bytes()), "source_sha256": digest(src.read_bytes()),
                         "library_bytes": target.stat().st_size}
    cpu = min(os.sched_getaffinity(0))
    os.sched_setaffinity(0, {cpu})
    library = ctypes.CDLL(str(out / "driver.so"))
    measure = library.measure_u8
    u8 = bench.U8
    measure.argtypes = (bench.Function, u8, ctypes.c_uint32, ctypes.POINTER(u8))
    measure.restype = ctypes.c_uint64
    handles = {k: ctypes.CDLL(str(out / (k + ".so"))) for k in products}
    functions = {k: bench.Function(("transform", lib)) for k, lib in handles.items()}

    def observed():
        for k, text in live.items():
            address = ctypes.cast(functions[k], ctypes.c_void_p).value
            require(ctypes.string_at(address, len(text)) == text, "loaded function mismatch " + k)

    observed()
    values = bytes(horner(list(range(7, 56)), x) for x in range(256))
    n = bench.N
    result = u8()
    for k, fn in functions.items():
        require(bytes(fn(x) for x in range(256)) == values, "return values " + k)
        measure(fn, 7, n // 10, ctypes.byref(result))
    rng = random.Random(seed)
    samples = []
    for _ in range(2):
        order = list(functions)
        rng.shuffle(order)
        for offset in rng.sample(range(len(order)), len(order)):
            sequence = order[offset:] + order[:offset]
            start = rng.randrange(256)
            oracle = start
            for i in range(n):
                oracle = values[(oracle + i) & 255]
            elapsed = {}
            for k in sequence:
                elapsed[k] = measure(functions[k], start, n, ctypes.byref(result))
                require(elapsed[k] > 0 and result.value == oracle, k + " chain")
            samples.append({"seed": start, "order": sequence, "ns": elapsed, "last": oracle})
    observed()
    row = {"sources": {f: digest((HERE / f).read_bytes()) for f in ("polynomial_leaf.py", "polynomial_bench.py",
            "polynomial_rewrite.py", "agent_pair.py", "driver_u8.c")}, "hepta": HEPTA, "seed": seed, "cpu": cpu,
           "versions": versions, "products": products, "samples": samples, "calls_per_sample": n,
           "cases_per_arm": len(values), "outputs_sha256": digest(values), "commands": tools,
           "leaf_loaded_before_after": True, "whole_image_proved": False, "default_changed": False}
    import statistics
    print(json.dumps(row, indent=2, sort_keys=True))
    print({k: round(statistics.median(s["ns"][k] for s in samples) / n, 3) for k in functions}, file=sys.stderr)


if __name__ == "__main__":
    run(Path(sys.argv[1]), Path(sys.argv[2]).resolve(), int(sys.argv[3]))
