"""Local range, alias and loop-step properties under decoded operation semantics."""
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

    base, size, index, count = z.BitVecs("base size index count", 64)

    def ext(v):
        return z.ZeroExt(1, v)

    limit = z.BitVecVal(1 << 64, 65)
    test("carry", [], z.ULT(base+size, base) == z.UGE(ext(base)+ext(size), limit))
    valid = [z.ULE(size, 65535), z.UGE(base+size, base)]
    for width in (1, 8):
        guard = (z.ULT(index, size) if width == 1 else
                 z.And(z.UGE(size, 8), z.ULE(index, size-8)))
        spec = z.ULE(ext(index)+width, ext(size))
        test(f"guard_{width}", [], guard == spec)
        last = base+index+width-1
        test(f"footprint_{width}", valid+[guard], z.And(
            z.UGE(base+index, base), z.UGE(last, base+index), z.ULT(last, base+size),
            ext(last) == ext(base)+ext(index)+width-1))
        test(f"control_wrapped_{width}", valid, z.ULE(index+width, size) == spec, True)
    subrange = z.And(z.ULE(index, size), z.ULE(count, size-index))
    spec = z.ULE(ext(index)+ext(count), ext(size))
    test("range_guard", [], subrange == spec)
    test("control_subtraction", valid, z.ULE(count, size-index) == spec, True)

    # After both 64-bit descriptor guards, address comparisons are natural-number
    # comparisons. Each nonempty range is half-open. Equality at the end is legal.
    a, n, b, m, i, j = z.Ints("a n b m i j")
    admitted = [a >= 0, b >= 0, n >= 0, m >= 0, n <= 65535, m <= 65535,
                a+n < 1 << 64, b+m < 1 << 64, z.Or(n == 0, a != 0), z.Or(m == 0, b != 0)]
    disjoint = z.Or(n == 0, m == 0, b+m <= a, a+n <= b)
    common = z.If(a > b, a, b)
    test("overlap_witness", admitted+[z.Not(disjoint)], z.And(
        a <= common, common < a+n, b <= common, common < b+m))
    offsets = [0 <= i, i < n, 0 <= j, j < m]
    test("separate_views", admitted+offsets+[disjoint], a+i != b+j)
    test("control_distinct_bases", admitted+offsets+[a != b], a+i != b+j, True)
    test("touching", admitted+[a+n == b], disjoint)

    src, dst, length, k, q = z.Ints("src dst length k q")
    loop = admitted + [disjoint, src >= 0, dst >= 0, length >= 0, src+length <= n,
                       dst+length <= m, k >= 0, k < length]
    read, write = a+src+k, b+dst+k
    test("copy_iteration", loop, z.And(read >= a, read < a+n, write >= b, write < b+m,
                                       read != write, 0 <= length-k-1, length-k-1 < length-k))
    memory = z.Array("bytes", z.IntSort(), z.BitVecSort(8))
    cell = z.BitVec("value", 8)
    for label, value in [("copy", memory[read]), ("fill", cell)]:
        after = z.Store(memory, write, value)
        test(label+"_store", loop+[q != write], z.And(after[write] == value, after[q] == memory[q]))
        test(label+"_earlier", loop+[0 <= q, q < k], after[b+dst+q] == memory[b+dst+q])
        test(label+"_source", loop+[0 <= q, q < n], after[a+q] == memory[a+q])
    # Any two distinct scalar edge positions may be separated by omitted roots.
    # All source reads go to the staging area before writing any value slot.
    shape = [0 <= i, i < 12, 0 <= j, j < 12, i != j, 16 <= src, src < 144,
             16 <= dst, dst < 144, 16 <= q, q < 144, dst != q]
    test("frame", shape, z.And(8*i+8 <= 128, 8*dst >= 128, 8*dst+8 <= 1152))
    slots = z.Array("slots", z.IntSort(), z.BitVecSort(64))
    stage = z.Store(slots, i, slots[src])
    test("stage_keeps_values", shape, z.And(stage[i] == slots[src], stage[j] == slots[j],
                                            stage[dst] == slots[dst]))
    moved = z.Store(slots, dst, slots[i])
    test("commit_keeps_staging", shape, z.And(moved[dst] == slots[i], moved[j] == slots[j],
                                              moved[q] == slots[q]))
    return dict(z3=z.get_version_string(), counterexamples=results)
