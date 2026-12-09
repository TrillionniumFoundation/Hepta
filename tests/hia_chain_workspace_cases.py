"""Finite workspace v6 fixtures with explicit test-only nominal name tables.

These tables are never imported by the runtime bridge. They describe these
fixed examples only; unknown fixture symbols raise instead of being resolved.
The existing composite/primitive reference checker supplies independent
expected results, while the future native run must execute every real owner.
"""
from __future__ import annotations

import copy

from tests.hia_typed_workspace_cases import function, imported, module, parameter, record
from tests.hia_resource_workspace_cases import block, op, ret

SCHEMA = 'hepta.hia.core-workspace.v6'
DECLARATION_SCHEMA = 'hepta.hia.composite.v4'


def unpack_envelope(value='box'):
    return [op('record.unpack', [value], [('marker', 'u8'), ('queue', 'Q')]),
            op('record.unpack', ['queue'], [('tag', 'u64'), ('owned', 'chain')])]


def pack_envelope(value):
    return [op('record.make', ['tag', value], [('next_queue', 'Q')]),
            op('record.make', ['marker', 'next_queue'], [('next_box', 'E')])]


def three_modules():
    push = function('push', [parameter('box', 'E'), parameter('payload', 'buffer')],
                    ['E', 'buffer', 'bool'], unpack_envelope() + [
                        op('chain.try_push', ['owned', 'payload'],
                           [('grown', 'chain'), ('unconsumed', 'buffer'), ('ok', 'bool')]),
                    ] + pack_envelope('grown'), ['next_box', 'unconsumed', 'ok'])
    push['effects'] = ['alloc']
    write = function('write', [parameter('box', 'E'), parameter('value', 'u64')], ['E'],
                     unpack_envelope() + [
                         op('chain.head_mut', ['owned'], [('view', 'mutbuf')]),
                         op('const', out=[('zero', 'usize')], value=0),
                         op('int.cast', ['value'], [('byte', 'u8')], mode='wrap'),
                         op('buffer.store', ['view', 'zero', 'byte']),
                         op('loan.end', ['view']),
                     ] + pack_envelope('owned'), ['next_box'])
    write['effects'] = ['read', 'write', 'trap']
    read = function('read', [parameter('box', 'E')], ['E', 'u64'], unpack_envelope() + [
        op('chain.head_read', ['owned'], [('view', 'readbuf')]),
        op('const', out=[('zero', 'usize')], value=0),
        op('buffer.load', ['view', 'zero'], [('byte', 'u8')]),
        op('loan.end', ['view']),
        op('int.cast', ['byte'], [('answer', 'u64')], mode='wrap'),
    ] + pack_envelope('owned'), ['next_box', 'answer'])
    read['effects'] = ['read', 'trap']
    pop = function('pop', [parameter('box', 'E')], ['E', 'buffer', 'bool'],
                   unpack_envelope() + [
                       op('chain.pop', ['owned'], [('rest', 'chain'), ('payload', 'buffer'), ('ok', 'bool')]),
                   ] + pack_envelope('rest'), ['next_box', 'payload', 'ok'])
    pop['effects'] = ['alloc']
    empty = function('empty', [parameter('box', 'E')], ['E', 'bool'], unpack_envelope() + [
        op('chain.is_empty', ['owned'], [('answer', 'bool')]),
    ] + pack_envelope('owned'), ['next_box', 'answer'])
    main = {
        'name': 'main', 'params': [parameter('x', 'u64')], 'returns': ['u64'],
        'effects': ['alloc', 'read', 'write', 'trap'], 'entry': 'entry', 'blocks': [
            block('entry', [('x', 'u64')], [
                op('const', out=[('one', 'usize')], value=1),
                op('buffer.try_new', ['one'], [('payload', 'buffer'), ('allocated', 'bool')]),
            ], {'op': 'branch', 'cond': 'allocated',
                'then': {'target': 'allocate_chain', 'args': ['payload', 'x']},
                'else': {'target': 'allocation_failed', 'args': ['payload']}}),
            block('allocation_failed', [('payload', 'buffer')], [
                op('owner.drop', ['payload']), op('const', out=[('failure', 'u64')], value=250),
            ], ret('failure')),
            block('allocate_chain', [('payload', 'buffer'), ('value', 'u64')], [
                op('chain.empty', out=[('owned', 'chain')]),
                op('const', out=[('tag', 'u64')], value=19),
                op('const', out=[('marker', 'u8')], value=1),
                op('record.make', ['tag', 'owned'], [('queue', 'Queue')]),
                op('record.make', ['marker', 'queue'], [('box', 'Envelope')]),
                op('call', ['box', 'payload'], [('grown', 'Envelope'), ('remainder', 'buffer'), ('pushed', 'bool')], function='enqueue'),
                # Both outcomes transfer a buffer: an empty owned buffer on
                # success, or the original still-owned payload on failure.
                op('owner.drop', ['remainder']),
            ], {'op': 'branch', 'cond': 'pushed',
                'then': {'target': 'roundtrip', 'args': ['grown', 'value']},
                'else': {'target': 'push_failed', 'args': ['grown']}}),
            block('push_failed', [('grown', 'Envelope')], [
                op('record.unpack', ['grown'], [('marker', 'u8'), ('queue', 'Queue')]),
                op('record.unpack', ['queue'], [('tag', 'u64'), ('owned', 'chain')]),
                op('owner.drop', ['owned']), op('const', out=[('failure', 'u64')], value=251),
            ], ret('failure')),
            block('roundtrip', [('grown', 'Envelope'), ('value', 'u64')], [
                op('call', ['grown', 'value'], [('written', 'Envelope')], function='store_head'),
                op('call', ['written'], [('read_box', 'Envelope'), ('answer', 'u64')], function='read_head'),
                op('call', ['read_box'], [('remaining', 'Envelope'), ('payload', 'buffer'), ('had_item', 'bool')], function='take_head'),
                op('owner.drop', ['payload']),
                op('call', ['remaining'], [('finished', 'Envelope'), ('now_empty', 'bool')], function='is_empty'),
                op('record.unpack', ['finished'], [('marker', 'u8'), ('queue', 'Queue')]),
                op('record.unpack', ['queue'], [('tag', 'u64'), ('owned', 'chain')]),
                op('owner.drop', ['owned']),
            ], ret('answer')),
        ],
    }
    # Fixture construction only: nominal SSA names are unique over a whole
    # function, not just a block. Keep every edge target/type/callee unchanged.
    for index, body in enumerate(main['blocks'][1:], 1):
        local = [item['name'] for item in body['params']]
        local += [item['name'] for instruction in body['ops'] for item in instruction['out']]
        assert len(local) == len(set(local))
        names = {name: 'b'+str(index)+'_'+name for name in local}
        for item in body['params']:
            item['name'] = names[item['name']]
        for instruction in body['ops']:
            instruction['args'] = [names[name] for name in instruction['args']]
            for item in instruction['out']:
                item['name'] = names[item['name']]
        term = body['term']
        if term['op'] == 'ret':
            term['values'] = [names[name] for name in term['values']]
        else:
            assert term['op'] == 'branch'
            term['cond'] = names[term['cond']]
            for edge in ('then', 'else'):
                term[edge]['args'] = [names[name] for name in term[edge]['args']]
    document = {'schema': SCHEMA, 'entry': 'app', 'modules': [
        module('app', [], [main], exports=['main'],
               imports=[imported('enqueue', 'ops', 'push'), imported('store_head', 'ops', 'write'),
                        imported('read_head', 'ops', 'read'), imported('take_head', 'ops', 'pop'),
                        imported('is_empty', 'ops', 'empty')],
               type_imports=[imported('Queue', 'types', 'Queue'), imported('Envelope', 'types', 'Envelope')]),
        module('ops', [], [push, write, read, pop, empty], exports=['push', 'write', 'read', 'pop', 'empty'],
               type_imports=[imported('Q', 'types', 'Queue'), imported('E', 'types', 'Envelope')]),
        module('types', [record('Queue', [('tag', 'u64'), ('storage', 'chain')]),
                         record('Envelope', [('marker', 'u8'), ('queue', 'Queue')])], [],
               type_exports=['Queue', 'Envelope']),
    ]}
    for item in document['modules']:
        item['core']['schema'] = DECLARATION_SCHEMA
    return document


