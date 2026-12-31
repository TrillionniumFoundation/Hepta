"""Independent prediction of all 98 f0 invocations from fixed scalar inputs."""
import json
from struct import pack, unpack_from

from catalog import need

GATES = (182, 189, 191, 207, 210, 212, 463, 470)
SUPPORT = (184, 208, 214)
IDS = tuple(sorted(GATES+SUPPORT))
MORE = 0xfffffff0
LIMIT = (1 << 64)-1
KINDS = {1: ('PJRWGQ01', 'process_read'), 2: ('PJSWGQ01', 'process_status'),
         4: ('PJWWGQ01', 'process_wait')}


def q(*xs):
    return pack('<'+'Q'*len(xs), *xs)


def word(buf, pos):
    return unpack_from('<Q', buf, pos)[0]


def compact(obj):
    return json.dumps(obj, separators=(',', ':'), ensure_ascii=False).encode()


def wrap(body, magic=b'HRCFGM01'):
    return magic+q(0, 0, len(body))+body


def transfer(i, label, packet, step, tag, message):
    return i, label, packet, MORE, b'', 'handoff', (step, tag, message)


def checks():
    for gate, kind, left, right, seconds, remainder, data in (
            (191, 1, 'A', 'B', 10, 123456789, {'n': 45}),
            (463, 2, 'ABC', 'QQ', 18446744073709551, 615999999, {'n': 77, 't': 'é'}),
            (212, 4, 'X', 'BBBB', 1, 999999, {'n': 3, 't': '青'}),
            (470, 1, 'A', 'B', 0, 1000000, {'n': 1})):
        body, final, render = (182, 189, 184) if gate in (191, 463) else (207, 210, 208)
        fields = compact(dict(host=left, job_id=right))
        prefix, action = KINDS[kind]
        src = prefix.encode()+q(1, len(fields), 0, 0, 0)+fields
        part = b'PJOWQ001'+q(kind, len(fields), 0)+fields
        query = b'PJOGQ001'+q(kind, 0, len(fields), 0)+fields
        yield transfer(gate, 'start', src, 1, 0, part)
        yield transfer(body, 'body', part, 1, 0, b'PJOPCQ01')
        yield transfer(body, 'return-1', part, 2, 1, query)
        yield transfer(body, 'grow', part, 2, 1, query)

        a, b = left.encode(), right.encode()
        params = bytearray(256)
        params[:32] = b'PJOPR001'+q(0, kind, 1)
        params[48:72] = q(16384, len(a), len(b))
        if kind == 4:
            params[104:112] = q(10)
        pair = bytes(params)+a+b
        args = b'PJOPQ001'+q(len(fields), kind)+fields
        yield 214, 'pair', args, 256, pair, 'dependency', None

        table = bytearray(512)
        table[:24] = b'PJRCR001'+q(0, 1)
        table[56:64] = q(len(a)+len(b))
        for j in range(17):
            offset = 512 + len(b)*(j > 2) + len(a)*(j > 3)
            length = {2: len(b), 3: len(a)}.get(j, 0)
            table[96+16*j:112+16*j] = q(offset, length)
        record = bytes(table)+b+a
        head = b'PJOGR001'+q(0, kind, 64, len(pair), len(record), 64, 0)
        whole = head+bytes(64)+pair+record+bytes(64)
        span = b'PJOOQ001'+q(kind, 0, len(whole), 0)+whole
        yield transfer(body, 'prepare', part, 3, 2, span)
        obj = compact(data)
        joined = b'PJOFSQ01'+q(kind, len(whole), len(obj))+bytes(32)+whole+obj
        yield transfer(body, 'return-3', part, 4, 3, joined)
        yield transfer(final, 'finish', joined, 1, 0, b'HRCFGQ01'+q(6, 0))
        yield transfer(final, 'return-1', joined, 2, 1, b'PJOFSC01')

        millis = (seconds*10**9+remainder)//10**6
        need(millis <= LIMIT, 'valid timestamp')
        stamp = b'PJOCP001'+q(1, len(a), len(b), kind, millis)+a+b
        yield transfer(final, 'return-2', joined, 3, 2, stamp)
        note = compact(dict(action=action, at_unix_ms=millis, host=left,
                            outcome=dict(ok=True, phase='observation'), subject=right))+b'\n'
        yield render, 'timestamp', stamp, 32+len(note), wrap(note), 'dependency', None
        block = b'HPOAQ001'+q(1, 2, len(note))+bytes(32)+b'/A'+note
        yield transfer(final, 'return-3', joined, 4, 3, block)
        yield transfer(final, 'return-4', joined, 5, 4, b'PJOFSP01')
        merge = b'PJOCP001'+q(2, len(a), len(b), 1, len(obj))+a+b+obj
        yield transfer(final, 'return-5', joined, 6, 2, merge)
        rendered = compact({'audit_recorded': True, **data})
        expected = wrap(rendered)
        yield render, 'merge', merge, len(expected), expected, 'dependency', None
        yield transfer(final, 'return-6', joined, 7, 5, b'SVCPJ001'+q(1, len(rendered))+rendered)
        yield final, 'return-7', joined, 32, expected, 'positive', None
        yield body, 'return-4', part, 32, wrap(rendered, b'PJOWR001'), 'positive', None
        if len(expected) > 64:
            yield transfer(gate, 'grow', src, 1, 0, part)
        yield gate, 'return-1', src, 32, expected, 'positive', None
        if gate in (191, 212):
            for sec, ns, name in ((18446744073709551, 616000000, 'range'),
                                  (0, 1000000000, 'fraction')):
                yield transfer(final, 'control', joined, 1, 0, b'HRCFGQ01'+q(6, 0))
                yield transfer(final, 'return-1', joined, 2, 1, b'PJOFSC01')
                result = 0xffffffff if ns >= 10**9 else 0xfffffff9
                need(ns >= 10**9 or sec*1000+ns//10**6 == LIMIT+1, 'negative boundary')
                yield final, name, joined, result, b'', 'reject', (sec, ns)
    for i in GATES:
        yield i, 'short', b'bad', 0xffffffff, b'', 'reject', None


def compare(prediction, item, frame, before, result, output, state):
    i, suffix, raw, expected_status, data, role, pending = prediction
    name = item['label']
    need(item['index'] == i and name.split('-', 1)[1] == suffix and item['role'] == role, name)
    need(frame == raw and result == expected_status and data.ljust(len(output), b'\0') == output, name)
    if result == MORE:
        step, tag, packet = pending
        need(word(state, 264) == step and word(state, 272) == tag and not word(state, 320), name)
        offset = word(state, 288)
        need(word(state, 296) == len(packet) and state[offset:offset+len(packet)] == packet, name)
    elif pending:
        pos = word(before, 304)
        need(before[pos:pos+40] == b'PJOFST01'+q(0, 0, *pending), name)
