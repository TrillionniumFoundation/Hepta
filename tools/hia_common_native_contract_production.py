"""Verify the actual COMMON producer with the complete retained custody reader.

The old production reader remains byte identical. Its complete functions run
in a private namespace with this producer's exact Git identity, the extra
COMMON selection, and the two observed native outputs. The new contract must
copy the complete reviewed COMMON metadata except for its native source map.
No cold, installed or delivery qualification follows from this provenance.
"""
from __future__ import annotations

import ast
from copy import deepcopy
from pathlib import Path

from tools import hia_typed_native_contract_production as original
from tools import hia_common_operator_native_prepare as preparation
from tools import hia_common_operator_successor as current
from tools.hia_current_native_prepare import _replace_statements

SELF = 'tools/hia_common_native_contract_production.py'
EXECUTED_SOURCE = Path(__file__).read_bytes()
ORIGINAL_PIN = (34473, '01a5411bb14d60c2cf2e108eda9914bbf26dc2b943acc4285c7f91768f6bea0e')
SOURCE_HEAD = '23ac911b82ff4b33bc712de78a99e9882f06514b'
SOURCE_TREE = 'c231bbba62b5cc35646518dfefa5cd3bd7f29383'
SCHEMA = 'hepta.hia.common-native-contract-production.v1'
NATIVE_OUTPUTS = (
    'docs/HIA_SELFHOST_CORE_SUPPORT.json',
    'examples/hia_bootstrap/source_release_cold_admit.hepta',
)
CONTRACT, PLANS, STAGES, CALLS = original.CONTRACT, original.PLANS, original.STAGES, original.CALLS
PUBLIC_FILES, EMPTY = original.PUBLIC_FILES, original.EMPTY
require, pin, canonical = original.require, original.pin, original.canonical
unique, content, relative, blob = original.unique, original.content, original.relative, original.blob
manifest, producer_packet = original.manifest, original.producer_packet
owner_request, validate_owner = original.owner_request, original.validate_owner


def expression(tree, before, after, count=1):
    old, new = ast.parse(before, mode='eval').body, ast.parse(after, mode='eval').body
    wanted, found = ast.dump(old, include_attributes=False), 0

    class Replace(ast.NodeTransformer):
        def visit(self, node):
            nonlocal found
            if ast.dump(node, include_attributes=False) == wanted:
                found += 1
                return deepcopy(new)
            return super().visit(node)

    Replace().visit(tree)
    require(found == count, 'complete production expression occurrence differs')


def validate_common_record(record, source):
    require(source(preparation.SELF) == Path(preparation.__file__).read_bytes()
        == preparation.EXECUTED_SOURCE, 'actual COMMON preparation author differs')
    require(record['schema'] == preparation.SCHEMA and record['profile'] == current.PROFILE
        and set(record['selection_sources']) == set(preparation.SOURCES)
        and record['metadata'] == dict(zip(('bytes', 'sha256'), current.CURRENT_METADATA))
        and record['operator_metadata_predecessor']
            == dict(zip(('bytes', 'sha256'), current.operator.OPERATOR_METADATA))
        and record['retained_receipt'] == dict(zip(('bytes', 'sha256'), current.RETAINED_RECEIPT)),
        'actual complete COMMON preparation selection differs')
    current.metadata_predecessor(source(current.METADATA))
    current.checked_receipt(source(current.RECEIPT_PATH))


def selected_program(raw):
    require(current.pin(raw) == ORIGINAL_PIN, 'complete original producer reader differs')
    nodes = [node for node in ast.parse(raw).body
             if isinstance(node, ast.FunctionDef) and node.name in ('git_source', 'validate')]
    require([node.name for node in nodes] == ['git_source', 'validate'],
            'complete original production function inventory differs')
    initial = ast.Module(body=nodes, type_ignores=[])
    selected = deepcopy(initial)
    statements = (
        ("for label in ('typed_current_source_successor', 'borrowed_u64_successor', "
         "'generation_composite_successor', 'background_bridge_successor'):\n"
         "    snapshot_names.update(prep[label]['selection_sources'])",
         "for label in ('typed_current_source_successor', 'borrowed_u64_successor', "
         "'generation_composite_successor', 'background_bridge_successor', "
         "'common_operator_source_successor'):\n"
         "    snapshot_names.update(prep[label]['selection_sources'])"),
        ("selection_names = {'typed_current_source_successor', 'borrowed_u64_successor', "
         "'generation_composite_successor', 'background_bridge_successor'}",
         "selection_names = {'typed_current_source_successor', 'borrowed_u64_successor', "
         "'generation_composite_successor', 'background_bridge_successor', "
         "'common_operator_source_successor'}"),
        ("extra = {'source_authority', 'parent_source_authority', 'native_additions'} "
         "if label.startswith('typed_') else set()",
         "extra = ({'metadata', 'operator_metadata_predecessor', 'retained_receipt'} "
         "if label == 'common_operator_source_successor' else "
         "({'source_authority', 'parent_source_authority', 'native_additions'} "
         "if label.startswith('typed_') else set()))"),
        ("bridge_preparation.validate_record(prep['background_bridge_successor'], source)",
         "bridge_preparation.validate_record(prep['background_bridge_successor'], source)\n"
         "_validate_common_record(prep['common_operator_source_successor'], source)"),
        ("restored['source_identity']['files'] = old['source_identity']['files']",
         "metadata = unique(source('docs/HIA_NATIVE_SELFHOST_METADATA.json'))\n"
         "restored['source_identity']['files'] = metadata['source_identity']['files']"),
    )
    expressions = (
        ("obs['schema'] == 'hepta.hia.typed-current-publication-observation.v1'",
         "obs['schema'] == 'hepta.hia.common-operator-publication-observation.v1'"),
        ('restored == old', 'restored == metadata'),
        ('len(changed) == 24', 'changed == list(NATIVE_OUTPUTS)'),
    )
    for before, after in statements:
        _replace_statements(selected, ast.parse(before).body, ast.parse(after).body, 1)
    for before, after in expressions:
        expression(selected, before, after)
    restored = deepcopy(selected)
    for before, after in reversed(expressions):
        expression(restored, after, before)
    for before, after in reversed(statements):
        _replace_statements(restored, ast.parse(after).body, ast.parse(before).body, 1)
    require(ast.dump(restored, include_attributes=False) == ast.dump(initial, include_attributes=False),
            'complete original production reader inverse differs')
    return selected


def functions():
    raw = Path(original.__file__).read_bytes()
    scope = dict(vars(original), SOURCE_HEAD=SOURCE_HEAD, SOURCE_TREE=SOURCE_TREE,
        SCHEMA=SCHEMA, NATIVE_OUTPUTS=NATIVE_OUTPUTS, _validate_common_record=validate_common_record)
    exec(compile(ast.fix_missing_locations(selected_program(raw)),
                 '<common-complete-production-reader>', 'exec'), scope)
    require(Path(original.__file__).read_bytes() == raw,
            'complete original production reader changed during selection')
    return scope


def git_source(objects, name):
    return functions()['git_source'](objects, name)


def validate(value, read, before_read, pending_profile):
    raw = Path(original.__file__).read_bytes()
    result = functions()['validate'](value, read, before_read, pending_profile)
    require(Path(original.__file__).read_bytes() == raw,
            'complete original production reader changed during validation')
    return result
