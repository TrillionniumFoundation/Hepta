"""Bounded, in-memory Bellman messages for one public example and five finite DAGs."""
from hashlib import sha256
import json
from pathlib import Path
import struct
import sys

IDS = STREAM = (661,)
SUPPORT = (545, 663, 665, 666, 668)
ALL = tuple(sorted(IDS+SUPPORT))
ABI = {'f0': ['readbuf', 'mutbuf', 'mutbuf', 'u32']}
OUT, BAD, MORE, GROW = 4096, 0xffffffff, 0xfffffff0, 0xffffffcd
WORK = {545: 262144, 661: 262144, 663: 262144, 665: 32768, 666: 65536, 668: 65536}
MODEL = 'b79543035c949c06cc04191284bc314d97d5b8679e55550acc9be731294f6ce6'
contract = dags = None


def need(ok, detail):
    if not ok:
        raise ValueError(detail)


def load_model(folder, vectors):
    global contract, dags
    path = (folder/'contract.py').resolve()
    need(sha256(path.read_bytes()).hexdigest() == MODEL, 'Bellman model')
    sys.path.insert(0, str(folder.resolve()))
    import contract
    need(Path(contract.__file__).resolve() == path, 'model path')
    dags = contract.load_reference(vectors)


def q(*values):
    return struct.pack('<'+'Q'*len(values), *values)


def event(kind, body=b''):
    # Three synthetic messages. Opaque labels 1 and 47 never leave memory.
    phase, flag, pending = {2: (2, 0, 1), 4: (4, 0, 0), 7: (4, 2, 0)}[kind]
    outer = b'HBPMSR01'+q(192+len(body), 1, 1, 47, 0 if kind == 7 else 128, len(body), 0)
    inner = b'HBPWRS01'+q(128, 0, kind, 47, phase, flag, pending)+bytes(64)
    return outer+inner+body


def arithmetic(check, name, states, packet):
    plan, summary = dags.solve(states)
    dags.enumerate_choices(states, summary)
    if name == 'schema':
        need([(s['action'], s['value']) for s in summary['states']] ==
             [(0, 2), (5, 4), (1, 3)], 'published values')
    direct = check(666, name, packet, len(plan), plan, 'dependency')
    record = contract.reference(dags, states)
    typed = check(665, name, b'HBCMT001'+contract.IMPLEMENTATION+packet, len(record), record, 'dependency')
    expected = contract.expected_result(dags, summary, record)
    render = b'HBLMRQ01'+q(1, len(direct), len(typed), dags.bits(.5), 0, 0, 0)+direct+typed
    result = check(668, name, render, len(expected), expected, 'dependency')
    parts = direct+typed+result
    # Fixed synthetic interval consistent with the 0.5 s field. No time measurement.
    wrapped = b'HBWKBOD1'+q(96+len(parts), len(direct), len(typed), len(result),
                           0, 500000000, 0, 0, 0, 0, 500000000)+parts
    return wrapped, result[64:]


