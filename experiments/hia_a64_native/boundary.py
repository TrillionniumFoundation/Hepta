"""Independent arithmetic, depth and byte-boundary controls."""
import re
from struct import pack

from native import Case, envelope, need
import author
import wide
import evaluate

ARITHMETIC = r'''
def arithmetic(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    n = load_word(s, 0)
    d = load_word(s, 8)
    if length(s) == 17:
        store_word(o, 0, n - d)
        return 8
    q = n * d
    store_word(o, 0, q)
    store_word(o, 8, n - d)
    return 16
'''

RECURSION = r'''
def start(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    a = byte(s, 0)
    value = 0
    if length(s) == 1:
        value = count(a)
    elif length(s) == 2:
        value = mutual(a)
    else:
        value = tail(a, 0)
    store_word(o, 0, value)
    return 8

def count(n:u64) -> u64:
    if n == 0:
        return 0
    return count(n - 1) + 1

def mutual(n:u64) -> u64:
    if n == 0:
        return 0
    return other(n - 1) + 1

def other(n:u64) -> u64:
    if n == 0:
        return 0
    return mutual(n - 1) + 1

def tail(n:u64, value:u64) -> u64:
    if n == 0:
        return value
    return tail(n - 1, value + 1)
'''


def programs():
    arith = author.source(text=ARITHMETIC, module="wide_math")
    arith = arith.replace(b"int.mul.wrap(", b"int.div.checked(").replace(b"int.sub.wrap(", b"int.rem.checked(")
    need(b"int.div.checked" in arith and b"int.rem.checked" in arith, "checked math")
    # Shift all non-parameter slots into the high frame page and all
    # non-entry labels past the old 127 boundary in this small fixture.
    def high(m):
        number = int(m[1])
        return b"v"+str(number+(1984 if number >= 3 else 0)).encode()

    header, body = arith.split(b"\n", 1)
    arith = header+b"\n"+re.sub(rb"\bv(\d+)\b", high, body)
    arith = re.sub(rb"\bb([1-9][0-9]*)\b", lambda m:b"b"+str(int(m[1])+128).encode(), arith)
    return {"arithmetic":arith, "depth":author.source(text=RECURSION, module="bounded_call")}


def exercise(batch, apps, fixtures):
    rows = []
    arith = wide.admit(fixtures["arithmetic"])
    for n in (0, 1, 2, 65537, (1 << 32)-1, 1 << 63, (1 << 64)-1):
        for d in (1, 2, 3, 17, 1 << 32, (1 << 64)-1):
            expected = pack("<2Q", *divmod(n, d))
            raw = pack("<2Q", n, d)
            need(evaluate.evaluate(arith, raw)[:2] == (16, expected), "arithmetic reference")
            rows.append(Case("divrem-"+str(len(rows)), raw, expected, cap=16))
    batch(apps["arithmetic"], rows)
    for i in (0, 1):
        raw = pack("<2Q", (1 << 64)-1, 0)+bytes(i)
        need(evaluate.evaluate(arith, raw)[0] is None, "zero guard")
        batch(apps["arithmetic"], [Case(("div-zero", "rem-zero")[i], raw, trap=True)])
    depth = wide.admit(fixtures["depth"])
    calls = []
    for i, kind in enumerate(("self", "mutual", "tail")):
        for n in (0, 1, 12, 126, 127, 255):
            raw = bytes([n])+bytes(i)
            expected = pack("<Q", n)
            observed = evaluate.evaluate(depth, raw)
            label = kind+"-"+str(n)
            if n < 127 or i == 2:
                need(observed[:2] == (8, expected), "successful "+label)
                calls.append(Case(label, raw, expected, cap=8))
            else:
                need(observed[0] is None, "depth refusal")
                batch(apps["depth"], [Case(label, raw, trap=True)])
    batch(apps["depth"], calls)


def reject(start, runtime, sample):
    src = envelope(start, runtime, sample)
    from challenges import bad_source
    rows = [Case("bad-"+r.name, envelope(start, runtime, r.src), rc=0xffffffff) for r in bad_source(sample)[:-2]]
    changed = sample.replace(b"v3:", b"v2240:", 1)
    need(changed != sample, "SSA boundary sample")
    for k, body in (("empty", b""), ("short", src[:39]), ("tag", b"_"+src[1:]),
                    ("mode", envelope(start, runtime, sample, 4)), ("over", src+b"!"),
                    ("bad-start", envelope(b"X"+start[1:], runtime, sample)),
                    ("bad-runtime", envelope(start, b"X"+runtime[1:], sample)),
                    ("high-slot", envelope(start, runtime, changed))):
        rows.append(Case(k, body, rc=0xffffffff))
    rows.extend([Case("short-output", src, cap=1048575, rc=0xfffffffe),
                 Case("short-arena", src, area=1048575, rc=0xfffffffe)])
    return rows
