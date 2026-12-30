"""Closed model of a new synthetic byte array. No host I/O callbacks."""
from struct import pack

IDS = (397, 399)
SUPPORT = (402, 603)
STREAM = ALL = tuple(sorted(IDS+SUPPORT))
ABI = {i: {'f16' if i == 397 else 'f0': ['readbuf', 'mutbuf', 'mutbuf', 'u32']} for i in ALL}
OUT, BAD, MORE = 4096, 0xffffffff, 0xffffffe0
WORK = {i: 65536 for i in ALL}
DATA = (('tile', 'blue', 2), ('页', '中文\r\n', 1), ('sky', 'bright 🙂', 8),
        ('note', 'x'*263, 63))


def need(ok, detail):
    if not ok:
        raise ValueError(detail)


def q(*values):
    return pack('<'+'Q'*len(values), *values)


def absent(check, name, item, key):
    need(item == b'HFLRIO01'+q(1, len(key))+bytes(40)+key, 'membership')
    state = bytes(WORK[402])
    for j, op in enumerate((0, 1, 0, 2, 1, 3), 1):
        if j % 2:
            at, status, tag = 640, 0xffffffe8, b'HMTAC001'
            a, b, code = (2 if j == 5 else 0), 0, 0
        else:
            at, status, tag = 256, 0xfffffff0, b'HFLRIOFX'
            a, b, code = (1024, len(key), 2) if op != 2 else (0, 0, 0)
        _, work = check(402, name+'-'+str(j), item, status, b'', 'dependency', name, j == 1, state)
        expected = tag+q(j, op, a, b, 0)+bytes(48)
        need(work[at:at+96] == expected and work[1024:1025+len(key)] == key+b'\0', ('read', j))
        update = bytearray(work)
        update[at+56:at+88] = q(0, code, 0, 1)
        state = bytes(update)
    result = b'HFLRO001'+q(1, 0, 8, 0)
    out, _ = check(402, name+'-done', item, 40, result, 'dependency', name, False, state)
    return out


def assemble(check, name, opening, key, body, split):
    state = bytes(WORK[397])
    size, start = len(body), 513+len(key)
    saved = bytearray()
    step = 0

    def advance(op, serial, stage, lane, turn, owner=1, seen=0, sent=0, stop=0, count=0, slot=0,
                complete=False):
        nonlocal state, step
        step += 1
        request = opening if step == 1 else opening[:8]+q(op)+opening[16:40]+q(serial)+opening[48:]
        flag = (lane << 16) | (turn << 8) | (2 if complete else 0)
        packet = b'HLCASR01'+q(128, stage, owner, 1, seen, sent, count, 0, 0,
                              0, stop, slot, int(slot > 1), flag, 0)
        _, state = check(397, name+'-'+str(step), request, 128, packet,
                         'handoff', name, step == 1, state)
        need(state[512:start+size] == key+b'\0'+body, ('label and payload', step))

    def consume(seq, kind, fields, length, value):
        nonlocal state
        desc = b'HLCREF01'+q(seq, kind, *fields)+bytes(40)
        need(state[128:224] == desc, ('descriptor', name, seq))
        if kind == 2:
            _, pos, width, _ = fields
            need(0 < length <= width, 'slice')
            saved.extend(state[pos:pos+length])
        after = bytearray(state)
        after[184:216] = q(1, length, 0, value)
        state = bytes(after)

    advance(1, 0, 10, 1, 0)
    advance(2, 0, 1, 1, 1, 2, 1)
    advance(3, 1, 10, 1, 2, 2, 1)
    advance(4, 1, 8, 1, 3, 2, 1, slot=1)
    consume(1, 1, (512, len(key), 524481, 438), 1, 1)
    advance(4, 1, 9, 1, 4, 2, 1, slot=2)
    advance(7, 1, 2, 1, 1, 2, 2, stop=size, slot=2)
    advance(3, 2, 10, 3, 2, 2, 2, size, size, slot=2)
    for seq, length in enumerate((split, size-split), 2):
        advance(4, 2, 8, 3, 3, 2, 2, size, size, count=len(saved), slot=2)
        consume(seq, 2, (1, start+len(saved), size-len(saved), 0), length, 0)
    need(saved == body, 'pieces')
    advance(4, 2, 9, 3, 4, 2, 2, size, size, size, 3)
    advance(7, 2, 4, 4, 4, 2, 2, size, size, size, 3, True)
    consume(4, 3, (1, 0, 0, 0), 0, 0)
    terminal = opening[:8]+q(5)+opening[16:40]+q(2)+opening[48:]
    expected = b'HLCRER01'+q(48, 0, 0, size, 0)
    result, final = check(397, name+'-done', terminal, 48, expected, 'positive', name, False, state)
    need(final[:16] == b'HLCREW01'+q(4) and final[128:224] == bytes(96), 'terminal')
    return result, bytes(saved)


def run(check, name, key, body, split):
    need(0 < split < len(body), 'nonempty pieces')
    first = b'HLCSPQ01'+q(1, 1, len(key), len(body), 1, 0, 0)+key+body
    raw = first
    seq = 0

    def ask(kind, data):
        nonlocal seq
        seq += 1
        mode = 5 if kind == 4 else 1
        output = b'HLCSPFX1'+q(64+len(data), kind, seq, 1, mode, len(data), 0)+data
        return check(399, name+'-'+str(seq), raw, MORE, output, 'handoff', name, seq == 1)[64:]

    def send(kind, response):
        nonlocal raw
        raw = b'HLCSPC01'+q(2, 1, seq, kind, len(response), len(response), 0)+response

    def cache(step, data, expected, start=False):
        return check(603, name+'-'+step, data, len(expected), expected, 'dependency', name, start)

    item = ask(1, b'HFLRIO01'+q(1, len(key))+bytes(40)+key)
    send(1, absent(check, name, item, key))
    ask(2, b'HSHCPQ01'+q(2, 0, 0, 0, len(key), 0, 0)+key)
    send(2, b'HSHCPR01'+q(2, 80)+bytes(56))
    opening = ask(4, b'HLCARQ01'+q(1, len(key), len(body), 1, 0, 0, 0)+key+body)
    answer, saved = assemble(check, name, opening, key, body, split)
    send(4, answer)
    ask(5, b'HRLKKEY1'+q(1, len(key))+bytes(40)+key)
    send(5, b'HRLKY001'+q(1, len(key), 0)+key)
    miss = b'HVCAR001'+bytes(24)
    get = b'HVCACH01'+q(1, 0, len(key), 0, 0)+key
    cache('begin', b'HVCACH01'+bytes(40), miss, True)
    cache('before', get, miss)
    item = ask(6, b'HVCACH01'+q(6, 1, len(key), len(body), 0)+key+body)
    send(6, cache('insert', item, miss))
    detail = f'File created successfully with {len(body)} bytes'.encode()
    answer = b'HLCSPR01'+q(1, 0, len(detail))+detail
    result = check(399, name+'-done', raw, len(answer), answer, 'positive', name)
    normalized = saved.replace(b'\r\n', b'\n')
    after = cache('after', get, b'HVCAR001'+q(1, len(normalized), 0)+normalized)
    need(saved == body and after[32:] == normalized and result[32:] == detail, 'readback')
    return first, opening


def exercise(check):
    for j, (name, text, width) in enumerate(DATA):
        first, opening = run(check, 'item'+str(j), name.encode(), text.encode(), width)
    check(397, 'short', opening[:-1], BAD, b'', 'reject', 'short', True, bytes(WORK[397]))
    check(399, 'short', first[:-1], BAD, b'', 'reject', 'short', True)
