"""Synthetic byte arrays with stateful assembly and versioned replacement."""
import base64
from hashlib import sha256
import json
import struct

BODIES = (424, 719, 727, 760)
TARGET = {424: 746, 719: 746, 727: 763, 760: 763}
IDS = STREAM = tuple(sorted((*BODIES, 746, 763)))
SUPPORT = (736, 756, 765)
ALL = tuple(sorted((*IDS, *SUPPORT)))
ABI = {'f0': ['readbuf', 'mutbuf', 'mutbuf', 'u32']}
OUT, BAD = 4096, 0xffffffff
WORK = {i: 2200000 if i in BODIES else 1100000 if i in STREAM else 65536 for i in ALL}
CASES = (('tile', b'hello', 0), ('青', bytes(range(31))+b'\xff', 7))
ABSENT = (1 << 64)-2
TAG = b'0123456789abcdef'*2
PART = b'.hepta-write-'+TAG
OLD = b'1:2:0:3000000004:5000000006'


def need(ok, detail):
    if not ok:
        raise ValueError(detail)


def q(*values):
    return struct.pack('<'+'Q'*len(values), *values)


def wire(doc):
    return json.dumps(doc, separators=(',', ':')).encode()


def request(tag, label, middle, data, marker=11):
    return tag+q(1, 0, 1, marker, len(label), len(middle), len(data), 1, 0, 0,
                 len(label+middle+data))+label+middle+data


def again(tag, seq, number, item=b''):
    return tag+q(2, seq, number)+bytes(56)+q(len(item))+item


def reply(tag, mode, seq=0, op=0, a=0, b=0, c=0, body=b''):
    return tag+q(mode, seq, op, a, b, c, len(body))+body


def row(inode=2, size=0):
    record = bytearray(144)
    struct.pack_into('<QQQII', record, 0, 1, inode, 1, 33152, 1024)
    struct.pack_into('<Q', record, 48, size)
    struct.pack_into('<QQQQ', record, 88, 3, 4, 5, 6)
    return bytes(record)


class Flow:
    def __init__(self, check, index, name, opening):
        self.check, self.index, self.name, self.opening = check, index, name, opening
        self.seq = 0
        self.tag = b'HBWTR001' if index in BODIES else b'HPUBR001'

    def ask(self, number, item, mode, op=0, a=0, b=0, c=0, data=b''):
        raw = self.opening if not self.seq else again(self.opening[:8], self.seq, number, item)
        self.seq += int(mode != 0)
        expected = reply(self.tag, mode, self.seq, op, a, b, c, data)
        name = self.name+f'-{self.seq}'+('-done' if mode == 0 else '')
        return self.check(self.index, name, raw, 64, expected, 'handoff' if mode else 'positive',
                          self.name, self.seq == 1)

    def version(self, number, item, label, close=True):
        self.ask(number, item, 1, 1, 11, data=label+b'\0')
        self.ask(39, b'', 1, 2, 39)
        self.ask(0, row(), 1, 2, 39)
        if close:
            self.ask(0, row(), 1, 3, 39)
        req = b'HSTVER01'+q(1, 1, 2, 0, 3, 4, 5, 6)
        packet = self.ask(0, b'' if close else row(), 2, 1, data=req)
        return self.check(765, f'{self.index}-{self.name}-{self.seq}', packet[64:],
                          len(OLD), OLD, 'dependency')


def replace(check, index, name, request_body, label, staged):
    need(request_body == request(b'HPUBQ001', label, PART, OLD, 0), 'forward')
    raw = request_body[:32]+q(11)+request_body[40:]
    flow = Flow(check, index, name, raw)
    step = flow.ask
    first = flow.version(0, b'', label)
    step(len(first), first, 1, 6, 11, data=PART+b'\0')
    step(44, b'', 1, 2, 44)
    step(0, row(4, len(staged)), 1, 5)
    second = flow.version(1024, b'', label, False)
    step(len(second), second, 2, 2, 39, 44, data=b'HMDTQ001'+q(1, 0, 3)+bytes(64))
    step(64, reply(b'HMDSR001', 0, 3, 3), 1, 3, 39)
    step(0, b'', 1, 7, 44)
    step(0, b'', 1, 3, 44)
    last = flow.version(0, b'', label)
    pair = label+b'\0'+PART+b'\0'
    event = step(len(last), last, 1, 10, 11, len(label)+1, len(PART)+1, pair)
    # Opaque symbols and byte arrays only. No filesystem calls.
    values = {label: b'', PART: bytes(staged)}
    left, right, end = event[64:].split(b'\0')
    need(not end and left == label and right == PART, 'replacement labels')
    values[left] = values.pop(right)
    step(0, b'', 1, 7, 11)
    terminal = step(0, b'', 0)
    need(values == {label: bytes(staged)} and len(values[left]) > 0, 'nonempty replacement')
    return terminal, values[left]


