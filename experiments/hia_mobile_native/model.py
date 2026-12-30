"""A closed A64 scan model plus arithmetic cuts for the exact p1 family."""
import struct

import z3 as z


def decode(data, k):
    """Only these 47 instructions. Check every immediate and all local edges."""
    if len(data) != 188:
        raise ValueError("length")
    w = struct.unpack("<47I", data)
    if (w[16] & 0xffe0001f) != 0x52800006 or ((w[16] >> 5) & 65535) != k:
        raise ValueError("MOVZ w6, needle")
    edges = {2: (0x54000009, 5), 5: (0xb5000001, 8), 8: (0xb5000000, 11),
             12: (0x54000003, 15), 18: (0x54000003, 35), 34: (0x54000002, 21),
             35: (0xb4000001, 45), 44: (0x54000001, 36)}
    for pos, (op, dest) in edges.items():
        imm = (w[pos] >> 5) & 0x7ffff
        disp = (imm ^ 0x40000) - 0x40000
        if (w[pos] & 0xff00001f) != op or pos + disp != dest:
            raise ValueError("conditional edge")
    # The length test, status returns and carry-producing end-pointer check.
    tests = [
        (0, (0xd29fffe3, 0xeb03003f)),
        (3, (0xd2c00020, 0xd65f03c0)),
        (6, (0xd2800000, 0xd65f03c0)),
        (9, (0xd2c00040, 0xd65f03c0, 0xab010003)),
        (13, (0xd2c00060, 0xd65f03c0, 0x52800002)),
        (17, (0xf100403f,)),
        # DUP/MOVI, load 16 post-index, CMEQ/CMGE, USHR, ADDV, UMOV,
        # accumulate packed result, subtract 16 and compare remaining length.
        (19, (0x4e010cc1, 0x4f06e402, 0x3cc10400, 0x6e218c03, 0x4e223c04,
              0x6f090463, 0x6f090484, 0x4e31b863, 0x4e31b884, 0x0e013c63,
              0x0e013c84, 0x0b030042, 0x0b044042, 0xd1004021, 0xf100403f)),
        # One byte, conditional increment and masked comparison, subtract one.
        (36, (0x38401403, 0x6b06007f, 0x1a821442, 0x121a0463,
              0x7102007f, 0x1a9f07e4, 0x0b044042, 0xf1000421)),
        (45, (0x2a0203e0, 0xd65f03c0)),
    ]
    covered = {16, *edges}
    for start, ops in tests:
        if w[start:start+len(ops)] != ops:
            raise ValueError(f"unexpected word at block {start}")
        covered.update(range(start, start+len(ops)))
    if covered != set(range(47)):
        raise ValueError("model gap")


