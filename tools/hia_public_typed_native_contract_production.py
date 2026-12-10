"""Validate one observed public/typed native producer without transferring qualification.

The complete CP and COMMON production readers stay immutable. Their Git,
descriptor, native-input, owner, deadline and terminal-output checks execute in
a private namespace. Only the explicit closed source domain and its two named
selection records differ. Fixed source identities are filled from the actual
pending commit after native production; an unbound template always refuses.
"""
from __future__ import annotations

import ast
from copy import deepcopy
from pathlib import Path
import re
from types import SimpleNamespace

from tools import hia_worker_compat_native_contract_production as original
from tools import hia_public_typed_source_profile as current
from tools import hia_public_typed_native_prepare as preparation
from tools.hia_current_native_prepare import _replace_statements

SELF = 'tools/hia_public_typed_native_contract_production.py'
EXECUTED_SOURCE = Path(__file__).read_bytes()
ORIGINAL_PIN = (2916, '9df61ce8dbb57a2a85845cbdc6e24a4800bdd2b86fce840f4e969eb7b8a73b61')
SOURCE_HEAD = 'cc7edff0f9a79455a87b25fd57d2c0da7e65cc88'
SOURCE_TREE = '1db55b4097d0d355ec32aa6c39292780bc70b438'
NATIVE_OUTPUTS = ('docs/HIA_SELFHOST_CORE_SUPPORT.json',)
SCHEMA = 'hepta.hia.public-typed-native-contract-production.v1'
OBSERVATION_SCHEMA = 'hepta.hia.public-typed-publication-observation.v1'
CONTRACT, PLANS, STAGES, CALLS = original.CONTRACT, original.PLANS, original.STAGES, original.CALLS
PUBLIC_FILES, EMPTY = original.PUBLIC_FILES, original.EMPTY
require, pin, canonical = original.require, original.pin, original.canonical
unique, content, relative, blob = original.unique, original.content, original.relative, original.blob
owner_request, validate_owner = original.owner_request, original.validate_owner
service = current.SERVICE
common = original.original
core = common.original


def checked_previous():
    current.checked_previous()
    require(Path(__file__).read_bytes() == EXECUTED_SOURCE,
            'public/typed production reader differs from its executing bytes')
    require(current.pin(Path(original.__file__).read_bytes()) == ORIGINAL_PIN
            and Path(original.__file__).read_bytes() == original.EXECUTED_SOURCE,
            'complete CP production reader differs')
    original.selected_program(Path(common.__file__).read_bytes())


def bound_source():
    checked_previous()
    require(type(SOURCE_HEAD) is str and re.fullmatch('[0-9a-f]{40}', SOURCE_HEAD)
            and type(SOURCE_TREE) is str and re.fullmatch('[0-9a-f]{40}', SOURCE_TREE)
            and NATIVE_OUTPUTS in ((CONTRACT,), tuple(sorted((
                CONTRACT, 'examples/hia_bootstrap/source_release_cold_admit.hepta')))),
            'public/typed native production is not bound to an observed source and output domain')


def validate_common_record(record, source):
    checked_previous()
    selected = SimpleNamespace(**dict(vars(current), PROFILE=current.OPERATOR_PROFILE))
    check = service.retained_function(common, 'validate_common_record',
        original.ORIGINAL_PIN, {'preparation': preparation, 'current': selected})
    check(record, source)


def validate_public_typed_record(record, source, read, after):
    checked_previous()
    preparation.checked_previous()
    authority, cold = read(current.AUTHORITY), read(current.COLD_FILES)
    parent, old_cold = current.inverse_authority(authority), current.inverse_cold(cold)
    require(source(current.SELF) == current.EXECUTED_SOURCE
            and source(preparation.SELF) == preparation.EXECUTED_SOURCE,
            'actual public/typed selector differs from the complete executing source')
    require(record['schema'] == preparation.TYPED_SCHEMA
            and record['profile'] == current.PROFILE
            and record['source_count'] == current.SOURCE_COUNT
            and record['source_authority'] == pin(authority)
            and record['cold_catalog'] == pin(cold)
            and record['retained_1924_authority'] == pin(parent)
            and record['retained_1923_cold_catalog'] == pin(old_cold)
            and record['historical_capture_rewritten'] is False
            and set(record['selection_sources']) == set(preparation.TYPED_SOURCES)
            and set(record['native_additions']) == set(current.ADDITIONS)
            and record['native_additions'] == {name: after[name] for name in current.ADDITIONS},
            'actual public/typed preparation selected another complete native domain')
    for name in current.ADDITIONS:
        require(pin(source(name)) == after[name],
                'actual added source bytes differ from their native producer capture: ' + name)


