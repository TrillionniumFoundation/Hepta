"""Explicit nested-record fixtures and independently stated expectations.

This module is test data only. It is not imported by either native bridge or
builder and provides no runtime name resolver or semantic fallback.
"""
from __future__ import annotations

import copy

from tests.hia_typed_workspace_cases import (
    function, imported, module, operation, parameter, record, scalar_constant,
)

SCHEMA = 'hepta.hia.core-workspace.v3'


def three_modules(*, empty=False):
    leaf_fields = [] if empty else [('n', 'u64')]
    read_leaf = (scalar_constant('read_leaf', 7) if empty else
                 function('read_leaf', [parameter('leaf', 'Leaf')], ['u64'], [
                     operation('record.get', ['leaf'], [parameter('n', 'u64')], {'field': 'n'}),
                 ], ['n']))
    if empty:
        read_leaf['params'] = [parameter('leaf', 'Leaf')]
        read_leaf['blocks'][0]['params'] = [parameter('leaf', 'Leaf')]
    read_box = function('read_box', [parameter('box', 'Box')], ['u64'], [
        operation('record.get', ['box'], [parameter('leaf', 'ImportedLeaf')], {'field': 'inner'}),
        operation('call', ['leaf'], [parameter('answer', 'u64')], {'function': 'read_leaf'}),
    ], ['answer'])
    main = function('main', [] if empty else [parameter('x', 'u64')], ['u64'], [
        operation('record.make', [] if empty else ['x'], [parameter('leaf', 'RemoteLeaf')]),
        operation('record.make', ['leaf'], [parameter('box', 'RemoteBox')]),
        operation('call', ['box'], [parameter('answer', 'u64')], {'function': 'read_box'}),
    ], ['answer'])
    return {'schema': SCHEMA, 'entry': 'app', 'modules': [
        module('app', [], [main], imports=[imported('read_box', 'boxes', 'read_box')],
               exports=['main'], type_imports=[imported('RemoteLeaf', 'leaves', 'Leaf'),
                                              imported('RemoteBox', 'boxes', 'Box')]),
        module('boxes', [record('Box', [('inner', 'ImportedLeaf')])], [read_box],
               imports=[imported('read_leaf', 'leaves', 'read_leaf')], exports=['read_box'],
               type_imports=[imported('ImportedLeaf', 'leaves', 'Leaf')], type_exports=['Box']),
        module('leaves', [record('Leaf', leaf_fields)],
               [read_leaf, scalar_constant('visible_to_importers', 23)],
               exports=['read_leaf', 'visible_to_importers'], type_exports=['Leaf']),
    ]}


def local_workspace(types, functions=(), *, type_exports=(), exports=('main',)):
    return {'schema': SCHEMA, 'entry': 'app', 'modules': [
        module('app', types, [scalar_constant('main'), *functions],
               type_exports=type_exports, exports=exports),
    ]}


def width_types(width):
    """Known fixture construction, not an arbitrary input layout calculator."""
    assert width in (6, 7, 16, 17, 512, 513)
    if width in (6, 7, 16, 17):
        half = width // 2
        return [record('Leaf', [(f'n{i}', 'u64') for i in range(half)]),
                record('Wide', [('left', 'Leaf'), ('right', 'Leaf')]
                       + ([('extra', 'u64')] if width % 2 else []))]
    return [record('Leaf', [(f'n{i}', 'u64') for i in range(16)]),
            record('Pair', [('left', 'Leaf'), ('right', 'Leaf')]),
            record('Wide', [(f'part{i}', 'Pair') for i in range(16)]),
            *([record('Overflow', [('body', 'Wide'), ('extra', 'u64')])] if width == 513 else [])]


def chain_types(depth, *, scalar=False):
    assert 0 <= depth <= 33
    first = record('D0', [('n', 'u64')] if scalar else [])
    links = depth - 1 if scalar else depth
    return [first, *[record(f'D{i}', [('next', f'D{i-1}')]) for i in range(1, links + 1)]]


