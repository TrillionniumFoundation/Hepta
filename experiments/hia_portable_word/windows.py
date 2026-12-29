# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Opt-in unsigned word objects with explicit Windows COFF and archive results."""
from dataclasses import dataclass
from hashlib import sha256
import os
from pathlib import Path
import runpy
from struct import pack

from experiments.hia_scalar_windows import scalar_coff
from experiments.hia_windows_kit.windows_check import ARM64, X64, TARGETS
from hepta.hia_arm64_scalar import _require_hosted_selection
from hepta.hia_machine_x64 import Code
from hepta.object_symbols import inspect_object_symbols


def need(ok, message):
    if not ok:
        raise ValueError(message)


file = Path(__file__).resolve().with_name("word.py")
need(not file.is_symlink() and sha256(file.read_bytes()).hexdigest() ==
     "b40fd9529a538636f925bf79b2eb207b42f6c18f49d4426733154b0d874accdc", "word profile changed")
word = runpy.run_path(str(file))
MACHINES = {target: machine for machine, (_, target) in TARGETS.items()}
need(MACHINES[scalar_coff.TARGET] == scalar_coff.AMD64 == X64, "Windows target mismatch")
PROFILE = "hepta.experiment.unsigned-word-windows.v1"
HOME = scalar_coff.HOME
STACK = scalar_coff.STACK_ARGUMENTS
POOL = ("rcx", "r8", "r9", *HOME)


def targets():
    return (*word["targets"](), *MACHINES)


def lower_x64(block, literals):
    """Microsoft x64 leaf. RSP stays fixed. RDX is reserved for division."""
    normalize = word["normalize"]
    code = Code()
    result, = block["term"]["values"]
    ops = block["ops"]
    last = {arg: i for i, op in enumerate(ops) for arg in op["args"]}
    last[result] = len(ops)
    slots, widths = {}, {}
    for i, param in enumerate(block["params"]):
        key, typ = param["name"], param["type"]
        if key not in last:
            continue
        widths[key] = typ
        if i < 4:
            code.mov_rr("rax", ("rcx", "rdx", "r8", "r9")[i])
            normalize(code, "rax", typ)
            code.store("rsp", HOME[i], "rax")
            slots[key] = HOME[i]
        else:
            slots[key] = STACK[i-4]

    def load(key, dest):
        location = slots[key]
        if isinstance(location, str):
            code.mov_rr(dest, location)
        elif location in HOME or widths[key] == "u64":
            code.load(dest, "rsp", location)
        elif widths[key] == "u8":
            code.load_u8(dest, "rsp", location)
        else:
            need(widths[key] == "u32", "stack argument width")
            # A 32-bit register write zero extends. Read just four bytes.
            code._mem(b"\x8b", dest, "rsp", location, wide=False)

    for i, ins in enumerate(ops):
        op, args = ins["op"], ins["args"]
        out, = ins["out"]
        if op == "const":
            code.mov_imm("rax", ins["attrs"]["value"])
        elif op == "select":
            load(args[0], "r11")
            load(args[1], "rax")
            load(args[2], "r10")
            code.test("r11", "r11")
            code.cmov("e", "rax", "r10")
        else:
            load(args[0], "rax")
            if len(args) == 2:
                load(args[1], "r10")
            if op in word["CONDITIONS"]:
                code.cmp("rax", "r10")
                code.setcc(word["CONDITIONS"][op], "rax")
            elif op in ("int.add.wrap", "int.sub.wrap", "int.mul.wrap", "bit.and", "bit.or", "bit.xor"):
                action = {"int.add.wrap": code.add, "int.sub.wrap": code.sub,
                          "int.mul.wrap": code.imul, "bit.and": code.and_,
                          "bit.or": code.or_, "bit.xor": code.xor}
                action[op]("rax", "r10")
            elif op == "int.div.checked":
                code.xor("rdx", "rdx")
                code.div("r10")
            elif op == "bit.not":
                code.bitnot("rax")
            elif op in ("int.shl.checked", "int.shr.checked"):
                code.shift_imm(op.split(".")[1], "rax", literals[args[1]])
            else:
                need(op == "int.cast", "unknown instruction")
        normalize(code, "rax", out["type"])
        for key in set(args):
            if last[key] == i:
                del slots[key]
        key = out["name"]
        if key in last:
            free = next((v for v in POOL if v not in slots.values()), None)
            need(free is not None, "Windows x64 live value bound")
            slots[key] = free
            if isinstance(free, str):
                code.mov_rr(free, "rax")
            else:
                code.store("rsp", free, "rax")
    load(result, "rax")
    code.ret()
    text, fixups = code.finalize()
    need(not fixups and 0 < len(text) <= 4096, "Windows x64 text bound")
    return text


def arm_object(name, text):
    """Use the repository Windows kit's one-section ARM64 COFF layout."""
    symbol = name.encode("ascii")
    strings = b""
    if len(symbol) > 8:
        strings = symbol + b"\0"
        symbol = pack("<II", 0, 4)
    header = pack("<HHIIIHH", ARM64, 1, 0, 60+len(text), 1, 0, 0)
    section = pack("<8sIIIIIIHHI", b".text", 0, 0, len(text), 60, 0, 0, 0, 0, 0x60500020)
    export = pack("<8sIhHBB", symbol, 0, 1, 0x20, 2, 0)
    return header + section + text + export + pack("<I", 4+len(strings)) + strings


def archive(name, obj):
    """Two COFF symbol indexes and one ordinary object member."""
    symbol = name.encode("ascii") + b"\0"

    def member(label, data, mode=b"0"):
        header = (label.ljust(16) + b"0".ljust(12) + b"0".ljust(6)*2 + mode.ljust(8) +
                  str(len(data)).encode().ljust(10) + b"\x60\n")
        return header + data + (b"\n" if len(data) & 1 else b"")

    # LLD 21 includes a terminating zero pad inside each linker member.
    symbol += b"\0" * (len(symbol) % 2)
    size = len(symbol)
    offset = 8 + (60+8+size) + (60+14+size)
    first = member(b"/", pack(">II", 1, offset) + symbol)
    second = member(b"/", pack("<IIIH", 1, offset, 1, 1) + symbol)
    prefix = b"!<arch>\n" + first + second
    need(len(prefix) == offset, "archive index layout")
    return prefix + member(b"word.obj/", obj, b"644")


@dataclass(frozen=True)
class Product:
    core_sha256: str
    target: str
    producer: str
    object_bytes: bytes
    text_bytes: bytes
    library_bytes: bytes | None


def emit(program, *, target):
    need(type(target) is str and target in targets(), "explicit known target required")
    if target not in MACHINES:
        old = word["emit"](program, target=target)
        return Product(old.core_sha256, old.target, old.producer, old.object_bytes, old.text_bytes, None)
    need(not any(k.startswith("HEPTA_") for k in os.environ), "clean environment")
    _require_hosted_selection()
    core, fn, block, literals, _ = word["admit"](program)
    name = fn["name"]
    machine = MACHINES[target]
    if machine == X64:
        text = lower_x64(block, literals)
        obj = scalar_coff._object(name, text)
    else:
        need(machine == ARM64, "Windows machine")
        text = word["lower"](block, literals)
        obj = arm_object(name, text)
    inventory = inspect_object_symbols(obj, "COFF", machine)
    need(inventory["defined"] == frozenset({name}) and not inventory["undefined"],
         "COFF symbol inventory")
    return Product(core.sha256, target, PROFILE, obj, text, archive(name, obj))