def run(check, i, name, label, data, split):
    coded = base64.b64encode(data)
    raw = request(b'HBWTQ001', label, OLD, coded)
    flow = Flow(check, i, name, raw)
    step = flow.ask
    packet = step(0, b'', 2, 2, data=b'HRCODEC1'+q(2, 0)+label)
    digest = sha256(label).hexdigest().encode()
    key = check(736, f'{i}-{name}-key', packet[64:], 64, digest, 'dependency')
    step(64, key, 1, 6, 11, data=b'.hepta-lock-'+key[:24]+b'\0')
    step(44, b'', 1, 2, 44)
    step(0, row(3), 1, 5)
    step(1024, b'', 1, 2, 44)
    step(0, row(3), 1, 8, 44, 2)
    step(0, b'', 1, 9, 44)
    step(0, b'', 1, 8, 44, 1)
    step(0, b'', 1, 8, 44, 1)
    step(0, b'', 1, 10, 44)
    version = flow.version(0, b'', label)
    request_data = step(len(version), version, 2, 3, data=b'HRCODEC1'+q(4, 0)+coded)
    expected = reply(b'HBRDS001', 0, body=data)
    decoded = check(756, f'{i}-{name}-value', request_data[64:], len(expected), expected, 'dependency')
    step(len(decoded), decoded, 2, 4, data=b'HENTQ001'+q(1, 0, 2)+bytes(64))
    step(96, reply(b'HENTR001', 0, 1, body=TAG), 1, 7, 11, data=PART+b'\0')
    step(58, b'', 1, 2, 58)
    step(0, row(4), 1, 5)
    count = 1024
    staged = bytearray()
    while len(staged) < len(data):
        tail = data[len(staged):]
        packet = step(count, b'', 1, 11, 58, len(tail), data=tail)
        count = split if split and not staged else len(tail)
        staged.extend(packet[64:64+count])
    need(bytes(staged) == data, 'full byte sequence')
    step(count, b'', 1, 12, 58)
    step(0, b'', 1, 3, 58)
    sub = step(0, b'', 2, 5, 11, data=request(b'HPUBQ001', label, PART, OLD, 0))
    answer, stored = replace(check, TARGET[i], f'{i}-{name}', sub[64:], label, staged)
    lookup = b'HBRDFD01'+q(1, 0, 2, 0, len(label))+bytes(40)+q(len(label))+label
    step(len(answer), answer, 2, 6, 11, data=lookup)
    version = f'1:4:{len(stored)}:3000000004:5000000006'
    stats = dict(mode=384, sha256=sha256(stored).hexdigest(), size=len(stored), version=version)
    synthetic = reply(b'HBRDS001', 0, body=wire(stats))
    step(len(synthetic), synthetic, 1, 13, 11, data=PART+b'\0')
    step(ABSENT, b'', 1, 3, 44)
    result = dict(written=len(data), **stats)
    out = step(0, b'', 0, data=wire(result))
    need(json.loads(out[64:]) == result, name)
    return raw


def exercise(check):
    for i in BODIES:
        for index, (label, data, split) in enumerate(CASES):
            raw = run(check, i, f'item{index}', label.encode(), data, split)
        check(i, 'short', raw[:-1], BAD, b'', 'reject', 'short', True)
    for i in (746, 763):
        raw = request(b'HPUBQ001', b'tile', PART, OLD)
        check(i, 'short', raw[:-1], BAD, b'', 'reject', 'short', True)
