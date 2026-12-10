"""Explicit resource-workspace development fixtures, never a runtime resolver.

The fixed expected composite uses independently written per-module name tables
for these examples only. Production must obtain its value graph from HIA.
"""
from __future__ import annotations

import copy

from tests.hia_typed_workspace_cases import function, imported, module, operation, parameter, record

SCHEMA = 'hepta.hia.core-workspace.v4'


def op(name, args=(), out=(), **attrs):
    return operation(name, list(args), [parameter(n, t) for n, t in out], attrs)


def block(name, params, operations, terminator):
    return {'id': name, 'params': [parameter(n, t) for n, t in params],
            'ops': operations, 'term': terminator}


def ret(*values):
    return {'op': 'ret', 'values': list(values)}


def three_modules():
    peek = function('peek', [parameter('reader', 'Reader')], ['u8'], [
        op('record.unpack', ['reader'], [('input', 'readbuf'), ('cursor', 'usize')]),
        op('buffer.load', ['input', 'cursor'], [('answer', 'u8')]),
    ], ['answer'])
    peek['effects'] = ['read', 'trap']
    poke = function('poke', [parameter('writer', 'Writer'), parameter('value', 'u8')], ['u8'], [
        op('record.unpack', ['writer'], [('output', 'mutbuf'), ('cursor', 'usize')]),
        op('buffer.store', ['output', 'cursor', 'value']),
        op('buffer.load', ['output', 'cursor'], [('answer', 'u8')]),
    ], ['answer'])
    poke['effects'] = ['read', 'write', 'trap']
    echo = function('echo', [parameter('box', 'OwnerBox')], ['OwnerBox'], [], ['box'])
    process = function('process', [parameter('session', 'Session'), parameter('value', 'u8')], ['u8'], [
        op('record.unpack', ['session'], [('owner', 'Own')]),
        op('record.borrow', ['owner'], [('write_view', 'mutbuf')], field='storage', mode='mut'),
        op('const', out=[('zero', 'usize')], value=0),
        op('record.make', ['write_view', 'zero'], [('write_request', 'WView')]),
        op('call', ['write_request', 'value'], [('stored', 'u8')], function='poke'),
        op('record.unpack', ['write_request'], [('write_again', 'mutbuf'), ('write_cursor', 'usize')]),
        op('loan.end', ['write_again']),
        op('record.borrow', ['owner'], [('read_view', 'readbuf')], field='storage', mode='read'),
        op('record.make', ['read_view', 'zero'], [('read_request', 'RView')]),
        op('call', ['read_request'], [('answer', 'u8')], function='peek'),
        op('record.unpack', ['read_request'], [('read_again', 'readbuf'), ('read_cursor', 'usize')]),
        op('loan.end', ['read_again']),
        op('record.unpack', ['owner'], [('owned_bytes', 'buffer')]),
        op('owner.drop', ['owned_bytes']),
    ], ['answer'])
    process['effects'] = ['alloc', 'read', 'write', 'trap']
    main = {
        'name': 'main', 'params': [parameter('x', 'u64')], 'returns': ['u64'],
        'effects': ['alloc', 'read', 'write', 'trap'], 'entry': 'entry', 'blocks': [
            block('entry', [('x', 'u64')], [
                op('const', out=[('size', 'usize')], value=1),
                op('buffer.try_new', ['size'], [('bytes', 'buffer'), ('ok', 'bool')]),
            ], {'op': 'branch', 'cond': 'ok',
                'then': {'target': 'success', 'args': ['bytes', 'x']},
                'else': {'target': 'failed', 'args': ['bytes']}}),
            block('failed', [('empty', 'buffer')], [
                op('owner.drop', ['empty']), op('const', out=[('failure', 'u64')], value=250),
            ], ret('failure')),
            block('success', [('storage', 'buffer'), ('value', 'u64')], [
                op('int.cast', ['value'], [('byte', 'u8')], mode='wrap'),
                op('record.make', ['storage'], [('box', 'OwnedAlias')]),
                op('call', ['box'], [('returned', 'OwnedAlias')], function='echo'),
                op('record.make', ['returned'], [('session', 'Work')]),
                op('call', ['session', 'byte'], [('result', 'u8')], function='process'),
                op('int.cast', ['result'], [('answer', 'u64')], mode='wrap'),
            ], ret('answer')),
        ],
    }
    return {'schema': SCHEMA, 'entry': 'app', 'modules': [
        module('app', [], [main], imports=[imported('process', 'service', 'process'),
                                          imported('echo', 'bytes', 'echo')], exports=['main'],
               type_imports=[imported('OwnedAlias', 'bytes', 'OwnerBox'),
                             imported('Work', 'service', 'Session')]),
        module('service', [record('Session', [('owner', 'Own')])], [process],
               imports=[imported('peek', 'bytes', 'peek'), imported('poke', 'bytes', 'poke')],
               exports=['process'], type_imports=[imported('Own', 'bytes', 'OwnerBox'),
                   imported('RView', 'bytes', 'Reader'), imported('WView', 'bytes', 'Writer')],
               type_exports=['Session']),
        module('bytes', [record('OwnerBox', [('storage', 'buffer')]),
                         record('Reader', [('view', 'readbuf'), ('cursor', 'usize')]),
                         record('Writer', [('view', 'mutbuf'), ('cursor', 'usize')])],
               [peek, poke, echo], exports=['peek', 'poke', 'echo'],
               type_exports=['OwnerBox', 'Reader', 'Writer']),
    ]}


