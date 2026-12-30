"""Closed differential corpus, including profile boundaries."""
from pathlib import Path
import random

HERE = Path(__file__).resolve().parent
MAX = 0xffffffff


def function(name, count, body):
    params = ",".join(f"a{i}:u32" for i in range(count))
    return (f"hia-asm.v2 hepta.hia.program.v9 sample\nexports({name})\n"
            f"fn {name}({params}) -> (u32) effects() entry(init)\nblock init(*)\n"
            + "\n".join(body) + "\nend\n").encode()


def long_chain(definitions=128):
    body = ["  factor:u32 = const 2654435761"]
    last = "a0"
    for i in range(definitions-2):
        op = ("int.mul.wrap", "int.add.wrap", "bit.xor", "int.sub.wrap")[i % 4]
        body.append(f"  r{i}:u32 = {op}({last},factor)")
        last = f"r{i}"
    return function("flow_chain", 1, body + [f"  ret({last})"])


def many_edges(moves=40, blocks=16, arity=12):
    # First edges pass 12 arguments. Later edges retain a single running sum.
    body, available = [], [f"a{i}" for i in range(6)]
    for i in range(1, blocks):
        width = min(arity, moves - (blocks - i - 1))
        if width <= 0:
            raise ValueError("missing edge operand")
        moves -= width
        args = [available[j % len(available)] for j in range(width)]
        params = [f"p{i}_{j}" for j in range(width)]
        body.append(f"  jump b{i}({','.join(args)})")
        body.append(f"block b{i}({','.join(p+':u32' for p in params)})")
        last = params[0]
        for j, p in enumerate(params[1:], 1):
            body.append(f"  s{i}_{j}:u32 = int.add.wrap({last},{p})")
            last = f"s{i}_{j}"
        available = [last, *params]
    return function("flow_edges", 6, body + [f"  ret({available[0]})"])


def corpus():
    for name in ("mix", "loop", "logic", "late"):
        yield (HERE / (name+".hepta")).read_bytes()
    yield function("flow_constant", 0, ["  high:u32 = const 4294967295", "  ret(high)"])
    yield long_chain()
    yield many_edges()
    yield function("flow_difference", 4, [
        "  bits:u32 = bit.xor(a0,a1)", "  pick:bool = compare.gt(bits,a2)",
        "  branch pick high(a0,a1) low(a2,a3)",
        "block high(x:u32,y:u32)", "  diff:u32 = int.sub.wrap(x,y)", "  ret(diff)",
        "block low(n:u32,m:u32)", "  both:u32 = bit.and(n,m)", "  ret(both)"])
    yield function("flow_"+"z"*58, 5, ["  pair:u32 = int.add.wrap(a4,a3)", "  ret(pair)"])
    # On every comparison, one arm returns a different constant so no predicate is masked.
    for pred in ("eq", "ne", "lt", "le", "gt", "ge"):
        yield function("flow_"+pred, 2, [
            f"  flag:bool = compare.{pred}(a0,a1)", "  branch flag yes() no()",
            "block yes()", "  y:u32 = const 123", "  ret(y)",
            "block no()", "  n:u32 = const 987", "  ret(n)"])


def vectors(arity):
    if not arity:
        return [()]
    edge = (0, 1, 2, 15, 31, 32, 63, 65535, 1 << 31, (1 << 31)-1, MAX-1, MAX)
    cases = [tuple([k]*arity) for k in edge]
    cases += [tuple(edge[(i+j) % len(edge)] for j in range(arity)) for i in range(len(edge))]
    if arity == 3:
        cases += [(123987, MAX, n) for n in range(64)]
    rng = random.Random(0xc027a261 + arity)
    cases += [tuple(rng.getrandbits(32) for _ in range(arity)) for _ in range(96)]
    return list(dict.fromkeys(cases))


def negatives():
    base = next(corpus())
    changes = {
        "missing_export": (b"exports(flow_mix)\n", b""),
        "unknown_export": (b"exports(flow_mix)", b"exports(other)"),
        "wrong_version": (b"program.v9", b"program.v6"),
        "argument_type": (b"a:u32", b"a:u8"),
        "out_of_scope": (b"int.mul.wrap(x,y)", b"int.mul.wrap(a,y)"),
        "wrong_target": (b"jump finish(mul)", b"jump missing(mul)"),
        "wrong_edge_arity": (b"less(a,b)", b"less(b)"),
        "wrong_condition": (b"branch cond", b"branch a"),
        "wrong_edge_type": (b"less(a,b)", b"less(a,cond)"),
        "wrong_return": (b"ret(r)", b"ret(bits)"),
        "missing_end": (b"end\n", b""),
        "effects": (b"effects()", b"effects(trap)"),
        "unreachable": (b"end\n", b"block dead()\n  z:u32 = const 0\n  ret(z)\nend\n"),
        "duplicate_value": (b"bits:u32", b"mul:u32"),
        "checked_math": (b"int.mul.wrap", b"int.mul.checked"),
        "reserved": (b"flow_mix", b"main"),
        "leading_underscore": (b"flow_mix", b"_call"),
        "wide_type": (b":u32", b":u64"),
        "trailing": (b"end\n", b"end\ntrailing\n"),
    }
    for label, (old, new) in changes.items():
        if old not in base:
            raise ValueError(label)
        yield label, base.replace(old, new)
    yield "payload_header", b"linux64\n" + base
    yield "too_many_definitions", long_chain(129)
    yield "too_many_blocks", many_edges(blocks=17)
    yield "too_many_moves", many_edges(moves=41)
    yield "too_many_edge_params", many_edges(arity=13)
    yield "too_many_parameters", function("flow_extra", 7, ["  ret(a0)"])
    yield "too_long_name", function("f"*64, 1, ["  ret(a0)"])
    yield "overflowing_literal", function("flow_imm", 0, ["  a:u32 = const 4294967296", "  ret(a)"])
    yield "empty", b""
