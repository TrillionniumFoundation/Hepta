"""Run the unchanged complete native producer with the explicit bridge ABI.

The generation preparation body, original sixty phases, 180+3 cold declaration,
native contract subprocess, source recapture and all process budgets remain.
Only source relation selection and its named historical data controls change.
"""
from __future__ import annotations

import ast
from copy import deepcopy
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ''):
    sys.path.insert(0, str(ROOT))
from tools import hia_generation_native_prepare as previous
from tools import hia_background_bridge_prepare as binding
from tools import hia_background_bridge_successor as bridge

SELF = 'tools/hia_background_bridge_native_prepare.py'
EXECUTED_SOURCE = Path(__file__).read_bytes()
SCHEMA = 'hepta.hia.background-bridge-native-preparation-selection.v1'
PROFILE = 'background-full-u64-error-length-v1'
SOURCES = (SELF, binding.SELF, bridge.SELF, bridge.PROFILE, bridge.EVIDENCE,
           bridge.OBSERVER, bridge.BUILDER_EVIDENCE, bridge.BUILDER_OBSERVER,
           'tests/hia_background_bridge_predecessor_controls.py',
           'tests/test_hia_background_bridge_successor.py',
           'tests/test_hia_background_bridge_feedback.py', *bridge.AUTHORS,
           *bridge.NATIVE_SOURCES, bridge.CATALOG, bridge.CATALOG_SOURCE,
           *(bridge.BOOT + 'release_stage_' + stage + '.hiastd' for stage in bridge.STAGES))
require = bridge.require


def select_main(raw):
    physical = Path(previous.__file__).read_bytes()
    original_profile = bridge.load_profile(ROOT)
    require(bridge.pin(physical) == original_profile['immutable_predecessors'][previous.SELF],
            'complete generation native preparer differs')
    original = previous.select_main(raw)
    selected = deepcopy(original)
    edits = (
        ('args = parser.parse_args()',
         'parser.add_argument("--background-bridge-profile", choices=("' + PROFILE + '",), required=True)\n'
         'args = parser.parse_args()', 1),
        ('report["generation_composite_successor"] = _capture_generation_selection(source)',
         'report["generation_composite_successor"] = _capture_retained_generation_selection(source)\n'
         'report["background_bridge_successor"] = _capture_bridge_selection(source)', 1),
        ('module("u64-release-bindings", "tools.hia_generation_composite_prepare", ["--root", str(source), "--write"])',
         'module("u64-release-bindings", "tools.hia_background_bridge_prepare", ["--root", str(source), "--write"])', 1),
        ('module("u64-release-bindings-check", "tools.hia_generation_composite_prepare", ["--root", str(source)])',
         'module("u64-release-bindings-check", "tools.hia_background_bridge_prepare", ["--root", str(source)])', 1),
        ('module("u64-data-binding-controls", "tests.hia_generation_predecessor_controls", ["--suite", "borrowed"])',
         'module("u64-data-binding-controls", "tests.hia_background_bridge_predecessor_controls", ["--suite", "borrowed"])', 1),
        ('_unchanged_generation_selection(source, report["generation_composite_successor"])',
         '_unchanged_retained_generation_selection(source, report["generation_composite_successor"])\n'
         '_unchanged_bridge_selection(source, report["background_bridge_successor"])', 2),
    )
    parsed = [(ast.parse(a).body, ast.parse(b).body, count) for a, b, count in edits]
    for before, after, count in parsed:
        binding.previous.replace(selected, before, after, count)
    restored = deepcopy(selected)
    for before, after, count in reversed(parsed):
        binding.previous.replace(restored, after, before, count)
    require(binding.previous.dump(restored) == binding.previous.dump(original),
            'complete original native producer AST inverse differs')
    return selected


def read_source():
    return previous.current.current.service.retained_function(
        previous.current.borrowed.selection, 'read_source',
        previous.current.PREPARATION_RECEIPT_PIN, {'SOURCES': SOURCES})


