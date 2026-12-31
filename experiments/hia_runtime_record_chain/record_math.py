"""Independent reconstruction of the arithmetic, frames and transition tables."""
from catalog import need
from chain_math import q, word, compact, wrap, transfer, MORE, LIMIT, compare as base_compare

GATES = (179, 180, 181, 188, 197, 206, 209, 213, 215, 488, 615, 672)
SUPPORT = (214,)
IDS = tuple(sorted(GATES+SUPPORT))
BAD = 0xffffffff


def compare(prediction, item, frame, before, result, output, state):
    record, response = prediction
    base_compare(record, item, frame, before, result, output, state)
    if response:
        step, status, body = response
        pos = word(before, 304)
        need(before[320:368] == q(step, status, 0, 0, len(body), 0)
             and len(body) <= word(before, 312)
             and before[pos:pos+len(body)] == body, ('incoming', item['label']))


def frame_chain(flow, bind, gate, mode, left, right, number):
    a, b = left.encode(), right.encode()
    raw = compact(dict(host=left, job_id=right))
    root = b'PJOGQ001'+q(mode, 0, len(raw), 0)+raw
    parsed = (b'PJOPR001'+q(0, mode, 1, 0, 0, 16384, len(a), len(b), 0, 0, 0, 0,
              10 if mode == 4 else 0)).ljust(256, b'\0')+a+b
    parts = [b'', b'', b, a, b'x', b'', b'tile/jobs/'+b, b'', b'', b'', b'', b'', b'{}']+[b'']*4
    joined = b''.join(parts)
    offsets = b''.join(q(512+sum(map(len, parts[:k])), len(v)) for k, v in enumerate(parts))
    header = b'PJRCR001'+q(0, 1, 1 << 15, 0, 0, 0, len(joined))+bytes(32)
    table = (header+offsets).ljust(512, b'\0')+joined
    extra = b'PJBOP001'+q(0, 0, 0, len(a), 1, 4, 1)+a+b'xtile'
    end = b'PJBOR001'+q(0, 5, 0, 0, 10, 0, 0)
    full = b'PJOGR001'+q(0, mode, len(end), len(parsed), len(table), len(extra), 0)+end+parsed+table+extra

    def group(row=b'', tail=b''):
        return b'PJBOQ001'+q(len(parsed), len(row), len(tail))+parsed+row+tail

    cfg = wrap(b'HRCFGI01'+q(3, 2)+b'[]')
    leaf = b+b'.json'
    key = b'/tile/jobs/'+leaf
    exchanges = [
        (0, b'HJSVS002'+q(1, len(raw))+raw, 32, b'HJSVR002'+q(0, len(raw), 0)+raw),
        (1, b'PJOPQ001'+q(len(raw), mode)+raw, 256, parsed),
        (2, group(), 64, b'PJBOR001'+q(0, 1, len(leaf))+bytes(32)+leaf),
        (3, b'HRCFGQ01'+q(6, 0), 37, wrap(b'/tile')),
        (4, b'PJODQ001'+q(1, 10)+bytes(40)+b'/tile/jobs', 32, wrap(b'')),
        (5, b'PJIOQ001'+q(1, len(key))+bytes(40)+key, 64, b'PJIOR001'+q(0, 0, 0, 2)+bytes(24)+b'{}'),
        (6, b'PJRCQ001'+q(1, len(b), 2)+bytes(32)+b+b'{}', 512, table),
        (2, group(table), 64, b'PJBOR001'+q(0, 2, len(a))+bytes(32)+a),
        (3, b'HRCFGQ01'+q(16, 0), len(cfg), cfg),
        (7, b'HPCFQ001'+q(len(a), len(cfg), 0)+a+cfg, len(extra), extra),
        (2, group(table, extra), 64, end),
    ]
    prior = None
    for step, (kind, request, status, answer) in enumerate(exchanges, 1):
        label = 'begin' if not prior else f'return-{step-1}'
        yield transfer(flow, label, root, step, kind, request), prior
        if kind == 1:
            yield (214, 'parse', request, status, answer, 'dependency', None), None
        elif kind == 2:
            part = {3: 1, 8: 2, 11: 5}[step]
            role = 'positive' if part == 5 else 'control'
            yield (bind, f'part-{part}', request, status, answer, role, None), None
        prior = step, status, answer
    yield (flow, 'return-11', root, 64, full, 'positive', None), prior
    outer = b'PJOOQ001'+q(mode, 0, len(full), 0)+full
    yield transfer(gate, 'outer', outer, 1, 7, outer), None
    reply = wrap(compact(dict(n=number)), b'PJOOR001')
    yield (gate, 'return-1', outer, 32, reply, 'positive', None), (1, 32, reply)


