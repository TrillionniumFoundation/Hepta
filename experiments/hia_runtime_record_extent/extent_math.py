"""Closed arrays for original 467. All transition operands are precomputed."""
from struct import pack_into
from chain_math import compact, q

IDS = GATES = (467,)
SUPPORT = ()
MORE = 0xfffffff0
LIMIT = 1 << 22


def rows(letter, obj, split):
    raw = b'PJIOQ001'+q(1, 64)+bytes(40)+letter*64
    payload = compact(obj)
    record = bytearray(160)
    pack_into('<QQQII', record, 0, 4, 33, 1, 0o100600, 22)
    pack_into('<Q', record, 32, 7)
    pack_into('<QQ', record, 48, len(payload), 4096)
    pack_into('<7Q', record, 64, *range(1, 8))
    pack_into('<Q', record, 144, 22)
    record = bytes(record)
    base = (2048+len(raw)+8) & ~7

    def ack(seq, count, *parts):
        return [(320, q(seq, count, 0)), *parts]

    def step(name, number, code, at, n, aux, size, changes):
        request = b'PJIOA001'+q(number, code, 0, at, n, aux, size)
        watch = ((256, request), (384, request))
        return 467, name, raw, MORE, b'', 'handoff', changes, watch

    yield step('begin', 1, 1, 512, 64, 2112, 160, None)
    yield step('head', 2, 2, 2112, 64, 657408, 0, ack(1, 0, (512, record)))
    yield step('index', 3, 3, 672, 160, 0, 160, ack(2, 1))
    written = 0
    changes = ack(3, 0, (672, record))
    for seq, name, data in [(4, 'shape', payload[:split]), (5, 'part', payload[split:]), (6, 'last', b'')]:
        left = LIMIT+1-written
        yield step(name, seq, 4, base+written, left, 0, left, changes)
        if data:
            changes = ack(seq, len(data), (base+written, data))
            written += len(data)
    yield step('end', 7, 3, 832, 160, 0, 160, ack(6, 0))
    yield step('check', 8, 1, 992, 64, 2112, 160, ack(7, 0, (832, record)))
    yield step('match', 9, 5, 0, 0, 0, 0, ack(8, 0, (992, record)))
    out = b'PJIOR001'+bytes(24)+q(written)+bytes(24)+payload
    yield 467, 'done', raw, 64, out, 'positive', ack(9, 0), ()


def checks():
    yield from rows(b'a', dict(n=45, m=6), 7)
    yield from rows(b'b', dict(n=7, letters='z'*2100), 1912)
    raw = b'PJIOQ001'+q(1, 63)+bytes(40)+b'c'*64
    yield 467, 'length', raw, 0xffffffff, b'', 'reject', None, ()
