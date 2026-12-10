"""Explicit source examples; no resolver, type checker or production oracle."""
from __future__ import annotations
import copy


def parameter(name, typ):
    return {'name': name, 'type': typ}


def operation(name, args, outputs, attrs=None):
    return {'op': name, 'args': args, 'out': outputs, 'attrs': {} if attrs is None else attrs}


def function(name, params, returns, operations, results):
    return {'name': name, 'params': copy.deepcopy(params), 'returns': returns, 'effects': [],
            'entry': 'b0', 'blocks': [{'id': 'b0', 'params': copy.deepcopy(params), 'ops': operations,
                                     'term': {'op': 'ret', 'values': results}}]}


def record(name, fields):
    return {'name': name, 'params': [], 'kind': 'record',
            'fields': [parameter(field, typ) for field, typ in fields]}


def module(name, types, functions, *, imports=(), exports=(), type_imports=(), type_exports=()):
    return {'core': {'schema': 'hepta.hia.composite.v1', 'module': name,
                     'types': list(types), 'functions': list(functions)},
            'imports': [dict(item) for item in imports], 'exports': list(exports),
            'type_imports': [dict(item) for item in type_imports], 'type_exports': list(type_exports)}


def imported(alias, target, symbol):
    return {'alias': alias, 'module': target, 'symbol': symbol}


def scalar_constant(name, value=19):
    return function(name, [], ['u64'], [operation('const', [], [parameter('v', 'u64')], {'value': value})], ['v'])


def ordinary():
    unwrap = function('unwrap', [parameter('item', 'Cell')], ['u64'],
                      [operation('record.get', ['item'], [parameter('n', 'u64')], {'field': 'n'})], ['n'])
    private_scalar = scalar_constant('visible_to_importers', 23)
    main = function('main', [parameter('x', 'u64')], ['u64'], [
        operation('record.make', ['x'], [parameter('cell', 'Remote')]),
        operation('call', ['cell'], [parameter('answer', 'u64')], {'function': 'read'}),
    ], ['answer'])
    return {'schema': 'hepta.hia.core-workspace.v2', 'entry': 'app', 'modules': [
        module('app', [], [main], imports=[imported('read', 'model', 'unwrap')], exports=['main'],
               type_imports=[imported('Remote', 'model', 'Cell')]),
        module('model', [record('Cell', [('n', 'u64')])], [unwrap, private_scalar],
               exports=['unwrap', 'visible_to_importers'], type_exports=['Cell']),
    ]}


def empty_record():
    value = function('consume', [parameter('token', 'Token')], ['u64'],
                     [operation('const', [], [parameter('answer', 'u64')], {'value': 7})], ['answer'])
    main = function('main', [], ['u64'], [
        operation('record.make', [], [parameter('token', 'ImportedToken')]),
        operation('call', ['token'], [parameter('answer', 'u64')], {'function': 'consume'}),
    ], ['answer'])
    return {'schema': 'hepta.hia.core-workspace.v2', 'entry': 'app', 'modules': [
        module('app', [], [main], imports=[imported('consume', 'model', 'consume')], exports=['main'],
               type_imports=[imported('ImportedToken', 'model', 'Token')]),
        module('model', [record('Token', [])], [value], exports=['consume'], type_exports=['Token']),
    ]}


