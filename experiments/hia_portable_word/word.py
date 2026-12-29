# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Experimental total unsigned leaves. No change to public producer selection."""
from dataclasses import dataclass
import os
import re

from hepta.hia_arm64_scalar import _require_hosted_selection
from hepta.hia_core_api import build_profiles
from hepta.hia_machine_aarch64_direct import A64Code
from hepta.hia_machine_aarch64_elf import write_elf_object
from hepta.hia_machine_aarch64_macho import write_macho_object, CPU_TYPE_ARM64
from hepta.hia_program import VerifiedProgram, verify_program
from hepta.hia_program_aarch64_direct import emit_program_aarch64_direct
from hepta.hia_program_native import emit_program_machine
from hepta.object_symbols import inspect_object_symbols

PROFILE = "hepta.experiment.unsigned-word-leaf.v1"
LINUX = {"native": emit_program_machine, "aarch64-direct": emit_program_aarch64_direct}
ARM = {
    "android-arm64-scalar-object-hosted": "android",
    "macos-arm64-scalar-object-hosted": "macos",
    "ios-arm64-scalar-object-hosted": "ios",
    "ios-simulator-arm64-scalar-object-hosted": "ios-simulator",
}
WIDTH = {"u8": 8, "u32": 32, "u64": 64}
# x2 holds the divide remainder or upper product. x9 to x11 are transient.
# Keep inputs and live SSA results in caller-saved registers only.
POOL = ("x0", "x1", "x3", "x4", "x5", "x6", "x7", "x12", "x13")
CONDITIONS = {"compare.eq": "e", "compare.ne": "ne", "compare.lt": "b",
              "compare.le": "be", "compare.gt": "a", "compare.ge": "ae"}


class Unsupported(ValueError):
    pass


def need(ok, message):
    if not ok:
        raise Unsupported(message)


def targets():
    public = build_profiles()
    rows = {public[k]["target"]: k for k in (*LINUX, *ARM)}
    need(len(rows) == 6, "public target catalog changed")
    return rows


def admit(program):
    """Bound every possible trap syntactically or by unsigned upper bounds."""
    need(isinstance(program, VerifiedProgram), "verified primitive program required")
    p = verify_program(program)
    doc = p.as_dict()
    need(p.structured_bytes is None and doc["schema"] == "hepta.hia.program.v8" and
         len(doc["functions"]) == 1, "one primitive v8 function")
    fn, = doc["functions"]
    name = fn["name"]
    need(re.fullmatch(r"[A-Za-z][A-Za-z0-9_]{0,95}", name) and name not in {"main", "start"} and
         p.scalar_entrypoints == frozenset({name}), "ordinary scalar export")
    need(len(fn["blocks"]) == 1 and len(fn["params"]) <= 6 and len(fn["returns"]) == 1 and
         fn["returns"][0] in WIDTH and all(row["type"] in WIDTH for row in fn["params"]) and
         set(fn["effects"]) <= {"trap"}, "unsigned leaf signature")
    block, = fn["blocks"]
    need(block["params"] == fn["params"] and block["term"]["op"] == "ret" and
         len(block["ops"]) <= 64, "straight-line leaf only")
    types = {row["name"]: row["type"] for row in fn["params"]}
    upper = {arg: (1 << WIDTH[t])-1 for arg, t in types.items()}
    literals, predicates = {}, {}
    for ins in block["ops"]:
        op, args = ins["op"], ins["args"]
        need(len(ins["out"]) == 1, "single result")
        out, = ins["out"]
        typ, key = out["type"], out["name"]
        if op in CONDITIONS:
            need(typ == "bool" and types[args[0]] in WIDTH, "unsigned comparison")
            predicates[key] = op, tuple(args)
            types[key], upper[key] = typ, 1
            continue
        need(typ in WIDTH, "unsigned instruction")
        limit = (1 << WIDTH[typ])-1
        values = [upper[a] for a in args]
        if op == "const":
            bound = literals[key] = ins["attrs"]["value"]
        elif op in ("int.add.wrap", "int.mul.wrap"):
            a, b = values
            bound = min(limit, a+b if op == "int.add.wrap" else a*b)
        elif op in ("int.sub.wrap", "bit.or", "bit.xor", "bit.not"):
            bound = limit
        elif op == "bit.and":
            bound = min(values)
        elif op == "int.div.checked":
            divisor = literals.get(args[1], 0)
            need(divisor > 0, "positive constant divisor required")
            bound = values[0] // divisor
        elif op in ("int.shl.checked", "int.shr.checked"):
            count = literals.get(args[1], -1)
            need(0 <= count < WIDTH[typ], "in-range constant shift required")
            bound = min(limit, values[0] << count) if op == "int.shl.checked" else values[0] >> count
        elif op == "int.cast":
            need(types[args[0]] in WIDTH, "unsigned cast")
            need(ins["attrs"]["mode"] == "wrap" or values[0] <= limit, "checked cast may trap")
            bound = min(values[0], limit)
        elif op == "select":
            cond, yes, no = args
            # Refine the bound only for exact SSA patterns computing min.
            cmp, operands = predicates[cond]
            minimum = ((cmp in {"compare.gt", "compare.ge"} and operands == (no, yes)) or
                       (cmp in {"compare.lt", "compare.le"} and operands == (yes, no)))
            bound = (min if minimum else max)(upper[yes], upper[no])
        else:
            raise Unsupported("unsupported instruction " + op)
        types[key], upper[key] = typ, bound
    return p, fn, block, literals, upper


