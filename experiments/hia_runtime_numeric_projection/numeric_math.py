"""Pure arithmetic checks of the frozen input bytes. No descriptor evaluation."""
import json
from struct import pack, unpack_from

from catalog import digest, need

IDS = (163, 164, 165, 170, 175, 202, 373)
MAX = (1 << 64) - 1
BAD, SHORT, GROW = 0xffffffff, 0xfffffffe, 0xffffffd0
TAGS = (b'NINTQ001', b'NINJQ001', b'NINPYQ01', b'HCRLQ001',
        b'PHGRQ001', b'PJSFQ001', b'HHPSQ001')


def q(*fields):
    return pack('<'+'Q'*len(fields), *fields)


def words(data, n):
    return unpack_from('<'+'Q'*n, data, 8)


def serialized(value, indent=None):
    return json.dumps(value, indent=indent, ensure_ascii=False).encode()


def stack_trace(root):
    # Fixed valid inputs visit at most one child container at any depth.
    # State records the terminal parser position of each container.
    markers = []
    while isinstance(root, (dict, list)):
        obj = isinstance(root, dict)
        markers.append((8 if root else 4) if obj else (3 if root else 1))
        children = root.values() if obj else root
        nested = [v for v in children if isinstance(v, (dict, list))]
        need(len(nested) <= 1, 'stack shape')
        root = nested[0] if nested else None
    return markers


def registry(raw, room, state):
    op, item, flag, reserved = words(raw, 4)
    if op > 3 or reserved:
        return BAD, b'', state
    if room < 64:
        return SHORT, b'', state
    if len(state) < 64:
        return GROW, b'PHGRG001'+q(64), state
    if not any(state):
        state = b'PHGRW001'+q(1)+bytes(len(state)-16)
    need(len(state) == 80 and state.startswith(b'PHGRW001'), 'registry')
    active, last, count, bit, a, b, c, *slots = words(state, 9)
    need(not (a or b or c) and count == sum(bool(n) for n in slots), 'slot count')
    need((not item and not flag) or op == 1, 'arguments')
    code = key = 0
    if op == 0:
        if not active:
            code = 1
        elif last == MAX:
            code = 2
        elif 0 not in slots:
            return GROW, b'PHGRG001'+q(len(state)*2), state
        else:
            last += 1
            key = last
            slots[slots.index(0)] = key
    elif op == 1:
        if not item or item not in slots:
            return BAD, b'', state
        key = item
        slots[slots.index(item)] = 0
        bit |= flag
    elif op == 2:
        active = 0
    count = sum(bool(n) for n in slots)
    updated = b'PHGRW001'+q(active, last, count, bit, 0, 0, 0, *slots)
    return 64, b'PHGRR001'+q(code, key, active, count, bit, last, 0), updated