def positive_cases():
    rows = [('scalar_record_alias', ordinary()), ('empty_record_alias', empty_record())]
    doc = ordinary()
    doc['modules'][0]['type_imports'].append(imported('SameOrigin', 'model', 'Cell'))
    doc['modules'][0]['core']['functions'][0]['blocks'][0]['ops'][0]['out'][0]['type'] = 'SameOrigin'
    rows.append(('two_aliases_one_identity', doc))
    doc = ordinary()
    doc['modules'][0]['core']['types'].append(record('Cell', [('n', 'u64')]))
    rows.append(('same_spelling_distinct_unused_local_type', doc))
    doc = ordinary();doc['modules'].reverse()
    rows.append(('module_inventory_order_is_not_name_identity', doc))
    doc = ordinary();doc['modules'][1]['core']['types'].append(record('UnusedEmpty', []))
    rows.append(('unused_empty_declaration_is_retained', doc))
    doc = ordinary();doc['modules'][0]['core']['functions'][0]['name'] = 'f1';doc['modules'][0]['exports'] = ['f1']
    rows.append(('public_name_collision_avoiding_copy', doc))
    get_unit = function('unwrap', [parameter('item', 'WithUnit')], ['unit'],
                        [operation('record.get', ['item'], [parameter('u', 'unit')], {'field': 'value'})], ['u'])
    main = function('main', [], ['unit'], [
        operation('const', [], [parameter('u', 'unit')], {'value': None}),
        operation('record.make', ['u'], [parameter('item', 'Imported')]),
        operation('call', ['item'], [parameter('answer', 'unit')], {'function': 'unwrap'}),
    ], ['answer'])
    doc = {'schema': 'hepta.hia.core-workspace.v2', 'entry': 'app', 'modules': [
        module('app', [], [main], imports=[imported('unwrap', 'model', 'unwrap')], exports=['main'],
               type_imports=[imported('Imported', 'model', 'WithUnit')]),
        module('model', [record('WithUnit', [('value', 'unit')])], [get_unit],
               exports=['unwrap'], type_exports=['WithUnit']),
    ]}
    rows.append(('unit_field_is_one_internal_slot', doc))
    doc = ordinary()
    relay = function('relay', [parameter('item','Via')], ['u64'], [
        operation('call', ['item'], [parameter('value','u64')], {'function':'unwrap'}),
    ], ['value'])
    doc['modules'].append(module('middle', [], [relay], imports=[imported('unwrap','model','unwrap')],
                                 exports=['relay'], type_imports=[imported('Via','model','Cell')]))
    doc['modules'][0]['imports'] = [imported('read','middle','relay')]
    rows.append(('origin_public_type_in_intermediate_library_signature', doc))
    doc = ordinary()
    doc['modules'][0]['core']['types'].append(record('Private', []))
    doc['modules'][0]['core']['functions'].append(function('private_helper', [parameter('x','Private')], [], [], []))
    rows.append(('private_helper_may_use_private_record', doc))
    return rows


