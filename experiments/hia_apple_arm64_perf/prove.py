# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Induction checks on the actual pinned ARM64 instruction words for this exact benchmark."""
from hashlib import sha256
import json
from pathlib import Path
from struct import unpack
import sys
import z3 as z

HERE = Path(__file__).resolve().parent
RET = 0xd65f03c0
ENTER = (0xd14007ff, 0xa9007bfd, 0x910003fd)
LEAVE = (0xa9407bfd, 0x914007ff, RET)
x, i, n = z.BitVecs("x i n", 32)
first, second = z.BitVecs("first second", 64)


def check(ok, label):
    if not ok:
        raise ValueError(label)


def spec(a, b):
    return (((a+b) ^ (a-b))*3+a) ^ b


def prove(condition, name):
    s = z.Solver()
    s.set(timeout=8000)
    s.add(z.Not(condition))
    result = s.check()
    check(result == z.unsat, (name, str(result)))
    return name


def unsigned(a):
    return z.ZeroExt(32, a)


def low(a):
    return z.Extract(31, 0, a)


def sext(x, bits):
    return (x ^ (1 << (bits-1))) - (1 << (bits-1))


def ssa(code, step, hot, cover):
    # The only stack operations admitted are the exact frame pair and aligned
    # accesses above it within this frame. Every nested BL gets a fresh frame.
    cut = hot + 25

    def execute(pc, r, mem, end, edge=None, initial=False, depth=0):
        check(depth <= 2, "call depth")
        cond = None
        if initial:
            check(code[pc:pc+3] == ENTER, "save FP and LR")
            cover.update(range(pc, pc+3))
            pc += 3
        for tick in range(200):
            if tick and pc == end:
                return r, mem, cond
            check(0 <= pc < len(code), "pc")
            w = code[pc]
            cover.add(pc)
            if code[pc:pc+3] == LEAVE:
                check(end is None, "unexpected return")
                cover.update(range(pc, pc+3))
                return r, mem, cond
            if w & 0xffc003fe in (0xf90003e0, 0xf94003e0):
                address = ((w >> 10) & 4095)*8
                check(16 <= address <= 4088, "stack slot")
                if w & (1 << 22):
                    r[w & 1] = mem[address]
                else:
                    mem[address] = r[w & 1]
            elif w in (0xd3407c00, 0xd3407c21):
                r[w & 1] = unsigned(low(r[w & 1]))
            elif w in (0x8b010000, 0xcb010000, 0xca010000, 0x9b017c00):
                a, b = r[0], r[1]
                r[0] = {0x8b010000: a+b, 0xcb010000: a-b, 0xca010000: a ^ b, 0x9b017c00: a*b}[w]
            elif w in (0xd2800060, 0xd2800000, 0xd2800020):
                check(code[pc+1:pc+4] == (0xf2a00000, 0xf2c00000, 0xf2e00000), "MOVK")
                cover.update(range(pc+1, pc+4))
                pc += 3
                r[0] = z.BitVecVal((w >> 5) & 65535, 64)
            elif w >> 26 in (5, 37):
                dest = pc + sext(w & 0x3ffffff, 26)
                if w >> 26 == 5:
                    pc = dest
                    continue
                check(dest < hot, "nested call target")
                sub, _, _ = execute(dest, dict(r), {}, None, initial=True, depth=depth+1)
                r = {0: sub[0]}
            elif w == 0xeb01001f:
                check(code[pc+1:pc+3] == (0x9a9f27e0, 0xd3400000), "unsigned LO and low bit")
                cover.update(range(pc+1, pc+3))
                pc += 2
                r[0] = z.If(z.ULT(r[0], r[1]), z.BitVecVal(1, 64), z.BitVecVal(0, 64))
            elif w & 0xff00001f == 0xb4000000:
                check(cond is None and edge is not None, "single CBZ")
                cond = r[0] == 0
                if edge:
                    pc += sext((w >> 5) & 0x7ffff, 19)
                    continue
            else:
                raise ValueError((pc, hex(w)))
            pc += 1
        raise ValueError("unrecognized control flow")

    a, b = low(first), low(second)
    result, _, _ = execute(step, {0:first, 1:second}, {}, None, initial=True)
    yield prove(result[0] == unsigned(spec(a, b)), "step")
    slots = [0x430, 0x440, 0x450]
    _, mem, _ = execute(hot, {0:first, 1:second}, {}, cut, initial=True)
    yield prove(z.And(mem[slots[0]] == unsigned(a), mem[slots[1]] == 0,
                      mem[slots[2]] == unsigned(b)), "loop_init")
    frame = dict(zip(slots, map(unsigned, (x, i, n))))
    _, next_frame, guard = execute(cut, {}, frame.copy(), cut, edge=False)
    # At a cutpoint, begin by executing its first instruction.
    yield prove(guard == z.Not(z.ULT(i, n)), "loop_condition")
    yield prove(z.Implies(z.ULT(i, n),
                          z.And(next_frame[slots[0]] == unsigned(spec(x, i)),
                                next_frame[slots[1]] == unsigned(i+1),
                                next_frame[slots[2]] == unsigned(n))), "loop_step")
    ret, _, done = execute(cut, {}, frame.copy(), None, edge=True)
    yield prove(z.And(done == guard, ret[0] == unsigned(x)), "loop_exit")