def process(document):
    return document['modules'][1]['core']['functions'][0]


def operations(document):
    return process(document)['blocks'][0]['ops']


def expected_composite(document):
    """Mechanical substitution under literal, fixture-specific bindings.

    This does not discover imports or validate any workspace. Unknown fixture
    names fail; native observations are never generated with this helper.
    """
    types = {
        'app': {'OwnedAlias': 't1', 'Work': 't0', 'AnotherOwner': 't1', 'OtherAlias': 't4'},
        'service': {'Session': 't0', 'Own': 't1', 'RView': 't2', 'WView': 't3'},
        'bytes': {'OwnerBox': 't1', 'Reader': 't2', 'Writer': 't3',
                  'Secret': 't4', 'OtherOwner': 't4'},
    }
    functions = {'app': {'main': 'main', 'process': 'f1', 'echo': 'f4'},
                 'service': {'process': 'f1', 'peek': 'f2', 'poke': 'f3'},
                 'bytes': {'peek': 'f2', 'poke': 'f3', 'echo': 'f4', 'private_drop': 'f5',
                           'bad_return': 'f5', 'borrow_return': 'f5'}}
    primitives = {'u8', 'u16', 'u32', 'u64', 'usize', 'i8', 'i16', 'i32', 'i64', 'isize',
                  'bool', 'unit', 'buffer', 'readbuf', 'mutbuf'}
    definitions, bodies = [], []
    for item in document['modules']:
        core = copy.deepcopy(item['core'])
        origin = core['module']

        def typ(value):
            return value if value in primitives else types[origin][value]

        for definition in core['types']:
            definition['name'] = types[origin][definition['name']]
            for field in definition['fields']:
                field['type'] = typ(field['type'])
            definitions.append(definition)
        for fn in core['functions']:
            fn['name'] = functions[origin][fn['name']]
            for param in fn['params']:
                param['type'] = typ(param['type'])
            fn['returns'] = [typ(t) for t in fn['returns']]
            for body in fn['blocks']:
                for param in body['params']:
                    param['type'] = typ(param['type'])
                for instruction in body['ops']:
                    for param in instruction['out']:
                        param['type'] = typ(param['type'])
                    if instruction['op'] == 'call':
                        instruction['attrs']['function'] = functions[origin][instruction['attrs']['function']]
            bodies.append(fn)
    return {'schema': 'hepta.hia.composite.v1', 'module': 'typed_workspace',
            'types': definitions, 'functions': bodies}


