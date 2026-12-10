"""Observe the explicit 1924-source typed preparation with original custody.

The complete Git/descriptor capture and preparation product observer remain
the original implementations in private scopes. Only the additive authority,
actual typed selection field, and exact Worker record successor are selected.
These source-only observations grant no cold, release or installation status.
"""
from __future__ import annotations

import argparse
import ast
from copy import deepcopy
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ''):
    sys.path.insert(0, str(ROOT))
from tools import hia_current_source_derivation as previous
from tools import qualify_hia_current_source_derivation as history
from tools import hia_typed_current_native_prepare as preparation
from tools import hia_typed_current_source_profile as typed
from tools import hia_background_bridge_source_derivation as bridge_derivation

SELF = 'tools/hia_typed_current_source_derivation.py'
PROFILE = typed.PROFILE
RELATION = 'tests/fixtures/hia_typed_current_source_derivation_v1.json'
RELATION_PIN = {'bytes': 14079, 'sha256': 'd3f6f8e82789654d6c0900d2ea74ac775d2d6bd6ed8b136b38a1eb2ea8b55ff5'}
PREVIOUS_PIN = (8179, '0b949cfe8ad3194e1ac69cb443e407c7eab3559cacfc21f977ac8bcb07b16827')
BRIDGE_DERIVATION_PIN = (4181, 'a180f4b50bb9cc10e5abbb048decf5cfe2b73fa652c287c42a6f812e94062b85')
BRIDGE_GENERATION_PIN = (14011, '1d91aec29c244119b54f8a271ec8e4be467573de5c8415f47ab44c148708fbc0')
WORKER_PATHS = history.WORKER_PATHS
SUPPORT = (SELF, RELATION, 'tests/test_hia_typed_current_source_derivation.py')
EXECUTED_SOURCE = Path(__file__).read_bytes()
require, pin, service = typed.require, typed.pin, typed.current.service


def load_relation():
    require((ROOT / SELF).read_bytes() == EXECUTED_SOURCE,
            'typed derivation source differs from its executing observer')
    raw = (ROOT / RELATION).read_bytes()
    require(history.pin(raw) == RELATION_PIN, 'complete typed Worker source relation differs')
    value = json.loads(raw)
    require(history.canonical(value) == raw
            and set(value) == {'schema', 'scope', 'native_source_profile',
                'parent_source_count', 'source_count', 'parent_authority',
                'source_authority', 'native_additions', 'worker_protocol',
                'worker_records', 'original_worker_author', 'sdist_support_added',
                'native_execution_claimed', 'whole_cold_qualified',
                'whole_native_delivery_qualified'}
            and value['schema'] == 'hepta.hia.typed-current-source-derivation.v1'
            and value['scope'] == 'complete-git-checkout-ci-observers'
            and value['native_source_profile'] == PROFILE
            and value['parent_source_count'] == 1912 and value['source_count'] == 1924
            and value['parent_authority'] == dict(zip(('bytes', 'sha256'), typed.PARENT_AUTHORITY_PIN))
            and value['source_authority'] == dict(zip(('bytes', 'sha256'), typed.AUTHORITY_PIN))
            and value['native_additions'] == list(typed.ADDITIONS)
            and value['worker_protocol'] == '02'
            and all(value[name] is False for name in ('sdist_support_added',
                'native_execution_claimed', 'whole_cold_qualified',
                'whole_native_delivery_qualified')),
            'typed derivation changed its explicit source-only scope')
    before = history.load_profile()['worker_records']
    require(set(value['worker_records']) == set(WORKER_PATHS),
            'typed Worker record relation role domain differs')
    for role, name in WORKER_PATHS.items():
        row = value['worker_records'][role]
        require(row['path'] == name and row['before'] == before[role]['after'],
                'complete current 1912 Worker record endpoint differs: ' + role)
    return value


