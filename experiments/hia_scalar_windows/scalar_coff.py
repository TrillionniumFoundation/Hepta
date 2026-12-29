"""Experimental direct AMD64 COFF writer for a bounded set of checked HIA leaf functions."""
from __future__ import annotations

from dataclasses import dataclass
import re
import struct

from hepta.hia_arm64_scalar import _checked_scalar, MacOSArm64ScalarRejected
from hepta.object_structure import qualified_object
from hepta.object_symbols import inspect_object_symbols

TARGET = "x86_64-pc-windows-msvc"
AMD64 = 0x8664
HOME = (8, 16, 24, 32)
STACK_ARGUMENTS = (40, 48)
# MOV rax or r10 from the read-only argument registers rcx, rdx, r8, r9.
ARGUMENT_MOVES = (
    tuple(bytes.fromhex(s) for s in ("4889c8", "4889d0", "4c89c0", "4c89c8")),
    tuple(bytes.fromhex(s) for s in ("4989ca", "4989d2", "4d89c2", "4d89ca")),
)
STACK_LOADS = (bytes.fromhex("488b4424"), bytes.fromhex("4c8b5424"))
NORMALIZE = {"u8": bytes.fromhex("0fb6c0"), "u32": bytes.fromhex("89c0"), "u64": b""}
BINARY = {"int.add.wrap": bytes.fromhex("4c01d0"), "int.sub.wrap": bytes.fromhex("4c29d0"),
          "int.mul.wrap": bytes.fromhex("490fafc2")}


class WindowsScalarRejected(ValueError):
    """Input outside the finite x64 leaf profile."""


@dataclass(frozen=True)
class Leaf:
    name: str
    text_bytes: bytes
    object_bytes: bytes
    core_sha256: str
    target: str = TARGET


def _text(function, block):
    """Keep RSP fixed and share the four home slots between live SSA results."""
    code = bytearray()
    params = {p["name"]: i for i, p in enumerate(block["params"])}
    ops = block["ops"]
    result = block["term"]["values"][0]
    last = {name: i for i, op in enumerate(ops) for name in op["args"]}
    last[result] = len(ops)
    home = {}

    def load(name, dest):
        if name in params:
            index = params[name]
            if index < 4:
                code.extend(ARGUMENT_MOVES[dest][index])
                return
            offset = STACK_ARGUMENTS[index - 4]
        else:
            offset = home[name]
        code.extend(STACK_LOADS[dest])
        code.append(offset)

    for i, op in enumerate(ops):
        value = op["out"][0]
        name = value["name"]
        if op["op"] == "const":
            code.extend(b"\x48\xb8" + struct.pack("<Q", op["attrs"]["value"]))
        else:
            load(op["args"][0], 0)
            load(op["args"][1], 1)
            code.extend(BINARY[op["op"]])
        # Only low width bits affect the admitted modular arithmetic.
        code.extend(NORMALIZE[value["type"]])
        for arg in set(op["args"]):
            if last[arg] == i:
                home.pop(arg, None)
        if name in last:
            slot = next((x for x in HOME if x not in home.values()), None)
            if slot is None:
                raise WindowsScalarRejected("more than four simultaneously live intermediate values")
            home[name] = slot
            code.extend(bytes.fromhex("48894424"))
            code.append(slot)
    load(result, 0)
    code.extend(NORMALIZE[function["returns"][0]])
    code.append(0xc3)
    return bytes(code)


def _object(name, text):
    """Write one executable read-only .text section and a single external function."""
    if re.fullmatch(r"[A-Za-z_][A-Za-z_0-9]{0,191}", name) is None:
        raise WindowsScalarRejected("expected an ordinary C function name")
    encoded = name.encode("ascii")
    strings = b""
    if len(encoded) > 8:
        strings = encoded + b"\x00"
        encoded = struct.pack("<II", 0, 4)
    symbol = struct.pack("<8sIhHBB", encoded, 0, 1, 0x20, 2, 0)
    header = struct.pack("<HHIIIHH", AMD64, 1, 0, 60 + len(text), 1, 0, 0)
    section = struct.pack("<8sIIIIIIHHI", b".text", 0, 0, len(text), 60, 0, 0, 0, 0, 0x60500020)
    obj = header + section + text + symbol + struct.pack("<I", 4 + len(strings)) + strings
    if not qualified_object(obj, "COFF", AMD64):
        raise WindowsScalarRejected("object structure mismatch")
    symbols = inspect_object_symbols(obj, "COFF", AMD64)
    if symbols["defined"] != frozenset({name}) or symbols["undefined"]:
        raise WindowsScalarRejected("symbol inventory mismatch")
    return obj


def emit_windows_scalar(program, *, target=TARGET):
    """Emit from a reverified explicit primitive v8 program. No host assembler is used."""
    if type(target) is not str or target != TARGET:
        raise WindowsScalarRejected("requires the Windows x64 MSVC target")
    try:
        checked, function, block = _checked_scalar(program)
    except MacOSArm64ScalarRejected as error:
        raise WindowsScalarRejected(str(error).removeprefix("E_HIA_MACOS_ARM64_SCALAR: ")) from error
    text = _text(function, block)
    symbol = function["name"]
    return Leaf(symbol, text, _object(symbol, text), checked.sha256)