def library(document, name):
    return next(fn for fn in document['modules'][1]['core']['functions'] if fn['name'] == name)


def operations(document, name):
    return library(document, name)['blocks'][0]['ops']


def add_extra(document, fn, *, export=False):
    assert fn['name'] == 'extra'
    document['modules'][1]['core']['functions'].append(fn)
    if export:
        document['modules'][1]['exports'].append('extra')


def expected_composite(document):
    """Fixed fixture tables; never a resolver for arbitrary workspace input."""
    types = {'app': {'Queue': 't0', 'Envelope': 't1', 'Alias': 't1', 'Other': 't2'},
             'ops': {'Q': 't0', 'E': 't1', 'Other': 't2', 'Hidden': 't2'},
             'types': {'Queue': 't0', 'Envelope': 't1', 'Twin': 't2', 'Private': 't2',
                       'Sixteen': 't2', 'Empty': 't2'}}
    functions = {'app': {'main': 'main', 'enqueue': 'f1', 'store_head': 'f2',
                        'read_head': 'f3', 'take_head': 'f4', 'is_empty': 'f5'},
                 'ops': {'push': 'f1', 'write': 'f2', 'read': 'f3', 'pop': 'f4',
                         'empty': 'f5', 'extra': 'f6'}, 'types': {}}
    primitives = {'u8', 'u16', 'u32', 'u64', 'usize', 'i8', 'i16', 'i32', 'i64',
                  'isize', 'bool', 'unit', 'buffer', 'readbuf', 'mutbuf', 'chain'}
    declarations, bodies = [], []
    for item in document['modules']:
        core = copy.deepcopy(item['core']); origin = core['module']
        def typ(value):
            return value if value in primitives else types[origin][value]
        for definition in core['types']:
            definition['name'] = types[origin][definition['name']]
            for field in definition['fields']:
                field['type'] = typ(field['type'])
            declarations.append(definition)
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
    return {'schema': DECLARATION_SCHEMA, 'module': 'typed_workspace',
            'types': declarations, 'functions': bodies}


