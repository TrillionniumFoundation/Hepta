"""A reachable wrapping-mix chain larger than both monolithic compiler caps.

Every helper transforms the incoming state, records an input-dependent nonzero
marker at its own workspace byte, and passes the transformed state onward.
The independent oracle computes the recurrence directly, without reading Core
operations, emitted bytes or producer receipts.
"""
from __future__ import annotations

from copy import deepcopy

FUNCTIONS = 140
ROUNDS = 17
MASK = (1 << 64) - 1
SCHEMA = 'hepta.hia.program.v8'
EFFECTS = ['read', 'write', 'trap']


class Body:
    def __init__(self, params):
        self.params = params
        self.next = len(params)
        self.ops = []

    def emit(self, opcode, arguments=(), typ=None, attrs=None):
        result = None if typ is None else 'v' + str(self.next)
        if typ is not None: self.next += 1
        self.ops.append({'op': opcode, 'args': list(arguments),
                         'out': [] if typ is None else [{'name': result, 'type': typ}],
                         'attrs': {} if attrs is None else attrs})
        return result

    def const(self, value, typ='u64'):
        return self.emit('const', typ=typ, attrs={'value': value})

    def function(self, name, result, typ):
        return {'name': name, 'params': deepcopy(self.params), 'returns': [typ],
                'effects': list(EFFECTS), 'entry': 'b0',
                'blocks': [{'id': 'b0', 'params': deepcopy(self.params), 'ops': self.ops,
                            'term': {'op': 'ret', 'values': [result]}}]}


def program(function_count=FUNCTIONS, rounds=ROUNDS):
    if not 2 <= function_count <= 256 or not 1 <= rounds <= 32:
        raise ValueError('outside the explicit finite scale-fixture family')
    p = [{'name': 'v0', 'type': 'readbuf'}, {'name': 'v1', 'type': 'mutbuf'},
         {'name': 'v2', 'type': 'mutbuf'}]
    b = Body(p)
    zero = b.const(0, 'usize')
    byte = b.emit('buffer.load', ['v0', zero], 'u8')
    seed = b.emit('int.cast', [byte], 'u64', {'mode': 'wrap'})
    total = b.emit('call', ['v2', seed], 'u64', {'function': 'f1'})
    low = b.emit('int.cast', [total], 'u8', {'mode': 'wrap'})
    result = b.emit('int.cast', [total], 'u32', {'mode': 'wrap'})
    b.emit('buffer.store', ['v1', zero, low])
    high = b.const(128)
    marked = b.emit('bit.or', [total, high], 'u64')
    marker = b.emit('int.cast', [marked], 'u8', {'mode': 'wrap'})
    b.emit('buffer.store', ['v2', zero, marker])
    functions = [b.function('f0', result, 'u32')]
    for index in range(1, function_count):
        b = Body([{'name': 'v0', 'type': 'mutbuf'}, {'name': 'v1', 'type': 'u64'}])
        value = 'v1'
        for step in range(rounds):
            # Both transformations are bijections of the full u64 state. All
            # intermediate results feed the next transformation and final call.
            key = b.const((0x9e3779b97f4a7c15 * (index + 1) + 2 * step + 1) & MASK)
            value = b.emit('bit.xor', [value, key], 'u64')
            delta = b.const((0xd1b54a32d192ed03 ^ (index << 32) ^ (step * 0x94d049bb133111eb)) & MASK)
            value = b.emit('int.add.wrap', [value, delta], 'u64')
        high = b.const(128)
        marked = b.emit('bit.or', [value, high], 'u64')
        marker = b.emit('int.cast', [marked], 'u8', {'mode': 'wrap'})
        at = b.const(index, 'usize')
        b.emit('buffer.store', ['v0', at, marker])
        if index + 1 < function_count:
            value = b.emit('call', ['v0', value], 'u64', {'function': 'f' + str(index + 1)})
        functions.append(b.function('f' + str(index), value, 'u64'))
    return {'schema': SCHEMA, 'module': 'scale_' + str(function_count), 'functions': functions}


def oracle(seed, function_count=FUNCTIONS, rounds=ROUNDS):
    if type(seed) is not int or not 0 <= seed <= 255:
        raise ValueError('one exact input byte required')
    state = seed
    trace = bytearray(function_count)
    for index in range(1, function_count):
        for step in range(rounds):
            key = (0x9e3779b97f4a7c15 * (index + 1) + 2 * step + 1) & MASK
            delta = (0xd1b54a32d192ed03 ^ (index << 32) ^ (step * 0x94d049bb133111eb)) & MASK
            state = ((state ^ key) + delta) & MASK
        trace[index] = (state | 128) & 255
    trace[0] = (state | 128) & 255
    return state & 0xffffffff, bytes([state & 255]), bytes(trace)


def alias_control():
    b = Body([{'name': 'v0', 'type': 'readbuf'}, {'name': 'v1', 'type': 'mutbuf'},
              {'name': 'v2', 'type': 'mutbuf'}])
    zero = b.const(0)
    result = b.emit('call', ['v1', 'v1', zero], 'u64', {'function': 'f1'})
    result = b.emit('int.cast', [result], 'u32', {'mode': 'wrap'})
    first = b.function('f0', result, 'u32')
    second = Body([{'name': 'v0', 'type': 'mutbuf'}, {'name': 'v1', 'type': 'mutbuf'},
                   {'name': 'v2', 'type': 'u64'}]).function('f1', 'v2', 'u64')
    return {'schema': SCHEMA, 'module': 'scale_alias_control', 'functions': [first, second]}
