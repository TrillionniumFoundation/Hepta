"""Check the final window ELF's checked-copy interval under an explicit stack contract."""
from __future__ import annotations

from hashlib import sha256
import json
from pathlib import Path
from struct import unpack_from
import sys
import z3 as z

EXPECTED = "bbf8861df669f4e0b2594cccb1fec57536809699cb741f62cd0c7644c0703846"
SOURCE = "1b872a0f6754d5256cdbd1b92842a4ef19fe0ea5711e56c2ff2487e3a66e77f0"
FIRST, CHECKS, LOOP, AFTER = 0x21c4, 0x21e4, 0x2248, 0x2260
SRC, DST, CAP = 0x500000, 0x710000, 1 << 20


def pin(data):
    return sha256(data).hexdigest()


def need(ok, label):
    if not ok:
        raise ValueError(label)


def bv(word):
    return z.BitVecVal(word, 64)


def jump(pc, w):
    offset = (w >> 5) & 0x7ffff
    return pc + 4 * (offset - (1 << 19) if offset & (1 << 18) else offset)


def solver():
    s = z.Solver()
    s.set(timeout=15000)
    return s


def prove(image, *, negative=False):
    # Mutate the last B.LS to B.LO in memory. Only the unedited file on disk
    # can enter the checker. This mutant is never installed or executed.
    need(pin(image) == EXPECTED, "ELF identity")
    if negative:
        need(image[0x222c] == 0x89, "guard condition")
        image = image[:0x222c] + b"\x83" + image[0x222d:]
    body = {pc: unpack_from("<I", image, pc)[0] for pc in range(FIRST, AFTER, 4)}
    n, dest, src, count, i, q = z.BitVecs("n dest src count i q", 64)
    pre = z.ULE(n, CAP)
    tests = []

    def check(name, assumption, *claims):
        s = solver()
        s.add(assumption)
        need(s.check() == z.sat, "empty or unknown domain " + name)
        s.add(z.Not(z.And(*claims)))
        need(s.check() == z.unsat, "unproved " + name)
        tests.append(name)

    # Assumed valid frame at the cut, with arbitrary buffer contents. Only
    # the listed 64-bit stack slots have defined values. Unmodeled reads fail.
    stack = {1024: bv(SRC), 1032: n, 1040: bv(DST), 1048: bv(CAP), 1168: dest,
             1184: src, 36848: count}
    base = {31: 0}
    r = {}
    used = []
    for pc in range(FIRST, CHECKS, 4):
        w = body[pc]
        d, a = w & 31, (w >> 5) & 31
        if w & 0xffc00000 == 0x91400000:
            need(d == 15 and a == 31, "high slot base")
            base[d] = ((w >> 10) & 4095) << 12
        else:
            need(w & 0xffc00000 == 0xf9400000 and d not in r and d not in base, "stack load")
            offset = base[a] + 8 * ((w >> 10) & 4095)
            need(offset in stack and 0 <= offset <= 9*4096-8, "known frame slot")
            used.append(offset)
            r[d] = stack[offset]
    need(sorted(used) == sorted(stack), "all operands")
    check("loaded_operands", pre, r[9] == DST, r[10] == SRC, r[11] == dest,
          r[12] == src, r[13] == count, r[14] == CAP, r[17] == n)

    # 65-bit sums specify the bounds semantics independently of the
    # subtract-before-compare implementation. All offset/count bits are free.
    def wide(x):
        return z.ZeroExt(1, x)
    valid = z.And(z.ULE(wide(dest) + wide(count), CAP), z.ULE(wide(src) + wide(count), wide(n)))
    allowed = z.BoolVal(True)
    flags = None
    traps = []
    pc = CHECKS
    while pc < LOOP:
        w = body[pc]
        d, a, b = w & 31, (w >> 5) & 31, (w >> 16) & 31
        site, pc = pc, pc + 4
        if w & 0xffe0fc1f == 0xeb00001f:
            flags = r[a], r[b]
        elif w & 0xff000010 == 0x54000000:
            need(flags is not None and jump(site, w) == pc + 12, "guard target")
            x, y = flags
            cond = {9: z.ULE(x, y), 3: z.ULT(x, y)}[w & 15]
            need([body[pc + j] for j in (0, 4, 8)] == [0xd2800ac0, 0xd2800bc8, 0xd4000001],
                 "non-returning exit_group(86)")
            traps.append(z.And(allowed, z.Not(cond)))
            allowed = z.And(allowed, cond)
            flags = None
            pc += 12
        elif w & 0xffe0fc00 in (0xcb000000, 0x8b000000):
            need(d in r, "register")
            r[d] = r[a] - r[b] if w & 0x40000000 else r[a] + r[b]
        else:
            need(w & 0xff000000 == 0xb4000000 and pc == LOOP and jump(site, w) == AFTER, "CBZ")
            skip = r[d] == 0
    need(len(traps) == 4, "guard sequence")
    if negative:
        s = solver()
        s.add(pre, valid, z.Not(allowed), n == 24, dest == CAP, src == 24, count == 0)
        need(s.check() == z.sat, "missing endpoint counterexample")
        return dict(mutant_sha256=pin(image), instruction_offset=0x222c, n=24, destination=CAP,
                    source=24, count=0, expected="skip", modeled_result="exit_group(86)", executed=False)
    for j, trap in enumerate(traps):
        check("trap_" + str(j), z.And(pre, trap), z.Not(valid))
    check("all_guards_equivalent", pre, allowed == valid, z.Or(*traps) == z.Not(valid))
    check("zero_count", z.And(pre, valid, count == 0), skip)
    check("loop_entry", z.And(pre, valid, count != 0), z.Not(skip),
          r[9] == DST + dest, r[10] == SRC + src, r[13] == count)
    # Invariant at the loop head: the first i bytes were copied from
    # the initial source. Every other byte of the array is unchanged.
    initial, memory = [z.Array(k, z.BitVecSort(64), z.BitVecSort(8)) for k in ("initial", "memory")]
    dst0, src0 = DST + dest, SRC + src

    def expected(address, done):
        inside = z.And(z.UGE(address, dst0), z.ULT(address, dst0 + done))
        return z.If(inside, initial[src0 + (address - dst0)], initial[address])

    check("initial_frame", z.And(pre, valid), expected(q, bv(0)) == initial[q])
    domain = z.And(pre, valid, z.ULT(i, count))
    x = {9: dst0+i, 10: src0+i, 13: count-i}
    read = write = None
    for site in range(LOOP, AFTER, 4):
        w = body[site]
        d, a = w & 31, (w >> 5) & 31
        if w & 0xffc00000 == 0x39400000:
            need(read is None and write is None, "one LDRB")
            read = x[a] + ((w >> 10) & 4095)
            x[d] = z.ZeroExt(56, memory[read])
        elif w & 0xffc00000 == 0x39000000:
            need(read is not None and write is None, "one STRB")
            write = x[a] + ((w >> 10) & 4095)
            updated = z.Store(memory, write, z.Extract(7, 0, x[d]))
        elif w & 0xffc00000 == 0x91000000:
            x[d] = x[a] + ((w >> 10) & 4095)
        elif w & 0xffc00000 == 0xf1000000:
            x[d] = x[a] - ((w >> 10) & 4095)
            nonzero = x[d] != 0
        else:
            need(w & 0xff00001f == 0x54000001 and jump(site, w) == LOOP and site+4 == AFTER,
                 "loop back edge")
    check("single_byte_accesses", domain, read == src0+i, write == dst0+i,
          z.UGE(read, SRC), z.ULT(read, SRC+n), z.UGE(write, DST), z.ULT(write, DST+CAP))
    check("source_preserved", domain, expected(read, i) == initial[read])
    # Instantiate the universal invariant at an arbitrary q and at the
    # single source lane read by this step. No other memory is assumed.
    invariant = z.And(memory[q] == expected(q, i), memory[read] == expected(read, i))
    check("copied_prefix_and_frame", z.And(domain, invariant), updated[q] == expected(q, i+1))
    check("progress_and_exit", domain, x[9] == dst0+i+1, x[10] == src0+i+1,
          x[13] == count-(i+1), z.ULT(x[13], count-i), nonzero == z.ULT(i+1, count),
          z.ULE(i+1, count))
    return dict(schema="hia.experimental.arm64-copy-cut.v1", status="PASS", z3=z.get_version_string(),
                image_sha256=pin(image), source_sha256=SOURCE, checker_sha256=pin(Path(__file__).read_bytes()),
                first=FIRST, after=AFTER, instructions=len(body), satisfiable_domains=len(tests),
                unsat_negations=tests, source_length_inclusive=[0, CAP], destination_length=CAP,
                offsets_count="arbitrary unsigned 64-bit", stack_offsets=sorted(used),
                assumptions=["typed stack slots at the copy cut", "mapped disjoint source and destination",
                             "non-returning Linux AArch64 exit_group", "sequential single-threaded execution"],
                excludes=["other instructions of the executable", "compiler correctness", "kernel and hardware"])


if __name__ == "__main__":
    data = Path(sys.argv[1]).read_bytes()
    need(pin(Path(__file__).with_name("window.hepta").read_bytes()) == SOURCE, "source identity")
    report = prove(data)
    report["counterexample"] = prove(data, negative=True)
    print(json.dumps(report, indent=2, sort_keys=True))
