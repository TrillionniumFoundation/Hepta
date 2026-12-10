"""Run the complete typed/bridge producer with explicit COMMON/operator input.

Every original phase, native contract call, recapture and deadline is retained.
The old receipt source and its typed/generation/bridge readers are unchanged.
A separate selection records every new author as its actual current physical
file. Neither retained author pins nor historical records are changed.
"""
from __future__ import annotations

import ast
from copy import deepcopy
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ''):
    sys.path.insert(0, str(ROOT))
from tools import hia_typed_current_native_prepare as previous
from tools import hia_common_operator_successor as current

SELF = 'tools/hia_common_operator_native_prepare.py'
EXECUTED_SOURCE = Path(__file__).read_bytes()
PREVIOUS_PIN = (5421, 'ee7bf9272820c2763ed9ffc02dfa4a596fcd9236c2e3a16fd28ff308be25f5c1')
SCHEMA = 'hepta.hia.common-operator-preparation-selection.v1'
PROFILE = current.PROFILE
SOURCES = (SELF, *current.SOURCES,
    'tools/generate_hia_common_source_phase_plans.py',
    'tools/generate_hia_cold_source_phase_plans.py',
    'tests/test_hia_common_operator_successor.py',
    'tests/hia_common_operator_predecessor_controls.py',
    'tools/generate_hia_elf_linker.py',
    'tools/generate_hia_core_json_frontend.py',
    'tools/generate_hia_core_json_cli.py',
    'tools/generate_hia_agent_stdio.py',
    'tools/build_hia_core_json_cli.py', 'tools/compile_hia_core_json.py',
    'hepta/hia_core_json_frontend_native.py',
    'tests/test_hia_elf_linker.py', 'tests/test_hia_core_json_frontend_native.py',
    'tests/test_hia_core_json_cli.py', 'tests/test_hia_agent_stdio.py',
    'tests/test_hia_workspace_release_member.py', 'tests/test_hia_source_filter_member.py')
require, pin, service = current.require, current.pin, current.SERVICE
bridge = previous.bridge


capture_typed, unchanged_typed = previous.capture_selection, previous.unchanged
capture_generation = bridge.capture_retained_generation
unchanged_generation = bridge.unchanged_retained_generation
capture_bridge, unchanged_bridge = bridge.capture_selection, bridge.unchanged


def capture_selection(source):
    require(Path(source).resolve(strict=True) == ROOT,
            'COMMON/operator preparation selected another source checkout')
    with current.custody(source, sources=SOURCES) as captured:
        require(captured[SELF][0] == EXECUTED_SOURCE,
                'COMMON/operator preparation differs from its executing source')
        current._checked_authors(captured)
        return {'schema': SCHEMA, 'profile': PROFILE,
            'selection_sources': {name: row[1] for name, row in captured.items()},
            'metadata': dict(zip(('bytes', 'sha256'), current.CURRENT_METADATA)),
            'operator_metadata_predecessor': dict(zip(('bytes', 'sha256'), current.operator.OPERATOR_METADATA)),
            'retained_receipt': dict(zip(('bytes', 'sha256'), current.RETAINED_RECEIPT)),
            'native_execution_claimed': False, 'whole_cold_qualified': False,
            'whole_native_delivery_qualified': False}


def unchanged(source, record):
    require(type(record) is dict and capture_selection(source) == record,
            'COMMON/operator preparation selection changed')


def select_main(raw):
    require(pin(Path(previous.__file__).read_bytes()) == PREVIOUS_PIN,
            'complete typed/bridge preparation selector differs')
    original = previous.select_main(raw)
    selected = deepcopy(original)
    edits = (
        ('args = parser.parse_args()',
         'parser.add_argument("--common-operator-profile", choices=("' + PROFILE + '",), required=True)\n'
         'args = parser.parse_args()', 1),
        ('from tools.hia_typed_current_source_profile import generate',
         'from tools.hia_common_operator_successor import generate', 1),
        ('module("source-qualification-phases", "tools.generate_hia_cold_source_phase_plans", ["--source", str(source)])',
         'module("source-qualification-phases", "tools.generate_hia_common_source_phase_plans", ["--source", str(source)])', 1),
        ('module("u64-data-binding-controls", "tests.hia_background_bridge_predecessor_controls", ["--suite", "borrowed"])',
         'module("u64-data-binding-controls", "tests.hia_common_operator_predecessor_controls", ["--suite", "borrowed"])', 1),
        ('module("u64-c2-construction-check", "tools.hia_borrowed_u64_cold_profile", ["--source", str(source)])',
         'module("u64-c2-construction-check", "tools.hia_common_operator_successor", ["--source", str(source)])', 1),
        ('report["typed_current_source_successor"] = _capture_typed_selection(source)',
         'report["typed_current_source_successor"] = _capture_typed_selection(source)\n'
         'report["common_operator_source_successor"] = _capture_common_selection(source)', 1),
        ('_unchanged_typed_selection(source, report["typed_current_source_successor"])',
         '_unchanged_typed_selection(source, report["typed_current_source_successor"])\n'
         '_unchanged_common_selection(source, report["common_operator_source_successor"])', 2),
    )
    parsed = [(ast.parse(before).body, ast.parse(after).body, count)
              for before, after, count in edits]
    for before, after, count in parsed:
        previous.previous._replace_statements(selected, before, after, count)
    restored = deepcopy(selected)
    for before, after, count in reversed(parsed):
        previous.previous._replace_statements(restored, after, before, count)
    require(previous.dump(restored) == previous.dump(original),
            'complete typed/bridge preparation main inverse differs')
    return selected


def preparation_function():
    original = previous.previous.borrowed.retained
    selected = select_main(Path(original.__file__).read_bytes())
    scope = dict(vars(original))
    scope.update(_capture_u64_selection=previous.previous.borrowed.capture_selection,
        _unchanged_u64_selection=previous.previous.borrowed.selection.unchanged,
        _capture_typed_selection=capture_typed, _unchanged_typed_selection=unchanged_typed,
        _capture_retained_generation_selection=capture_generation,
        _unchanged_retained_generation_selection=unchanged_generation,
        _capture_bridge_selection=capture_bridge, _unchanged_bridge_selection=unchanged_bridge,
        _capture_common_selection=capture_selection, _unchanged_common_selection=unchanged)
    exec(compile(ast.fix_missing_locations(selected),
                 '<common-operator-typed-native-preparation>', 'exec'), scope)
    return scope['main']


def main():
    return preparation_function()()


if __name__ == '__main__':
    main()