def selected_program(raw):
    require(current.pin(raw) == ORIGINAL_PIN and raw == original.EXECUTED_SOURCE,
            'complete CP production reader differs')
    baseline = original.selected_program(Path(common.__file__).read_bytes())
    selected = deepcopy(baseline)
    statements = (
        (
            "extra = ({'metadata', 'operator_metadata_predecessor', 'retained_receipt'} "
            "if label == 'common_operator_source_successor' else "
            "({'source_authority', 'parent_source_authority', 'native_additions'} "
            "if label.startswith('typed_') else set()))",
            "extra = ({'metadata', 'operator_metadata_predecessor', 'retained_receipt'} "
            "if label == 'common_operator_source_successor' else "
            "({'source_count', 'source_authority', 'cold_catalog', 'retained_1924_authority', "
            "'retained_1923_cold_catalog', 'native_additions', 'historical_capture_rewritten'} "
            "if label == _TYPED_RECORD else set()))",
        ),
        (
            "require(typed['schema'] == 'hepta.hia.typed-current-native-source-selection.v1' "
            "and typed['profile'] == 'typed-current-worker-source-1924-v1' "
            "and typed['source_authority'] == pin(read(pending.AUTHORITY)) "
            "and typed['parent_source_authority'] == dict(zip(('bytes', 'sha256'), "
            "typed_preparation.typed.PARENT_AUTHORITY_PIN)) "
            "and set(typed['selection_sources']) == set(typed_preparation.SOURCES) "
            "and set(typed['native_additions']) == set(pending.NATIVE_ADDITIONS) "
            "and typed['native_additions'] == {name: after[name] for name in pending.NATIVE_ADDITIONS}, "
            "'actual typed preparation selected another native addition domain')",
            "_validate_public_typed_record(typed, source, read, after)",
        ),
    )
    for before, after in statements:
        _replace_statements(selected, ast.parse(before).body, ast.parse(after).body, 1)
    constants = (
        (1924, current.SOURCE_COUNT, 6),
        (1923, current.SOURCE_COUNT - 1, 2),
        ('typed_current_source_successor', preparation.TYPED_RECORD, 3),
        ('common_operator_source_successor', preparation.COMMON_RECORD, 4),
        ('typed-current-worker-source-1924-v1', current.PROFILE, 1),
        ('hepta.hia.common-operator-publication-observation.v1', OBSERVATION_SCHEMA, 1),
    )
    selected = service.replace_constants(selected, constants)
    restored = service.replace_constants(selected, tuple((new, old, count)
        for old, new, count in reversed(constants)))
    for before, after in reversed(statements):
        _replace_statements(restored, ast.parse(after).body, ast.parse(before).body, 1)
    require(ast.dump(restored, include_attributes=False) == ast.dump(baseline, include_attributes=False),
            'complete CP production function inverse differs')
    return selected


def helper_program(name):
    checked_previous()
    raw = Path(core.__file__).read_bytes()
    require(current.pin(raw) == common.ORIGINAL_PIN and raw == core.EXECUTED_SOURCE,
            'complete original native production helpers differ')
    nodes = [node for node in ast.parse(raw).body
             if isinstance(node, ast.FunctionDef) and node.name == name]
    require(len(nodes) == 1 and name in ('manifest', 'producer_packet'),
            'complete native production helper inventory differs')
    return service.replace_constants(ast.Module(body=nodes, type_ignores=[]),
        ((1924, current.SOURCE_COUNT, 2 if name == 'manifest' else 3),))


def helper(name):
    scope = dict(vars(core))
    exec(compile(ast.fix_missing_locations(helper_program(name)),
                 '<public-typed-complete-production-helper>', 'exec'), scope)
    return scope[name]


def manifest(raw):
    return helper('manifest')(raw)


def producer_packet(raw, metadata, before, after):
    return helper('producer_packet')(raw, metadata, before, after)


def functions():
    bound_source()
    raw = Path(original.__file__).read_bytes()
    scope = original.functions()
    require((scope['SOURCE_HEAD'], scope['SOURCE_TREE'], scope['SCHEMA'], scope['NATIVE_OUTPUTS'])
            == (original.SOURCE_HEAD, original.SOURCE_TREE, original.SCHEMA, original.NATIVE_OUTPUTS),
            'complete CP production namespace differs')
    scope.update(SOURCE_HEAD=SOURCE_HEAD, SOURCE_TREE=SOURCE_TREE, SCHEMA=SCHEMA,
        NATIVE_OUTPUTS=NATIVE_OUTPUTS, manifest=manifest, producer_packet=producer_packet,
        _TYPED_RECORD=preparation.TYPED_RECORD, _validate_common_record=validate_common_record,
        _validate_public_typed_record=validate_public_typed_record)
    exec(compile(ast.fix_missing_locations(selected_program(raw)),
                 '<public-typed-complete-production-reader>', 'exec'), scope)
    require(Path(original.__file__).read_bytes() == raw,
            'CP production reader changed during selection')
    return scope


def git_source(objects, name):
    return functions()['git_source'](objects, name)


def validate(value, read, before_read, pending_profile):
    raw = Path(original.__file__).read_bytes()
    result = functions()['validate'](value, read, before_read, pending_profile)
    require(Path(original.__file__).read_bytes() == raw,
            'CP production reader changed during validation')
    return result