def cases():
    rows = []

    def add(name, document, *, stage=None, code=None, diagnostic=None, policy_only=False,
            expected_types=None, widths=None, property):
        row = {'name': name, 'document': document, 'expected_stage': stage, 'expected_code': code,
               'scope': 'TYPE_POLICY_ONLY' if policy_only else 'COMPLETE_NATIVE_JSON_CHAIN',
               'property': property}
        if diagnostic is not None:
            row['expected_diagnostic'] = {'code': diagnostic[0], 'message': diagnostic[1]}
        if expected_types is not None:
            row['expected_materialized_types'] = expected_types
        if widths is not None:
            row['expected_flat_widths'] = widths
        rows.append(row)

    expected = [record('t0', [('inner', 't1')]), record('t1', [('n', 'u64')])]
    add('three_module_nested_record', three_modules(), expected_types=expected, widths=[1, 1],
        property='two independent imported type edges and internal calls preserve origin; only main is public')
    add('three_module_nested_empty_record', three_modules(empty=True),
        expected_types=[record('t0', [('inner', 't1')]), record('t1', [])], widths=[0, 0],
        property='nested empty values retain two identities while contributing zero slots')

    doc = three_modules()
    doc['modules'][0]['type_imports'].append(imported('OtherLeafAlias', 'leaves', 'Leaf'))
    doc['modules'][0]['core']['functions'][0]['blocks'][0]['ops'][0]['out'][0]['type'] = 'OtherLeafAlias'
    add('two_aliases_of_same_nested_origin', doc, expected_types=expected, widths=[1, 1],
        property='a second alias names the same origin rather than allocating a fresh nominal identity')

    doc = three_modules()
    doc['modules'].reverse()
    add('module_order_does_not_change_nested_identity', doc,
        expected_types=[record('t0', [('n', 'u64')]), record('t1', [('inner', 't0')])], widths=[1, 1],
        property='native ordinal names may change but every reference follows its declaration origin')

    helper = function('private_helper', [parameter('box', 'Box')], ['u64'], [
        operation('record.get', ['box'], [parameter('leaf', 'Leaf')], {'field': 'inner'}),
        operation('record.get', ['leaf'], [parameter('n', 'u64')], {'field': 'n'}),
    ], ['n'])
    private_types = [record('Box', [('inner', 'Leaf')]), record('Leaf', [('n', 'u64')])]
    add('private_nested_helper_is_legal', local_workspace(private_types, [helper]),
        expected_types=expected, widths=[1, 1],
        property='a private function may use entirely private nested records; declaration order is not dependency order')

    repeated = [record('Leaf', [('n', 'u64')]), record('Pair', [('left', 'Leaf'), ('right', 'Leaf')])]
    add('repeated_child_fields_count_separately', local_workspace(repeated),
        expected_types=[record('t0', [('n', 'u64')]), record('t1', [('left', 't0'), ('right', 't0')])],
        widths=[1, 2], property='one shared child identity contributes one slot for each field occurrence')

    unit_types = [record('UnitLeaf', [('u', 'unit')]), record('UnitBox', [('inner', 'UnitLeaf')])]
    add('nested_unit_leaf_has_one_slot', local_workspace(unit_types),
        expected_types=[record('t0', [('u', 'unit')]), record('t1', [('inner', 't0')])], widths=[1, 1],
        property='unit occupies one internal scalar slot even through a record boundary')

    for count in (16, 17):
        helper = function('empty_arguments', [parameter(f'x{i}', 'Empty') for i in range(count)], [], [], [])
        add(f'empty_parameter_occurrences_{count}', local_workspace([record('Empty', [])], [helper]),
            stage=None if count == 16 else 'framing', policy_only=count == 16, widths=[0],
            property='zero expanded slots do not replace the original sixteen-parameter occurrence limit')
    for count in (6, 7):
        helper = function('empty_results', [parameter('x', 'Empty')], ['Empty'] * count, [], ['x'] * count)
        add(f'empty_result_occurrences_{count}', local_workspace([record('Empty', [])], [helper]),
            stage=None if count == 6 else 'framing', policy_only=count == 6, widths=[0],
            property='zero expanded slots do not replace the original six-result occurrence limit')

    for width in (16, 17):
        types = width_types(width)
        helper = function('consume_wide', [parameter('x', 'Wide')], [], [], [])
        add(f'expanded_parameter_slots_{width}', local_workspace(types, [helper]),
            stage=None if width == 16 else 'types', code=None if width == 16 else 0xffffffec,
            policy_only=width == 16, widths=[width // 2, width],
            property='parameter admission uses recursively expanded scalar slots, keeping the original limit sixteen')

    for width in (6, 7):
        types = width_types(width)
        helper = function('return_wide', [parameter('x', 'Wide')], ['Wide'], [], ['x'])
        add(f'expanded_result_slots_{width}', local_workspace(types, [helper]),
            stage=None if width == 6 else 'types', code=None if width == 6 else 0xffffffec,
            policy_only=width == 6, widths=[width // 2, width],
            property='one nominal result still consumes its complete recursive width under the original limit six')

    for width in (512, 513):
        add(f'unused_flat_layout_{width}', local_workspace(width_types(width)),
            stage=None if width == 512 else 'types', code=None if width == 512 else 0xffffffe7,
            policy_only=True, widths=[16, 32, 512] + ([513] if width == 513 else []),
            property='all unused declarations obey the existing nominal 512-slot layout bound')

    for scalar in (False, True):
        for depth in (32, 33):
            definitions = chain_types(depth, scalar=scalar)
            add(f'unused_{"scalar" if scalar else "empty"}_chain_depth_{depth}', local_workspace(definitions),
                stage=None if depth == 32 else 'types', code=None if depth == 32 else 0xffffffe7,
                policy_only=True, widths=[1 if scalar else 0] * len(definitions),
                property='complete structural depth is checked even when every flattened width is zero')

    for depth in (32, 33):
        definitions = chain_types(depth - 1)
        definitions += [record('Short', [('value', 'D0')]),
                        record('Root', [('short', 'Short'), ('long', f'D{depth-1}')])]
        definitions.reverse()
        add(f'shared_empty_dag_longest_path_{depth}', local_workspace(definitions),
            stage=None if depth == 32 else 'types', code=None if depth == 32 else 0xffffffe7,
            policy_only=True, widths=[0] * len(definitions),
            property='longest path is independent of declaration order and shorter shared cache paths')

    add('unused_direct_cycle', local_workspace([record('Loop', [('self', 'Loop')])]),
        stage='types', code=0xffffffe8, property='unused private self-recursion is rejected before erasure')
    add('unused_indirect_cycle', local_workspace([record('A', [('b', 'B')]), record('B', [('a', 'A')])]),
        stage='types', code=0xffffffe8, property='unused private two-node recursion is rejected')
    add('unused_cycle_beside_acyclic_declarations', local_workspace([
        record('Empty', []), record('A', [('b', 'B')]), record('B', [('a', 'A')]),
        record('Good', [('x', 'Empty')]),
    ]), stage='types', code=0xffffffe8, property='progress on unrelated nodes cannot hide a residual cycle')
    add('unknown_unused_nested_field', local_workspace([
        record('Outer', [('inner', 'Inner')]), record('Inner', [('unknown', 'Absent')]),
    ]), stage='types', code=0xfffffff2, property='every nested reference is resolved even in unused declarations')

    add('unused_public_wrapper_exposes_private_origin', local_workspace([
        record('Public', [('secret', 'Secret')]), record('Secret', []),
    ], type_exports=['Public']), stage='types', code=0xffffffe6,
        property='a public record cannot hide a private inner origin merely because its layout is empty')
    add('transitive_public_field_privacy', local_workspace([
        record('Outer', [('middle', 'Middle')]), record('Middle', [('secret', 'Secret')]), record('Secret', []),
    ], type_exports=['Outer', 'Middle']), stage='types', code=0xffffffe6,
        property='every public node checks its own edges, including unused intermediate public declarations')
    doc = three_modules()
    doc['modules'][2]['type_exports'] = []
    add('nested_imported_origin_is_private', doc, stage='types', code=0xfffffff5,
        property='existing import visibility rejects a private origin before layout analysis')

    doc = three_modules()
    doc['modules'][1]['core']['types'].append(record('SecretBox', [('inner', 'ImportedLeaf')]))
    doc['modules'][1]['core']['functions'].append(function('unused_public', [parameter('x', 'SecretBox')], [], [], []))
    doc['modules'][1]['exports'].append('unused_public')
    add('unused_exported_signature_with_private_nested_type', doc, stage='types', code=0xffffffe9,
        property='old origin visibility for all exported function signatures remains mandatory')

    doc = three_modules()
    doc['modules'][2]['core']['types'].append(record('OtherLeaf', [('n', 'u64')]))
    doc['modules'][2]['type_exports'].append('OtherLeaf')
    doc['modules'][0]['type_imports'].append(imported('Other', 'leaves', 'OtherLeaf'))
    doc['modules'][0]['core']['functions'][0]['blocks'][0]['ops'][0]['out'][0]['type'] = 'Other'
    add('same_layout_distinct_inner_origin', doc, stage='nominal',
        diagnostic=('E_HIA_TYPE', 'record fields differ from nominal declaration'),
        property='same scalar layout cannot substitute a distinct inner declaration in record.make')

    doc = three_modules()
    doc['modules'][2]['core']['types'].append(record('OtherLeaf', [('n', 'u64')]))
    doc['modules'][2]['type_exports'].append('OtherLeaf')
    doc['modules'][1]['type_imports'].append(imported('OtherLeaf', 'leaves', 'OtherLeaf'))
    doc['modules'][1]['core']['functions'][0]['blocks'][0]['ops'][0]['out'][0]['type'] = 'OtherLeaf'
    add('nested_record_get_cannot_relabel_inner_origin', doc, stage='nominal',
        diagnostic=('E_HIA_TYPE', 'nominal output type/arity mismatch'),
        property='record.get must return the declared inner origin even when another leaf has the same layout')

    doc = three_modules()
    doc['modules'][0]['core']['types'].append(record('OtherBox', [('inner', 'RemoteLeaf')]))
    doc['modules'][0]['core']['functions'][0]['blocks'][0]['ops'][1]['out'][0]['type'] = 'OtherBox'
    add('same_layout_distinct_nested_wrapper_argument', doc, stage='nominal',
        diagnostic=('E_HIA_CALL', 'nominal call argument types differ'),
        property='same inner identity and layout do not merge two outer nominal declarations')

    doc = three_modules(empty=True)
    doc['modules'][0]['core']['types'].append(record('OtherBox', [('inner', 'RemoteLeaf')]))
    doc['modules'][0]['core']['functions'][0]['blocks'][0]['ops'][1]['out'][0]['type'] = 'OtherBox'
    add('empty_nested_wrapper_identities_are_distinct', doc, stage='nominal',
        diagnostic=('E_HIA_CALL', 'nominal call argument types differ'),
        property='zero flattened slots do not erase wrapper identity before call checking')

    doc = three_modules()
    doc['modules'][0]['core']['types'].append(record('OtherBox', [('inner', 'RemoteLeaf')]))
    doc['modules'][0]['core']['functions'].append(function('bad_return', [parameter('box', 'RemoteBox')],
                                                         ['OtherBox'], [], ['box']))
    add('unused_nested_return_identity_mismatch', doc, stage='nominal',
        diagnostic=('E_HIA_TYPE', 'nominal return types differ'),
        property='unused function returns retain nominal identity before scalar erasure')

    doc = three_modules()
    doc['modules'][0]['core']['functions'][0]['params'][0]['type'] = 'RemoteBox'
    add('nested_record_is_not_public_scalar_parameter', doc, stage='types', code=0xffffffed,
        property='v3 cannot widen the original entry scalar ABI')
    doc = three_modules(empty=True)
    doc['modules'][0]['core']['functions'][0]['returns'] = ['RemoteBox']
    add('zero_width_nested_record_is_not_public_result', doc, stage='types', code=0xffffffed,
        property='zero-width nominal identity is still outside the public scalar ABI')
    doc = three_modules()
    doc['modules'][0]['core']['functions'][0]['returns'] += ['u64']
    add('v3_multiple_public_results_remain_refused', doc, stage='types', code=0xffffffed,
        property='v3 preserves the one-result public ABI')

    doc = three_modules()
    doc['schema'] = 'hepta.hia.core-workspace.v2'
    add('v2_nested_fields_still_refused', doc, stage='types', code=0xfffffff9,
        property='new semantics require the explicit new protocol version')
    doc = three_modules()
    doc['schema'] = 'hepta.hia.core-workspace.v1'
    add('v1_is_not_reinterpreted', doc, stage='framing',
        property='the typed JSON API still rejects workspace v1')
    doc = three_modules()
    doc['modules'][1]['core']['types'][0]['params'] = ['T']
    add('generic_nested_declaration_remains_outside_slice', doc, stage='framing',
        property='non-generic declaration grammar remains exact')
    add('unused_enum_remains_outside_slice', local_workspace([
        {'name': 'Unsupported', 'params': [], 'kind': 'enum', 'fields': []},
    ]), stage='types', code=0xffffffea, property='the new version does not silently add enum semantics')
    add('resource_field_remains_outside_slice', local_workspace([record('BufferBox', [('buffer', 'buffer')])]),
        stage='types', code=0xfffffff2, property='record nesting does not introduce resources or loans')
    return rows
