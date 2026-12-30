"""Finite, fixed inputs only. The clock transcript contains synthetic integers."""
from struct import unpack_from
from dags import (GRAPHS, INVALID, binary, bits, document, encode, frame, need,
                  enumerate_choices, sweep, q, render, schema_errors, solve)

ROUTES = {'baseline': (657, 272, 660, 658), 'current': (663, 666, 670, 668)}
PRIMARY = sorted({662}.union(*ROUTES.values()))
IDS = sorted([*PRIMARY, 667])
ABI = {'f0': ['readbuf', 'mutbuf', 'mutbuf', 'u32']}
OUT = 4096
WORK = {657: 262144, 663: 262144, 662: 131072, 272: 8192, 666: 8192,
        660: 8192, 670: 8192, 658: 65536, 668: 65536, 667: 1024}
BAD, MORE = 0xffffffff, 0xffffffe0
START, STEP = 1000, 250000000
LIMIT = START+30000000000


def envelope(count, seq=0, phase=0, index=0, now=START, done=False):
    length = 128+count*72
    kind = 2 if phase == 2 else 1
    input_size = 16+count*720
    mode = 2 if done else int(seq != 0)
    head = frame(b'HBTMST01', mode, 32, START, LIMIT, now, seq, phase,
                 input_size if seq else 0, OUT if seq else 0, count if seq else 0,
                 length if done else 0, 8192)
    if not seq:
        return head.ljust(512, b'\0')
    head = head.ljust(128, b'\0')+q(count, length, index)
    turn = frame(b'HBTMEF01', seq, kind, 32, phase, index, START, LIMIT, input_size, OUT, length)
    return (head.ljust(256, b'\0')+turn).ljust(512, b'\0')


def timed(io, i, label, data, plan, count):
    intro = frame(b'HBTMIN01', 32, START, 1, 0, 0, 0, 0)
    ready = frame(b'HBTMIR01', 64, 32, START, LIMIT, 0, 0, 0)
    _, state = io(i, label+'-init', intro, ready, role='control',
                  before=bytes(WORK[i]), tail=envelope(count))
    need(not any(state[:-512]), 'initial scratch')
    now, seq = START, 0
    for phase in range(1, 6):
        kind = 2 if phase == 2 else 1
        for index in range(1 if phase in (2, 5) else count):
            seq += 1
            _, state = io(i, f'{label}-turn-{seq}', data, b'', role='handoff',
                          status=MORE, before=state, tail=envelope(count, seq, phase, index, now))
            need(not any(state[len(plan):-512]), 'unused scratch')
            if kind == 1:
                now = START+seq*STEP
            # Pure acknowledgement; neither phase reads an actual clock.
            ack = frame(b'HBTMAK01', seq, kind, 32, now if kind == 1 else 0, 0, 0, 0)
            state = state[:-128]+ack+state[-64:]
    real, work = io(i, label+'-plan', data, plan, before=state,
                    tail=envelope(count, seq, 5, 0, now, done=True))
    need(work[:-512] == plan.ljust(WORK[i]-512, b'\0'), 'timed plan state')
    return real, unpack_from('<Q', work, len(work)-512+40)[0]


def exercise(io):
    for key, route in ROUTES.items():
        params, core, clock, output = route
        for name, states in GRAPHS.items():
            tag = key+'-'+name
            packed = binary(states)
            expected = frame(b'HBLPAT01', 0, len(packed), 0, len(states), *([0]*11))+packed
            converted, _ = io(params, tag, encode(document(states)), expected)
            data = converted[128:]
            plan, summary = solve(states)
            enumerate_choices(states, summary)
            ordinary, _ = io(core, tag, data, plan)
            wrapped, end = timed(io, clock, tag, data, plan, len(states))
            need(ordinary == wrapped, 'timed/ordinary')
            ticks = (3*len(states)+2)*STEP
            seconds = ticks/1e9
            elapsed, _ = io(667, tag, frame(b'HBELRQ01', START, end, 0),
                            frame(b'HBELRS01', bits(seconds), ticks), role='dependency')
            # A fixed empty metadata fixture exercises only the output format.
            meta = frame(b'HBCMTRES', 0)+bytes(112)
            raw = frame(b'HBLMRQ01', 1, len(wrapped), len(meta),
                        unpack_from('<Q', elapsed, 8)[0], 0, 0, 0)+wrapped+meta
            io(output, tag, raw, render(summary, seconds))
            if name == 'one':
                io(output, tag+'-short', raw[:-1], b'', 'reject', BAD)
        for name, states in sweep():
            plan, summary = solve(states)
            enumerate_choices(states, summary)
            io(core, key+'-'+name, binary(states), plan)
        for name, (states, status) in INVALID.items():
            io(core, key+'-'+name, binary(states), b'', 'reject', status)
        for label, obj, info, text in schema_errors():
            tag = key+'-'+label
            packet = encode(obj)
            err = frame(b'HBLPAT01', 1, 0, 0, 0, *info, *([0]*7))
            actual, _ = io(params, tag, packet, err, role='reject')
            reply = frame(b'HBLPDR01', 0, len(text), 0, 0, 0, 0, 0)+text.encode()
            io(662, tag, actual+packet, reply)
        # Same two-state document with and without sorted keys.
        sample = [[2], [[(1, 0, 2, 0)], 1]]
        obj = document(sample)
        packed = binary(sample)
        ordered = frame(b'HBLPAT01', 0, len(packed), 0, 2, *([0]*11))+packed
        io(params, key+'-sorted', encode(obj), ordered)
        io(params, key+'-unsorted', encode(obj, False), b'', 'reject', 0xfffffffd)
