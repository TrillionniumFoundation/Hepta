"""Check the final trial ELF's in-place move instructions under a local frame contract."""
from __future__ import annotations

import json
from pathlib import Path
from struct import unpack_from
import sys
import z3 as z

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "hia_a64_copy"))
from prove_copy import bv, jump, need, pin, solver

EXPECTED = "d8ef82d6d7b1953fc5d2b233730fa670b5013e6d476680a7f11e6e20998227cb"
SOURCE = "6c50e3b434cbaf16a13d169e34621035596155a58ead3447c8b0682f2d8d5f71"
FIRST, GUARDS, CHOICE, DOWN, UP, END = 0x2398, 0x23b4, 0x2418, 0x2428, 0x2444, 0x245c
BASE, CAP = 0x820000, 1 << 20


def step(words, regs, memory, backward):
    # From the head of the chosen direction to the conditional back edge.
    first = DOWN if backward else UP
    x = dict(regs)
    read = write = None
    for pc in range(first, first + 24, 4):
        w = words[pc]
        d, a = w & 31, (w >> 5) & 31
        imm = (w >> 10) & 4095
        if w & 0xffc00000 == 0x39400000:
            need(read is None and write is None, "load order")
            read = x[a] + imm
            x[d] = z.ZeroExt(56, memory[read])
        elif w & 0xffc00000 == 0x39000000:
            need(read is not None and write is None, "store order")
            write = x[a] + imm
            out = z.Store(memory, write, z.Extract(7, 0, x[d]))
        elif w & 0xffc00000 in (0x91000000, 0xd1000000):
            x[d] = x[a] - imm if w & 0x40000000 else x[a] + imm
        elif w & 0xffc00000 == 0xf1000000:
            x[d] = x[a] - imm
            nonzero = x[d] != 0
        else:
            need(pc == first+20 and w & 0xff00001f == 0x54000001 and jump(pc, w) == first, "B.NE")
    if backward:
        w = words[first+24]
        need(w & 0xfc000000 == 0x14000000 and first+24 + 4*(w & 0x3ffffff) == END, "backward exit")
    else:
        need(first + 24 == END, "forward exit")
    return x, out, read, write, nonzero