class Arena:
    """Independent byte model of the five regions and callback metadata used here."""
    def __init__(self, name, check):
        self.name, self.check = name, check
        self.data = bytearray(WORK[661])
        self.cursor, self.seq, self.calls = 4096, 0, 0
        self.slots = {}

    def write(self, pos, data):
        need(0 <= pos <= len(self.data)-len(data), 'fixed region')
        self.data[pos:pos+len(data)] = data

    def slot(self, i, size, payload=None):
        pos, cap, used = self.slots.get(i, (0, 0, 0))
        if size > cap:
            old = bytes(self.data[pos:pos+used])
            pos, cap = self.cursor, max(size, cap*2)
            self.cursor += cap
            self.write(pos, old)
            self.write(384, q(self.cursor))
        self.slots[i] = pos, cap, size
        self.write(512+i*32, q(pos, cap, size))
        if payload is not None:
            need(len(payload) == size, 'payload')
            self.write(pos, payload)

    def issue(self, step, item, size, grow=False):
        if not grow:
            self.seq += 1
            self.slot(0, len(item), item)
        self.slot(1, size)
        key = int(step >= 4)*47
        op = 0 if step == 1 else 2
        self.write(8, q(step, self.seq, 1, key, 1 if step < 4 else 2, op, len(item),
                        len(self.start) if step < 4 else 64, OUT, WORK[661], 1))
        self.write(256, b'HBLCAC01'+q(self.seq, op, int(grow), self.slots[0][0],
                                      len(item), *self.slots[1][:2])+bytes(48))

    def receipt(self, answer):
        pos, cap, _ = self.slots[1]
        grow = len(answer) > cap
        if not grow:
            self.write(pos, answer)
        self.write(320, q(self.seq, GROW if grow else len(answer), 0, 0, len(answer)))
        return grow

    def call(self, before, payload=b'', role='handoff', raw=None):
        self.calls += 1
        packet = raw or (self.start if self.seq < 3 else b'HBLCLQ01'+q(2, 1, 0, 0, 0, 0, 0))
        number = BAD if role == 'reject' else 64 if payload else MORE
        out, after = self.check(661, self.name+'-'+str(self.calls), packet, number, payload,
                                role, self.name, self.calls == 1, (before, bytes(self.data)))
        need(bytes(after) == bytes(self.data), 'arena')
        self.data[:] = after
        pos, _, used = self.slots.get(0, (0, 0, 0))
        return out if payload else bytes(after[pos:pos+used])

    def deliver(self, step, item, answer):
        if self.receipt(answer):
            before = bytes(self.data)
            self.issue(step, item, len(answer), True)
            need(self.call(before) == item, 'same request after growth')
            need(not self.receipt(answer), 'reserved capacity')
        return bytes(self.data)


def run(check, name, states, source):
    doc = dags.document(states)
    need(json.loads(source) == doc, name)
    packet = dags.encode(doc)
    data = check(545, name, b'HSJVAL01'+q(1, len(source))+source, len(packet)-64,
                 packet[64:], 'dependency')
    arena = Arena(name, check)
    arena.start = b'HBLCLQ01'+q(1, 1, len(data), 0, 0, 0, 0)+data
    before = bytes(arena.data)
    arena.write(0, b'HBLCST01')
    arena.write(128, q(1, 0, len(arena.start)))
    arena.slot(2, len(arena.start), arena.start)
    arena.issue(1, packet, 128)
    issued = arena.call(before)
    need(issued == packet, 'parameter frame')
    packed = dags.binary(states)
    expected = b'HBLPAT01'+q(0, len(packed), 0, len(states))+bytes(88)+packed
    reply = check(663, name, issued, len(expected), expected, 'dependency')
    before = arena.deliver(1, packet, reply)
    arena.slot(3, len(packed), reply[128:])
    arena.write(152, q(len(packed)))
    start = b'HBWKRQ01'+q(1, 1, 0, 0, len(packed), 0, 0)+packed
    arena.issue(3, start, 192)
    request = arena.call(before)
    need(request == start, 'numeric input')
    wrapped, final = arithmetic(check, name, states, request[64:])
    before = arena.deliver(3, start, event(2))
    arena.write(8, q(10))
    arena.write(32, q(47))
    arena.call(before, b'HBLCLR01'+q(3, 1, 47)+bytes(32))
    before = bytes(arena.data)
    poll = b'HBWKRQ01'+q(2, 1, 47, 0, 0, 0, 0)
    arena.issue(4, poll, 192)
    need(arena.call(before) == poll, 'poll')
    before = arena.deliver(4, poll, event(4))
    take = b'HBWKRQ01'+q(4, 1, 47, 0, 0, 0, 0)
    arena.issue(5, take, 192)
    need(arena.call(before) == take, 'result request')
    before = arena.deliver(5, take, event(7, wrapped))
    arena.slot(4, len(final), final)
    arena.write(8, q(0))
    arena.write(104, q(len(final)))
    done = arena.call(before, b'HBLCLR01'+q(0, 1, 47, len(final))+bytes(24)+final, 'positive')
    need(done[64:] == final and json.loads(final)['states'], name)
    return arena.start


def exercise(check):
    for name, states, source in contract.examples(dags):
        begin = run(check, name, states, source)
    arena = Arena('short', check)
    arena.call(bytes(arena.data), role='reject', raw=begin[:-1])