def straight(seq, r):
    for w in seq:
        dst, a, b = w & 31, w >> 5 & 31, w >> 16 & 31
        check(dst <= 11, "temporary")
        if w & 0xffe0ffe0 == 0x2a0003e0:
            r[dst] = r[b]
        elif w & 0xffe00000 == 0x52800000:
            r[dst] = z.BitVecVal((w >> 5) & 65535, 32)
        elif w & 0xffe0fc00 == 0x1b007c00:
            r[dst] = r[a]*r[b]
        elif w & 0xffe0fc00 == 0x4a000000:
            r[dst] = r[a] ^ r[b]
        elif w & 0xffe08000 in (0x0b000000, 0x2b000000, 0x4b000000, 0x6b000000):
            shifted = r[b] << ((w >> 10) & 31)
            r[dst] = r[a]-shifted if w & (1 << 30) else r[a]+shifted
        else:
            raise ValueError(hex(w))
    return r


def registered(code, step, hot, compiler, cover):
    block = code[step:hot or None]
    loop = code[hot:step or None]
    if step != 0 and hot != 0:
        raise ValueError("two packed functions")
    check(block[-1] == RET and loop[-1] == RET, "RET")
    yield prove(straight(block[:-1], {0:x, 1:i})[0] == spec(x, i), "step")
    if compiler:
        # CBZ n jumps to ret. Two zero induction variables initially hold -i and i.
        check(loop[:3] == (0x340001a1, 0x52800008, 0x52800009) and len(loop) == 14, "compiler initial")
        check(loop[-5:] == (0x11000529, 0x51000508, 0x6b09003f, 0x54fffee1, RET), "compiler loop tail")
        regs = straight(loop[3:-5], {0:x, 1:n, 8:-i, 9:i})
        x1, n1, i1 = regs[0], regs[1], regs[9]+1
        again = n1 != i1
        yield prove(regs[8]-1 == -i1, "negative_index")
    else:
        check(loop[:2] == (0x2a0103e2, 0x52800001), "save n and zero i")
        check(loop[2] == 0x34000002 | ((len(loop)-3) << 5), "CBZ n to RET")
        check(loop[-4:-2] == (0x11000421, 0x6b02003f), "increment and compare")
        check(loop[-2] == 0x54000003 | (((5-len(loop)) & 0x7ffff) << 5), "B.LO to cut")
        regs = straight(loop[3:-4], {0:x, 1:i, 2:n})
        x1, n1, i1 = regs[0], regs[2], regs[1]+1
        again = z.ULT(i1, n1)
    yield prove(z.Implies(z.ULT(i, n), z.And(x1 == spec(x, i), n1 == n, i1 == i+1,
                                            again == z.ULT(i+1, n))), "loop_step_and_condition")
    cover.update(range(len(code)))


def main(path):
    data = path.read_bytes()
    check(sha256(data).hexdigest() == "0bd39385ad95fd421263da6f0a84386075e71b5e77f60312fc8a21ed1c2ec4db", "inventory")
    proofs = {}
    for label, item in json.loads(data)["objects"].items():
        code = unpack("<%dI" % (item["bytes"]//4), bytes.fromhex(item["text"]))
        step, hot = (item["symbols"][k]//4 for k in ("step", "hot"))
        cover = set()
        claims = (ssa(code, step, hot, cover) if label in ("multi", "inline") else
                  registered(code, step, hot, label in ("rust", "cpp"), cover))
        proofs[label] = dict(unsat=list(claims), words=len(code))
        check(cover == set(range(len(code))), "decoded words")
    rank = prove(z.Implies(z.ULT(i, n), z.And(z.UGT(i+1, i), z.ULE(i+1, n), z.ULT(n-i-1, n-i))), "rank")
    # A wrong multiplier has a concrete distinguishing pair.
    s = z.Solver()
    s.add((((x+i) ^ (x-i))*5+x ^ i) != spec(x,i), x == 0, i == 1)
    check(s.check() == z.sat, "negative control")
    print(json.dumps(dict(objects=proofs, rank=rank, wrong_multiplier_witness=[0,1],
                          solver=z.get_version_string()), sort_keys=True, indent=2))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