def prove(leaves):
    if len(leaves) != 256 or z.get_version_string() != "4.15.4":
        raise ValueError("model inventory")
    for k, text in enumerate(leaves):
        decode(text, k)
    # A changed immediate, forward edge, load, signed predicate, loop and return.
    controls = (16, 18, 21, 23, 34, 46)
    for pc in controls:
        bad = bytearray(leaves[10])
        bad[pc*4] ^= 32
        try:
            decode(bytes(bad), 10)
        except ValueError:
            continue
        raise ValueError("mutation accepted")

    outcomes = {}

    def check(label, hypotheses, conclusion, wrong=False):
        solver = z.Solver()
        solver.set(timeout=20000)
        solver.add(*hypotheses)
        if solver.check() != z.sat:
            raise ValueError("inconsistent assumptions")
        solver.add(z.Not(conclusion))
        result = solver.check()
        if result != (z.sat if wrong else z.unsat):
            raise ValueError((label, result))
        outcomes[label] = str(result)

    addr, size = z.BitVecs("addr size", 64)
    wide = z.ZeroExt(1, addr) + z.ZeroExt(1, size)
    carry = z.Extract(64, 64, wide) == 1
    # -1 stands for the success branch into the counting loop.
    guard = z.If(z.UGT(size, 65535), 1, z.If(size == 0, 0,
                 z.If(addr == 0, 2, z.If(carry, 3, -1))))
    spec = z.If(z.Extract(63, 16, size) != 0, 1, z.If(size == 0, 0,
                z.If(addr == 0, 2, z.If(z.ULT(addr+size, addr), 3, -1))))
    check("entry_status_priority", [], guard == spec)
    b, needle = z.BitVecs("b needle", 8)
    one, zero, full = [z.BitVecVal(v, 8) for v in (1, 0, 255)]
    hit, lead = b == needle, b & 192 != 128
    for name, cond, expect in (("hits", hit, hit), ("starts", b >= 192, lead)):
        mask = z.If(cond, full, zero)
        check("neon_"+name, [], z.LShR(mask, 7) == z.If(expect, one, zero))
    check("sse2_signed_threshold", [], -(z.If(b > 191, full, zero)) == z.If(lead, one, zero))
    check("control_wrong_threshold", [], (b > 192) == lead, True)
    check("scalar_cinc", [], (z.ZeroExt(24, b) == z.ZeroExt(24, needle)) == hit)
    check("scalar_cset", [], ((z.ZeroExt(24, b) & 192) != 128) == lead)

    # Tie the two per-byte predicates to the source's 64-bit SWAR expression.
    word = z.BitVec("word", 64)
    x = word ^ z.Concat(*([needle]*8))
    hi, lo = 0x8080808080808080, 0x7f7f7f7f7f7f7f7f
    lines = z.LShR(~(((x & lo)+lo) | x) & hi, 7)
    heads = z.LShR(~(word & ~(word+word)) & hi, 7)
    goals = []
    for i in range(8):
        def lane(v):
            return z.Extract(8*i+7, 8*i, v)
        goals.extend([lane(lines) == z.If(lane(word) == needle, one, zero),
                      lane(heads) == z.If(lane(word) & 192 != 128, one, zero)])
    check("core_swar_flags", [], z.And(*goals))
    flags = [z.BitVec(f"flag{i}", 8) for i in range(16)]
    bound = [z.ULE(f, 1) for f in flags]
    def reduce8(parts):
        return z.LShR(z.Concat(*reversed(parts)) * 0x0101010101010101, 56)
    total = sum(z.ZeroExt(56, f) for f in flags)
    check("eight_flag_reduction", bound[:8],
          reduce8(flags[:8]) == sum(z.ZeroExt(56, f) for f in flags[:8]))
    check("neon_addv_no_wrap", bound, z.And(z.ZeroExt(56, sum(flags)) == total, z.ULE(total, 16)))

    # Inductive memory and packing steps. The caller supplies the entire stable region.
    p, n, i, lf, starts, a, h = z.Ints("base n i lf starts a h")
    limit = 2**64
    inv = [0 < p, 0 <= i, i <= n, n <= 65535, p+n < limit,
           0 <= lf, lf <= i, 0 <= starts, starts <= i]
    for width in (1, 8, 16):
        chunk = [n-i >= width, 0 <= a, a <= width, 0 <= h, h <= width]
        after = i+width
        count = lf + (starts*65536) + a + (h*65536)
        check("step_"+str(width), inv+chunk, z.And(
            p <= p+i, p+i+width <= p+n, p+i+width < limit,
            0 <= n-after, n-after < n-i, lf+a <= after, starts+h <= after,
            0 <= count, count < 2**32, count % 65536 == lf+a, count / 65536 == starts+h))
    check("tail_and_exit", inv+[n-i < 16],
          z.Or(i == n, z.And(i < n, 0 <= n-i-1, n-i-1 < 15)))
    check("control_length_65536", [n == 65536, lf == n], lf % 65536 == lf, True)
    return {"z3": z.get_version_string(), "arm_bodies": len(leaves), "rejected_mutations": len(controls),
            "counterexamples": outcomes}
