"""Test finite streams of immutable records. All replies are local byte strings."""
from hashlib import sha256
import json
from struct import pack, pack_into

ABI = {'f0': ['readbuf', 'mutbuf', 'mutbuf', 'u32']}
SNAP = (635, 641, 678, 739, 761)
ALIASES = (SNAP,)
IDS = STREAM = tuple(sorted(SNAP+(650,)))
SUPPORT = (638,)
ALL = tuple(sorted(IDS+SUPPORT))
OUT, BAD = 74016, 0xffffffff
WORK = {**dict.fromkeys(SNAP, 5456952), 638: 8192, 650: 300000}
M, P = b'HMDTQ001', b'HPRDQ001'
SAMPLES = (('a-7', 0, 3), ('青/块-9', 257, 257), ('frame/αβ/🙂/end', 64, 65535))


def need(ok, detail):
    if not ok:
        raise ValueError(detail)


def q(*values):
    return pack('<'+'Q'*len(values), *values)


def packet(tag, fields, body=b''):
    return tag+q(*fields)+bytes(8*(10-len(fields)))+q(len(body))+body


def result(tag, mode, seq, op, value=0, cap=0, body=b''):
    return tag+q(mode, seq, op, value, cap, 0, len(body))+body


def data_record(word, size):
    raw = bytearray(144)
    pack_into('<QQQI', raw, 0, 1, 2, 1, 32768+word)
    pack_into('<Q', raw, 48, size)
    pack_into('<QQQQ', raw, 88, 3, 4, 5, 6)
    return bytes(raw)


def snapshot(word):
    # Two empty, fixed-capacity sections follow a 128-byte little-endian header.
    first, second = 128, 128+8192
    total = second+65536
    return (b'HMTSS001'+q(1, 0, 0, word, 1, 0, 0, 0, 0, total, 0, first, second, total, 0)
            + bytes(total-128))


def json_bytes(obj):
    return json.dumps(obj, ensure_ascii=False, separators=(',', ':')).encode()


def metadata(word):
    return dict(uid=0, gid=0, mode=word, link_count=1, xattr_names=[], xattr_sha256={},
                acl_sha256=sha256(b'').hexdigest(), metadata_platform='linux')


def collect(check, i, name, number, word, size, changed=False):
    name += '-collect'
    def step(j, raw, mode, op, value=0, cap=0, body=b'', role='handoff'):
        answer = result(b'HMDSR001', mode, min(3, j+1), op, value, cap, body)
        return check(i, name+'-'+str(j), raw, answer, role, name, j == 0)

    one = data_record(word, size)
    step(0, packet(M, [1, 0, 1, number]), 1, 1, number)
    step(1, packet(M, [2, 1, 0], one), 1, 2, number, 256)
    step(2, packet(M, [2, 2, 0]), 1, 1, number)
    if changed:
        msg = b'source metadata changed during capture'
        return step(3, packet(M, [2, 3, 0], data_record(word, size+1)),
                    3, 1, cap=len(msg), body=msg, role='reject')
    return step(3, packet(M, [2, 3, 0], one), 0, 1, body=snapshot(word), role='positive')


def render(check, i, name, request, word):
    name += '-render'
    raw = b'HRCODEC1'+q(2, 0)
    handoff = result(b'HMDSR001', 2, 1, 1, body=raw)
    frame = check(i, name+'-0', request, handoff, 'handoff', name, True)
    digest = check(638, f'{i}-{name}-codec', frame[64:], sha256(b'').hexdigest().encode(), 'dependency')
    carry = packet(M, [2, 1, len(digest)], digest)
    expected = result(b'HMDSR001', 0, 1, 2, body=json_bytes(metadata(word)))
    return check(i, name+'-1', carry, expected, 'positive', name)


def components(check, name, text):
    labels = text.encode().split(b'/')
    path = b'/'+text.encode()
    seq = 1

    def step(suffix, raw, mode, op, number=0, data=b'', role='handoff'):
        response = result(b'HBRDS001', mode, seq, op, number, body=data)
        return check(650, name+'-'+suffix, raw, response, role, name, suffix == 'start')

    step('start', packet(P, [1, 0, 1, 1, len(path)], b'/'+path), 1, 1)
    mark = 40
    for j, part in enumerate(labels[:-1]):
        seq += 1
        step(f'part-{j}', packet(P, [2, seq-1, mark]), 1, 2, mark, part+b'\0')
        seq += 1
        step(f'next-{j}', packet(P, [2, seq-1, mark+1]), 1, 5, mark)
        mark += 1
    raw = packet(P, [2, seq, 0 if len(labels) > 1 else mark])
    leaf = step('leaf', raw, 6, mark, len(labels[-1]), labels[-1])
    seq += 1
    step('end', packet(P, [3, seq-1]), 1, 5, mark)
    step('done', packet(P, [2, seq, 0]), 0, 0, role='positive')
    return leaf[64:]


def exercise(check):
    for j, (title, word, size) in enumerate(SAMPLES):
        label = 'record-'+str(j)
        leaf = components(check, label, title)
        need(leaf == title.rsplit('/', 1)[-1].encode(), label)
        for i in SNAP:
            first = collect(check, i, label, 51+j, word, size)
            frame = packet(M, [1, 0, 2, 0, 0, len(first)-64], first[64:])
            second = render(check, i, label, frame, word)
            need(json.loads(second[64:]) == metadata(word), label)
    for i in SNAP:
        collect(check, i, 'different', 71, 64, 121, True)
    for i in IDS:
        wire = packet(P, [1, 0, 1, 1, 2], b'//a') if i == 650 else packet(M, [1, 0, 1, 88])
        check(i, 'short', wire[:-1], BAD, 'reject', 'short', True)