def notes(mark, n, value):
    body = compact(dict(n=n))+b'\n'
    row = b'HPOAQ001'+q(1, len(mark), len(body))+bytes(32)+mark+body
    suffix = mark.rstrip(b'/')+b'/audit'
    part = b'PJAUMQ01'+q(1, 0, len(suffix))+bytes(32)+suffix
    trailer = b'PJAUMR01'+q(int(value != 0), value, 0)
    revised = b'HPOAQ002'+row[8:32]+q(value, 1, 0, 0)+row[64:]
    for mode, tail, text, label in [(0, b'', part, 'prefix'), (1, trailer, revised, 'suffix')]:
        request = b'PJOAPQ01'+q(mode, len(row), len(tail))+bytes(32)+row+tail
        result = b'PJOAPR01'+q(mode, len(text), 0)+text
        role = 'positive' if mode else 'control'
        yield (179, label, request, len(result), result, role, None), None
    rows = [(0, 0, row, 1, 0, 1, 0),
            (1, value, b'', 0, int(not value), 1, 6 if value else 1),
            (6, 0, b'', 6 if value else 0, int(not value), 0, 6 if value else 1)]
    for op, param, payload, code, acquired, active, phase in rows:
        request = b'PJOAWQ01'+q(op, 1, 2, param, 0, len(payload), 0)+payload
        result = b'PJOAWR01'+q(code, 0, 0, 0, acquired, active, phase, 1, 0)
        role = 'positive' if op == 6 and not code else 'control'
        yield (180, f'note-{op}', request, 80, result, role, None), None


def slots(index, start, finish):
    fields = [0]*23
    fields[2] = 1
    fields[14] = 192
    events = [(0, 0, 0, 1), (1,), (1,), (2,), (2,), (3, 1), (4, 1, start),
              (5, 1, finish, 5), (6, 1), (12,), (11,), (1,)]
    for args in events:
        op = args[0]
        code = key = 0
        if op == 1:
            if fields[1]:
                code = 1
            else:
                fields[0] += 1
                fields[4] += 1
                fields[14] += 128
                key = fields[0]
        elif op == 2:
            if fields[3] == fields[2]:
                code = 3
            else:
                key = 1
                fields[3] += 1
                fields[5] += 1
        elif 3 <= op <= 6:
            key = 1
            fields[op+3] += 1
            if op == 5:
                fields[3] -= 1
        elif op == 11:
            fields[1] = 1
        phase = min(op, 5) if key else 0
        times = {4: (start, 0, 0), 5: (start, finish, 5)}.get(phase, (0, 0, 0))
        offset = 64+128*key if key else 0
        head = b'HPTWR001'+q(320, code, op, key, phase, int(op == 6), 0,
                             *times, 0, offset, int(phase >= 4), int(phase >= 3), 0)
        result = head+b'HPTWS001'+q(*fields)
        request = (b'HPTWQ001'+q(*args)).ljust(64, b'\0')
        role = 'control' if code else 'positive'
        yield (index, f'slot-{op}', request, 320, result, role, None), None


def pool(now):
    """Count active slots and check the exact unsigned deadline range."""
    deadline = now+30_000_000_000
    short = now == 14
    t = d = 0
    for args in [(0,), (1,), (2, 1), (3, 1, now), (5, 1, 53, 1), (6, 1), (8, 1), (9,), (1,), (10,)]:
        op = args[0]
        raw = (b'HBPWRQ01'+q(*args)).ljust(64, b'\0')
        if op == 3:
            if deadline > LIMIT:
                need(deadline == LIMIT+1, 'deadline overflow')
                yield (672, 'deadline-range', raw, BAD, b'', 'reject', None), None
                return
            t, d = now, deadline
        if op == 9:
            t = d = 0
        # Expected columns after the first transition into each phase.
        # The second op 1 follows op 9, so check its refusal separately.
        rows = {
            0: (0, 0, 0, 0, 0, 0, 0, 0, 0),
            1: (1, 0, 1, 0, 0, 1, 1, 0, 0),
            2: (2, 0, 1, 0, 0, 1, 1, 1, 0),
            3: (3, 0, 1, 0, 0, 1, 1, 1, 0),
            5: (4, 0, 0, 1, 0, 0, 1, 1, 1),
            6: (4, 1, 0, 1, 0, 0, 1, 1, 1),
            8: (4, 1, 0, 1, 1, 0, 0, 1, 1),
            9: (0, 0, 0, 0, 0, 0, 0, 1, 1),
        }
        if op == 0:
            closed = False
        if op == 9:
            closed = True
        code = 2 if closed and op == 1 else 0
        phase, flags, active, total, ended, *stats = rows[9 if closed else op]
        body = b'HBPWRS01'+q(128, code, op, int(phase > 0), phase, flags,
                             active, t, d, total, ended, *stats)
        role = 'positive' if (short and not code) or op == 3 else 'control'
        yield (672, f'pool-{op}', raw, 128, body, role, None), None
        if not short and op == 3:
            need(d == LIMIT, 'deadline maximum')
            return


def checks():
    yield from frame_chain(197, 181, 188, 2, 'A', 'B', 45)
    yield from frame_chain(213, 206, 209, 4, 'Oh', 'Bee', 1024)
    yield from notes(b'/A', 45, 0)
    yield from notes(b'/Ab/', 1024, 2)
    yield from slots(215, 100, 104)
    yield from slots(488, (1 << 32)+15, (1 << 32)+15)
    for n in (14, LIMIT-30_000_000_000, LIMIT-29_999_999_999):
        yield from pool(n)
    for obj, message in (({}, b''), ({'n': 45}, b'unknown field `n`, there are no fields')):
        fragment = compact(obj)
        raw = b'HWPPQ001'+q(len(fragment), 1)+fragment
        result = b'HWPPR001'+q(int(bool(obj)), 1)+bytes(48)+q(len(message))+bytes(176)+message
        role = 'control' if message else 'positive'
        yield (615, 'params', raw, 256, result, role, None), None
    for i in GATES:
        yield (i, 'short', b'bad', BAD, b'', 'reject', None), None
