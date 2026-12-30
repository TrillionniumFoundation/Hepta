"""Four fixed in-memory UTF-8 arrays with exact acknowledgement order."""
from hashlib import sha256
import json
import struct

IDS = STREAM = (595,)
SUPPORT = (736,)
ALL = IDS+SUPPORT
ABI = {'f0': ['readbuf', 'mutbuf', 'mutbuf', 'u32']}
OUT, BAD = 4096, 0xffffffff
WORK = {595: 9600000, 736: 65536}
CASES = (('tile', 'hello', 0), ('青', '蓝色方块', 2),
         ('stars', '☆きらきら\n'*8, 64), ('line', 'a\r\nb\n' * 96, 257))
PART = b'.hepta-text-'+bytes(range(16)).hex().encode()+b'\0'


def need(ok, detail):
    if not ok:
        raise ValueError(detail)


def q(*values):
    return struct.pack('<'+'Q'*len(values), *values)


def source(path, data):
    return b'HTPBQ001'+q(1, 0, 1, len(path), len(data), 6, len(path+data)+6)+path+data+b'absent'


def receive(seq, status, payload=b''):
    return b'HTPBQ001'+q(2, seq, status, 0, 0, 0, len(payload))+payload


def row(data):
    stat = bytearray(144)
    struct.pack_into('<QQQII', stat, 0, 1, 2, 1, 33152, 1024)
    struct.pack_into('<Q', stat, 48, len(data))
    struct.pack_into('<QQQQ', stat, 88, 3, 4, 5, 6)
    return bytes(stat)


def run(check, name, leaf, text, split):
    path = '/canvas/'+leaf
    data = text.encode()
    label = leaf.encode()+b'\0'
    first = source(path.encode(), data)
    seq = 0

    def ask(code, item, mode, op=0, a=0, b=0, c=0, body=b''):
        nonlocal seq
        raw = first if not seq else receive(seq, code, item)
        seq += int(mode != 0)
        payload = b'HTPBS001'+q(mode, seq, op, a, b, c, len(body))+body
        tag = name+'-'+str(seq)+('-done' if not mode else '')
        return check(595, tag, raw, 64, payload, 'handoff' if mode else 'positive', name, seq == 1)[64:]

    ask(0, b'', 1, 1)
    ask(8, b'', 1, 2, 8, body=b'canvas\0')
    ask(11, b'', 1, 5, 8)
    ask(0, b'', 1, 8, 11)
    ask(0, b'', 1, 7, 11, body=label)
    code, item = (1 << 64)-2, b''
    digest = sha256(data).hexdigest()
    # Relay the actual 128-byte continuation as opaque data. The final output
    # has an independent hashlib oracle, across one or multiple blocks.
    for op in (3, 4, 6):
        packet = b'HRCODEC1'+q(op, 0)+item+(data if op == 4 else b'')
        issued = ask(code, item, 2, op, body=packet)
        expected = digest.encode() if op == 6 else None
        code = 64 if op == 6 else 128
        item = check(736, name+'-'+str(op), issued, code, expected, 'dependency')
        if op != 6:
            need(len(item) == 128 and item[:8] == b'HSHA2561', 'opaque codec continuation')
    ask(code, item, 1, 12, 16)
    ask(16, bytes(range(16)), 1, 4, 11, body=PART)
    ask(17, b'', 1, 13, 17, 384)
    count = 0
    values = {PART: bytearray()}
    while len(values[PART]) < len(data):
        tail = data[len(values[PART]):]
        actual = ask(count, b'', 1, 14, 17, len(tail), body=tail)
        count = split if split and not values[PART] else len(tail)
        need(0 < count <= len(actual), 'progress')
        values[PART].extend(actual[:count])
    need(bytes(values[PART]).decode() == text, 'full UTF-8 array')
    ask(count, b'', 1, 15, 17)
    ask(0, b'', 1, 6, 17)
    ask(0, row(values[PART]), 1, 5, 17)
    pair = ask(0, b'', 1, 16, 11, 1, len(PART), PART+label)
    left, right = pair[:len(PART)], pair[len(PART):]
    values[right] = values.pop(left)
    need(values == {label: data}, 'final mapping')
    ask(0, b'', 1, 15, 11)
    ask(0, b'', 1, 17, 11, body=PART)
    ask(0, b'', 1, 7, 11, body=label)
    ask(0, row(values[label]), 1, 5, 11)
    version = f'1:2:{len(data)}:3:4:5:6'
    result = dict(bytes=len(data), external_writers_transactionally_excluded=False, mode='create',
                  path=path, published=True, same_path_atomic_publication=True, sha256=digest,
                  version=version, was_new_file=True)
    expected = json.dumps(result, ensure_ascii=False, separators=(',', ':')).encode()
    output = ask(0, b'', 0, body=expected)
    need(json.loads(output) == result, 'final fields')
    return first


def exercise(check):
    for index, item in enumerate(CASES):
        first = run(check, 'item'+str(index), *item)
    check(595, 'short', first[:-1], BAD, b'', 'reject', 'short', True)