def worker_predecessor(role, raw, *, relation=None):
    require(role in WORKER_PATHS, 'registered typed Worker record role required')
    relation = load_relation() if relation is None else relation
    row = relation['worker_records'][role]
    old = history.predecessor(raw, row)
    # The original relation still authenticates the complete 1912 endpoint.
    history.worker_predecessor(role, old)
    if role == 'record':
        before, after = json.loads(old), json.loads(raw)
        restored = deepcopy(after)
        for field in ('table_bytes', 'table_sha256', 'source_sha256'):
            restored[field] = before[field]
        for domain, expected in ((restored['sources']['native_source_authority']['paths'], 1924),
                                 (restored['sources']['runtime_files'], 1734)):
            require(type(domain) is list and domain == sorted(set(domain))
                    and len(domain) == expected and set(typed.ADDITIONS) <= set(domain),
                    'typed Worker record source domain differs')
            for name in typed.ADDITIONS:
                domain.remove(name)
        require(restored == before, 'typed Worker record changed another original field')
        for field, name, endpoint in (('table_bytes', 'table', 'bytes'),
                                      ('table_sha256', 'table', 'sha256'),
                                      ('source_sha256', 'policy', 'sha256')):
            require(after[field] == relation['worker_records'][name]['after'][endpoint],
                    'typed Worker record differs from its complete native source endpoint')
    return old


def worker_current(role, raw, *, relation=None):
    relation = load_relation() if relation is None else relation
    row = relation['worker_records'][role]
    if history.pin(raw) == row['after']:
        worker_predecessor(role, raw, relation=relation)
        return raw
    result = history.splices.project(raw, row, reverse=False)
    require(worker_predecessor(role, result, relation=relation) == raw,
            'complete typed Worker record forward replay differs')
    return result


def selected_authority_paths(raw, profile):
    require(profile == PROFILE, 'typed capture requires its explicit authority selection')
    parent = typed.inverse_authority(raw)
    paths = previous.selected_authority_paths(parent, previous.PROFILE)
    selected = json.loads(raw)['paths']
    require(selected == sorted([*paths, *typed.ADDITIONS]) and len(selected) == 1924,
            'complete typed capture source domain differs')
    return selected


def capture_function():
    return service.retained_function(previous, 'capture_function', PREVIOUS_PIN,
        {'PROFILE': PROFILE, 'selected_authority_paths': selected_authority_paths})()


def capture(source, expected_head, expected_tree, output, *, authority_profile):
    require(authority_profile == PROFILE, 'typed capture requires its explicit authority selection')
    return capture_function()(source, expected_head, expected_tree, output,
                              authority_profile=authority_profile)


def preparation_validator():
    """Recover every original preparation guard by a complete AST inverse."""
    raw = Path(previous.__file__).read_bytes()
    require(pin(raw) == PREVIOUS_PIN, 'complete retained current derivation observer differs')
    functions = [node for node in ast.parse(raw).body
                 if isinstance(node, ast.FunctionDef) and node.name == 'validate_preparation_selection']
    require(len(functions) == 1, 'original preparation validator inventory differs')
    original = ast.Module(body=functions, type_ignores=[])
    selected = service.replace_constants(original, ((1912, 1924, 1),))
    selected = previous._statement_successor(selected,
        'preparation.unchanged(Path(source), report["current_native_source_successor"])',
        '_typed_preparation.unchanged(Path(source), report["typed_current_source_successor"])')
    namespace = dict(vars(previous))
    namespace.update(current=typed, _typed_preparation=preparation)
    exec(compile(ast.fix_missing_locations(selected), '<typed-preparation-validator>', 'exec'), namespace)
    return namespace['validate_preparation_selection']


def generation_preparation_validator():
    """Keep the actual e46 generation selector and its whole original body."""
    controls, generation = bridge_derivation.controls, bridge_derivation.generation
    require(pin(Path(controls.__file__).read_bytes()) == BRIDGE_GENERATION_PIN,
            'complete current bridge generation selector differs')
    read = lambda name: (ROOT / name).read_bytes()
    original = controls.retained_function(generation, 'validate_preparation_selection', read)
    raw = controls.source_predecessor(generation.SELF, read(generation.SELF))
    nodes = [node for node in ast.parse(raw).body if isinstance(node, ast.FunctionDef)
             and node.name == 'validate_preparation_selection']
    require(len(nodes) == 1, 'complete retained generation validator inventory differs')
    selected = previous._statement_successor(ast.Module(body=nodes, type_ignores=[]),
        'original = current.current.service.retained_function(current, "validate_preparation_selection", CURRENT_CAPTURE_PIN)',
        'original = _typed_base_validator')
    scope = dict(original.__globals__, _typed_base_validator=preparation_validator())
    exec(compile(ast.fix_missing_locations(selected), '<typed-retained-generation-validator>', 'exec'), scope)
    return scope['validate_preparation_selection']