def cases():
    rows = []

    def add(name, document, *, stage=None, code=None, diagnostic=None, reference=False, property):
        row = {'name': name, 'document': document, 'expected_stage': stage, 'expected_code': code,
               'scope': 'COMPLETE_RESOURCE_NATIVE_JSON_CHAIN', 'property': property}
        if reference:
            row['reference_composite'] = expected_composite(document)
        if diagnostic:
            row['expected_diagnostic'] = {'code': diagnostic[0], 'message': diagnostic[1]}
        rows.append(row)

    add('three_module_owner_reader_writer', three_modules(), reference=True,
        property='owned return/call, stored views and caller endings cross three module boundaries')
    doc = three_modules()
    doc['modules'][0]['type_imports'].append(imported('AnotherOwner', 'bytes', 'OwnerBox'))
    doc['modules'][0]['core']['functions'][0]['blocks'][2]['ops'][1]['out'][0]['type'] = 'AnotherOwner'
    add('second_alias_preserves_owner_identity', doc, reference=True,
        property='two aliases retain one nominal and owned capability identity')
    doc = three_modules()
    ops = operations(doc)
    ops.insert(10, op('call', ['read_request'], [('again', 'u8')], function='peek'))
    add('caller_loan_record_survives_two_calls', doc, reference=True,
        property='loan-only record arguments are borrowed by callees and ended by their caller')
    doc = three_modules()
    doc['modules'][2]['core']['types'].append(record('Secret', [('storage', 'buffer')]))
    helper = function('private_drop', [parameter('box', 'Secret')], [], [
        op('record.unpack', ['box'], [('bytes', 'buffer')]), op('owner.drop', ['bytes']),
    ], [])
    helper['effects'] = ['alloc']
    doc['modules'][2]['core']['functions'].append(helper)
    add('unused_private_owner_helper_is_checked_and_legal', doc, reference=True,
        property='a private owner-bearing nominal signature is legal without public type export')
    doc = three_modules()
    ops = operations(doc)
    ops[4:4] = [
        op('record.borrow', ['write_request'], [('child', 'readbuf')], field='view', mode='read'),
        op('buffer.len', ['child'], [('available', 'usize')]), op('loan.end', ['child']),
    ]
    add('stored_mutable_view_reborrow_then_parent_resumes', doc, reference=True,
        property='a correctly ended child reborrow does not permanently consume its parent')

    for version in (2, 3):
        for typ in ('buffer', 'readbuf', 'mutbuf'):
            doc = three_modules();doc['schema'] = f'hepta.hia.core-workspace.v{version}'
            # The first field occurrence is deliberately a primitive resource;
            # the refusal does not depend on a later nested-field restriction.
            doc['modules'][1]['core']['types'][0]['fields'][0]['type'] = typ
            add(f'old_v{version}_does_not_resolve_{typ}', doc, stage='types', code=0xfffffff2,
                property='new owners keep each old version vocabulary rather than widening it')
    for typ in ('buffer', 'readbuf', 'mutbuf'):
        for part in ('parameter', 'return'):
            doc = three_modules();fn = doc['modules'][0]['core']['functions'][0]
            if part == 'parameter':
                fn['params'][0]['type'] = typ;fn['blocks'][0]['params'][0]['type'] = typ
            else:
                fn['returns'] = [typ]
            add(f'public_{typ}_{part}_refused', doc, stage='types', code=0xffffffed,
                property='workspace resource IDs 13–15 never enter the original public scalar ABI')
    doc = three_modules();doc['modules'][2]['core']['types'][0]['fields'][0]['type'] = 'chain'
    add('chain_remains_outside_resource_slice', doc, stage='types', code=0xfffffff2,
        property='resource support is not a blanket admission of every retained primitive')
    doc = three_modules();doc['modules'][2]['core']['types'].append(record('Secret', [('storage', 'buffer')]))
    doc['modules'][2]['core']['functions'].append(function('private_drop', [parameter('box', 'Secret')], [], [], []))
    doc['modules'][2]['exports'].append('private_drop')
    add('unused_exported_owner_signature_cannot_expose_private_origin', doc,
        stage='types', code=0xffffffe9,
        property='ownership does not relax declaration-origin visibility for unused exports')
    doc = three_modules();doc['modules'][1]['core']['types'].append(record('Hidden', [('view', 'readbuf')]))
    doc['modules'][1]['core']['types'][0]['fields'].append(parameter('secret', 'Hidden'))
    add('public_record_cannot_hide_private_resource_wrapper', doc, stage='types', code=0xffffffe6,
        property='nested visibility is checked before ownership or nominal erasure')
    doc = three_modules();doc['modules'][2]['core']['types'].append(record('Loop', [('self', 'Loop'), ('view', 'readbuf')]))
    add('unused_resource_record_cycle', doc, stage='types', code=0xffffffe8,
        property='resource leaves do not conceal an unused recursive by-value edge')
    doc = three_modules();doc['modules'][2]['core']['types'].append(record('Bad', [('view', 'Missing')]))
    add('unused_resource_neighbor_unknown_type', doc, stage='types', code=0xfffffff2,
        property='all unused field occurrences are resolved before any record is erased')

    def nominal(name, mutate, code, message, property):
        doc = three_modules();mutate(doc)
        add(name, doc, stage='nominal', diagnostic=(code, message), reference=True, property=property)

    nominal('record_get_cannot_copy_owned_field',
        lambda d: operations(d).__setitem__(12, op('record.get', ['owner'], [('owned_bytes', 'buffer')], field='storage')),
        'E_HIA_RESOURCE', 'linear fields require consuming record.unpack/take',
        'linear field projection cannot duplicate the owner retained by a record')
    nominal('record_get_cannot_copy_loan_field',
        lambda d: operations(d).__setitem__(5, op('record.get', ['write_request'], [('write_again', 'mutbuf')], field='view')),
        'E_HIA_RESOURCE', 'linear fields require consuming record.unpack/take',
        'a stored view is not a duplicable scalar field')
    nominal('owner_record_cannot_be_used_after_consuming_call',
        lambda d: d['modules'][0]['core']['functions'][0]['blocks'][2]['ops'].insert(
            3, op('call', ['box'], [('twice', 'OwnedAlias')], function='echo')),
        'E_HIA_RESOURCE', 'use of consumed nominal value',
        'ownership-returning calls transfer rather than copy the original record')
    nominal('record_cannot_be_unpacked_twice',
        lambda d: operations(d).insert(1, op('record.unpack', ['session'], [('second_owner', 'Own')])),
        'E_HIA_RESOURCE', 'use of consumed nominal value',
        'consuming an outer nominal record cannot be repeated')
    nominal('borrowing_aggregate_field_is_not_primitive_field_borrow',
        lambda d: operations(d).insert(0, op('record.borrow', ['session'], [('forged', 'readbuf')], field='owner', mode='read')),
        'E_HIA_TYPE', 'record.borrow requires a primitive owner/view field',
        'nested aggregate fields cannot be reinterpreted as primitive capabilities')
    nominal('invalid_field_borrow_mode',
        lambda d: operations(d)[1]['attrs'].update(mode='unchecked'),
        'E_HIA_LOAN', 'record.borrow mode must be read or mut',
        'unsupported permissions are rejected by the original nominal owner')

    def distinct(d):
        d['modules'][2]['core']['types'].append(record('OtherOwner', [('storage', 'buffer')]))
        d['modules'][2]['type_exports'].append('OtherOwner')
        d['modules'][0]['type_imports'].append(imported('OtherAlias', 'bytes', 'OtherOwner'))
        d['modules'][0]['core']['functions'][0]['blocks'][2]['ops'][1]['out'][0]['type'] = 'OtherAlias'
    nominal('equal_resource_layout_does_not_merge_origin', distinct,
        'E_HIA_CALL', 'nominal call argument types differ',
        'same owned field shape cannot substitute another declaring origin at a call')

    def wrong_field(d):
        d['modules'][2]['core']['types'][2]['fields'][0]['type'] = 'readbuf'
    nominal('mutable_field_requires_exact_declared_permission', wrong_field,
        'E_HIA_TYPE', 'record fields differ from nominal declaration',
        'a same-size mutable capability cannot be silently stored under a different nominal field type')
    for typ in ('Reader', 'readbuf'):
        doc = three_modules()
        doc['modules'][2]['core']['functions'].append(
            function('borrow_return', [parameter('view', typ)], [typ], [], ['view']))
        add(f'unused_{typ.lower()}_return_cannot_escape', doc, stage='nominal', reference=True,
            diagnostic=('E_HIA_LOAN', 'stored loans may not escape a function'),
            property='composite.v1 forbids returned loans, including from an unused function')

    # These cases preserve complete nominal syntax while deliberately violating
    # the existing closed primitive capability/effect rules after erasure.
    nominal('callee_cannot_end_incoming_record_loan',
        lambda d: d['modules'][2]['core']['functions'][0]['blocks'][0]['ops'].append(op('loan.end', ['input'])),
        'E_HIA_LOAN', "callee cannot end its caller's loan",
        'record unpack retains the incoming-view external ownership marker')
    def premature_drop(d):
        operations(d)[:] = [
            op('record.unpack', ['session'], [('owner', 'Own')]),
            op('record.borrow', ['owner'], [('view', 'readbuf')], field='storage', mode='read'),
            op('record.unpack', ['owner'], [('premature', 'buffer')]),
            op('owner.drop', ['premature']), op('loan.end', ['view']),
            op('const', out=[('answer', 'u8')], value=0),
        ]
    nominal('borrowed_owner_cannot_be_dropped', premature_drop,
        'E_HIA_LOAN', 'owner moved/dropped/returned while borrowed',
        'an owner retained through a record remains tied to the original live loan')
    def conflicting_borrow(d):
        operations(d)[2:2] = [
            op('record.borrow', ['owner'], [('second_write', 'mutbuf')], field='storage', mode='mut'),
            op('loan.end', ['second_write']),
        ]
    nominal('second_exclusive_borrow_conflicts', conflicting_borrow,
        'E_HIA_LOAN', 'conflicting live borrow',
        'two field borrows cannot fabricate independent roots from one owner')
    def suspended_parent(d):
        ops = operations(d)
        ops.insert(4, op('record.borrow', ['write_request'], [('child', 'readbuf')], field='view', mode='read'))
        ops.insert(6, op('loan.end', ['child']))
    nominal('borrowed_record_parent_is_suspended_at_cross_module_call', suspended_parent,
        'E_HIA_LOAN', 'parent view is suspended until child loans end',
        'calling a writer through a stored parent view cannot bypass its live child loan')
    def early_parent_end(d):
        operations(d)[:] = [
            op('record.unpack', ['session'], [('owner', 'Own')]),
            op('record.borrow', ['owner'], [('parent', 'mutbuf')], field='storage', mode='mut'),
            op('borrow.read', ['parent'], [('child', 'readbuf')]),
            op('loan.end', ['parent']), op('loan.end', ['child']),
            op('record.unpack', ['owner'], [('bytes', 'buffer')]), op('owner.drop', ['bytes']),
            op('const', out=[('answer', 'u8')], value=0),
        ]
    nominal('stored_parent_loan_cannot_end_before_child', early_parent_end,
        'E_HIA_LOAN', 'end child loans before their parent',
        'ending a parent preserves the original child-first lifetime obligation')
    nominal('required_write_effect_is_not_erased',
        lambda d: d['modules'][2]['core']['functions'][1]['effects'].remove('write'),
        'E_HIA_EFFECT', "missing effects ['write']",
        'correct nominal names do not excuse omitted primitive write effects')

    doc = three_modules();doc['modules'][2]['core']['types'][0]['params'] = ['T']
    add('generic_resource_record_still_refused', doc, stage='framing',
        property='resource admission does not enable generic record syntax')
    doc = three_modules();doc['modules'][2]['core']['schema'] = 'hepta.hia.composite.v4'
    add('workspace_v4_does_not_select_composite_v4', doc, stage='framing',
        property='workspace and Core schema versions are distinct; returned-loan profile is not inferred')
    doc = three_modules();doc['schema'] = 'hepta.hia.core-workspace.v1'
    add('old_untyped_v1_remains_refused', doc, stage='framing',
        property='old v1 is never silently reinterpreted as a resource workspace')
    return rows