def negative_cases():
    rows = []
    def add(name, stage, code, change, factory=ordinary):
        doc = factory();change(doc);rows.append((name, stage, code, doc))
    add('private_type_even_when_import_unused', 'types', 0xfffffff5,
        lambda d: d['modules'][1].update(type_exports=[]))
    add('missing_imported_type', 'types', 0xfffffff6,
        lambda d: d['modules'][0]['type_imports'][0].update(symbol='Missing'))
    add('missing_imported_module', 'types', 0xfffffff7,
        lambda d: d['modules'][0]['type_imports'][0].update(module='Missing'))
    add('duplicate_type_alias', 'types', 0xfffffff8,
        lambda d: d['modules'][0]['type_imports'].append(imported('Remote', 'model', 'Cell')))
    add('local_type_alias_collision', 'types', 0xfffffff8,
        lambda d: d['modules'][0]['core']['types'].append(record('Remote', [])))
    add('scalar_type_alias_collision', 'types', 0xfffffff8,
        lambda d: d['modules'][0]['type_imports'][0].update(alias='u64'))
    add('resource_type_alias_collision', 'types', 0xfffffff8,
        lambda d: d['modules'][0]['type_imports'][0].update(alias='buffer'))
    add('duplicate_local_type', 'types', 0xfffffffc,
        lambda d: d['modules'][1]['core']['types'].append(record('Cell', [])))
    add('resource_declaration_shadow', 'types', 0xfffffffb,
        lambda d: d['modules'][1]['core']['types'].append(record('readbuf', [])))
    add('duplicate_record_field', 'types', 0xfffffffa,
        lambda d: d['modules'][1]['core']['types'][0]['fields'].append(parameter('n', 'u64')))
    add('unsupported_unused_kind', 'types', 0xffffffea,
        lambda d: d['modules'][1]['core']['types'].append({'name':'Bad','params':[],'kind':'enum','fields':[]}))
    add('recursive_record_is_outside_slice', 'types', 0xfffffff9,
        lambda d: d['modules'][1]['core']['types'][0]['fields'][0].update(type='Cell'))
    add('unknown_unused_field_type', 'types', 0xfffffff2,
        lambda d: d['modules'][1]['core']['types'].append(record('Unused', [('x', 'Missing')])))
    add('duplicate_type_export', 'types', 0xfffffff3,
        lambda d: d['modules'][1]['type_exports'].append('Cell'))
    add('type_alias_cannot_be_reexported', 'types', 0xfffffff4,
        lambda d: d['modules'][0]['type_exports'].append('Remote'))
    add('unknown_operation_output_type', 'types', 0xfffffff2,
        lambda d: d['modules'][0]['core']['functions'][0]['blocks'][0]['ops'][0]['out'][0].update(type='Missing'))
    add('unknown_uncalled_function_type', 'types', 0xfffffff2,
        lambda d: d['modules'][0]['core']['functions'].append(
            function('unused', [parameter('x','Missing')], [], [], [])))
    add('non_ascii_identifier', 'types', 0xffffffff,
        lambda d: d['modules'][0]['type_imports'][0].update(alias='类型'))
    add('reserved_identifier_prefix', 'types', 0xffffffff,
        lambda d: d['modules'][0]['type_imports'][0].update(alias='__hia_Reserved'))
    def cycle(doc):
        doc['modules'][0]['core']['types'].append(record('AppType', []))
        doc['modules'][0]['type_exports'].append('AppType')
        doc['modules'][1]['type_imports'].append(imported('Back', 'app', 'AppType'))
        doc['modules'][0]['type_imports'] = []
        doc['modules'][0]['core']['types'].append(record('Remote', [('n','u64')]))
    add('mixed_function_and_type_dependency_cycle', 'types', 0xfffffff1, cycle)
    add('missing_entry_module', 'types', 0xfffffff0, lambda d: d.update(entry='absent'))
    add('nominal_public_parameter', 'types', 0xffffffed,
        lambda d: d['modules'][0]['core']['functions'][0]['params'][0].update(type='Remote'))
    add('unit_public_parameter', 'types', 0xffffffed,
        lambda d: d['modules'][0]['core']['functions'][0]['params'][0].update(type='unit'))
    add('multiple_public_results', 'types', 0xffffffed,
        lambda d: d['modules'][0]['core']['functions'][0]['returns'].append('u64'))
    add('empty_record_public_result', 'types', 0xffffffed,
        lambda d: d['modules'][0]['core']['functions'][0].update(returns=['ImportedToken']), empty_record)
    def private_interface(doc):
        doc['modules'][1]['core']['types'].append(record('Secret', []))
        doc['modules'][1]['core']['functions'].append(function('unused_public', [parameter('x','Secret')], [], [], []))
        doc['modules'][1]['exports'].append('unused_public')
    add('unused_exported_signature_cannot_expose_private_type', 'types', 0xffffffe9, private_interface)
    add('private_function_import', 'functions', None,
        lambda d: d['modules'][1].update(exports=['visible_to_importers']))
    def mismatch(doc):
        doc['modules'][0]['core']['types'].append(record('Local', [('n','u64')]))
        doc['modules'][0]['core']['functions'][0]['blocks'][0]['ops'][0]['out'][0]['type']='Local'
    add('same_layout_different_nominal_argument', 'nominal', None, mismatch)
    def empty_mismatch(doc):
        doc['modules'][0]['core']['types'].append(record('Local', []))
        doc['modules'][0]['core']['functions'][0]['blocks'][0]['ops'][0]['out'][0]['type']='Local'
    add('two_empty_records_are_distinct', 'nominal', None, empty_mismatch, empty_record)
    def return_mismatch(doc):
        doc['modules'][1]['core']['types'].append(record('Other', [('n','u64')]))
        doc['modules'][1]['core']['functions'].append(function('wrong_return', [parameter('item','Cell')], ['Other'], [], ['item']))
    add('unused_nominal_return_mismatch', 'nominal', None, return_mismatch)
    add('generic_declaration_outside_slice', 'framing', None,
        lambda d: d['modules'][1]['core']['types'][0].update(params=['T']))
    add('v1_not_silently_reinterpreted', 'framing', None,
        lambda d: d.update(schema='hepta.hia.core-workspace.v1'))
    return rows
