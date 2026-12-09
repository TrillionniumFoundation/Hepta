"""Keep the complete current native producer with an explicit composite choice.

The original current, borrowed-u64 and base preparers remain immutable. The
selection changes two development binding module names and gives the original
u64 assertions a named complete predecessor fixture. It adds physical custody
for those choices and recovers the entire current main by inverse before use.
"""
from __future__ import annotations

import ast
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ''):
    sys.path.insert(0, str(ROOT))
from tools import hia_current_native_prepare as current
from tools import hia_generation_composite_prepare as binding
from tools import hia_generation_composite_successor as composite

SELF = 'tools/hia_generation_native_prepare.py'
EXECUTED_SOURCE = Path(__file__).read_bytes()
CURRENT_PIN = (5767, 'dbf04278c89488583a62b21ad1f845a8294474c0fbbf4ba7cc311712a434852a')
SCHEMA = 'hepta.hia.generation-composite-preparation-selection.v1'
PROFILE = 'generation-borrowed-composites-v1'
SOURCES = (
    SELF, binding.SELF, composite.SELF, composite.PROFILE,
    composite.EVIDENCE, composite.OBSERVER, composite.PROBE, composite.PROBE_OBSERVER,
    'tests/hia_generation_predecessor_controls.py',
    'tests/test_hia_generation_preparation.py',
)
require, dump = current.require, current.dump


def select_main(raw):
    physical = Path(current.__file__).read_bytes()
    require((len(physical), sha256(physical).hexdigest()) == CURRENT_PIN,
            'complete current native preparation selector differs')
    original = current.select_main(raw)
    selected = deepcopy(original)
    edits = (
        ('args = parser.parse_args()',
         'parser.add_argument("--generation-composite-profile", choices=("' + PROFILE + '",), required=True)\n'
         'args = parser.parse_args()', 1),
        ('report["current_native_source_successor"] = _capture_current_selection(source)',
         'report["current_native_source_successor"] = _capture_current_selection(source)\n'
         'report["generation_composite_successor"] = _capture_generation_selection(source)', 1),
        ('module("u64-release-bindings", "tools.hia_background_error_status", ["--root", str(source), "--write"])',
         'module("u64-release-bindings", "tools.hia_generation_composite_prepare", ["--root", str(source), "--write"])', 1),
        ('module("u64-release-bindings-check", "tools.hia_background_error_status", ["--root", str(source)])',
         'module("u64-release-bindings-check", "tools.hia_generation_composite_prepare", ["--root", str(source)])', 1),
        ('module("u64-data-binding-controls", "unittest", ["-v", "tests.test_hia_borrowed_u64_bindings"])',
         'module("u64-data-binding-controls", "tests.hia_generation_predecessor_controls", ["--suite", "borrowed"])', 1),
        ('_unchanged_current_selection(source, report["current_native_source_successor"])',
         '_unchanged_current_selection(source, report["current_native_source_successor"])\n'
         '_unchanged_generation_selection(source, report["generation_composite_successor"])', 2),
    )
    parsed = [(ast.parse(a).body, ast.parse(b).body, count) for a, b, count in edits]
    for before, after, count in parsed:
        binding.replace(selected, before, after, count)
    restored = deepcopy(selected)
    for before, after, count in reversed(parsed):
        binding.replace(restored, after, before, count)
    require(dump(restored) == dump(original), 'complete current native preparation main inverse differs')
    return selected


def source_reader():
    return current.current.service.retained_function(
        current.borrowed.selection, 'read_source', current.PREPARATION_RECEIPT_PIN,
        {'SOURCES': SOURCES})


def capture_selection(source):
    source = Path(source)
    require(source == ROOT and Path(composite.__file__).resolve() == source / composite.SELF,
            'generation preparation imported another physical relation')
    read = source_reader()
    captures = {name: read(source, name) for name in SOURCES}
    require(captures[SELF][0] == EXECUTED_SOURCE
            and captures[binding.SELF][0] == binding.EXECUTED_SOURCE
            and captures[composite.SELF][0] == composite.EXECUTED_SOURCE,
            'generation preparation source differs from its executing code')
    composite.load_profile(source, read=lambda name: (captures[name][0] if name in captures
                                                       else (source / name).read_bytes()))
    record = {'schema': SCHEMA, 'profile': PROFILE,
              'selection_sources': {name: row[1] for name, row in captures.items()},
              'native_execution_claimed': False, 'whole_cold_qualified': False,
              'whole_native_delivery_qualified': False}
    unchanged(source, record)
    return record


def validate_record(record, read):
    import stat
    require(type(record) is dict and set(record) == {
        'schema', 'profile', 'selection_sources', 'native_execution_claimed',
        'whole_cold_qualified', 'whole_native_delivery_qualified'}
        and record['schema'] == SCHEMA and record['profile'] == PROFILE
        and all(record[key] is False for key in ('native_execution_claimed',
            'whole_cold_qualified', 'whole_native_delivery_qualified')),
        'generation preparation selection scope differs')
    require(type(record['selection_sources']) is dict
            and set(record['selection_sources']) == set(SOURCES),
            'generation preparation selection source domain differs')
    for name, row in record['selection_sources'].items():
        identity = row.get('identity')
        require(type(row) is dict and set(row) == {'bytes', 'sha256', 'identity'}
                and {key: row[key] for key in ('bytes', 'sha256')} == binding.status.pin(read(name))
                and type(identity) is list and len(identity) == 9
                and all(type(x) is int and x >= 0 for x in identity)
                and stat.S_ISREG(identity[2]) and identity[3] == 1 and identity[6] == row['bytes'],
                'generation preparation selected physical source differs: ' + name)


def unchanged(source, record):
    read = source_reader()
    validate_record(record, lambda name: read(source, name)[0])
    for name, expected in record['selection_sources'].items():
        require(read(source, name)[1] == expected,
                'generation preparation selection changed: ' + name)


def preparation_function():
    selected = select_main(Path(current.borrowed.retained.__file__).read_bytes())
    scope = dict(vars(current.borrowed.retained))
    scope.update(_capture_u64_selection=current.borrowed.capture_selection,
                 _unchanged_u64_selection=current.borrowed.selection.unchanged,
                 _capture_current_selection=current.capture_selection,
                 _unchanged_current_selection=current.unchanged,
                 _capture_generation_selection=capture_selection,
                 _unchanged_generation_selection=unchanged)
    exec(compile(ast.fix_missing_locations(selected), '<generation-composite-native-preparation-selection>', 'exec'), scope)
    return scope['main']


def main():
    return preparation_function()()


if __name__ == '__main__':
    main()
