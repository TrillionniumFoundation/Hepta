"""Closed rollback acknowledgements for fixed synthetic labels. No application resources."""
from hashlib import sha256
import json
import struct

IDS = (31, 32, 734)
RECORDS = {31: 720, 32: 723, 734: 742}
ACTORS = {31: 712, 32: 715, 734: 748}
SUPPORT = tuple(sorted((*RECORDS.values(), *ACTORS.values(), 736)))
ALL = tuple(sorted(IDS + SUPPORT))
STREAM = IDS+tuple(RECORDS.values())
ABI = {'f0': ['readbuf', 'mutbuf', 'mutbuf', 'u32']}
OUT, BAD = 4096, 0xffffffff
WORK = {i: 4300000 if i in IDS else 1093814 if i in STREAM else 65536 for i in ALL}
CASES = (('tile', 'sample01'), ('青四', 'note_321-B'))
ABSENT = (1 << 64)-2


def need(ok, detail):
    if not ok:
        raise ValueError(detail)


def q(*values):
    return struct.pack('<'+'Q'*len(values), *values)


def packet(tag, fields, body=b''):
    return tag+q(*fields)+bytes(8*(10-len(fields)))+q(len(body))+body


def reply(tag, state, seq, op=0, a=0, b=0, body=b''):
    return tag+q(state, seq, op, a, b, 0, len(body))+body


def frozen():
    record = bytearray(144)
    struct.pack_into('<QQQII', record, 0, 1, 2, 1, 33152, 1024)
    struct.pack_into('<QQQQ', record, 88, 3, 4, 5, 6)
    return bytes(record)


def key_request(key, mark):
    size = len(key)+len(mark)
    return b'HBUBQ001'+q(1, 0, 3, 11, len(key), 0, 0, 0, len(mark), 0, size)+bytes(64)+key+mark


def child(i, key, kind):
    caps = (9997, 9997, 9998) if i == 31 else (20000,)*3
    return b'HBURQ001'+q(1, 0, kind, 3, 0, len(key), 0, 0, 0, 0, 0, 0,
                         *caps, 0, 0, 0, len(key))+key


def digest_record(check, i, name, encoded, data):
    need(encoded == b'HRCODEC1'+q(2, 0)+data, 'codec input')
    digest = sha256(data).hexdigest().encode()
    return check(736, f'{i}-{name}', encoded, 64, digest, 'dependency')


def run(check, i, name, key, mark):
    trace = 0
    request = key_request(key, mark)

    def step(code, item, state, op=0, a=0, b=0, payload=b''):
        nonlocal trace
        raw = request if not trace else packet(b'HBUBQ001', (2, trace, code), item)
        trace += int(state != 0)
        want = reply(b'HBUBR001', state, trace, op, a, b, payload)
        final = state == 0
        label = f'{name}-{trace}'+('-done' if final else '')
        result = check(i, label, raw, 64, want, 'positive' if final else 'handoff', name, trace == 1)
        return result[64:]

    one = step(0, b'', 2, 2, payload=b'HRCODEC1'+q(2, 0)+key)
    v1 = digest_record(check, i, name+'-key', one, key)
    step(64, v1, 1, 6, 11, payload=b'.hepta-lock-'+v1[:24]+b'\0')
    step(44, b'', 1, 2, 44)
    step(0, frozen(), 1, 5)
    step(1024, b'', 1, 2, 44)
    step(0, frozen(), 1, 8, 44, 2)
    if i == 31:
        step(0, b'', 1, 9, 44)
    else:
        step(0, b'', 1, 16, 44, 131072)
    step(0, b'', 1, 8, 44, 1)
    step(0, b'', 1, 8, 44, 1)
    step(0, b'', 1, 10, 44)

    combined = key+b'\0'+mark
    two = step(0, b'', 2, 2, payload=b'HRCODEC1'+q(2, 0)+combined)
    v2 = digest_record(check, i, name+'-combined', two, combined)
    prefix = b'.hepta-upload-'+v2
    tag = prefix+b'.json'
    get = packet(b'HBUMQ001', (1, 0, 1, 0, len(tag)), tag)
    actual = step(64, v2, 2, 7, 11, payload=get)
    dep = RECORDS[i]
    query = reply(b'HBUMR001', 1, 1, 1, body=tag+b'\0')
    check(dep, name+'-ask', actual, 64, query, 'dependency', name, True)
    absent = check(dep, name+'-absent', packet(b'HBUMQ001', (2, 1, ABSENT)), 64,
                   reply(b'HBUMR001', 0, 1), 'dependency', name)
    actor = step(len(absent), absent, 2, 8, payload=child(i, key, 1))
    empty = reply(b'HBUJR001', 0, 0, body=reply(b'HBURR001', 0, 0))
    chosen = check(ACTORS[i], name, actor, 64, empty, 'dependency')
    step(len(chosen), chosen, 1, 13, 11, payload=prefix+b'\0')

    # Keep the secondary metadata sink abstract. Nothing is created or modified.
    record = child(i, key, 9)
    message = packet(b'HBUMQ001', (1, 0, 2, 0, len(tag), len(record)), tag+record)
    step(ABSENT, b'', 2, 7, 11, payload=message)
    step(64, reply(b'HBUMR001', 0, 15), 1, 3, 44)
    if i != 31:
        step(0, b'', 1, 17)
    final = step(0, b'', 0, payload=b'{"aborted":true}')
    need(json.loads(final) == {'aborted': True}, 'acknowledgement')
    return request


def exercise(check):
    for i in IDS:
        for index, (key, mark) in enumerate(CASES):
            raw = run(check, i, f'item{index}', key.encode(), mark.encode())
        check(i, 'short', raw[:-1], BAD, b'', 'reject', 'short', True)