def capture_selection(source):
    source = Path(source)
    require(source == ROOT and Path(bridge.__file__).resolve() == source / bridge.SELF,
            'bridge preparation selected another physical source')
    take = read_source()
    captures = {name: take(source, name) for name in SOURCES}
    require(captures[SELF][0] == EXECUTED_SOURCE
            and captures[binding.SELF][0] == binding.EXECUTED_SOURCE
            and captures[bridge.SELF][0] == bridge.EXECUTED_SOURCE,
            'bridge selection differs from executed bytes')
    bridge.load_profile(source, read=lambda name: captures[name][0] if name in captures
                        else (source / name).read_bytes())
    result = {'schema': SCHEMA, 'profile': PROFILE,
              'selection_sources': {name: row[1] for name, row in captures.items()},
              'native_execution_claimed': False, 'whole_cold_qualified': False,
              'whole_native_delivery_qualified': False}
    validate_record(result, lambda name: take(source, name)[0])
    return result


def validate_record(record, read):
    import stat
    require(type(record) is dict and set(record) == {
        'schema', 'profile', 'selection_sources', 'native_execution_claimed',
        'whole_cold_qualified', 'whole_native_delivery_qualified'}
        and record['schema'] == SCHEMA and record['profile'] == PROFILE
        and all(record[key] is False for key in ('native_execution_claimed',
            'whole_cold_qualified', 'whole_native_delivery_qualified'))
        and set(record['selection_sources']) == set(SOURCES), 'bridge selection record scope differs')
    for name, row in record['selection_sources'].items():
        identity = row.get('identity')
        require(set(row) == {'bytes', 'sha256', 'identity'}
                and {key: row[key] for key in ('bytes', 'sha256')} == bridge.pin(read(name))
                and type(identity) is list and len(identity) == 9
                and all(type(value) is int and value >= 0 for value in identity)
                and stat.S_ISREG(identity[2]) and identity[3] == 1 and identity[6] == row['bytes'],
                'physical bridge selection source differs: ' + name)


def unchanged(source, record):
    require(capture_selection(source) == record, 'physical bridge selection changed')


def capture_retained_generation(source):
    """Keep the original physical record; select old catalog bytes explicitly."""
    from tests.hia_current_caller_input_profile import Capture
    source = Path(source)
    require(source == ROOT and Path(previous.composite.__file__).resolve() == source / previous.composite.SELF,
            'generation relation selected another physical source')
    physical = Capture(source)
    profile = bridge.load_profile(source, read=physical.read)
    retained = bridge.retained_reader(physical.read, profile=profile)
    previous.composite.load_profile(source, read=retained)
    take = previous.source_reader()
    captures = {name: take(source, name) for name in previous.SOURCES}
    require(captures[previous.SELF][0] == previous.EXECUTED_SOURCE
            and captures[previous.binding.SELF][0] == previous.binding.EXECUTED_SOURCE
            and captures[previous.composite.SELF][0] == previous.composite.EXECUTED_SOURCE,
            'original generation selection executing bytes differ')
    record = {'schema': previous.SCHEMA, 'profile': previous.PROFILE,
              'selection_sources': {name: row[1] for name, row in captures.items()},
              'native_execution_claimed': False, 'whole_cold_qualified': False,
              'whole_native_delivery_qualified': False}
    previous.validate_record(record, physical.read)
    physical.verify()
    return record


def unchanged_retained_generation(source, record):
    require(capture_retained_generation(source) == record,
            'retained generation selection changed physical source')


def preparation_function():
    current = previous.current
    selected = select_main(Path(current.borrowed.retained.__file__).read_bytes())
    scope = dict(vars(current.borrowed.retained))
    scope.update(_capture_u64_selection=current.borrowed.capture_selection,
                 _unchanged_u64_selection=current.borrowed.selection.unchanged,
                 _capture_current_selection=current.capture_selection,
                 _unchanged_current_selection=current.unchanged,
                 _capture_retained_generation_selection=capture_retained_generation,
                 _unchanged_retained_generation_selection=unchanged_retained_generation,
                 _capture_bridge_selection=capture_selection,
                 _unchanged_bridge_selection=unchanged)
    exec(compile(ast.fix_missing_locations(selected), '<background-bridge-native-preparation>', 'exec'), scope)
    return scope['main']


def main():
    return preparation_function()()


if __name__ == '__main__':
    main()
