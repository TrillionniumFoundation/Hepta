"""Local layout, branch displacement and flag identities. This is not an ISA decoder."""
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
    test("frame", valid, z.And(4*i >= 0, 4*i+4 <= 64, 4*x >= 64, 4*x+4 <= 576,
                               z.Or(4*x+4 <= 4*y, 4*y+4 <= 4*x)))
    # Actual edge algorithm, arbitrary registers and overlap between sources and destinations.
    # For every arity the old contents are arbitrary. Inputs may repeat, destinations may not.
    stack = z.Array("stack", z.IntSort(), z.BitVecSort(32))
    src = [z.Int(f"src{j}") for j in range(12)]
    dst = [z.Int(f"dst{j}") for j in range(12)]
    for n in range(1, 13):
        pre = [z.And(16 <= v, v < 144) for v in src[:n]+dst[:n]] + [z.Distinct(*dst[:n])]
        state = stack
        for j in range(n):
            state = z.Store(state, j, state[src[j]])
        for j in range(n):
            state = z.Store(state, dst[j], state[j])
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
    a, b = z.BitVecs("a b", 32)
    zero = (a-b == 0)
    borrow = z.Extract(32, 32, z.ZeroExt(1, a)-z.ZeroExt(1, b)) == 1
    carry = z.Extract(32, 32, z.ZeroExt(1, a)+z.ZeroExt(1, ~b)+1) == 1
    test("unsigned_flags", [], z.And(zero == (a == b), z.Not(borrow) == carry,
         borrow == z.ULT(a, b), z.Or(borrow, zero) == z.ULE(a, b),
         z.And(carry, z.Not(zero)) == z.UGT(a, b), carry == z.UGE(a, b)))
    test("control_signed_comparison", [], borrow == (a < b), True)
    test("low_product", [], z.Extract(31, 0, z.SignExt(32, a) * z.SignExt(32, b)) == a*b)
    test("boolean_not", [z.ULE(a, 1)], (a ^ 1) == z.If(a == 0, z.BitVecVal(1, 32), 0))
    return {"z3": z.get_version_string(), "counterexamples": results}
