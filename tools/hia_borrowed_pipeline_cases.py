"""Finite ordinary inputs for actual native borrowed-module observations."""
from __future__ import annotations
import copy
import struct

from tools.hia_borrowed_history import compiler_workspace, original_functions

MASK = (1 << 64) - 1


def instruction(op, arguments=(), outputs=(), **attrs):
    return {'op': op, 'args': list(arguments), 'out': [{'name': n, 'type': t} for n, t in outputs],
            'attrs': attrs}


def constant(name, typ, value):
    return instruction('const', outputs=((name, typ),), value=value)


def function(name, parameters, operations, result):
    params = [{'name': n, 'type': t} for n, t in parameters]
    return {'name': name, 'params': params, 'returns': ['u64'], 'effects': ['read', 'write', 'trap'],
            'entry': 'b0', 'blocks': [{'id': 'b0', 'params': copy.deepcopy(params), 'ops': operations,
                                     'term': {'op': 'ret', 'values': [result]}}]}


def module(name, functions, exports, imports=()):
    return {'core': {'schema': 'hepta.hia.program.v8', 'module': name, 'functions': functions},
            'exports': list(exports), 'imports': list(imports)}


def workspace(entry, modules):
    return {'schema': 'hepta.hia.core-workspace.v1', 'entry': entry, 'modules': modules}


def positives(root):
    shift = function('entry', [('buf', 'mutbuf'), ('amount', 'u64')], [
        constant('high', 'u64', 0x8100000000000001),
        instruction('int.shl.checked', ('high', 'amount'), (('answer', 'u64'),))], 'answer')
    params = [('buf', 'mutbuf')] + [('a' + str(i), 'u64') for i in range(15)]
    operations = [constant('acc0', 'u64', 0)]
    for i in range(15):
        operations += [constant('weight' + str(i), 'u64', 2 * i + 1),
            instruction('int.mul.wrap', ('a' + str(i), 'weight' + str(i)), (('term' + str(i), 'u64'),)),
            instruction('int.add.wrap', ('acc' + str(i), 'term' + str(i)), (('acc' + str(i + 1), 'u64'),))]
    callee = function('sum15', params, operations, 'acc15')
    values = [0x8100000000000001 + n * 0x001020304050607 for n in range(15)]
    operations = [constant('value' + str(n), 'u64', value) for n, value in enumerate(values)]
    operations += [instruction('call', ['buf', *('value' + str(n) for n in range(15))],
                               (('answer', 'u64'),), function='use')]
    caller = function('entry', [('buf', 'mutbuf')], operations, 'answer')
    slots = workspace('slot_caller', [module('slot_caller', [caller], ['entry'], [
        {'alias': 'use', 'module': 'slot_callee', 'symbol': 'sum15'}]),
        module('slot_callee', [callee], ['sum15'])])
    direct = copy.deepcopy(slots)
    direct['entry'] = 'slot_callee'
    return {'f15': (compiler_workspace('f15', root), 'f15', 0),
            'f37': (compiler_workspace('f37', root), 'f37', 1),
            'shift': (workspace('shift', [module('shift', [shift], ['entry'])]), 'entry', 0),
            'slots': (slots, 'entry', 0), 'slots-direct': (direct, 'sum15', 1)}, values


