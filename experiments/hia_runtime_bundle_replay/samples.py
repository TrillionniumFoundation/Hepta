"""Closed byte streams for the three metadata readers and their JSON decoders."""
from hashlib import sha256
import json
import struct

LIMIT = {720: 9997, 723: 20000, 742: 20000}
ROUTES = {720: 685, 723: 713, 742: 740}
IDS = tuple(ROUTES)
SUPPORT = tuple(sorted((*ROUTES.values(), 717, 718)))
ALL = tuple(sorted(IDS+SUPPORT))
STREAM = IDS+tuple(ROUTES.values())
ABI = {'f0': ['readbuf', 'mutbuf', 'mutbuf', 'u32']}
OUT, BAD = 4096, 0xffffffff
WORK = {i: 1093814 if i in IDS else 65536 for i in ALL}
CASES = (('simple', 'tile', 0), ('split', 'line\tone\nnext', 3), ('unicode', '青🙂', 11))


def need(ok, detail):
    if not ok:
        raise ValueError(detail)


def q(*values):
    return struct.pack('<'+'Q'*len(values), *values)


def request(tag, fields, body=b''):
    return tag+q(*fields)+bytes(8*(10-len(fields)))+q(len(body))+body


def reply(tag, state, seq, op, a=0, b=0, c=0, body=b''):
    return tag+q(state, seq, op, a, b, c, len(body))+body


def fixture(length):
    # Fixed opaque data. No OS resources are opened.
    record = bytearray(144)
    struct.pack_into('<QQQII', record, 0, 1, 2, 1, 32768+384, 1024)
    struct.pack_into('<Q', record, 48, length)
    struct.pack_into('<QQQQ', record, 88, 3, 4, 5, 6)
    return bytes(record)


def nested(check, outer, name, packet, data):
    target = ROUTES[outer]

    def ask(step, arg, state, op, payload):
        want = reply(b'HBUJR001', state, min(step+1, 2), op, body=payload)
        return check(target, f'{name}-{step}', arg, 64, want, 'dependency', name, step == 0)

    one = ask(0, packet, 2, 1, data)
    text = data.decode('utf-8')
    wide = text.encode('utf-32le')
    decoded = b'HPYDER01'+q(0, 1, len(text), 0, 0, 0, len(wide))+wide
    d = check(717, f'{outer}-{name}', one[64:], len(decoded), decoded, 'dependency')
    parse = b'HPYJSQ01'+q(1, len(text), 0, LIMIT[outer], LIMIT[outer], 0, len(wide))+wide
    two = ask(1, request(b'HBUJQ001', (2, 1, len(d)), d), 2, 2, parse)
    typed = b'HPYJSR01'+q(0, 7, 1, 0, len(text), 1, len(wide))+wide
    v = check(718, f'{outer}-{name}', two[64:], len(typed), typed, 'dependency')
    result = ask(2, request(b'HBUJQ001', (2, 2, len(v)), v), 0, 0, typed)
    need(result[128:].decode('utf-32le').encode() == data, 'nested value')
    return result


def begin(data):
    key = b'.hepta-upload-'+sha256(data).hexdigest().encode()+b'.json'
    raw = request(b'HBUMQ001', (1, 0, 1, 11, len(key)), key)
    return raw, key


def stream(check, i, name, title, split):
    obj = dict(label=title, state='staging', size=len(title.encode()))
    data = json.dumps(obj, separators=(',', ':'), ensure_ascii=False).encode()
    initial, key = begin(data)
    seq = 0

    def send(code, item, op, a=0, b=0, c=0, payload=b'', state=1, final=False):
        nonlocal seq
        raw = initial if seq == 0 else request(b'HBUMQ001', (2, seq, code), item)
        seq += int(not final)
        want = reply(b'HBUMR001', state, seq, op, a, b, c, payload)
        return check(i, f'{name}-{seq}'+('-done' if final else ''), raw, 64, want,
                     'positive' if final else 'handoff', name, seq == 1)

    send(0, b'', 1, 11, payload=key+b'\0')
    send(38, b'', 2, 38)
    frozen = fixture(len(data))
    send(0, frozen, 5)
    send(1024, b'', 2, 38)
    if i == 720:
        send(0, frozen, 9, 38)
        send(0, b'', 17, 0, 8192)
    else:
        send(0, frozen, 17, 0, 131072)
    send(0, b'', 8, 38, 1)

    chunks = [data[:split], data[split:]] if split else [data]
    part, offset = b'', 0
    for index in range(len(chunks)+1):
        if i == 720:
            # These samples have 3 or more bytes in the first fragment.
            requested = retained = 16384 if index == 0 else 8192
        else:
            requested, retained = 131072-offset, 16385-offset
        send(len(part), part, 14, 38, requested, retained)
        if index < len(chunks):
            part = chunks[index]
            offset += len(part)
    parse = request(b'HBUJQ001', (1, 0, 1, len(data), 0, LIMIT[i], LIMIT[i]), data)
    frame = send(0, b'', 5, payload=parse, state=2)
    answer = nested(check, i, name, frame[64:], data)
    send(len(answer), answer, 3, 38)
    send(0, b'', 18)
    final = send(0, b'', 1, payload=data, state=0, final=True)
    need(final[64:] == data and json.loads(final[64:]) == obj, 'completed record')
    return final[64:]


def exercise(check):
    for args in CASES:
        results = [stream(check, i, *args) for i in IDS]
        need(len(set(results)) == 1, 'different reader results')
    raw, _ = begin(b'{"label":"tile"}')
    for i in IDS:
        check(i, 'short', raw[:-1], BAD, b'', 'reject', 'short', True)
