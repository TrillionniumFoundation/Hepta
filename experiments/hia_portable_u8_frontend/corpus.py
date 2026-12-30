# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Ordinary scalar fixtures and mathematical oracles. No test source is read by author.py."""
from itertools import product


def unary():
    return [(x,) for x in (*range(256), 256, 511, 65537, 2**31, 2**32-1)]


def boundary():
    cuts = (0, 1, 2, 127, 128, 254, 255, 256, 257, 2**31-1, 2**31, 2**32-1)
    return list(product(cuts, repeat=2))


def trial(name, params, result, statements, final):
    return ("hia-asm.v2 hepta.hia.program.v8 experiment_" + name + "\n"
            + "exports(" + name + ")\n"
            + "fn " + name + "(" + params + ") -> (" + result + ") effects() entry(initial)\n"
            + "block initial(*)\n"
            + "".join("  " + op + "\n" for op in statements)
            + "  ret(" + final + ")\nend\n").encode()


def cases():
    # Neither the program nor any of its names is referenced by the parser.
    for factor, delta in [(173, 39), (119, 221)]:
        name = "unit_" + str(factor)
        raw = trial(name, "mask:u8", "u8", [
            f"alpha:u8 = const {factor}",
            "port_mask:u8 = int.mul.wrap(mask,alpha)",
            f"v_mask:u8 = const {delta}",
            "down:u8 = int.sub.wrap(port_mask,v_mask)",
            "smaller:bool = compare.lt(down,mask)",
            "best:u8 = select(smaller,down,mask)"], "best")
        yield name, raw, unary(), lambda x, k=factor, d=delta: min((x*k-d) % 256, x)
    raw = trial("rollover", "total:u32,balance:u32", "u32", [
        "limit:u32 = const 4294967295",
        "next:u32 = int.add.wrap(total,limit)",
        "lower:bool = compare.lt(next,balance)",
        "choose:u32 = select(lower,next,balance)"], "choose")
    yield "rollover", raw, boundary(), lambda x, y: min((x-1) % 2**32, y)
    raw = trial("blend", "key:u32,tone:u8", "u8", [
        "mid:u32 = const 2147483648",
        "low:bool = compare.lt(key,mid)",
        "scale:u8 = const 203",
        "raised:u8 = int.add.wrap(tone,scale)",
        "choice:u8 = select(low,tone,raised)"], "choice")
    yield "blend", raw, boundary(), lambda x, y: y if x < 2**31 else (y+203) % 256
    for op, func in [("eq", int.__eq__), ("ne", int.__ne__), ("lt", int.__lt__),
                     ("le", int.__le__), ("gt", int.__gt__), ("ge", int.__ge__)]:
        name = "predicate_" + op
        raw = trial(name, "lhs:u8,rhs:u8", "u8", [
            f"take_left:bool = compare.{op}(lhs,rhs)",
            "both:u8 = bit.and(lhs,rhs)",
            "either:u8 = bit.or(lhs,rhs)",
            "exclusive:u8 = bit.xor(lhs,rhs)",
            "picked:u8 = select(take_left,both,either)",
            "result:u8 = int.add.wrap(picked,exclusive)"], "result")
        yield name, raw, boundary(), lambda x, y, f=func: (((x & y) if f(x, y) else (x | y)) + (x ^ y)) % 256
    raw = trial("six", "p:u32,q:u32,r:u32,s:u32,t:u32,u:u32", "u32", [
        "x:u32 = int.add.wrap(p,q)", "y:u32 = int.sub.wrap(r,s)",
        "z:u32 = int.mul.wrap(t,u)", "h:u32 = bit.xor(x,y)",
        "answer:u32 = int.add.wrap(h,z)"], "answer")
    yield "six", raw, [(j, j+1, 7, 9, 65539, j) for j in (0, 128, 255, 2**31)], (
        lambda p, q, r, s, t, u: (((p+q) ^ (r-s)) + t*u) % 2**32)
    raw = chain(40)
    yield "chain", raw, [(0,), (255,), (2**32-1,)], lambda x: x * 41 % 256


def chain(size):
    names = ["input"] + ["step" + str(i) for i in range(size)]
    return trial("chain", "input:u8", "u8", [
        f"{out}:u8 = int.add.wrap({prev},input)" for prev, out in zip(names, names[1:])
    ], names[-1])


def negative():
    root = trial("reject", "x:u8", "u8", [
        "one:u8 = const 1", "value:u8 = int.add.wrap(x,one)"], "value")
    yield "empty", b""
    yield "length", b"x"*8193
    yield "last-byte", root[:-1]
    yield "suffix", root + b"\0"
    yield "duplicate-program", root + root
    yield "steps", chain(41)
    yield "identifier", root.replace(b"reject", b"a"*49)
    yield "arity", root.replace(b"x:u8", b"x:u8,a:u8,b:u8,c:u8,d:u8,e:u8,f:u8")
    for label, old, new in [
        ("module", b"experiment_", b"1bad_"), ("header", b"v2", b"v1"),
        ("exports", b"exports(reject)", b"exports(other)"),
        ("entry", b"block initial", b"block next"),
        ("effect", b"effects()", b"effects(read)"),
        ("name", b"one:", b"x:"), ("bad-byte", b"one:", b"\xff:"),
        ("type", b"x:u8", b"x:u32"), ("return", b"-> (u8)", b"-> (u32)"),
        ("integer-width", b"one:u8", b"one:u16"),
        ("high", b"const 1", b"const 256"), ("sign", b"const 1", b"const -1"),
        ("leading-zero", b"const 1", b"const 001"),
        ("self", b"wrap(x,one)", b"wrap(x,value)"),
        ("forward", b"wrap(x,one)", b"wrap(x,later)"),
        ("extra", b"wrap(x,one)", b"wrap(x,one,x)"),
        ("term", b"ret(value)", b"ret(other)"),
        ("predicate", b"int.add.wrap(x,one)", b"select(x,x,one)"),
        ("result", b"int.add.wrap(x,one)", b"compare.lt(x,one)"),
        ("operation", b"int.add.wrap", b"int.div.checked"),
    ]:
        assert old in root
        yield label, root.replace(old, new, 1)
    yield "u32-overflow", root.replace(b"u8", b"u32").replace(b"const 1", b"const 4294967296")
