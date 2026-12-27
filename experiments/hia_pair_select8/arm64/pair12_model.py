"""Bit-vector model of the three reviewed AArch64 instructions, with no loader."""
from struct import unpack

import z3

MASK = 0xffffffff


def require(value, message):
    if not value:
        raise ValueError(message)


def decode(code):
    """CMP W0,W1, CSEL W0,(W0,W1 in either order), RET X30."""
    require(type(code) is bytes and len(code) == 12, "bad instruction extent")
    cmp_, csel, ret = unpack("<III", code)
    require(cmp_ == 0x6b01001f and ret == 0xd65f03c0, "bad comparison or return")
    cond = (csel >> 12) & 15
    yes, no = (csel >> 5) & 31, (csel >> 16) & 31
    require(cond in (0, 1, 2, 3, 8, 9) and {yes, no} == {0, 1}
            and csel == 0x1a800000 | no << 16 | cond << 12 | yes << 5,
            "not an unsigned W-register pair selector")
    return cond, yes, no


def machine(code, words):
    condition, yes, no = decode(code)
    regs = [z3.Extract(31, 0, w) for w in words]
    a, b = regs
    # SUBS WZR,W0,W1 performs AddWithCarry(a, NOT b, 1) at width 32.
    total = z3.ZeroExt(1, a) + z3.ZeroExt(1, ~b) + 1
    zero = z3.Extract(31, 0, total) == 0
    carry = z3.Extract(32, 32, total) == 1
    take = {0: zero, 1: z3.Not(zero), 2: carry, 3: z3.Not(carry),
            8: z3.And(carry, z3.Not(zero)), 9: z3.Or(z3.Not(carry), zero)}[condition]
    return z3.ZeroExt(32, z3.If(take, regs[yes], regs[no]))


def meaning(checked, words):
    """Read the original graph independently of both instruction encoders."""
    doc = checked.as_dict()
    fn, = doc["functions"]
    block, = fn["blocks"]
    cmp_, select = block["ops"]
    params = [{"name": v, "type": "u32"} for v in ("x", "y")]
    require(doc["schema"] == "hepta.hia.program.v9" and doc["exports"] == ["calculate"]
            and fn["name"] == "calculate" and fn["effects"] == []
            and fn["entry"] == block["id"] and fn["returns"] == ["u32"]
            and fn["params"] == block["params"] == params
            and cmp_["args"] == ["x", "y"] and cmp_["attrs"] == {}
            and cmp_["out"] == [{"name": "lt", "type": "bool"}]
            and select["op"] == "select" and select["attrs"] == {}
            and select["args"][0] == "lt" and set(select["args"][1:]) == {"x", "y"}
            and select["out"] == [{"name": "result", "type": "u32"}]
            and block["term"] == {"op": "ret", "values": ["result"]}, "unsupported original graph")
    a, b = [z3.Extract(31, 0, w) for w in words]
    condition = {"compare.eq": a == b, "compare.ne": a != b,
                 "compare.lt": z3.ULT(a, b), "compare.le": z3.ULE(a, b),
                 "compare.gt": z3.UGT(a, b), "compare.ge": z3.UGE(a, b)}[cmp_["op"]]
    env = {"x": a, "y": b}
    _, take, fallback = select["args"]
    return z3.ZeroExt(32, z3.If(condition, env[take], env[fallback]))


def compare(checked, code):
    words = z3.BitVecs("x0 x1", 64)
    solver = z3.SolverFor("QF_BV")
    solver.set(timeout=5000)
    solver.add(meaning(checked, words) != machine(code, words))
    answer = solver.check()
    if answer == z3.unsat:
        return None
    require(answer == z3.sat, "inconclusive pair result")
    model = solver.model()
    return tuple(model.eval(w, model_completion=True).as_long() for w in words)
