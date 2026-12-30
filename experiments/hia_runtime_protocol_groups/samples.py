"""In-memory record conversions. All integer fields and labels are synthetic."""
from base64 import b64encode
from hashlib import sha256
from struct import pack
import json

IDS = (696, 701, 702, 705, 706)
SUPPORT = (691,)
ALL = tuple(sorted(IDS+SUPPORT))
STREAM = (702,)
OUT, BAD = 131072, 0xffffffff
WORK = {i: 5 << 20 if i == 705 else 131072 for i in ALL}
ABI = {'f0': ['readbuf', 'mutbuf', 'mutbuf', 'u32']}
VECTORS = ((), (('sample', b'ab'),), (('sample', b'abc'), ('tile', bytes(range(16)))),
           (('ink', '紫色🙂'.encode()), ('row', b'XYZ'), ('tail', b'\0\xff')))


def need(ok, label):
    if not ok:
        raise ValueError(label)


def frame(tag, *values):
    need(len(tag) == 8, tag)
    return tag+pack('<'+'Q'*len(values), *values)


def wire(obj):
    return json.dumps(obj, separators=(',', ':')).encode()


def wide(text):
    return text.encode('utf-32le')


def digest(data):
    return sha256(data).hexdigest()


def metadata(j):
    fields = VECTORS[j]
    encoded = {k: b64encode(v).decode('ascii') for k, v in fields}
    # Inert record literals. There is no system object behind them.
    obj = dict(uid=1024, gid=1025, mode=384, nlink=j+1, flags=0, xattrs=encoded, acl=None)
    size = 73856+sum(len(data) for _, data in fields)
    data = bytearray(size)
    names, end = 8320, 73856
    for k, (label, value) in enumerate(fields):
        key = label.encode('ascii')
        data[names:names+len(key)] = key
        data[end:end+len(value)] = value
        data[128+32*k:160+32*k] = pack('<QQQQ', names, len(key), end, len(value))
        names += len(key)+1
        end += len(value)
    data[:128] = frame(b'HMTSS001', 1, obj['uid'], obj['gid'], obj['mode'], obj['nlink'],
                       0, len(fields), names-8320, end-73856, end, 0, 128, 8320, 73856, 0)
    return obj, bytes(data)


def value(text):
    body = wide(text)
    return frame(b'HPYJSR01', 0, 5, 1, 0, len(text), 1, len(body))+body


def choice(text, field):
    raw = wide(text)
    return frame(b'HINRPQ01', 2, len(text), 0, field, 0, 0, len(raw))+raw


def status(seq, kind, data, final=False):
    return frame(b'HINSR001', 0 if final else 2, seq, kind, 0, 0, 0, len(data))+data


def resume(seq, payload):
    return frame(b'HINSQ001', 2, seq, len(payload), 0, 0, 0, 0, 0, 0, 0, len(payload))+payload


def exercise(check):
    for j in range(len(VECTORS)):
        label = 'record-'+str(j)
        obj, expected = metadata(j)
        text = wire(obj).decode()
        raw = frame(b'HINDMQ01', 1, len(text), 0, 0, 0, 0, 4*len(text))+wide(text)
        section = frame(b'HINMS001', 1, 1, obj['uid'], 1, obj['gid'], 1, obj['nlink'],
                        1, 1, obj['mode'], 1, 0, 1, 0, len(expected))+expected
        packet = frame(b'HINMDR01', 0, 1, len(section), 0, 0, 0, len(section))+section
        decoded = check(705, label, raw, len(packet), packet)
        record = decoded[192:]
        encode = frame(b'HINEMQ01', 1, 0, 0, 0, 0, 0, len(record))+record
        actual = check(706, label, encode, len(text), text.encode())
        need(json.loads(actual) == obj and actual == wire(obj), 'roundtrip')

        name = 'sample-'+str(100+j)
        inode, count = 11+j, obj['nlink']
        now = digest(actual)
        tags = ('complete', digest(b'first'+actual), digest(b'last'+actual))
        sample = dict(state=tags[0], before_sha256=tags[1], after_sha256=tags[2])
        contents = wire(sample).decode()
        data = name.encode()+wide(contents)
        begin = frame(b'HINSQ001', 1, 0, 1, 0, inode, count, len(name), len(contents),
                      0, 0, len(data))+data
        response = check(702, label+'-begin', begin, 64, status(1, 1, choice(contents, 4)),
                         'handoff', label, True)
        for k in range(3):
            field = value(tags[k])
            expected_field = frame(b'HINRPR01', 0, 0, 3, 0, 0, 0, len(field))+field
            picked = check(696, label+'-field-'+str(k), response[64:], len(expected_field), expected_field)
            if k == 0:
                query = frame(b'HINHQ001', 1, 0, 1, *([0]*8))
                answer = check(702, label+'-digest', resume(1, picked), 64, status(2, 2, query),
                               'handoff', label)
                need(answer[64:] == query, 'digest descriptor')
                # Only the byte array from 706 is hashed. No descriptor or resource is opened.
                supplied = frame(b'HINHR001', 0, 0, 1, 0, 0, 0, 64)+now.encode()
                response = check(702, label+'-before', resume(2, supplied), 64,
                                 status(3, 1, choice(contents, 5)), 'handoff', label)
            elif k == 1:
                response = check(702, label+'-after', resume(3, picked), 64,
                                 status(4, 1, choice(contents, 6)), 'handoff', label)
        pieces = [value(t) for t in tags]
        blob = name.encode()+now.encode()+b''.join(pieces)
        layout = frame(b'HINRV001', 1, inode, count, len(name), 64, *map(len, pieces),
                       0, 0, 0, 0, 0, 0, len(blob))+blob
        completed = check(702, label+'-done', resume(4, picked), 64, status(4, 1, layout, True),
                          'positive', label)
        report = dict(state=tags[0], transaction_id=name, inode=inode, link_count=count,
                      atomic_visibility=False, current_sha256=now,
                      before_sha256=tags[1], after_sha256=tags[2])
        compact = wire(report).decode()
        ir = frame(b'HINIR001', 1, len(compact), 0, 0, 0, 0, 4*len(compact))+wide(compact)
        rendered = check(701, label, completed[64:], len(ir), ir)
        native = frame(b'HINFJQ01', 1, len(compact), 0, len(compact), 0, 0, len(rendered)-64)
        standard = json.dumps(report).encode('ascii')
        want = frame(b'HPYJSR01', 1, 7, 1, 0, len(standard), 2, len(standard))+standard
        final = check(691, label, native+rendered[64:], len(want), want, 'dependency')
        need(json.loads(final[64:]) == report, label)

    for index, msg in ((705, raw), (706, encode), (696, response[64:]), (701, completed[64:])):
        check(index, 'short', msg[:-1], BAD, b'', 'reject')
    check(702, 'short', begin[:-1], BAD, b'', 'reject', 'short', True)
