# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Bit-vector checks for four fixed, single-block, scalar functions."""
from struct import pack
import z3 as z


def need(ok, message):
    if not ok:
        raise ValueError(message)


def require_equal(pairs):
    solver = z.SolverFor("QF_BV")
    solver.set(timeout=10000)
    need(pairs and solver.check() == z.sat, "empty or inconsistent model")
    solver.add(z.Or(*(a != b for a, b in pairs)))
    need(solver.check() == z.unsat, "symbolic mismatch")


def low(x):
    return z.Extract(7, 0, x)


def widen(x):
    return z.ZeroExt(24, x) if z.is_bv(x) and x.size() == 8 else x


def core(fn, inputs):
    block, = fn["blocks"]
    need(not fn["effects"] and block["params"] == fn["params"]
         and block["id"] == fn["entry"] and block["term"]["op"] == "ret", "block")
    names = {p["name"]: low(x) if p["type"] == "u8" else x
             for x, p in zip(inputs, fn["params"], strict=True)}
    for step in block["ops"]:
        dest, = step["out"]
        op = step["op"]
        args = [names[name] for name in step["args"]]
        if op == "const":
            width = {"u8": 8, "u32": 32}[dest["type"]]
            result = z.BitVecVal(step["attrs"]["value"], width)
        elif op == "select":
            result = z.If(*args)
        else:
            a, b = args
            result = {
                "int.add.wrap": lambda: a + b,
                "int.mul.wrap": lambda: a * b,
                "int.sub.wrap": lambda: a - b,
                "compare.lt": lambda: z.ULT(a, b),
                "bit.and": lambda: a & b,
            }[op]()
        names[dest["name"]] = result
    name, = block["term"]["values"]
    return names, names[name]


def relation(key, source, portable):
    x, y = z.BitVecs("x y", 32)
    args = [x, y] if key == "root" else [x]
    old, original = core(source, args)
    new, returned = core(portable, args)
    want = z.If(z.ULT(x, y), z.BitVecVal(1, 32), z.BitVecVal(4, 32)) if key == "root" else (
        x + (-1 if key == "added" else 51)) & 255
    pairs = [(widen(original), want), (returned, want)]
    if key != "root":
        pairs.append((new["byte"], x & 255))
    # Even the two unused wrap results in 'added' must have the original values.
    for step in source["blocks"][0]["ops"]:
        name = step["out"][0]["name"]
        pairs.append((widen(old[name]), new[name]))
    require_equal(pairs)
    return args, new, returned, len(pairs)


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
            match(bytes([0x89, 0x84 + (reg << 3), 0x24]) + u32(off))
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
    incoming = (0, 1) if arm else ((1, 2) if win else (7, 6))
    for i, value in enumerate(args):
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
        elif kind == "compare.lt":
            # SUBS / CSET LO and CMP / SETB / MOVZX both test unsigned borrow.
            match(bytes.fromhex("3f010a6b e9279f1a" if arm else "39c8 0f92c0 0fb6c0"))
            out = z.If(z.ULT(*vals), z.BitVecVal(1, 32), z.BitVecVal(0, 32))
        elif kind == "select":
            match(bytes.fromhex("3f010071 49118b1a" if arm else "85c0 0f45d1 89d0"))
            cond, yes, no = vals
            out = z.If(cond != 0, yes, no)
        else:
            a, b = vals
            enc = {"int.add.wrap": ("01c8", "29010a0b", a+b),
                   "int.sub.wrap": ("29c8", "29010a4b", a-b),
                   "int.mul.wrap": ("0fafc1", "297d0a1b", a*b),
                   "bit.and": ("21c8", "29010a0a", a & b)}[kind]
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
