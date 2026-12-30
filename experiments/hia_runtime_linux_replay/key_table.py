"""Fixed synthetic JSON to typed keys. No task, connection or model exists."""
import json
from struct import pack
from catalog import digest, need

KEYS = [7, "7", -61, 7, 0, -9007199254740991, "7", "7", -61, 0, -9007199254740991, 7]


def q(*v):
    return pack('<'+'Q'*len(v), *(n % (1 << 64) for n in v))


def encode(value, ordered=False):
    return json.dumps(value, separators=(',', ':'), sort_keys=ordered).encode()


def message(key, seq):
    op = 1 if seq <= 6 else 2
    method = 'ping' if op == 1 else 'notifications/cancelled'
    if op == 1:
        obj = dict(jsonrpc='2.0', id=key, method=method)
        tag = 1 if type(key) is int else 2
        kind, param, name = 1, b'', encode(key)
    else:
        obj = dict(jsonrpc='2.0', method=method, params=dict(requestId=key, reason='color'))
        kind, tag, param, name = 101, 0, encode(obj['params'], True), b''
    data = encode(obj)
    if seq % 2 == 0:
        data = b' '+data+b'\n'
    packet = b'HRCJQ001'+q(1, len(data))+data
    head = bytearray(256)
    head[:56] = b'HRCJR001'+q(op, kind, 3, 0, tag, key if tag == 1 else 0)
    body = bytearray()
    for offset, item in ((64, method.encode()), (80, name), (96, b'{}'), (176, param)):
        if item:
            head[offset:offset+16] = q(256+len(body), len(item))
            body.extend(item)
    return packet, bytes(head+body)


class Table:
    def __init__(self):
        self.rows = {}
        self.serial, self.pos = 0, 256
        self.state = bytearray(4096)
        self.state[:24] = b'HRTKST02'+q(15, 1)
        self.state[72:80] = q(256)
        self.state[120:128] = q(1)

    def update(self, key, seq, raw):
        work = self.state
        tag = 1 if type(key) is int else 2
        item = encode(key)
        code, num, flags = 0, 0, 0
        if seq <= 6:
            if key in self.rows:
                old, _ = self.rows[key]
                work[old+16:old+24] = q(0)
            self.serial += 1
            num, pos = self.serial, self.pos
            width = (112+len(item)+7)//8*8
            work[pos:pos+24] = q(width, num, 1)
            work[pos+64:pos+80] = q(tag, len(item))
            work[pos+112:pos+112+len(item)] = item
            self.rows[key] = pos, num
            self.pos += width
            code, flags = 1, 1
        else:
            at = raw.rindex(b'"requestId":') + len(b'"requestId":')
            work[128:152] = q(at, len(item), tag)
            if key in self.rows:
                pos, num = self.rows.pop(key)
                work[pos+16:pos+32] = q(0, 1)
                work[pos+56:pos+64] = q(1)
                code, flags = 2, 34
            else:
                code = 3
        n, live = self.serial, len(self.rows)
        work[16:24] = q(n+1)
        work[40:80] = q(live, n, 0, n, self.pos)
        work[88:96] = q(seq)
        return b'HRTKRS02'+q(code, 15, num, 0, 0, flags, 0, live, n, 0, n, self.pos, 0, 0, 0, 0,
                              seq, 0, 0, 0, 1, 0, 0)


def exercise(check, links):
    seen = {}
    initial = bytes(4096)
    table = Table()
    for seq, key in enumerate(KEYS, 1):
        packet, expected = message(key, seq)
        label = f'record-{seq}'
        frames = []
        for index in (536, 537):
            n, out, _ = check(index, label, 'parser', packet, 512, bytes(65536))
            need(n == len(expected) and out == expected.ljust(512, b'\0'), (index, label))
            frames.append(bytes(out[:n]))
        need(frames[0] == frames[1], label)
        op = 1 if seq <= 6 else 2
        if (op, key) in seen:
            old, value = seen[op, key]
            need(old != packet and value == frames[0], ('spaces', label))
        seen[op, key] = packet, frames[0]
        body = frames[(seq-1) % 2]
        raw = b'HRTKRQ02'+q(op, 15, 0, 0, 0, len(body), 0)+body
        role = 'repeat' if seq in (4, 8) else 'transition'
        n, out, initial = check(540, label, role, raw, 192, initial)
        need(n == 192 and out == table.update(key, seq, raw) and initial == table.state, label)
        link = dict(label=label, source=536+(seq-1) % 2, bytes=len(body), frame=digest(body),
                    code=int.from_bytes(out[8:16], 'little'), token=int.from_bytes(out[24:32], 'little'),
                    keys=len(table.rows))
        need(link == links[seq-1], ('link', seq))
        if seq == 3:
            n, out, scratch = check(540, 'truncated', 'reject', raw[:-1], 192, initial)
            need(n == 0xffffffff and not any(out) and scratch == initial, 'live state')
    need(not table.rows, 'pending keys')
    valid, _ = message(7, 1)
    for index in (536, 537):
        bad = b'HRCJQ001'+q(1, 1)+b'{'
        n, out, _ = check(index, 'syntax', 'diagnostic', bad, 512, bytes(65536))
        need(n == 256 and out == b'HRCJR001'+bytes(504), 'syntax')
        for label, raw, size, width, code in [
            ('length', valid[:-1], 512, 65536, 0xffffffff),
            ('output', valid, 255, 65536, 0xfffffffe),
            ('work', valid, 512, 65535, 0xfffffffe)
        ]:
            n, out, state = check(index, label, 'reject', raw, size, bytes(width))
            need(n == code and not any(out) and not any(state), label)
