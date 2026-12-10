"""Run every original derivation control through an explicit generation view.

The original PhysicalInputs owner, 162 identities, nested observations, complete
fixture readback and 240-second child deadline are retained. Two complete
catalog predecessors supplement the original fourteen graph inverses.
"""
from __future__ import annotations

import argparse
import ast
from copy import deepcopy
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ''):
    sys.path.insert(0, str(ROOT))
from tools import qualify_hia_current_source_derivation as previous
from tools import hia_generation_source_derivation as selection
from tools import hia_generation_composite_prepare as binding
from tools import hia_generation_composite_successor as composite

SELF = 'tools/qualify_hia_generation_source_derivation.py'
EXECUTED_SOURCE = Path(__file__).read_bytes()
CATALOGS = ('docs/HIA_GENERATION_IDENTITY_COMPONENT_CATALOG.json',
            'examples/hia_bootstrap/generation_component_identity_catalog.hepta')
require = previous.require


def selected_function(raw, name):
    require(type(raw) is bytes and selection.current.pin(raw) == selection.OLD_QUALIFIER_PIN,
            'complete original current derivation qualifier differs')
    require(name in ('current_inputs', 'qualify'), 'unknown generation qualifier function')
    nodes = [node for node in ast.parse(raw).body
             if isinstance(node, ast.FunctionDef) and node.name == name]
    require(len(nodes) == 1, 'complete original qualifier function inventory differs')
    original = ast.Module(body=nodes, type_ignores=[])
    selected = deepcopy(original)
    if name == 'current_inputs':
        edits = (
            ('from tools import hia_background_error_status as background',
             'from tools import hia_generation_composite_prepare as background'),
            ('native = background.prepare(root)',
             'native = background.prepare(root)\n'
             'replacements.update(_generation_catalog_predecessors(capture))'),
        )
    else:
        edits = (('capture = PhysicalInputs(source)',
                  'capture = PhysicalInputs(source)\n_generation_source_selection(capture)'),)
    parsed = [(ast.parse(before).body, ast.parse(after).body) for before, after in edits]
    for before, after in parsed:
        binding.replace(selected, before, after)
    restored = deepcopy(selected)
    for before, after in reversed(parsed):
        binding.replace(restored, after, before)
    require(binding.dump(restored) == binding.dump(original),
            'complete original derivation qualifier AST inverse differs')
    return selected


def capture_selection(capture):
    require(capture.read(SELF) == EXECUTED_SOURCE,
            'generation derivation qualifier imported another physical source')
    profile = selection.load_profile(capture.root, read=capture.read)
    capture.verify()
    return profile


def catalog_predecessors(capture):
    old = composite.predecessors(capture.read)
    require(set(old) == set(selection.CURRENT_PRODUCTS),
            'complete four-source generation predecessor domain differs')
    return {name: old[name] for name in CATALOGS}


def current_inputs(capture):
    profile = capture_selection(capture)
    raw = capture.read('tools/qualify_hia_current_source_derivation.py')
    selected = selected_function(raw, 'current_inputs')

    def workflow_predecessor(physical, *, profile):
        current = selection.workflow_predecessor(physical, profile=generation_profile)
        return previous.workflow_predecessor(current, profile=profile)

    generation_profile = deepcopy(profile)
    scope = dict(vars(previous))
    scope.update(workflow_predecessor=workflow_predecessor,
                 _generation_catalog_predecessors=catalog_predecessors)
    exec(compile(ast.fix_missing_locations(selected),
                 '<generation-current-derivation-inputs>', 'exec'), scope)
    try:
        replacements, record = scope['current_inputs'](capture)
        require(set(CATALOGS) <= set(replacements), 'complete catalog predecessors were omitted')
        record = dict(record, generation_composite_source_successor={
            'profile': selection.pin(capture.read(selection.PROFILE)),
            'actual_product_sources': {name: selection.pin(capture.read(name))
                                       for name in selection.CURRENT_PRODUCTS},
            'complete_original_function_inverse_verified': True,
            'catalog_predecessors': {name: selection.pin(replacements[name]) for name in CATALOGS},
            'physical_capture_rewritten': False, 'native_execution_claimed': False,
            'whole_native_delivery_qualified': False})
        return replacements, record
    finally:
        require(selection.load_profile(capture.root, read=capture.read) == profile,
                'generation derivation relation changed during current input selection')
        capture.verify()


def qualify(source, output):
    raw = (Path(source) / 'tools/qualify_hia_current_source_derivation.py').read_bytes()
    selected = selected_function(raw, 'qualify')
    scope = dict(vars(previous))
    scope.update(current_inputs=current_inputs, _generation_source_selection=capture_selection)
    exec(compile(ast.fix_missing_locations(selected),
                 '<generation-current-derivation-qualification>', 'exec'), scope)
    return scope['qualify'](source, output)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    qualify(args.source, args.output)


if __name__ == '__main__':
    from tools.hia_background_bridge_generation_derivation import qualifier_main
    qualifier_main()