def cases():
    rows = []
    def add(name, document, *, stage=None, code=None, diagnostic_code=None, property):
        row = {'name': name, 'document': document, 'expected_stage': stage,
               'expected_code': code, 'property': property, 'scope': 'V6_OWNED_CHAIN_NATIVE_JSON_CHAIN'}
        if stage in (None, 'nominal'):
            row['reference_composite'] = expected_composite(document)
        if diagnostic_code is not None:
            row['reference_must_reject_with_code'] = diagnostic_code
        rows.append(row)
    def nominal(name, edit, code, property):
        value = three_modules(); edit(value)
        add(name, value, stage='nominal', diagnostic_code=code, property=property)
    def transfer_while_borrowed(document, kind):
        # Keep the rest of the nominal function valid, so the expected
        # refusal observes the primitive owner-free guard rather than an
        # unrelated later use of the already-consumed nominal owner.
        target = 'write' if kind == 'move' else 'read'
        body = operations(document, target)
        if kind == 'drop':
            added = [op('owner.drop', ['owned']), op('chain.empty', out=[('replacement', 'chain')])]
        elif kind == 'move':
            added = [op('owner.move', ['owned'], [('replacement', 'chain')])]
        else:
            assert kind == 'pop'
            added = [op('chain.pop', ['owned'], [('replacement', 'chain'), ('payload', 'buffer'), ('ok', 'bool')]),
                     op('owner.drop', ['payload'])]
        body[3:3] = added
        for instruction in body:
            if instruction['op'] == 'record.make' and instruction['args'] == ['tag', 'owned']:
                instruction['args'][1] = 'replacement'
        library(document, target)['effects'] = ['alloc', 'read', 'write', 'trap']
    def conflicting_head(document, target, operation_name, result_type):
        body = operations(document, target)
        body[3:3] = [op(operation_name, ['owned'], [('second', result_type)]),
                     op('loan.end', ['second'])]

    add('three_module_nested_chain_roundtrip', three_modules(),
        property='all six existing chain opcodes, nominal identities and owner transfers across app/ops/types; scalar entry only')
    document = three_modules()
    extra = function('extra', [], ['bool'], [op('chain.empty', out=[('empty', 'chain')]),
        op('chain.pop', ['empty'], [('rest', 'chain'), ('payload', 'buffer'), ('present', 'bool')]),
        op('owner.drop', ['payload']), op('owner.drop', ['rest'])], ['present'])
    extra['effects'] = ['alloc']; add_extra(document, extra)
    add('empty_pop_consumes_both_owned_results', document,
        property='empty-pop false path still owns and consumes both returned chain and buffer')
    document = three_modules()
    extra = function('extra', [parameter('input', 'chain')], ['chain'], [], ['input'])
    add_extra(document, extra, export=True)
    add('library_chain_owned_parameter_and_return', document,
        property='library export may transfer chain ownership while entry remains scalar')
    document = three_modules(); body = operations(document, 'read')
    body.insert(3, op('chain.head_read', ['owned'], [('other', 'readbuf')]))
    body.insert(5, op('loan.end', ['other']))
    add('two_shared_head_reads_end_before_owner_transfer', document,
        property='read-head loans may coexist and both must end before record reconstruction')
    document = three_modules()
    document['modules'][0]['type_imports'].append(imported('Alias', 'types', 'Envelope'))
    document['modules'][0]['core']['functions'][0]['blocks'][2]['ops'][4]['out'][0]['type'] = 'Alias'
    add('two_aliases_keep_same_chain_record_identity', document,
        property='chain-containing record aliases preserve declaration-origin identity')
    document = three_modules()
    document['modules'][2]['core']['types'].append(record('Sixteen', [('s'+str(i), 'chain') for i in range(16)]))
    add('unused_sixteen_chain_fields_within_existing_bound', document,
        property='each chain occupies one original slot; unused declarations are still admitted')
    document = three_modules()
    extra = function('extra', [parameter('view', 'mutbuf')], ['mutbuf'], [], ['view'])
    extra['return_loans'] = [{'param': 'view', 'fields': []}]
    add_extra(document, extra)
    body = operations(document, 'write')
    at = next(i for i,x in enumerate(body) if x['op']=='buffer.store')
    body.insert(at, op('call', ['view'], [('child', 'mutbuf')], function='extra'))
    body[at+1]['args'][0] = 'child'; body.insert(at+2, op('loan.end', ['child']))
    add('head_mutable_view_reborrow_return_keeps_existing_origin', document,
        property='existing v5 returned-loan semantics apply to an incoming head view without exporting the chain owner')

    nominal('chain_owner_used_after_push',
        lambda d: operations(d, 'push').insert(3, op('owner.drop', ['owned'])), 'E_HIA_RESOURCE',
        'try_push consumes the original chain before creating result owners')
    nominal('payload_used_after_push',
        lambda d: operations(d, 'push').insert(3, op('owner.drop', ['payload'])), 'E_HIA_RESOURCE',
        'try_push consumes the original payload on both outcomes')
    nominal('chain_owner_used_after_pop',
        lambda d: operations(d, 'pop').insert(3, op('owner.drop', ['owned'])), 'E_HIA_RESOURCE',
        'pop transfers the source owner to the returned chain')
    nominal('drop_chain_with_live_read_head',
        lambda d: transfer_while_borrowed(d, 'drop'), 'E_HIA_LOAN',
        'a live head view prevents owner drop')
    nominal('move_chain_with_live_mutable_head',
        lambda d: transfer_while_borrowed(d, 'move'), 'E_HIA_LOAN',
        'a live mutable head view prevents owner movement')
    nominal('pop_chain_with_live_read_head',
        lambda d: transfer_while_borrowed(d, 'pop'), 'E_HIA_LOAN',
        'pop must use the same original owner-free guard')
    nominal('second_mutable_head_conflicts',
        lambda d: conflicting_head(d, 'write', 'chain.head_mut', 'mutbuf'), 'E_HIA_LOAN',
        'one chain root cannot have two live mutable head loans')
    nominal('mutable_head_conflicts_with_read_head',
        lambda d: conflicting_head(d, 'read', 'chain.head_mut', 'mutbuf'), 'E_HIA_LOAN',
        'read-to-mutable escalation requires all conflicting views to end')
    nominal('read_head_conflicts_with_mutable_head',
        lambda d: conflicting_head(d, 'write', 'chain.head_read', 'readbuf'), 'E_HIA_LOAN',
        'a mutable head loan excludes a new shared head view')
    nominal('ordinary_borrow_does_not_accept_chain_owner',
        lambda d: operations(d, 'write').__setitem__(2, op('borrow.mut', ['owned'], [('view', 'mutbuf')])), 'E_HIA_LOAN',
        'chain head access must use the existing chain-specific opcode')
    nominal('head_read_cannot_mint_mutable_permission',
        lambda d: operations(d, 'read')[2]['out'][0].__setitem__('type', 'mutbuf'), 'E_HIA_TYPE',
        'chain.head_read output type is fixed to readbuf')
    nominal('push_requires_existing_allocation_effect',
        lambda d: library(d, 'push').__setitem__('effects', []), 'E_HIA_EFFECT',
        'new workspace must not hide the existing allocation effect')
    nominal('pop_requires_existing_allocation_effect',
        lambda d: library(d, 'pop').__setitem__('effects', []), 'E_HIA_EFFECT',
        'pop releases a chain node under the existing alloc effect contract')
    nominal('head_load_requires_read_effect',
        lambda d: library(d, 'read').__setitem__('effects', ['trap']), 'E_HIA_EFFECT',
        'head reads retain read and trap effects')
    nominal('head_store_requires_write_effect',
        lambda d: library(d, 'write').__setitem__('effects', ['read', 'trap']), 'E_HIA_EFFECT',
        'head stores retain write effects')
    def leaking_owned_origin(document):
        fn = function('extra', [parameter('owned', 'chain')], ['readbuf'],
                      [op('chain.head_read', ['owned'], [('view', 'readbuf')])], ['view'])
        fn['effects'] = ['read', 'trap']; fn['return_loans'] = [{'param': 'owned', 'fields': []}]
        add_extra(document, fn)
    nominal('head_loan_cannot_escape_consumed_chain_parameter', leaking_owned_origin, 'E_HIA_LOAN',
        'returned-loan origin remains an incoming loan-only parameter, never an owned chain')
    def unconsumed_push_result(document):
        body = document['modules'][0]['core']['functions'][0]['blocks'][2]['ops']
        del body[-1]
    nominal('push_result_buffer_cannot_be_ignored_on_edges', unconsumed_push_result, 'E_HIA_RESOURCE',
        'result buffer must be transferred or consumed even when success is expected')
    def wrong_inner(document):
        document['modules'][2]['core']['types'].append(record('Twin', [('tag', 'u64'), ('storage', 'chain')]))
        document['modules'][2]['type_exports'].append('Twin')
        document['modules'][0]['type_imports'].append(imported('Other', 'types', 'Twin'))
        document['modules'][0]['core']['functions'][0]['blocks'][2]['ops'][3]['out'][0]['type'] = 'Other'
    nominal('same_layout_inner_chain_record_origin_is_distinct', wrong_inner, 'E_HIA_TYPE',
        'record.make checks the declared inner nominal identity before flattening chain slots')

    document = three_modules(); document['schema'] = 'hepta.hia.core-workspace.v5'
    add('v5_json_rejected_by_v6_framer', document, stage='framing', code=0xfffffe00,
        property='new owner never silently changes the v5 schema contract')
    document = three_modules(); document['schema'] = 'hepta.hia.core-workspace.v7'
    add('unknown_future_json_version_refused', document, stage='framing', code=0xfffffe00,
        property='future workspace versions remain explicitly rejected')
    document = three_modules(); document['modules'][1]['core']['schema'] = 'hepta.hia.composite.v3'
    add('composite_profile_downgrade_refused', document, stage='framing', code=0xfffffe00,
        property='all modules retain the explicit v4 nominal contract')
    document = three_modules(); document['modules'][2]['core']['types'][0]['fields'][1]['type'] = 'task'
    add('task_resource_is_not_part_of_chain_slice', document, stage='types', code=4294967282,
        property='new chain identity does not implicitly admit other runtime resource types')
    document = three_modules(); document['modules'][2]['core']['types'][0]['fields'][1]['type'] = 'Unknown'
    add('unused_unknown_field_type_is_checked', document, stage='types', code=4294967282,
        property='declarations and all typeref occurrences remain checked before erasure')
    document = three_modules(); document['modules'][2]['core']['types'].append(record('Private', [('storage', 'chain')]))
    document['modules'][1]['type_imports'].append(imported('Hidden', 'types', 'Private'))
    add('private_chain_record_import_is_refused', document, stage='types', code=4294967285,
        property='resource fields do not bypass declaration-origin visibility')
    document = three_modules(); document['modules'][0]['core']['functions'][0]['params'][0]['type'] = 'chain'
    document['modules'][0]['core']['functions'][0]['blocks'][0]['params'][0]['type'] = 'chain'
    add('public_entry_chain_parameter_refused', document, stage='types', code=4294967277,
        property='entry-only scalar ABI excludes primitive chain ID16')
    document = three_modules(); document['modules'][0]['core']['functions'][0]['returns'] = ['chain']
    add('public_entry_chain_result_refused', document, stage='types', code=4294967277,
        property='chain result cannot escape through public scalar entry flags')
    document = three_modules(); document['modules'][2]['core']['types'].append(record('Sixteen', [('s'+str(i), 'chain') for i in range(17)]))
    add('seventeen_chain_fields_refused_by_original_bound', document, stage='framing', code=0xfffffe00,
        property='chain support does not raise the original sixteen-field count')
    return rows
