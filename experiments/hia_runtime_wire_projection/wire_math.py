"""Independent array oracle for seven fixed HIA data transforms. No external calls."""
from struct import pack, unpack_from

from catalog import digest, need

IDS = (30, 383, 453, 456, 476, 482, 486)
READ = (30, 453, 456, 476, 486)
POSITIVES = ('below', 'split', 'above', 'higher', 'default')
FAILURES = ('short', 'quotient', 'text', 'terminator', 'header')
LITERAL = '34869e46754dfb862eb8bd8a14df8fcec467a8711b7ac03ebb3548dd5311887b'


def q(*fields):
    return pack('<'+'Q'*len(fields), *fields)


def word(data, start):
    return unpack_from('<Q', data, start)[0]


def entry(data):
    return q(len(data))+data+b'\0'


def cells(data, count):
    values = []
    pos = 0
    for _ in range(count):
        length = word(data, pos)
        end = pos+8+length
        need(end < len(data) and data[end] == 0, 'terminator')
        values.append(data[pos+8:end])
        pos = end+1
    need(pos == len(data), 'list extent')
    return values


def project(index, name, raw, fixed):
    """Reconstruct both result segments from the frozen input, never from a reply."""
    test = POSITIVES.index(name)
    kind, left, right, extent, count, n, reserved = unpack_from('<7Q', raw, 8)
    need(kind == (0 if index == 383 else 1 if not test else 2) and reserved == 0, name)
    need(raw[:8] == (b'HPWCQ001' if index == 383 else b'HRWRQ001'), name)
    need(n == (65535, 65536, 65537, 131071, 4294967296)[test], name)
    need(len(raw) == 64+left+right+extent and count == (0, 2, 1, 3, 1)[test], name)
    first = raw[64:64+left]
    second = raw[64+left:64+left+right]
    table = raw[64+left+right:]
    values = cells(table, count)
    need(all(b'\0' not in v and v.decode('utf-8') for v in values), name)
    b = second[64:]
    need(second[:64] == b'HSSBR001'+q(n, n >> 16, n & 65535, 0, 0, 0, len(b)), name)
    copy = b''
    if index == 383:
        a, tail = first[64:-32], first[-32:]
        need(first[:64] == b'HPCPQ001'+q(0, len(a), 32, 20000000000, 0, 0, 0), name)
        need(tail[:8] == b'HPNQ0001' and word(tail, 8) <= 0xffffffff
             and 1 <= word(tail, 16) <= 128 and not word(tail, 24), name)
    else:
        op, total, width, span, x, y, z = unpack_from('<7Q', first, 8)
        need(first[:8] == b'HRSSQ001' and op == kind and x == y == z == 0, name)
        need(total >= 256 and 64+total+width+span == left, name)
        payload = first[64:64+total]
        label = first[64+total:64+total+width]
        a = first[64+total+width:]
        if index == 482:
            number = word(payload, 48)
            data = payload[256:]
            need(width == 0 and 1 <= number <= 64, name)
            need(payload[:256] == b'SVCPR001'+q(0, 1, 0, 0, 0, number, 0, len(data))+bytes(184), name)
            pos = 0
            for _ in range(number):
                size = word(data, pos)
                value = data[pos+8:pos+8+size]
                need(1 <= len(value) == size <= 128 and value.isascii(), name)
                pos += 8+size
            need(pos == len(data), name)
            tail = b'SVCRQ001'+q(number)+data
        else:
            copy = payload
            flags, offset, limit = (word(payload, p) for p in (32, 48, 56))
            lengths = unpack_from('<8Q', payload, 88)
            need(payload[:256] == b'HBPRR001'+q(0, kind, 0, flags, 0, offset, limit, 0, 0, 0,
                                                *lengths)+bytes(104), name)
            need(sum(lengths)+256 == total and flags == (0 if test in (0, 4) else 1552), name)
            fields, pos = [], 256
            for size in lengths:
                value = payload[pos:pos+size]
                value.decode('utf-8')
                fields.append(value)
                pos += size
            col, extra = fields[1], fields[3]
            need(fields[0] == b'row' and not any(fields[2:3]+fields[4:]), name)
            data = label+col+extra
            if kind == 1:
                tag, clipped = b'HFRDQ001', 0
            else:
                tag = b'HBRDQ001'
                clipped = max(1, min(65536, limit)) if flags & 1024 else 32768
            need(clipped == (0, 1, 65536, 65536, 32768)[test], name)
            tail = tag+q(1, 0, 1, width, len(col), len(extra), bool(flags & 16),
                         offset, clipped, 0, len(data))+data
    need(a.decode('utf-8') and b.decode('utf-8') and b'\0' not in a+b, name)
    body = fixed+b''.join(entry(v) for v in (a, b, *values))
    size = 64+len(body)
    need(size == 258+len(a)+len(b)+extent, name)
    tag = b'HPWCR001' if index == 383 else b'HRWRR001'
    result = tag+q(0, size, len(tail), 0, 0, 0, 0)
    result += b'HSDCMD01'+q(3, 12, count, 7, size, 0, 0)+body+tail
    return result, copy


def examples(payload):
    fixed = bytes(payload['literal'])
    need(len(fixed) == 176 and digest(fixed) == LITERAL, 'constant region')
    need(list(map(len, cells(fixed[4:], 10))) == [3, 2, 2, 13, 2, 16, 2, 25, 2, 15], 'lengths')
    frames = {key: bytes.fromhex(value) for key, value in payload['frames'].items()}
    rows = payload['records']
    need(len(frames) == 27 and set(frames) == {r['packet'] for r in rows}, 'packets')
    need(all(digest(b) == k for k, b in frames.items()), 'packet identity')
    labels = POSITIVES+FAILURES+('output',)
    need([(r['index'], r['label']) for r in rows] ==
         [(i, k) for i in IDS for k in labels+(('scratch',) if i in READ else ())], 'case list')
    saved = {}
    for r in rows:
        i, name = r['index'], r['label']
        raw = frames[r['packet']]
        if name in POSITIVES:
            expected, copy = project(i, name, raw, fixed)
            if name == 'split':
                saved[i] = raw, expected, copy
            status, role = 64, 'positive'
            out = expected+bytes(17 if name == 'split' else 0)
        else:
            original, expected, copy = saved[i]
            altered = bytearray(original)
            if name == 'short':
                altered.pop()
            elif name == 'quotient':
                altered[80+word(original, 16)] ^= 1
            elif name == 'text':
                altered[{383: 128, 482: 392}.get(i, 387)] = 255
            elif name == 'terminator':
                altered[-1] = 7
            need(raw == altered, name)
            if name in FAILURES:
                status, role = (0xfffffffe if name == 'header' else 0xffffffff), 'reject'
                out = bytes(63 if name == 'header' else len(expected))
            else:
                status, role = 0xffffffd0, 'control'
                what, target = (1, 48+len(copy)) if name == 'scratch' else (2, len(expected))
                room = len(expected)-(name == 'output')
                out = (b'HGRWS002'+q(what, target, 0)).ljust(room, b'\0')
        work = (48+len(copy) if copy else 64)-(name == 'scratch')
        memory = bytes(work)
        if copy and name not in ('scratch', 'header', 'short'):
            memory = bytes(48)+raw[128:128+len(copy)]
        need((status, role) == (r['result'], r['role']) and
             r['size'] == [len(raw), len(out), work] and len(memory) == work, (i, name))
        yield r, raw, out, memory
