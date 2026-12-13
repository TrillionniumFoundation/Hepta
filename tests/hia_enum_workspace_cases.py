"""Independent finite workspace-v7 enum examples; never a production resolver."""
from __future__ import annotations

import copy

from tests.hia_typed_workspace_cases import function, imported, module, parameter, record
from tests.hia_resource_workspace_cases import block, op, ret

SCHEMA = 'hepta.hia.core-workspace.v7'


def enum(name, variants):
    return {'name': name, 'params': [], 'kind': 'enum',
            'variants': [{'name': label, 'fields': [parameter(n, t) for n, t in fields]}
                         for label, fields in variants]}


def workspace(modules):
    for item in modules:
        item['core']['schema'] = 'hepta.hia.composite.v4'
    return {'schema': SCHEMA, 'entry': 'app', 'modules': modules}


def match(value, cases):
    return {'op': 'match', 'value': value, 'cases': [
        {'variant': label, 'target': target, 'args': list(args)}
        for label, target, args in cases]}


def mixed_widths():
    declaration = enum('Response', [('none', []), ('byte', [('value', 'u8')]),
                                    ('wide', [('value', 'u16')])])
    make = {'name': 'make', 'params': [parameter('flag', 'u8'), parameter('x', 'u8')],
            'returns': ['R'], 'effects': [], 'entry': 'entry', 'blocks': [
        block('entry', [('flag', 'u8'), ('x', 'u8')], [
            op('const', out=[('zero', 'u8')], value=0),
            op('compare.eq', ['flag', 'zero'], [('is_zero', 'bool')]),
        ], {'op': 'branch', 'cond': 'is_zero',
            'then': {'target': 'none', 'args': []},
            'else': {'target': 'nonzero', 'args': ['flag', 'x']}}),
        block('none', [], [op('enum.make', out=[('no_value', 'R')], variant='none')], ret('no_value')),
        block('nonzero', [('nonzero_flag', 'u8'), ('nonzero_x', 'u8')], [
            op('const', out=[('one', 'u8')], value=1),
            op('compare.eq', ['nonzero_flag', 'one'], [('is_one', 'bool')]),
        ], {'op': 'branch', 'cond': 'is_one',
            'then': {'target': 'byte', 'args': ['nonzero_x']},
            'else': {'target': 'wide', 'args': ['nonzero_x']}}),
        block('byte', [('byte_x', 'u8')], [
            op('enum.make', ['byte_x'], [('byte_result', 'R')], variant='byte'),
        ], ret('byte_result')),
        block('wide', [('wide_x', 'u8')], [
            op('int.cast', ['wide_x'], [('wide_u16', 'u16')], mode='wrap'),
            op('const', out=[('offset', 'u16')], value=257),
            op('int.add.wrap', ['wide_u16', 'offset'], [('wide_payload', 'u16')]),
            op('enum.make', ['wide_payload'], [('wide_result', 'R')], variant='wide'),
        ], ret('wide_result')),
    ]}
    read = {'name': 'read', 'params': [parameter('item', 'R')], 'returns': ['u64'],
            'effects': ['trap'], 'entry': 'entry', 'blocks': [
        block('entry', [('item', 'R')], [], match('item', [
            ('none', 'none', []), ('byte', 'byte', []), ('wide', 'wide', [])])),
        block('none', [], [op('const', out=[('none_answer', 'u64')], value=5000)], ret('none_answer')),
        block('byte', [('byte_value', 'u8')], [
            op('int.cast', ['byte_value'], [('byte_u64', 'u64')], mode='wrap'),
            op('const', out=[('byte_base', 'u64')], value=10000),
            op('int.add.wrap', ['byte_u64', 'byte_base'], [('byte_answer', 'u64')]),
        ], ret('byte_answer')),
        block('wide', [('wide_value', 'u16')], [
            op('int.cast', ['wide_value'], [('wide_u64', 'u64')], mode='wrap'),
            op('const', out=[('wide_base', 'u64')], value=20000),
            op('int.add.wrap', ['wide_u64', 'wide_base'], [('wide_answer', 'u64')]),
        ], ret('wide_answer')),
    ]}
    main = function('main', [parameter('x', 'u8')], ['u64'], [
        op('const', out=[('mask', 'u8')], value=3),
        op('bit.and', ['x', 'mask'], [('flag', 'u8')]),
        op('call', ['flag', 'x'], [('item', 'Alias')], function='construct'),
        op('call', ['item'], [('answer', 'u64')], function='consume'),
    ], ['answer'])
    main['effects'] = ['trap']
    return workspace([
        module('app', [], [main], exports=['main'],
               imports=[imported('construct', 'ops', 'make'), imported('consume', 'ops', 'read')],
               type_imports=[imported('Alias', 'model', 'Response')]),
        module('ops', [], [make, read], exports=['make', 'read'],
               type_imports=[imported('R', 'model', 'Response')]),
        module('model', [declaration], [], type_exports=['Response']),
    ])


