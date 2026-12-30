"""HBAUNI01 classification windows checked against a Unicode property oracle."""
from hashlib import sha256
from pathlib import Path
from struct import pack
import json
import re

IDS = ALL = (781,)
SUPPORT = ()
ABI = {'f0': ['readbuf', 'mutbuf', 'mutbuf', 'u32']}
OUT, BAD, SMALL = 512, 0xffffffff, 0xfffffffe
WORK = {781: 24576}
LIMIT = 0x110000


def need(ok, detail):
    if not ok:
        raise ValueError(detail)


def reference():
    path = Path(__file__).with_name('escape.json')
    raw = path.read_bytes()
    need(sha256(raw).hexdigest() == 'f8bdf947ccfa9df9cc6a4967f58fe2b875a527e27687e0f4889590b661699b11', 'reference')
    table = json.loads(raw)
    expected = bytearray(LIMIT)
    prior = -1
    for low, high in table:
        need(prior < low <= high < LIMIT, 'ordered')
        expected[low:high+1] = b'\x0f'*(high-low+1)
        prior = high
    expected[0xd800:0xe000] = b'\x10'*2048
    need(len(table) == 909 and expected.count(15) == 954588, 'range count')
    return expected, table


def constants(raw):
    # Cross-check the stored interval constants only. This does not prove
    # that the HIA interpreter or a backend implements the search correctly.
    source = raw.decode('utf-8').split('fn f3(', 1)[1].split('fn f11(', 1)[0]
    pattern = (r'(v\d+):u64 = const\(\) \{"value":(\d+)\}\n\s*'
               r'(v\d+):u64 = const\(\) \{"value":(\d+)\}\n\s*'
               r'v\d+:u64 = call\(v0,\1,\3\) \{"function":"f13"\}')
    intervals = []
    for _, addr, _, packed in re.findall(pattern, source):
        need(int(addr) == 16384+8*len(intervals), 'table address')
        high, low = divmod(int(packed), 1 << 21)
        intervals.append([low, high])
    _, table = reference()
    need(intervals == table, 'source interval data')
    return len(intervals)


def packet(first, count):
    return b'HBAUNI01'+pack('<QQ', first, count)


def boundaries(table):
    return {cp for lo, hi in table for cp in (lo-1, lo, hi, hi+1) if 0 <= cp < LIMIT}


def windows(table):
    # Greedily add a full window at each still-uncovered transition.
    starts = {0, 0x4e00, 0xd700, 0xdf00, 0x1f400, LIMIT-OUT}
    for cp in sorted(boundaries(table)):
        if not any(a <= cp < a+OUT for a in starts):
            starts.add(min(LIMIT-OUT, cp))
    return sorted(starts)


def exercise(check):
    expected, table = reference()
    for start in windows(table):
        check(781, f'u{start:06x}', packet(start, OUT), OUT, bytes(expected[start:start+OUT]))
    check(781, 'upper', packet(LIMIT-1, 1), 1, bytes(expected[-1:]))
    check(781, 'empty', packet(LIMIT, 0), 0, b'', 'control')
    check(781, 'past-end', packet(LIMIT, 1), BAD, b'', 'reject')
    check(781, 'truncated', packet(0, 2)[:-1], BAD, b'', 'reject')
    check(781, 'capacity', packet(0, OUT+1), SMALL, b'', 'reject')
