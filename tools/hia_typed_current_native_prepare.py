"""Explicit 1924-source preparation retaining the full current native gate.

The complete current background-bridge preparer is the predecessor. Its phases,
owner helpers, deadlines, native contract producer and refusal controls remain
intact. This independent entry selects the additive typed source authority and
records its own source-selection receipt; it never pretends to be old 1912.
"""
from __future__ import annotations

import ast
from copy import deepcopy
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ''):
    sys.path.insert(0, str(ROOT))
from tools import hia_generation_native_prepare as generation
from tools import hia_background_bridge_native_prepare as bridge
from tools import hia_typed_current_source_profile as typed

SELF = 'tools/hia_typed_current_native_prepare.py'
PREVIOUS_SELECTOR_PIN = (7371, '21ecceb26b4a43511b9341054a24fa310dcfbc59c7e47fd59b95677762f9bdf4')
BRIDGE_SELECTOR_PIN = (8997, '24fa8440dc7c1634978d10c2a5f8e28ec0e59dc6c3cdb47f8115f526a46ecae5')
SCHEMA = 'hepta.hia.typed-current-native-source-selection.v1'
SOURCES = (typed.SELF, SELF, 'tests/test_hia_typed_current_source_profile.py')
EXECUTED_SOURCE = Path(__file__).read_bytes()
previous = generation.current
require, pin, dump = typed.require, typed.pin, previous.dump


def select_main(raw):
    require(pin(Path(generation.__file__).read_bytes()) == PREVIOUS_SELECTOR_PIN,
            'complete generation native preparation selector differs')
    require(pin(Path(bridge.__file__).read_bytes()) == BRIDGE_SELECTOR_PIN,
            'complete current background-bridge preparation selector differs')
    original = bridge.select_main(raw)
    selected = deepcopy(original)
    edits = (
        ('parser.add_argument("--native-source-profile", choices=("' + typed.current.PROFILE + '",), required=True)',
         'parser.add_argument("--native-source-profile", choices=("' + typed.PROFILE + '",), required=True)', 1),
        ('from tools.hia_current_native_source_profile import generate',
         'from tools.hia_typed_current_source_profile import generate', 1),
        ('report["current_native_source_successor"] = _capture_current_selection(source)',
         'report["typed_current_source_successor"] = _capture_typed_selection(source)', 1),
        ('_unchanged_current_selection(source, report["current_native_source_successor"])',
         '_unchanged_typed_selection(source, report["typed_current_source_successor"])', 2),
    )
    parsed = [(ast.parse(a).body, ast.parse(b).body, count) for a, b, count in edits]
    for before, after, count in parsed:
        previous._replace_statements(selected, before, after, count)
    restored = deepcopy(selected)
    for before, after, count in reversed(parsed):
        previous._replace_statements(restored, after, before, count)
    require(dump(restored) == dump(original), 'complete background-bridge preparation main inverse differs')
    return selected


def source_reader():
    return typed.current.service.retained_function(
        previous.borrowed.selection, 'read_source', previous.PREPARATION_RECEIPT_PIN,
        {'SOURCES': SOURCES})


def capture_selection(source):
    source = Path(source)
    require(source == ROOT and Path(typed.__file__).resolve() == source / typed.SELF,
            'typed preparation imported another physical source selection')
    read = source_reader()
    captures = {name: read(source, name) for name in SOURCES}
    require(captures[SELF][0] == EXECUTED_SOURCE and captures[typed.SELF][0] == typed.EXECUTED_SOURCE,
            'typed preparation selection differs from executing source')
    authority = (source / typed.AUTHORITY).read_bytes()
    parent = typed.inverse_authority(authority)
    return {'schema': SCHEMA, 'profile': typed.PROFILE,
            'selection_sources': {name: row[1] for name, row in captures.items()},
            'source_authority': dict(zip(('bytes', 'sha256'), pin(authority))),
            'parent_source_authority': dict(zip(('bytes', 'sha256'), pin(parent))),
            'native_additions': typed.checked_additions(source),
            'native_execution_claimed': False, 'whole_cold_qualified': False,
            'whole_native_delivery_qualified': False}


def unchanged(source, record):
    require(type(record) is dict and capture_selection(source) == record,
            'typed current native preparation selection changed')


def preparation_function():
    selected = select_main(Path(previous.borrowed.retained.__file__).read_bytes())
    scope = dict(vars(previous.borrowed.retained))
    scope.update(_capture_u64_selection=previous.borrowed.capture_selection,
                 _unchanged_u64_selection=previous.borrowed.selection.unchanged,
                 _capture_typed_selection=capture_selection,
                 _unchanged_typed_selection=unchanged,
                 _capture_retained_generation_selection=bridge.capture_retained_generation,
                 _unchanged_retained_generation_selection=bridge.unchanged_retained_generation,
                 _capture_bridge_selection=bridge.capture_selection,
                 _unchanged_bridge_selection=bridge.unchanged)
    exec(compile(ast.fix_missing_locations(selected), '<typed-current-native-preparation-selection>', 'exec'), scope)
    return scope['main']


def main():
    return preparation_function()()


if __name__ == '__main__':
    main()
