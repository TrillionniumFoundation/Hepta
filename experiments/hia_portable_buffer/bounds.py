"""Local layout, branch, guard and flag identities. No ISA decoder."""
import z3 as z


def prove():
    if z.get_version_string() != "4.15.4":
        raise ValueError("expected Z3 4.15.4")
    results = {}

    def test(label, facts, claim, control=False):
        solver = z.Solver()
        solver.set(timeout=15000)
        solver.add(*facts)
        if solver.check() != z.sat:
            raise ValueError("inconsistent facts")
        solver.add(z.Not(claim))
        answer = solver.check()
        if answer != (z.sat if control else z.unsat):
            raise ValueError((label, answer))
        results[label] = str(answer)

    i, x, y = z.Ints("i x y")
    valid = [0 <= i, i < 12, 16 <= x, x < 144, 16 <= y, y < 144, x != y]
    test("frame", valid, z.And(8*i >= 0, 8*i+8 <= 128, 8*x >= 128, 8*x+8 <= 1152,
                               z.Or(8*x+8 <= 8*y, 8*y+8 <= 8*x)))
    # Scalar moves have at most one hole at the borrowed descriptor position.
    # The unmodified readbuf stays in its input register pair.
    stack = z.Array("stack", z.IntSort(), z.BitVecSort(64))
    src = [z.Int(f"src{j}") for j in range(12)]
    dst = [z.Int(f"dst{j}") for j in range(12)]
    for n in range(1, 13):
        pre = [z.And(16 <= v, v < 144) for v in src[:n]+dst[:n]] + [z.Distinct(*dst[:n])]
        hole = z.Int("hole")
        pre += [0 <= hole, hole <= n] if n < 12 else [hole == n]
        stage = [z.If(j < hole, j, j+1) for j in range(n)]
        state = stack
        for j in range(n):
            state = z.Store(state, stage[j], state[src[j]])
        for j in range(n):
            state = z.Store(state, dst[j], state[stage[j]])
        test(f"parallel_{n}", pre, z.And(*[state[dst[j]] == stack[src[j]] for j in range(n)]))
    broken = z.Store(stack, 16, stack[17])
    broken = z.Store(broken, 17, broken[16])
    test("control_sequential_swap", [], broken[17] == stack[16], True)

    def signed(value, bits):
        value = value % (1 << bits)
        return z.If(value < (1 << (bits-1)), value, value - (1 << bits))

    pc, label = z.Ints("pc label")
    x86 = [0 <= pc, pc+4 <= 8192, 0 <= label, label < 8192]
    arm = [0 <= pc, pc+4 <= 4096, 0 <= label, label < 4096, pc % 4 == 0, label % 4 == 0]
    delta = label-pc
    test("sysv_relative", x86, pc+4+signed(2**32+delta-4, 32) == label)
    test("arm_b", arm, pc+4*signed((2**28+delta)/4, 26) == label)
    test("arm_cbz", arm+[pc < label], pc+4*signed(delta/4, 19) == label)
    a, b = z.BitVecs("a b", 64)
    zero = (a-b == 0)
    borrow = z.Extract(64, 64, z.ZeroExt(1, a)-z.ZeroExt(1, b)) == 1
    carry = z.Extract(64, 64, z.ZeroExt(1, a)+z.ZeroExt(1, ~b)+1) == 1
    test("unsigned_flags", [], z.And(zero == (a == b), z.Not(borrow) == carry,
         borrow == z.ULT(a, b), z.Or(borrow, zero) == z.ULE(a, b),
         z.And(carry, z.Not(zero)) == z.UGT(a, b), carry == z.UGE(a, b)))
    test("control_signed_comparison", [], borrow == (a < b), True)
    test("boolean_not", [z.ULE(a, 1)], (a ^ 1) == z.If(a == 0, z.BitVecVal(1, 64), 0))
    ptr, size, index = z.BitVecs("ptr size index", 64)

    def ext(v):
        return z.ZeroExt(1, v)

    limit = z.BitVecVal(1 << 64, 65)
    test("addition_carry", [], z.ULT(a+b, a) == z.UGE(ext(a)+ext(b), limit))
    admitted = [z.ULE(size, 65535), z.Or(size == 0, ptr != 0), z.UGE(ptr+size, ptr)]
    for width in (1, 8):
        guard = (z.ULT(index, size) if width == 1 else
                 z.And(z.UGE(size, 8), z.ULE(index, size-8)))
        spec = z.ULE(ext(index)+width, ext(size))
        test(f"size_{width}", [], guard == spec)
        last = ptr+index+width-1
        test(f"read_{width}", admitted+[guard], z.And(
            z.UGE(ptr+index, ptr), z.UGE(last, ptr+index), z.ULT(last, ptr+size),
            ext(last) == ext(ptr)+ext(index)+width-1))
        test(f"control_naive_{width}", admitted, z.ULE(index+width, size) == spec, True)
    test("control_short_extent", admitted, z.ULE(index, size-8) == z.ULE(ext(index)+8, ext(size)), True)
    return {"z3": z.get_version_string(), "counterexamples": results}