def nested_record():
    value = mixed_widths()
    app = value['modules'][0]
    app['core']['types'].append(record('Envelope', [('marker', 'u8'), ('payload', 'Alias')]))
    body = app['core']['functions'][0]['blocks'][0]
    body['ops'][3:3] = [
        op('const', out=[('marker', 'u8')], value=19),
        op('record.make', ['marker', 'item'], [('envelope', 'Envelope')]),
        op('record.unpack', ['envelope'], [('same_marker', 'u8'), ('unpacked', 'Alias')]),
    ]
    body['ops'][-1]['args'] = ['unpacked']
    return value


def payloadless():
    main = {'name': 'main', 'params': [parameter('x', 'u8')], 'returns': ['u64'],
            'effects': ['trap'], 'entry': 'entry', 'blocks': [
        block('entry', [('x', 'u8')], [
            op('const', out=[('mask', 'u8')], value=1),
            op('bit.and', ['x', 'mask'], [('flag', 'u8')]),
            op('const', out=[('zero', 'u8')], value=0),
            op('compare.eq', ['flag', 'zero'], [('even', 'bool')]),
        ], {'op': 'branch', 'cond': 'even',
            'then': {'target': 'make_left', 'args': []},
            'else': {'target': 'make_right', 'args': []}}),
        block('make_left', [], [op('enum.make', out=[('left', 'Choice')], variant='left')],
              {'op': 'jump', 'target': 'consume', 'args': ['left']}),
        block('make_right', [], [op('enum.make', out=[('right', 'Choice')], variant='right')],
              {'op': 'jump', 'target': 'consume', 'args': ['right']}),
        block('consume', [('choice', 'Choice')], [], match('choice', [
            ('left', 'left', []), ('right', 'right', [])])),
        block('left', [], [op('const', out=[('left_answer', 'u64')], value=11)], ret('left_answer')),
        block('right', [], [op('const', out=[('right_answer', 'u64')], value=29)], ret('right_answer')),
    ]}
    return workspace([module('app', [enum('Choice', [('left', []), ('right', [])])],
                             [main], exports=['main'])])


def six_return_slots():
    value = mixed_widths()
    value['modules'][2]['core']['types'][0] = enum(
        'Response', [('none', []), ('payload', [(f'p{i}', 'u8') for i in range(5)])])
    # Distinct wrapped values plus positional weights make slot swaps observable.
    payload_ops = []
    for index, offset in enumerate((1, 3, 7, 15), 1):
        payload_ops += [op('const', out=[(f'offset{index}', 'u8')], value=offset),
                        op('int.add.wrap', ['x', f'offset{index}'], [(f'value{index}', 'u8')])]
    payload_ops.append(op('enum.make', ['x', 'value1', 'value2', 'value3', 'value4'],
                          [('result', 'R')], variant='payload'))
    make = function('make', [parameter('flag', 'u8'), parameter('x', 'u8')], ['R'],
                    payload_ops, ['result'])
    read = {'name': 'read', 'params': [parameter('item', 'R')], 'returns': ['u64'],
            'effects': ['trap'], 'entry': 'entry', 'blocks': [
        block('entry', [('item', 'R')], [], match('item', [
            ('none', 'none', []), ('payload', 'payload', [])])),
        block('none', [], [op('const', out=[('none_answer', 'u64')], value=77)], ret('none_answer')),
        block('payload', [(f'p{i}', 'u8') for i in range(5)], [
            *[op('int.cast', [f'p{i}'], [(f'w{i}', 'u64')], mode='wrap') for i in range(5)],
            *[instruction for i in range(1, 5) for instruction in (
                op('const', out=[(f'scale{i}', 'u64')], value=1 << (8 * i)),
                op('int.mul.wrap', [f'w{i}', f'scale{i}'], [(f'weighted{i}', 'u64')]))],
            op('int.add.wrap', ['w0', 'weighted1'], [('sum1', 'u64')]),
            op('int.add.wrap', ['sum1', 'weighted2'], [('sum2', 'u64')]),
            op('int.add.wrap', ['sum2', 'weighted3'], [('sum3', 'u64')]),
            op('int.add.wrap', ['sum3', 'weighted4'], [('sum4', 'u64')]),
            op('const', out=[('base', 'u64')], value=1000),
            op('int.add.wrap', ['sum4', 'base'], [('answer', 'u64')]),
        ], ret('answer')),
    ]}
    value['modules'][1]['core']['functions'] = [make, read]
    return value


