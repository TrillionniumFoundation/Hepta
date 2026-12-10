"""Capture the explicit public/typed source domain with original descriptor custody.

The complete original Git observer, preparation-product observer, generation
and bridge gates remain intact in private scopes. New physical selections and
full Worker source relations have their own names and exact source bindings.
"""
from __future__ import annotations
import ast
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ''):
    sys.path.insert(0, str(ROOT))
from tools import hia_typed_current_source_derivation as previous
from tools import hia_public_typed_source_profile as current
from tools import hia_public_typed_native_prepare as preparation
from tools import hia_public_typed_source_history as history

SELF = 'tools/hia_public_typed_source_derivation.py'
EXECUTED_SOURCE = Path(__file__).read_bytes()
PREVIOUS_PIN = (14366, 'a9926869b36808810f2c10bd75e164735a9e04359794c8635ce555a4feaf21e8')
PROFILE = current.PROFILE
require, pin, service = current.require, current.pin, current.SERVICE


def checked_previous():
    current.checked_previous()
    require(pin(Path(previous.__file__).read_bytes()) == PREVIOUS_PIN,
            'complete original typed source/product observer differs')
    require((ROOT / SELF).read_bytes() == EXECUTED_SOURCE,
            'public/typed source observer differs from executing bytes')


def function_program(name, replacements=()):
    checked_previous()
    raw = Path(previous.__file__).read_bytes()
    nodes = [node for node in ast.parse(raw).body
             if isinstance(node, ast.FunctionDef) and node.name == name]
    require(len(nodes) == 1, 'complete retained typed function inventory differs: ' + name)
    return service.replace_constants(ast.Module(body=nodes, type_ignores=[]), replacements)


def selected_authority_paths(raw, profile):
    require(profile == PROFILE, 'public/typed capture requires its explicit source selection')
    parent = current.inverse_authority(raw)
    paths = previous.selected_authority_paths(parent, previous.PROFILE)
    import json
    selected = json.loads(raw)['paths']
    require(selected == sorted([*paths, *current.ADDITIONS])
            and len(selected) == current.SOURCE_COUNT,
            'complete public/typed capture source domain differs')
    return selected


def capture_function():
    checked_previous()
    return service.retained_function(previous.previous, 'capture_function', previous.PREVIOUS_PIN,
        {'PROFILE': PROFILE, 'selected_authority_paths': selected_authority_paths})()


def capture(source, expected_head, expected_tree, output, *, authority_profile):
    checked_previous()
    require(authority_profile == PROFILE, 'public/typed capture requires its explicit authority')
    return capture_function()(source, expected_head, expected_tree, output,
                              authority_profile=authority_profile)


def preparation_validator():
    old = '_typed_preparation.unchanged(Path(source), report["typed_current_source_successor"])'
    new = '_typed_preparation.unchanged_typed(Path(source), report["' + preparation.TYPED_RECORD + '"])'
    tree = function_program('preparation_validator', ((1924, current.SOURCE_COUNT, 1), (old, new, 1)))
    scope = dict(vars(previous), typed=current, preparation=preparation)
    exec(compile(ast.fix_missing_locations(tree), '<public-typed-complete-base-validator>', 'exec'), scope)
    return scope['preparation_validator']()


def generation_preparation_validator():
    checked_previous()
    return service.retained_function(previous, 'generation_preparation_validator', PREVIOUS_PIN,
        {'preparation_validator': preparation_validator})()


def bridge_preparation_validator():
    checked_previous()
    return service.retained_function(previous, 'bridge_preparation_validator', PREVIOUS_PIN,
        {'generation_preparation_validator': generation_preparation_validator})()


def validate_preparation_selection(report, source):
    checked_previous()
    require(bridge_preparation_validator()(report, source) is True,
            'complete original generation/bridge source checks failed')
    require(preparation.COMMON_RECORD in report,
            'actual public/typed COMMON preparation selection is missing')
    preparation.unchanged(source, report[preparation.COMMON_RECORD])
    return True


def product_scope(namespace=None):
    """Select exact new endpoints in the complete unchanged product observer."""
    checked_previous()
    selected_history = history.load_relation()
    records = {role: selected_history['relations'][name]
               for role, name in history.WORKER_PATHS.items()}
    view = {'worker_records': records}

    def load_records():
        return view

    def current_worker(role, raw, *, relation):
        require(relation is view, 'product observer selected another complete Worker relation')
        return history.worker_current(role, raw, relation=selected_history)

    before = (
        'require(preparation_report.get("schema") == "hepta.hia.current-native-source-preparation.v1" '
        'and preparation_report.get("source_count") == 1924 '
        'and preparation_report.get("frontend_vm_profile") == "inline-read-guarded-word-c2-v1", '
        '"complete preparation profile differs")')
    after = before.replace('== 1924 ', '== ' + str(current.SOURCE_COUNT) + ' ')
    tree = function_program('product_scope',
                            ((1924, current.SOURCE_COUNT, 1), (before, after, 1)))
    scope = dict(vars(previous), typed=current, PROFILE=PROFILE,
        load_relation=load_records, worker_current=current_worker,
        validate_preparation_selection=validate_preparation_selection)
    exec(compile(ast.fix_missing_locations(tree), '<public-typed-complete-product-observer>', 'exec'), scope)
    return scope['product_scope'](namespace)


def capture_products(source, preparation_path, source_input, expected_head, output):
    return product_scope()['capture'](source, preparation_path, source_input, expected_head, output)


def main():
    checked_previous()
    return service.retained_function(previous, 'main', PREVIOUS_PIN,
        {'PROFILE': PROFILE, 'capture': capture, 'capture_products': capture_products})()


if __name__ == '__main__':
    main()
