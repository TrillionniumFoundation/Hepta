# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Extend hia_portable_u8/proof.py's instruction model to all six arguments and predicates."""
from struct import pack
from proof import need, require_equal, z


def machine(text, fn, args, values, returned, abi):
    """Decode only the admitted straight-line instruction forms, including every stack slot."""
    body = memoryview(text)
    pc = 0
    arm = abi == "arm64"
    win = abi == "win64"
    frame = 584 if win else 576
    stack = {}
    pairs = []

    def match(pattern):
        nonlocal pc
        need(body[pc:pc+len(pattern)] == pattern, (abi, "instruction", pc))
        pc += len(pattern)

    def u32(x):
        return pack("<I", x)

    def store(reg, index, value):
        off = 64 + 4*index
        need(off+4 <= frame and index not in stack, "stack definition")
        if arm:
            match(u32(0xb90003e0 | reg | (off//4 << 10)))  # str wN, [sp, #off]
        else:
            if reg >= 8:
                match(b"\x44")  # REX.R for r8d/r9d
            match(bytes([0x89, 0x84 + ((reg & 7) << 3), 0x24]) + u32(off))
        stack[index] = value

    def load(reg):
        if arm:
            bits = int.from_bytes(body[pc:pc+4], "little")
            off = 4*((bits >> 10) & 0xfff)
            match(u32(0xb94003e0 | reg | (off//4 << 10)))  # ldr wN, [sp, #off]
        else:
            match(bytes([0x8b, 0x84 + (reg << 3), 0x24]))
            off = int.from_bytes(body[pc:pc+4], "little")
            match(u32(off))
        index = (off-64)//4
        need(off % 4 == 0 and index in stack, "uninitialized or misaligned read")
        return stack[index]

    match(u32(0xd10903ff) if arm else b"\x48\x81\xec" + u32(frame))
    incoming = range(6) if arm else ((1, 2, 8, 9) if win else (7, 6, 2, 1, 8, 9))
    need(1 <= len(args) <= 6, "ABI")
    for i, value in enumerate(args):
        if win and i >= 4:
            # Win64 arguments 5 and 6 above the frame, return PC and shadow space.
            match(b"\x8b\x84\x24" + u32(frame+40+(i-4)*8))
            store(0, i, value)
        else:
            store(incoming[i], i, value)
    for op in fn["blocks"][0]["ops"]:
        kind = op["op"]
        vals = [load(j + (9 if arm else 0)) for j in range(len(op["args"]))]
        if kind == "const":
            if arm:
                lo = int.from_bytes(body[pc:pc+4], "little") >> 5 & 65535
                match(u32(0x52800009 | lo << 5))
                hi = int.from_bytes(body[pc:pc+4], "little") >> 5 & 65535
                match(u32(0x72a00009 | hi << 5))
                value = lo | hi << 16
            else:
                match(b"\xb8")
                value = int.from_bytes(body[pc:pc+4], "little")
                match(u32(value))
            out = z.BitVecVal(value, 32)
        elif kind.startswith("compare."):
            # SETcc / CSET. A64 CSINC uses the inverted condition code.
            x, y = vals
            cc, inverse, flag = {
                "eq": (4, 1, x == y), "ne": (5, 0, x != y),
                "lt": (2, 2, z.ULT(x, y)), "le": (6, 8, z.ULE(x, y)),
                "gt": (7, 9, z.UGT(x, y)), "ge": (3, 3, z.UGE(x, y)),
            }[kind.split(".")[1]]
            if arm:
                match(u32(0x6b0a013f) + u32(0x1a9f07e9 | inverse << 12))
            else:
                match(bytes.fromhex("39c80f") + bytes([0x90+cc]) + bytes.fromhex("c00fb6c0"))
            out = z.If(flag, z.BitVecVal(1, 32), z.BitVecVal(0, 32))
        elif kind == "select":
            match(bytes.fromhex("3f010071 49118b1a" if arm else "85c0 0f45d1 89d0"))
            cond, yes, no = vals
            out = z.If(cond != 0, yes, no)
        else:
            a, b = vals
            enc = {"int.add.wrap": ("01c8", "29010a0b", a+b),
                   "int.sub.wrap": ("29c8", "29010a4b", a-b),
                   "int.mul.wrap": ("0fafc1", "297d0a1b", a*b),
                   "bit.and": ("21c8", "29010a0a", a & b),
                   "bit.or": ("09c8", "29010a2a", a | b),
                   "bit.xor": ("31c8", "29010a4a", a ^ b)}[kind]
            match(bytes.fromhex(enc[int(arm)]))
            out = enc[2]
        store(9 if arm else 0, len(stack), out)
        expected = values[op["out"][0]["name"]]
        if z.is_bool(expected):
            expected = z.If(expected, z.BitVecVal(1, 32), z.BitVecVal(0, 32))
        pairs.append((out, expected))
    result = load(0)
    match(bytes.fromhex("ff030991 c0035fd6") if arm else b"\x48\x81\xc4"+u32(frame)+b"\xc3")
    need(pc == len(text), "trailing bytes")
    pairs.append((result, returned))
    require_equal(pairs)
    return len(pairs)
