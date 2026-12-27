"""Reproduce compact/timing/benchmark.py's exact frozen 4,096 input rows.

Adapted only the oracle and vector generation. The 512-pass timing multiplier
is irrelevant here. Verify the complete packed rows against the original pin.
"""
from hashlib import sha256, sha512
import struct

MAX = (1 << 64) - 1
ROWS = 4096
CORPUS_PIN = "cf75388dc1258ec6dc51b874c64afd573ebc05667556a9e1ccae8cc702307578"


def oracle(words):
    d, p, l, pc, lc, g = words
    if not (0 < g <= d < MAX):
        return 0
    eligible = [(base + charge, choice) for choice, base, charge in ((1, p, pc), (2, l, lc))
                if 0 < base < MAX and charge < MAX and base + charge + g <= d]
    if not eligible or (len(eligible) == 2 and eligible[0][0] == eligible[1][0]):
        return 0
    return min(eligible)[1]


def corpus():
    cases = [
        (100, 40, 60, 2, 2, 5), (100, 60, 40, 2, 2, 5), (100, 30, 40, 10, 0, 20),
        (100, 80, 81, 0, 0, 20), (100, 81, 82, 0, 0, 20), (0, 1, 2, 0, 0, 1),
        (MAX, 1, 2, 0, 0, 1), (10, 1, 2, 0, 0, 0), (10, 1, 2, 0, 0, 11),
        (10, 1, 2, 0, 0, 10), (10, 0, 2, 0, 0, 1), (10, 1, 0, 0, 0, 1),
        (MAX-1, MAX-2, MAX, 0, 0, 1), (MAX-1, MAX, MAX-2, 0, 0, 1),
        (100, MAX-1, 9, 3, 0, 1), (100, 9, MAX-1, 0, 3, 1),
        (100, 1, 9, MAX, 0, 1), (100, 9, 1, 0, MAX, 1), (MAX,)*6, (0,)*6,
    ]
    edges = [0, 1, 2, 3, 2**32-1, 2**32, 2**63-1, 2**63, MAX-2, MAX-1, MAX]
    for i in range(len(cases), ROWS):
        raw = sha512(b"hia-frozen-selector-v1/" + i.to_bytes(4, "little")).digest()
        a, b, c, d, e, f = struct.unpack_from("<6Q", raw)
        k = i % 8
        if k == 0:
            row = (a, b, c, d, e, f)
        elif k == 1:
            row = tuple(edges[x % len(edges)] for x in (a,b,c,d,e,f))
        elif k in (2, 3):
            low, high = 1+b%35000, 50000+c%30000
            row = (100000+a%50000, low if k == 2 else high, high if k == 2 else low,
                   d%10000, e%10000, 1+f%12000)
        elif k == 4:
            row = (100000, 1+b%75000, 1+c%75000, d%20000, e%20000, 1+f%100000)
        elif k == 5:
            row = (100000, 1+b%40000, 1+b%40000, d%5000, d%5000, 1+f%50000)
        elif k == 6:
            row = (MAX-1, MAX-b%5000, 1+c%50000, 6000+d%10000, e%10000, 1+f%20000)
        else:
            row = (MAX-1, 1+b%50000, MAX-c%5000, d%10000, 6000+e%10000, 1+f%20000)
        cases.append(row)
    results = [oracle(c) for c in cases]
    raw = b"".join(struct.pack("<7Q", *c, r) for c, r in zip(cases, results, strict=True))
    if sha256(raw).hexdigest() != CORPUS_PIN:
        raise ValueError("corpus differs from the two-architecture baseline")
    return raw
