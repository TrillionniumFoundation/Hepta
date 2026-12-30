"""Local verification conditions for the fixed four-way histogram image."""
from pathlib import Path
import sys
import z3 as z

sys.path.insert(0, str(Path(__file__).resolve().parent))
from decode_lanes import decode, digest, load, require


def verify(raw, proved):
    d = decode(raw)
    require(z.get_version_string() == '4.15.4', 'expected Z3 4.15.4')
    passed = []

    def prove(label, facts, conclusion):
        # Negative probes share exact formulas. Reuse only completed proofs.
        key = (label, tuple(f.sexpr() for f in facts), conclusion.sexpr())
        if key in proved:
            passed.append(label)
            return
        solver = z.Solver()
        solver.set(timeout=15000)
        solver.add(*facts)
        require(solver.check() == z.sat, label+' premises are empty or unresolved')
        solver.add(z.Not(conclusion))
        result = solver.check()
        require(result == z.unsat, f'{label} returned {result}')
        proved.add(key)
        passed.append(label)

    def num(n):
        return z.BitVecVal(n, 64)

    n, i, cap, seed, src, dst, sp = z.BitVecs('n i cap seed src dst sp', 64)
    j, k, other = z.BitVecs('j k other', 64)
    initial, public, a, b, c = z.BitVecs('initial public a b c', 64)
    valid = [z.ULE(n, 1 << 20), z.ULE(i, n)]
    output = [z.ULE(dst, ~num(2048)), z.ULT(k, 256)]
    require(d.threshold == 4096 and d.minimum == 8 and d.private == [0, 2048, 4096]
            and d.probes == [4096, 2096], 'frame or profile changed')
    prove('acceptance', [], z.And(cap == d.capacity, seed == d.seed) == z.And(cap == 2048, seed == 0))

    # The caller supplies valid disjoint regions. A symbolic selected bin k
    # sees no write from any other bin even on an unaligned output address.
    prove('selected output bin', output, z.And(z.ULE(dst, dst+8*k), z.ULT(dst+8*k+7, dst+2048)))
    prove('other bins disjoint', [*output, z.ULT(other, 256), other != k],
          z.Or(z.ULT(dst+8*k+7, dst+8*other), z.ULT(dst+8*other+7, dst+8*k)))
    frame = sum(d.probes)
    for lane, pos in enumerate(d.private, 1):
        at = sp+pos+8*k
        prove(f'private array {lane}', [z.ULE(sp, ~num(frame)), z.ULT(k, 256)],
              z.And(z.ULE(sp+pos, at), z.ULT(at+7, sp+pos+2048), z.ULT(at+7, sp+frame-48)))

    for name, (step, limit) in [('zero', d.zero), ('merge', d.merge)]:
        prove(name+' loop index', [z.ULT(j, 256)], z.And(
            j+step == j+1, z.ULT(j, j+step), z.ULT(j+step, limit) == (j != 255)))
    # For every selected bin, after j iterations all lower indices are zero.
    prove('zero invariant', [z.ULT(k, 256), z.ULT(j, 256), z.Implies(z.ULT(k, j), a == 0)],
          z.Implies(z.ULT(k, j+d.zero[0]), z.If(j == k, num(0), a) == 0))
    prove('aggregate base', [a == 0, b == 0, c == 0], initial+a+b+c == initial)

    prove('input pointer', [*valid, z.ULT(i, n), z.ULE(src, ~n)],
          z.And(z.ULE(src, src+i), z.ULT(src+i, src+n)))
    data = z.Array('data', z.BitVecSort(64), z.BitVecSort(8))

    def contribution(offset, amount):
        byte = z.ZeroExt(56, z.Select(data, i+offset))
        return z.If(k == byte, num(amount), num(0))

    def loop(name, instructions, stride, minimum, bias):
        width = len(instructions)
        enabled = z.UGE(n, minimum)
        ready = z.ULT(i, n-bias) if width == 8 else z.ULT(i, n)
        prove(name+' guard', valid, z.And(enabled, ready) == z.And(enabled, z.ULE(i+width, n)))
        # The body loops back on the same unsigned comparison. n is unchanged.
        premise = [*valid, enabled, ready]
        prove(name+' progress', premise, z.And(i+stride == i+width, z.ULT(i, i+stride),
              z.ULE(i+stride, n), z.ULT(n-i-stride, n-i)))
        safe = [z.And(z.ULE(i, i+offset), z.ULT(i+offset, n))
                for offset, _, _ in instructions]
        prove(name+' input addresses', premise, z.And(*safe))
        cells = [public, a, b, c]
        before = sum(cells)
        for offset, lane, amount in instructions:
            cells[lane] = cells[lane]+contribution(offset, amount)
        expected = before+sum(contribution(offset, 1) for offset in range(width))
        prove(name+' selected bin update', [*premise, z.ULT(k, 256)], sum(cells) == expected)

    loop('four-way', d.lanes, d.step, d.threshold, d.bias)
    loop('ordinary', d.ordinary, d.old_step, d.minimum, d.old_bias)
    loop('tail', d.scalar, d.tail, 0, 0)
    prove('tail exit', [*valid, z.UGE(i, n)], i == n)

    # Before j, the public bin already equals the aggregate at end of bulk.
    # At and after j, it still needs the three private contributions.
    total = z.BitVec('total', 64)
    prove('private sum', [], (a+b+c)+public == public+a+b+c)
    # The following condition holds for every 64-bit delta, including zero.
    delta = z.BitVec('delta', 64)
    expected = z.If(z.ULT(k, j), public, public+delta)
    written = z.If(z.And(k == j, delta != 0), public+delta, public)
    after = z.If(z.ULT(k, j+d.merge[0]), written, written+delta)
    prove('merge base', [j == 0], expected == public+delta)
    prove('merge invariant', [z.ULT(k, 256), z.ULT(j, 256), total == expected], after == total)
    prove('merge exit', [z.ULT(k, 256), j == 256, total == expected], public == total)
    return passed


def negatives(raw, proved):
    # Mutate the checked fragment after identity validation. The reader or
    # solver must reject the change independently of the binary digests.
    cases = [(0x84, 1), (0xf3, 1), (0x116, 1), (0x137, 3), (0x169, 2),
             (0x16f, 8), (0x1ba, 7), (0x1dd, 0x85), (0x1f2, 2), (0x29d, 2)]
    for pc, value in cases:
        probe = bytearray(raw)
        require(probe[pc] != value, 'unchanged probe')
        probe[pc] = value
        try:
            verify(bytes(probe), proved)
        except ValueError as e:
            require('unknown' not in str(e) and 'unresolved' not in str(e), 'solver did not decide')
            print(f'negative 0x{pc:x} rejected by {e}')
        else:
            raise ValueError(f'accepted altered fragment at 0x{pc:x}')
    return len(cases)


if __name__ == '__main__':
    if len(sys.argv) != 2:
        raise SystemExit('usage: prove_lanes.py ARTIFACT_DIRECTORY')
    raw = load(Path(sys.argv[1]))
    print('checked bytes', len(raw), digest(raw))
    proved = set()
    obligations = verify(raw, proved)
    for label in obligations:
        print('unsat', label)
    rejected = negatives(raw, proved)
    print(len(obligations), 'proved local conditions,', rejected, 'mutations rejected')