def projection(i, raw, room, work):
    need(raw[:8] == TAGS[IDS.index(i)], 'input magic')
    if i == 175:
        return registry(raw, room, work)
    need(not any(work), 'zero initial state')
    invalid = BAD, b'', work
    short = SHORT, b'', work

    def grow(where, extent, state=work):
        return GROW, b'HGRWS002'+q(where, extent, 0), state

    if i in (163, 164, 165):
        offset = 40 if i == 165 else 32
        if room < (64 if i == 165 else 32):
            return short
        version, mode, *tail = words(raw, offset//8-1)
        s = raw[offset:]
        if version != 1 or len(s) != tail[-1]:
            return invalid
        if i == 163:
            if not 1 <= mode <= 3:
                return invalid
            t = s if mode == 3 else s.strip()
            data = t if mode == 1 else serialized(t.decode())
            size = len(data)+32
            if room < size:
                return grow(2, size)
            return size, b'NINTR001'+q(1, mode, len(data))+data, work
        if i == 164:
            if mode > 1 << 20:
                return invalid
            if len(work) < 64:
                return grow(1, 64)
            # The fixtures are compact JSON with no extraneous whitespace.
            for value in (serialized(json.loads(s), 2), s):
                weight = 79 + len(value) + sum(value.count(bytes([c])) for c in (10, 34, 92))
                if weight <= mode:
                    n = 32 + len(value)
                    memory = q(n, int(n <= room), weight, mode)+bytes(32)
                    if n > room:
                        return grow(2, n, memory)
                    return 32, b'HRCFGM01'+q(0, 0, len(value))+value, memory
            raise ValueError('uncovered budget')
        depth = tail[0]
        if 0 < mode < 640 or not depth:
            return invalid
        if len(work) < 64+8*depth:
            return grow(1, 64+8*depth)
        if s == b'x':
            tag, reason, height, memory = 1, 1, 0, q(40)
        elif depth == 1 and s == b'[[]]':
            tag, reason, height, memory = 2, 3, 1, q(41, 1, 1, 0, 0, 3, 0, 0, 3)
        else:
            stack = stack_trace(json.loads(s))
            height = len(stack)
            need(height <= depth, 'scope')
            tag = reason = 0
            memory = q(40+len(s), 0, height)+bytes(40)+q(*stack)
        memory = memory.ljust(len(work), b'\0')
        n = 64+len(s)
        if n > room:
            return grow(2, n, memory)
        return n, b'NINPYR01'+q(1, tag, len(s), height, 0, 0, reason)+s, memory

    if i == 170:
        op, slot, a, b, c = words(raw, 5)
        need(len(raw) == 1760 and not (a or b or c or any(raw[112:])), 'empty extension')
        if op not in (1, 2, 3) or slot >= 8 or (op == 1 and slot) or (op < 3 and any(raw[48:112])):
            return invalid
        if room < 192:
            return short
        target = bytearray(192)
        target[:40] = b'HCRLR001'+q(MAX)+b'PJSCQ001'+q(op, slot)
        if op == 3:
            target[128:] = raw[48:112]
        return 192, bytes(target), work

    if i == 202:
        op, kind, a, b, mode, x, y, z = words(raw, 8)
        need(len(raw) == 1760 and not (a or b or any(raw[72:])), 'zero extension')
        if kind > 4 or op not in (1, 2):
            return invalid
        if room < 112:
            return short
        group = {0: 1, 3: 3}.get(kind, 2)
        if mode == 0:
            need(not (x or y or z), 'mode zero')
            fields = (0, MAX, 0, 0, 0, 0) if op == 1 else (1, MAX, 0, 0, 2*(kind < 4), group)
        elif op == 2 and kind < 4 and mode == 1 and 3 <= x < 1 << 31 and not (y or z):
            fields = 0, x, 1, 0, 0, 0
        elif op == 2 and kind < 4 and mode == 2 and not x and 1 <= y < 4096 and z == 2:
            fields = z, MAX, 0, y, 0, group
        else:
            return invalid
        return 112, b'PJSFR001'+q(0, 0, *fields, MAX, 0, kind, op, 0), work

    flag, code, narrow, n, size, a, b = words(raw, 7)
    data = raw[64:]
    need(i == 373 and len(data) == size and not (a or b), 'array extent')
    if flag > 1 or narrow >= 1 << 12 or n >= 1 << 32 or size > 257 or not flag and (code or narrow):
        return invalid
    if room < 32:
        return short
    if flag:
        value = 1 if code == 403 else 3
    elif n:
        value = 2
    else:
        value = 0 if data == b'hepta-host-health-v1\n' else 4
    return 32, b'HHPSR001'+q(value, 0, 0), work


def examples(payload):
    previous = None
    frames, seeds = payload['frames'], payload['seeds']
    seen = set()
    for r in payload['records']:
        key = r['index'], r['label']
        need(key not in seen and key[0] in IDS, key)
        seen.add(key)
        n, room, size = r['size']
        raw = bytes.fromhex(frames[r['packet']])
        work = bytes.fromhex(seeds[r['scratch']]) if r['scratch'] in seeds else bytes(size)
        need(len(raw) == n and digest(raw) == r['packet'] and len(work) == size, key)
        if key[0] == 175 and key[1] not in ('empty', 'last', 'minimum', 'room', 'mode'):
            need(previous == work, ('state chain', key))
        code, output, state = projection(key[0], raw, room, work)
        role = 'reject' if code in (SHORT, BAD) else 'control' if code == GROW else 'positive'
        need((code, role) == (r['result'], r['role']) and len(output) <= room and len(state) == size, key)
        previous = state
        yield r, raw, output.ljust(room, b'\0'), state, work