def observations(values):
    rows = []
    for label, index, value in (('zero', 0, 0), ('high-index-and-result', 255, 0x0123456789abcdef),
                                ('wrap-all-ones', 17, MASK)):
        offset = 4136 + 320 * index
        raw = bytearray(offset + 8)
        raw[72] = index
        struct.pack_into('<Q', raw, offset, value)
        rows.append(('f15-' + label, 'f15', bytes(raw), [], (((value + 2) & MASK) * 16 + 576) & MASK, False))
    for label, value in (('max-u64', MASK), ('high-u64', 0x80000000deadbeef)):
        rows.append(('f37-' + label, 'f37', b'prefix!' + struct.pack('<Q', value), [7], value, False))
    rows += [('f37-last-byte', 'f37', b'1234567', [0], 0, True),
             ('f37-empty-buffer', 'f37', b'', [0], 0, True),
             ('f37-large-index', 'f37', b'12345678', [MASK], 0, True),
             ('shift-zero', 'shift', b'', [0], 0x8100000000000001, False),
             ('shift-63', 'shift', b'', [63], 1 << 63, False),
             ('shift-64', 'shift', b'', [64], 0, True)]
    expected = sum(value * (2 * i + 1) for i, value in enumerate(values)) & MASK
    reverse = sum(value * (2 * i + 1) for i, value in enumerate(reversed(values))) & MASK
    if expected == reverse:
        raise ValueError('slot-order fixture does not distinguish reversal')
    rows += [('slots-internal-order', 'slots', b'own', [], expected, False),
             ('slots-external-order', 'slots-direct', b'own', values, expected, False)]
    return rows


def refusals(root):
    seed = compiler_workspace('f15', root)
    rows = [('entry-not-exported', copy.deepcopy(seed), 'not_exported')]
    def changed(label, edit):
        value = copy.deepcopy(seed)
        edit(value)
        rows.append((label, value, 'f15'))
    changed('unknown-entry-module', lambda w: w.update(entry='missing'))
    changed('unexported-import', lambda w: w['modules'][1].update(exports=[]))
    changed('duplicate-module', lambda w: w['modules'].append(copy.deepcopy(w['modules'][1])))
    for label, effects in (('erase-write', ['read', 'trap']), ('extra-alloc', ['alloc', 'read', 'write', 'trap']),
                           ('duplicate-effect', ['read', 'write', 'trap', 'read'])):
        changed(label, lambda w, effects=effects: w['modules'][1]['core']['functions'][0].update(effects=effects))
    def readonly(w):
        fn = w['modules'][1]['core']['functions'][0]
        fn['params'][0]['type'] = fn['blocks'][0]['params'][0]['type'] = 'readbuf'
    changed('readbuf-first-parameter', readonly)
    changed('wrong-result', lambda w: w['modules'][1]['core']['functions'][0].update(returns=['u8']))
    changed('explicit-return-loans', lambda w: w['modules'][1]['core']['functions'][0].update(return_loans=[]))
    body = function('entry', [('buf', 'mutbuf')], [constant('offset', 'usize', 0),
                    constant('byte', 'u8', 1), instruction('buffer.store', ('buf', 'offset', 'byte')),
                    constant('result', 'u64', 7)], 'result')
    rows.append(('write-instruction', workspace('mutation', [module('mutation', [body], ['entry'])]), 'entry'))
    body = function('entry', [('buf', 'mutbuf')], [constant('result', 'u64', 7)], 'result')
    last = copy.deepcopy(body['blocks'][0])
    last['id'] = 'b1'
    body['blocks'][0]['ops'] = []
    body['blocks'][0]['term'] = {'op': 'jump', 'target': 'b1', 'args': ['buf']}
    body['blocks'].append(last)
    rows.append(('two-block-profile', workspace('cfg', [module('cfg', [body], ['entry'])]), 'entry'))
    functions = original_functions(root)
    selected, pending = set(), ['f47']
    while pending:
        name = pending.pop()
        if name in selected:
            continue
        selected.add(name)
        pending.extend(op['attrs']['function'] for block in functions[name]['blocks']
                       for op in block['ops'] if op['op'] == 'call')
    definitions = [copy.deepcopy(fn) for name, fn in functions.items() if name in selected]
    if len(definitions) != 14 or sum(len(fn['blocks']) for fn in definitions) != 55:
        raise ValueError('complete original f47 closure differs')
    rows.append(('original-f47-outside-profile', workspace('f47_original', [
        module('f47_original', definitions, ['f47'])]), 'f47'))
    return rows