def prove(image, *, negative=False):
    need(pin(image) == EXPECTED, "trial image")
    if negative:
        # Change B.LS to B.HS. Keep the branch target fixed.
        need(image[0x241c] == 0x49, "direction guard")
        image = image[:0x241c] + b"\x42" + image[0x241d:]
    words = {pc: unpack_from("<I", image, pc)[0] for pc in range(FIRST, END, 4)}
    d, s, k, i, q = z.BitVecs("dst src size done lane", 64)
    stack = {1056: bv(BASE), 1064: bv(CAP), 1312: d, 1328: s, 1344: k}
    tests = []

    def check(name, assumptions, *properties):
        t = solver()
        t.add(assumptions)
        need(t.check() == z.sat, "uninhabited or unknown " + name)
        t.add(z.Not(z.And(*properties)))
        need(t.check() == z.unsat, "unproved " + name)
        tests.append(name)

    r = {}
    for pc in range(FIRST, GUARDS, 4):
        w = words[pc]
        need(w & 0xffc003e0 == 0xf94003e0, "SP-relative load")
        r[w & 31] = stack[8*((w >> 10) & 4095)]
    check("loaded_frame", True, r[9] == BASE, r[10] == BASE, r[11] == d, r[12] == s,
          r[13] == k, r[14] == CAP, r[17] == CAP)

    valid = z.And(z.ULE(z.ZeroExt(1,d)+z.ZeroExt(1,k), CAP),
                  z.ULE(z.ZeroExt(1,s)+z.ZeroExt(1,k), CAP))
    pc, accepted, traps = GUARDS, z.BoolVal(True), []
    while pc < CHOICE:
        w = words[pc]
        target, a, b = w & 31, (w >> 5) & 31, (w >> 16) & 31
        if w & 0xffe0fc1f == 0xeb00001f:
            flags = r[a], r[b]
        elif w & 0xff00001f == 0x54000009:
            need(jump(pc,w) == pc+16, "unsigned guard")
            need([words[pc+n] for n in (4,8,12)] == [0xd2800ac0, 0xd2800bc8, 0xd4000001],
                 "exit_group(86)")
            ok = z.ULE(*flags)
            traps.append(z.And(accepted, z.Not(ok)))
            accepted = z.And(accepted, ok)
            pc += 12
        elif w & 0xffe0fc00 in (0xcb000000, 0x8b000000):
            r[target] = r[a]-r[b] if w & 0x40000000 else r[a]+r[b]
        else:
            need(pc == CHOICE-4 and w & 0xff000000 == 0xb4000000 and jump(pc,w) == END, "CBZ")
            skip = r[target] == 0
        pc += 4
    need(len(traps) == 4, "complete guard sequence")
    for j, path in enumerate(traps):
        check("trap_" + str(j), path, z.Not(valid))
    check("exact_bounds", True, accepted == valid, z.Or(*traps) == z.Not(valid))
    check("no_iteration", valid, skip == (k == 0))

    need(words[CHOICE] == 0xeb0c017f, "CMP X11,X12")
    w = words[CHOICE+4]
    need(w & 0xff000010 == 0x54000000 and jump(CHOICE+4,w) == UP, "direction")
    forward = {9: z.ULE(r[11],r[12]), 2: z.UGE(r[11],r[12])}[w & 15]
    initial, m = [z.Array(name, z.BitVecSort(64), z.BitVecSort(8)) for name in ("initial", "memory")]
    if negative:
        r1, m1, _, _, again = step(words, r, initial, False)
        r2, m2, _, _, more = step(words, r1, m1, False)
        t = solver()
        t.add(accepted, z.Not(skip), forward, d == 1, s == 0, k == 2,
              initial[bv(BASE)] == 0, initial[bv(BASE+1)] == 1, initial[bv(BASE+2)] == 2,
              again, z.Not(more), m2[bv(BASE+2)] != initial[bv(BASE+1)])
        need(t.check() == z.sat, "overlap witness")
        return dict(image_sha256=pin(image), site=CHOICE+4, dst=1, src=0, count=2,
                    before=[0,1,2], expected=[0,0,1],
                    modeled=[t.model().eval(m2[bv(BASE+j)]).as_long() for j in range(3)], executed=False)
    check("choice", z.And(valid, k != 0), forward == z.ULE(d,s))
    dst, src = BASE+d, BASE+s
    for backward in (False, True):
        direction = "backward" if backward else "forward"
        chosen = z.Not(forward) if backward else forward
        entry = dict(r)
        if backward:
            for pc in (CHOICE+8, CHOICE+12):
                word = words[pc]
                need(word & 0xffe0fc00 == 0x8b000000, "reverse initialization")
                entry[word & 31] = entry[(word >> 5) & 31] + entry[(word >> 16) & 31]

        def invariant(address, done):
            start, stop = (dst+k-done, dst+k) if backward else (dst, dst+done)
            inside = z.And(z.UGE(address, start), z.ULT(address, stop))
            return z.If(inside, initial[src+(address-dst)], initial[address])

        def head(done):
            displacement = k-done if backward else done
            return {9: dst+displacement, 10: src+displacement, 13: k-done}

        domain = z.And(valid, chosen, z.ULT(i,k))
        check(direction+"_initial", z.And(valid, chosen, k != 0), invariant(q, bv(0)) == initial[q],
              *(entry[reg] == value for reg, value in head(bv(0)).items()))
        next_regs, after, read, write, repeat = step(words, head(i), m, backward)
        lane = k-i-1 if backward else i
        check(direction+"_access", domain, read == src+lane, write == dst+lane,
              z.UGE(read,BASE), z.ULT(read,BASE+CAP), z.UGE(write,BASE), z.ULT(write,BASE+CAP))
        check(direction+"_source_not_overwritten", domain, invariant(read,i) == initial[read])
        induction = z.And(domain, m[q] == invariant(q,i), m[read] == invariant(read,i))
        check(direction+"_step", induction, after[q] == invariant(q,i+1))
        check(direction+"_progress", domain, repeat == z.ULT(i+1,k), z.ULT(next_regs[13], k-i), z.ULE(i+1,k),
              *(next_regs[reg] == value for reg, value in head(i+1).items()))
        result = z.If(z.And(z.UGE(q,dst), z.ULT(q,dst+k)), initial[src+(q-dst)], initial[q])
        check(direction+"_frame", z.And(valid, chosen, k != 0), invariant(q,k) == result)

    return dict(schema="hia.experimental.arm64-move-cut.v1", status="PASS", z3=z.get_version_string(),
                image_sha256=pin(image), source_sha256=SOURCE, checker_sha256=pin(Path(__file__).read_bytes()),
                helper_sha256=pin(Path(__file__).resolve().parent.parent.joinpath("hia_a64_copy/prove_copy.py").read_bytes()),
                first=FIRST, after=END, instructions=len(words), satisfiable_domains=len(tests),
                unsat_negations=tests, extent=CAP, offsets_count="arbitrary unsigned 64-bit",
                assumptions=["typed stack slots", "writable arena at 0x820000", "single-threaded execution",
                             "Linux exit_group does not return"],
                excludes=["other instructions", "compiler correctness", "input frame construction", "kernel and hardware"])


if __name__ == "__main__":
    image = Path(sys.argv[1]).read_bytes()
    need(pin(Path(__file__).with_name("trial.hepta").read_bytes()) == SOURCE, "trial source")
    report = prove(image)
    report["counterexample"] = prove(image, negative=True)
    print(json.dumps(report, sort_keys=True, indent=2))