def positive_cases():
    rows = [('mixed', mixed_widths(), 'mixed'), ('nested', nested_record(), 'mixed'),
            ('payloadless', payloadless(), 'payloadless'),
            ('six_return_slots', six_return_slots(), 'six')]
    alias = mixed_widths()
    alias['modules'][0]['type_imports'].append(imported('SameOrigin', 'model', 'Response'))
    alias['modules'][0]['core']['functions'][0]['blocks'][0]['ops'][2]['out'][0]['type'] = 'SameOrigin'
    rows.append(('two_aliases_same_identity', alias, 'mixed'))
    return rows


def negative_cases():
    rows = []
    value = mixed_widths()
    value['modules'][0]['core']['types'].append(copy.deepcopy(value['modules'][2]['core']['types'][0]))
    value['modules'][0]['core']['functions'][0]['blocks'][0]['ops'][2]['out'][0]['type'] = 'Response'
    rows.append(('same_layout_distinct_nominal_identity', value, 'nominal'))
    value = mixed_widths()
    value['modules'][2]['core']['types'][0]['variants'][2]['name'] = 'byte'
    rows.append(('duplicate_variant', value, 'nominal'))
    value = mixed_widths()
    fields = value['modules'][2]['core']['types'][0]['variants'][1]['fields']
    fields.append(copy.deepcopy(fields[0]))
    rows.append(('duplicate_field_within_variant', value, 'nominal'))
    value = mixed_widths()
    value['modules'][1]['core']['functions'][1]['blocks'][0]['term']['cases'].pop()
    rows.append(('nonexhaustive_match', value, 'nominal'))
    value = mixed_widths()
    value['modules'][1]['core']['functions'][0]['blocks'][-1]['ops'][-1]['attrs']['variant'] = 'missing'
    rows.append(('unknown_variant', value, 'nominal'))
    value = mixed_widths()
    value['modules'][2]['core']['types'][0]['variants'][1]['fields'][0]['type'] = 'u16'
    rows.append(('wrong_payload_type', value, 'nominal'))
    for typ in ('readbuf', 'mutbuf'):
        value = mixed_widths()
        value['modules'][2]['core']['types'].append(enum('Borrowed', [('view', [('payload', typ)])]))
        # Force actual nominal use: an unused declaration is not a stored loan.
        value['modules'][2]['core']['functions'].append(function(
            'store_borrowed', [parameter('view', typ)], ['Borrowed'],
            [op('enum.make', ['view'], [('stored', 'Borrowed')], variant='view')], ['stored']))
        rows.append(('stored_' + typ + '_payload', value, 'nominal'))
    value = mixed_widths()
    value['modules'][2]['core']['types'].append(record('Private', [('x', 'u8')]))
    value['modules'][2]['core']['types'][0]['variants'][1]['fields'][0]['type'] = 'Private'
    rows.append(('exported_payload_exposes_private_type', value, 'types'))
    value = mixed_widths()
    value['modules'][2]['core']['types'].append(record('Node', [('child', 'Response')]))
    value['modules'][2]['core']['types'][0]['variants'][1]['fields'][0]['type'] = 'Node'
    value['modules'][2]['type_exports'].append('Node')
    rows.append(('enum_record_cycle', value, 'types'))
    value = mixed_widths()
    value['modules'][0]['type_imports'][0]['symbol'] = 'Missing'
    rows.append(('unresolved_type_import', value, 'types'))
    value = mixed_widths()
    value['modules'][2]['core']['types'][0]['params'] = ['T']
    rows.append(('generic_enum', value, 'framing'))
    value = mixed_widths()
    value['modules'][2]['core']['types'][0]['variants'][1]['fields'] = [
        parameter('p' + str(i), 'u8') for i in range(17)]
    rows.append(('enum_payload_occurrences_above_16', value, 'framing'))
    return rows


def width_case(position, total_slots):
    """This case exercises only native type admission, not a complete program."""
    value = payloadless()
    value['modules'][0]['core']['types'].append(
        enum('Width', [('none', []), ('payload', [('p' + str(i), 'u8')
                                                for i in range(total_slots - 1)])]))
    helper = function('width', [parameter('item', 'Width')] if position == 'params' else [],
                      ['Width'] if position == 'returns' else [], [], [])
    value['modules'][0]['core']['functions'].append(helper)
    return value