def normalize(code, reg, typ):
    if typ in WIDTH and WIDTH[typ] < 64:
        shift = 64-WIDTH[typ]
        code.shift_imm("shl", reg, shift)
        code.shift_imm("shr", reg, shift)


def lower(block, literals):
    """Stack-free AArch64. No call, relocation, branch, memory access or x18."""
    code = A64Code()
    ops = block["ops"]
    returned, = block["term"]["values"]
    last = {name: i for i, ins in enumerate(ops) for name in ins["args"]}
    last[returned] = len(ops)
    slots = {}
    for i, param in enumerate(block["params"]):
        name = param["name"]
        if name not in last:
            continue
        reg = "x" + str(i)
        if i == 2:
            code.mov_rr("x13", reg)
            reg = "x13"
        normalize(code, reg, param["type"])
        slots[name] = reg
    for i, ins in enumerate(ops):
        op, args = ins["op"], ins["args"]
        result, = ins["out"]
        if op == "const":
            code.mov_imm("x9", ins["attrs"]["value"])
        elif op == "select":
            code.mov_rr("x11", slots[args[0]])
            code.mov_rr("x9", slots[args[1]])
            code.mov_rr("x10", slots[args[2]])
            code.neg("x11")
            code.xor("x9", "x10")
            code.and_("x9", "x11")
            code.xor("x9", "x10")
        else:
            code.mov_rr("x9", slots[args[0]])
            if len(args) == 2:
                code.mov_rr("x10", slots[args[1]])
            if op in CONDITIONS:
                code.cmp("x9", "x10")
                code.setcc(CONDITIONS[op], "x9")
            elif op in ("int.add.wrap", "int.sub.wrap", "bit.and", "bit.or", "bit.xor"):
                action = {"int.add.wrap": code.add, "int.sub.wrap": code.sub,
                          "bit.and": code.and_, "bit.or": code.or_, "bit.xor": code.xor}
                action[op]("x9", "x10")
            elif op == "int.mul.wrap":
                code.mul("x10")
            elif op == "int.div.checked":
                code.div("x10")
            elif op == "bit.not":
                code.bitnot("x9")
            elif op in ("int.shl.checked", "int.shr.checked"):
                code.shift_imm(op.split(".")[1], "x9", literals[args[1]])
            else:
                need(op == "int.cast", "lowering scope")
        normalize(code, "x9", result["type"])
        for arg in set(args):
            if last[arg] == i:
                del slots[arg]
        key = result["name"]
        if key in last:
            free = next((r for r in POOL if r not in slots.values()), None)
            need(free is not None, "more than nine live register values")
            slots[key] = free
            code.mov_rr(free, "x9")
    code.mov_rr("x0", slots[returned])
    code.ret()
    text, relocations = code.finalize()
    need(not relocations and 0 < len(text) <= 4096, "A64 code bound")
    return text


@dataclass(frozen=True)
class Object:
    core_sha256: str
    target: str
    producer: str
    object_bytes: bytes
    text_bytes: bytes
    result_upper_bound: int


def emit(program, *, target):
    """Explicit experimental dispatch. No automatic fallback or publication."""
    need(not any(k.startswith("HEPTA_") for k in os.environ), "clean environment")
    _require_hosted_selection()
    rows = targets()
    need(type(target) is str and target in rows, "unknown target")
    p, fn, block, literals, upper = admit(program)
    name, backend = fn["name"], rows[target]
    bound = upper[block["term"]["values"][0]]
    if backend in LINUX:
        image = LINUX[backend](p, target=target)
        need(image.core_sha256 == p.sha256 and image.target == target, "Linux producer identity")
        return Object(p.sha256, target, backend, image.object_bytes, image.text_bytes, bound)
    platform = ARM[backend]
    text = lower(block, literals)
    symbols = [{"name": name, "offset": 0, "size": len(text), "global": True}]
    if platform == "android":
        data = write_elf_object(text, symbols, [])
        inventory = inspect_object_symbols(data, "ELF64", 183)
    else:
        data = write_macho_object(text, symbols, [], platform=platform)
        inventory = inspect_object_symbols(data, "MACHO64", CPU_TYPE_ARM64)
    need(inventory["defined"] == frozenset({name}) and not inventory["undefined"] and
         len(data) <= 65536, "object contract")
    return Object(p.sha256, target, PROFILE, data, text, bound)