def bridge_preparation_validator():
    """Select only the 1924 base callback in the complete current bridge gate."""
    raw = Path(bridge_derivation.__file__).read_bytes()
    require(pin(raw) == BRIDGE_DERIVATION_PIN,
            'complete current bridge preparation observer differs')
    nodes = [node for node in ast.parse(raw).body if isinstance(node, ast.FunctionDef)
             and node.name == 'validate_preparation_selection']
    require(len(nodes) == 1, 'complete current bridge validator inventory differs')
    selected = previous._statement_successor(ast.Module(body=nodes, type_ignores=[]),
        'original = controls.retained_function(generation, "validate_preparation_selection", lambda name: (source / name).read_bytes())',
        'original = _typed_generation_validator()')
    scope = dict(vars(bridge_derivation), _typed_generation_validator=generation_preparation_validator)
    exec(compile(ast.fix_missing_locations(selected), '<typed-current-bridge-validator>', 'exec'), scope)
    return scope['validate_preparation_selection']


def validate_preparation_selection(report, source):
    return bridge_preparation_validator()(report, source)


def product_scope(namespace=None):
    products = previous.previous_products
    require(pin(Path(previous.__file__).read_bytes()) == PREVIOUS_PIN,
            'complete retained current derivation observer differs')
    require(pin(Path(products.__file__).read_bytes()) == previous.PRODUCTS_PIN,
            'complete retained service product observer differs')
    raw = Path(products.prior.__file__).read_bytes()
    require(pin(raw) == service.PRIOR_PRODUCTS_PIN,
            'complete retained original preparation observer differs')
    selected = service.replace_constants(ast.parse(raw), (
        (115086, typed.AUTHORITY_PIN[0], 1),
        (service.PRIOR_AUTHORITY_PIN[1], typed.AUTHORITY_PIN[1], 1),
        ('inline-read-guarded-word-c2-1910', PROFILE, 1),
        (1910, 1924, 3),
    ))
    selected = products._record_scope(selected)
    selected = previous._statement_successor(selected,
        'require(preparation_report.get("schema") == "hepta.hia.current-native-source-preparation.v1" '
        'and preparation_report.get("source_count") == 1924 '
        'and preparation_report.get("frontend_vm_profile") == "inline-read-guarded-word-c2-v1", '
        '"complete preparation profile differs")',
        '_typed_preparation_selection(preparation_report, source)')
    relation = load_relation()
    records = relation['worker_records']
    endpoints = lambda side: {role: (row[side]['bytes'], row[side]['sha256'])
                              for role, row in records.items()}
    def record_current(raw):
        return worker_current('record', raw, relation=relation)
    capture_record = service.retained_function(products, '_capture_record', previous.PRODUCTS_PIN,
        {'CURRENT': endpoints('after'), 'PREVIOUS': endpoints('before'),
         'record_current': record_current})
    namespace = {} if namespace is None else namespace
    namespace.update(__name__='tools._typed_current_preparation_products',
        __file__=products.prior.__file__, __package__='tools',
        _SERVICE_RECORD=products.DEVELOPMENT_RECORD,
        _service_record_capture=capture_record, _service_record_verify=products._verify_record,
        _typed_preparation_selection=validate_preparation_selection)
    exec(compile(ast.fix_missing_locations(selected), '<typed-current-preparation-products>', 'exec'), namespace)
    return namespace


def capture_products(source, preparation_path, source_input, expected_head, output):
    return product_scope()['capture'](source, preparation_path, source_input, expected_head, output)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    inputs = commands.add_parser('capture-inputs')
    products = commands.add_parser('capture-products')
    for command in (inputs, products):
        command.add_argument('--source', type=Path, required=True)
        command.add_argument('--expected-head', required=True)
        command.add_argument('--output', type=Path, required=True)
        command.add_argument('--authority-profile', choices=(PROFILE,), required=True)
    inputs.add_argument('--expected-tree', required=True)
    products.add_argument('--preparation', type=Path, required=True)
    products.add_argument('--source-input', type=Path, required=True)
    args = parser.parse_args()
    if args.command == 'capture-inputs':
        capture(args.source, args.expected_head, args.expected_tree, args.output,
                authority_profile=args.authority_profile)
    else:
        print(json.dumps(capture_products(args.source, args.preparation, args.source_input,
                                          args.expected_head, args.output), sort_keys=True))


if __name__ == '__main__':
    main()
