"""Pure formulas on the synthetic input bytes. No parsing of program output."""
import json
from struct import pack, unpack_from

from catalog import digest, need

IDS = (168, 173, 184, 201, 204, 208, 214, 381, 615)
TAGS = (b'HCMDEQ01', b'PHERQ001', b'PJOCP001', b'PJSOQ001', b'PJTOQ001',
        b'PJOCP001', b'PJOPQ001', b'HPRRQ001', b'HWPPQ001')
BAD, SHORT, RESIZE = 0xffffffff, 0xfffffffe, 0xffffffd0


def q(*values):
    return pack('<'+'Q'*len(values), *values)


def words(data, n):
    return unpack_from('<'+'Q'*n, data, 8)


def compact(value):
    return json.dumps(value, ensure_ascii=False, separators=(',', ':')).encode()


def projection(i, raw, room, size):
    need(raw[:8] == TAGS[IDS.index(i)], 'magic')
    work = bytearray(size)
    invalid = BAD, b'', work
    short = SHORT, b'', work

    if i == 168:
        version, n = words(raw, 2)
        data = raw[24:]
        if version != 1 or n != len(data):
            return invalid
        origin = 1 << 20
        if room < 64 or size < origin + 2*n + 8:
            return short
        [key] = json.loads(data)
        field = key.encode()
        cursor = data.index(b'":')+1
        line = 1+data[:cursor].count(b'\n')
        column = cursor-data.rfind(b'\n', 0, cursor)-1
        msg = (f'unknown field `{key}`, expected `schema` or `files` '
               f'at line {line} column {column}').encode()
        last = origin+n
        work[16384:16408] = q(origin+cursor, origin, last)
        work[16432:16504] = q(310, origin+cursor, origin, 3, last+len(field), last, len(field), 0, 1)
        work[131072:131072+len(msg)] = msg
        work[origin:last+len(field)] = data+field
        return 64+len(msg), b'HCMDEP01'+q(1, 3, line, column, len(msg), 0, 0)+msg, work

    if i in (173, 381):
        first = i == 173
        if len(raw) != (80 if first else 64):
            return invalid
        n = words(raw, 2 if first else 3)[-1]
        if not 1 <= n < 4096:
            return invalid
        if room < (64 if first else 32):
            return short
        need(size == (1024 if first else 4096), 'decimal state')
        names = {1: 'Operation not permitted', 2: 'No such file or directory',
                 7: 'Argument list too long', 13: 'Permission denied', 22: 'Invalid argument',
                 34: 'Numerical result out of range'}
        desc = names.get(n, f'Unknown error {n}')
        msg = f'{desc} (os error {n})'.encode()
        start = 64 if first else 128
        work[start:start+len(msg)] = msg
        out = (b'PHPRS001'+q(1, n, 0, 0, 0, len(msg), 0) if first else
               b'HRCFGM01'+q(1, 0, len(msg)))+msg
        if len(out) > room:
            return short if first else (RESIZE, b'HGRWS002'+q(2, len(out), 0), work)
        return len(out), out, work

    if i in (184, 208):
        op, n, m, kind, value = words(raw, 5)
        if n+m > len(raw)-48:
            return invalid
        try:
            x = raw[48:48+n].decode()
            y = raw[48+n:48+n+m].decode()
        except UnicodeDecodeError:
            return invalid
        suffix = raw[48+n+m:]
        if op == 1:
            actions = {1: 'process_read', 2: 'process_status'}
            if i == 208:
                actions[4] = 'process_wait'
            if kind not in actions or suffix:
                return invalid
            obj = dict(action=actions[kind], at_unix_ms=value, host=x,
                       outcome=dict(ok=True, phase='observation'), subject=y)
            body = compact(obj) + b'\n'
        else:
            need(op == 2 and kind == 1 and value == len(suffix), 'fixed object input')
            body = compact(dict(audit_recorded=True, **json.loads(suffix)))
        length = len(body)+32
        if room < length:
            return short
        return length, b'HRCFGM01'+q(0, 0, len(body))+body, work

    if i == 201:
        mode, key, m, n, *rest = words(raw, 8)
        need(len(raw) == 72 and not mode and not any(rest), 'numeric subtype')
        if not 3 <= key <= 5 or m >= 64:
            return invalid
        if room < 72 or size < 64:
            return short
        flags = (31 | ((m & 48) << 1)) if key == 3 else 2 if key == 4 else 0
        clipped = min(n, 30) if not flags else 0
        folded = 0
        if key != 4:
            for dst, src in enumerate((1, 2, 4, 5, 3, 6)):
                folded |= ((flags >> src) & 1) << dst
        return (72, b'PJSOR001'+q(0, clipped, 24, flags, 0, 20 if key == 4 else 10+clipped,
                                 folded, flags & 28), work)

    if i == 204:
        a, bits, n, m, b, c = words(raw, 6)
        need(not (a or b or c), 'slice subset')
        if n > 128 or bits > 3 or len(raw) != 56+n+m:
            return invalid
        if size < 128 or room < 32:
            return short
        work[:32] = q(56+n, len(raw), n, bits)
        if room < 32+m:
            return short
        return 32+m, b'PJTOR001'+q(0, m, 0)+raw[56+n:], work

    n, k = words(raw, 2)
    s = raw[24:]
    if n != len(s) or k not in ((1, 2, 4) if i == 214 else (1,)):
        return invalid
    if room < 256:
        return short
    magic = b'PJOPR001' if i == 214 else b'HWPPR001'
    header = bytearray(256)
    header[:24] = magic+q(0, k)
    extent = 65536+max(512, len(raw))
    if size < extent:
        header[8:16], header[80:88] = q(2), q(extent)
        return 256, header, work
    data = json.loads(s)
    if i == 615:
        need(data == {}, 'empty parameters')
        work[32768:32776] = q(2)
        return 256, header, work
    left, right = data['host'].encode(), data['job_id'].encode()
    start = raw.index(b'"'+left+b'"')
    second = raw.index(b'"'+right+b'"')
    end = second+2+len(right)
    ranged, timed = 'limit' in data, 'timeout_seconds' in data
    x, y = data.get('stdout_offset', 0), data.get('stderr_offset', 0)
    limit = data.get('limit', 16384)
    timeout = data.get('timeout_seconds', 10 if k == 4 else 0)
    work[:8] = q(end)
    work[808:816] = q(6)
    work[824:832] = q(k)
    work[32768:32770] = bytes([2, 5])
    work[65568:65584] = q(start, len(left))
    work[65600:65616] = q(second, len(right))
    if ranged or timed:
        work[8:16] = q(limit if ranged else timeout)
        work[88:104] = q(raw.rindex(b':')+1, 17)
        work[808:816] = q(62 if ranged else 70)
        if ranged:
            for offset, value in [(65648, x), (65680, y), (65712, limit)]:
                work[offset:offset+8] = q(value)
        else:
            work[65744:65752] = q(timeout)
    else:
        work[16:24] = q(len(right))
        work[88:104] = q(second, 5)
    total = 256+len(left)+len(right)
    if total > room:
        header[8:16], header[80:88] = q(3), q(total)
        return 256, header, work
    header[24:72] = q(1, x, y, min(limit, 16384), len(left), len(right))
    header[88:128] = q(ranged, limit if ranged else 0, timeout, timed, timeout if timed else 0)
    return 256, header+left+right, work


def examples(payload):
    unique, pairs = set(), {}
    for row in payload['records']:
        name, i = row['label'], row['index']
        key = i, name
        need(key not in unique and i in IDS, key)
        unique.add(key)
        raw = bytes.fromhex(payload['frames'][row['packet']])
        n, room, size = row['size']
        need(len(raw) == n and digest(raw) == row['packet'], key)
        result, data, work = projection(i, raw, room, size)
        if result in (SHORT, BAD):
            role = 'reject'
        elif i == 615 or result == RESIZE or (i == 214 and words(data, 1)[0] in (2, 3)):
            role = 'control'
        else:
            role = 'positive'
        need((result, role) == (row['result'], row['role']), key)
        need(len(data) <= room and len(work) == size, key)
        if name.startswith('decimal-'):
            msg = data[64 if i == 173 else 32:]
            if i == 173:
                pairs[name] = msg
            else:
                need(pairs.pop(name) == msg, key)
        if i in (184, 208) and name != 'extra' and not name.startswith('render-4-'):
            values = raw, data, result, room
            if i == 184:
                pairs[name] = values
            else:
                need(pairs.pop(name) == values, key)
        yield row, raw, data.ljust(room, b'\0'), work, bytes(size)
    need(not pairs, 'unmatched pair')
