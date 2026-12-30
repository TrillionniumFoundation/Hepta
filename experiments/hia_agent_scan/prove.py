"""Quantifier-free arithmetic obligations for the two-count scan; no object execution."""
import json
import z3 as z

checks = []


def prove(label, pre, goal, negative=False):
    s = z.Solver()
    s.set(timeout=20000)
    s.add(*pre)
    if s.check() != z.sat:
        raise ValueError('inconsistent assumptions: '+label)
    s.add(z.Not(goal))
    outcome = s.check()
    if outcome != (z.sat if negative else z.unsat):
        raise ValueError((label, outcome))
    checks.append({'goal': label, 'counterexample': str(outcome), 'control': negative})


def byte(w, i):
    return z.Extract(8*i+7, 8*i, w)


def pack(values):
    return z.Concat(*reversed(values))


def word():
    w = z.BitVec('word', 64)
    hi, lo = 0x8080808080808080, 0x7f7f7f7f7f7f7f7f
    x = w ^ 0x0a0a0a0a0a0a0a0a
    hits = z.LShR((~(((x & lo)+lo) | x)) & hi, 7)
    heads = z.LShR((~(w & ~(w+w))) & hi, 7)
    for i in range(8):
        b = byte(w, i)
        lf = z.If(b == 10, z.BitVecVal(1, 8), z.BitVecVal(0, 8))
        lead = z.If(b & 192 != 128, z.BitVecVal(1, 8), z.BitVecVal(0, 8))
        prove('linefeed-lane-'+str(i), [], byte(hits, i) == lf)
        prove('head-lane-'+str(i), [], byte(heads, i) == lead)
    prove('control-wrong-lane', [], byte(hits, 0) == byte(hits, 1), True)
    a = [z.BitVec('a'+str(i), 8) for i in range(8)]
    b = [z.BitVec('b'+str(i), 8) for i in range(8)]
    pre = []
    for m, n in zip(a, b):
        pre.extend([z.ULE(m, 7), z.ULE(n, 1)])
    prove('lane-step', pre, z.And(pack(a)+pack(b) == pack([m+n for m,n in zip(a,b)]),
          *[z.ULE(m+n, 8) for m,n in zip(a,b)]))
    total = sum(z.ZeroExt(56, v) for v in a)
    extract = z.LShR(pack(a)*0x0101010101010101, 56)
    prove('lane-reduction', [z.ULE(v, 8) for v in a], z.And(extract == total, z.ULE(total, 64)))
    prove('control-unbounded-lanes', [], extract == total, True)


def loop():
    size, i, f, h, df, dh = z.Ints('n i f h df dh')
    invariant = [0 <= i, i <= size, size <= 65535, 0 <= f, f <= i, 0 <= h, h <= i]
    scale = 65536
    for width in [1, 8, 16, 32, 64]:
        pre = invariant + [size-i >= width, 0 <= df, df <= width, 0 <= dh, dh <= width]
        k = i + width
        acc = f + scale*h
        change = df + scale*dh
        new = acc + change
        prove('packed-step-'+str(width), pre, z.And(0 <= k, k <= size, size-k < size-i,
              f+df <= k, h+dh <= k, 0 <= new, new < 2**32, new % scale == f+df,
              new / scale == h+dh, new == f+df+scale*(h+dh)))
        for offset in range(0, width, 8):
            prove(f'read-{width}-{offset}', pre, z.And(i+offset >= 0,
                  i+offset+min(8, width) <= size, i+offset+min(8, width) < 2**64))
        if width > 1:
            prove('tail-'+str(width), invariant + [size-i < width], z.And(size-i >= 0,
                  z.Or(i == size, z.And(i < size, size-(i+1) < width))))
    prove('control-wrong-cap', [size == 65536, f == size, h == size],
          (f+scale*h) % scale == f, True)
    n, a, c, m, b, d = z.Ints('n0 a c m b d')
    pre = [0 <= n, n <= 2**63-1, 0 <= a, a <= n, 0 <= c, c <= n,
           0 <= m, m <= 65535, 0 <= b, b <= m, 0 <= d, d <= m, n+m <= 2**63-1]
    pair = b + scale*d
    prove('stream-fold', pre, z.And(a+pair%scale == a+b, c+pair/scale == c+d,
          a+b <= n+m, c+d <= n+m, a+b < 2**64, c+d < 2**64))


def tail():
    for b in range(256):
        inc = (1 if b == 10 else 0) + (65536 if (b & 192) != 128 else 0)
        if (inc % 65536, inc // 65536) != (int(b == 10), int(b < 128 or b >= 192)):
            raise ValueError(b)


if __name__ == '__main__':
    word()
    loop()
    tail()
    print(json.dumps(dict(scope='arithmetic', z3=z.get_version_string(), scalar_cases=256,
                         checks=checks, proved=sum(not r['control'] for r in checks),
                         controls=sum(r['control'] for r in checks)), indent=2, sort_keys=True))
