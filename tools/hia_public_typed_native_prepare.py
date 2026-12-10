"""Select the public/typed source domain through the complete original producer.

All source/owner/native phases and original deadlines execute unchanged.
Distinct actual physical selection records describe the new domain; retained
typed/COMMON source bytes and their accepted historical domains stay intact.
"""
from __future__ import annotations

import ast
from copy import deepcopy
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ''):
    sys.path.insert(0, str(ROOT))
from tools import hia_common_operator_native_prepare as previous
from tools import hia_public_typed_source_profile as current

SELF = 'tools/hia_public_typed_native_prepare.py'
EXECUTED_SOURCE = Path(__file__).read_bytes()
PREVIOUS_PIN = (6732, '889fbd89556926fb75aef80d0000f47fe99b06421a29f7596fc2e9a8d5fb2a01')
SCHEMA = 'hepta.hia.public-typed-operator-preparation-selection.v1'
TYPED_SCHEMA = 'hepta.hia.public-typed-native-source-selection.v1'
PROFILE = current.OPERATOR_PROFILE
bridge = previous.bridge
require, pin, service = current.require, current.pin, current.SERVICE
TYPED_SOURCES = tuple(dict.fromkeys((*previous.previous.SOURCES, current.SELF, SELF,
    current.AUTHORITY, *current.ADDITIONS)))
SOURCES = tuple(dict.fromkeys((*previous.SOURCES, current.SELF, SELF)))
TYPED_RECORD = 'public_typed_source_successor'
COMMON_RECORD = 'public_typed_operator_source_successor'


def checked_previous():
    current.checked_previous()
    require(pin(Path(previous.__file__).read_bytes()) == PREVIOUS_PIN,
            'complete original COMMON preparation selector differs')
    require((ROOT / SELF).read_bytes() == EXECUTED_SOURCE,
            'public/typed preparation selector differs from its executing source')


def capture_typed(source):
    checked_previous()
    require(Path(source).resolve(strict=True) == ROOT,
            'public/typed preparation selected another physical checkout')
    with current.custody(source, sources=TYPED_SOURCES) as captured:
        require(captured[SELF][0] == EXECUTED_SOURCE
                and captured[current.SELF][0] == current.EXECUTED_SOURCE,
                'public/typed source selection differs from executing bytes')
        authority = captured[current.AUTHORITY][0]
        read_cold = current.receipt_function('read_source', sources=(current.COLD_FILES,))
        cold, cold_identity = read_cold(source, current.COLD_FILES)
        parent, old_cold = current.inverse_authority(authority), current.inverse_cold(cold)
        additions = current.checked_additions(source)
        require(additions == {name: dict(zip(('bytes', 'sha256'), pin(captured[name][0])))
                              for name in current.ADDITIONS},
                'public/typed added native bytes differ from physical capture')
        require(read_cold(source, current.COLD_FILES) == (cold, cold_identity),
                'cold input catalog changed during its complete source selection')
        return {'schema': TYPED_SCHEMA, 'profile': current.PROFILE,
            'selection_sources': {name: row[1] for name, row in captured.items()},
            'source_count': current.SOURCE_COUNT,
            'source_authority': dict(zip(('bytes', 'sha256'), pin(authority))),
            'cold_catalog': dict(zip(('bytes', 'sha256'), pin(cold))),
            'retained_1924_authority': dict(zip(('bytes', 'sha256'), pin(parent))),
            'retained_1923_cold_catalog': dict(zip(('bytes', 'sha256'), pin(old_cold))),
            'native_additions': additions, 'historical_capture_rewritten': False,
            'native_execution_claimed': False, 'whole_cold_qualified': False,
            'whole_native_delivery_qualified': False}


def unchanged_typed(source, record):
    require(type(record) is dict and capture_typed(source) == record,
            'public/typed native source selection changed')


def capture_selection(source):
    checked_previous()
    return service.retained_function(previous, 'capture_selection', PREVIOUS_PIN,
        {'current': current, 'SELF': SELF, 'EXECUTED_SOURCE': EXECUTED_SOURCE,
         'SCHEMA': SCHEMA, 'PROFILE': PROFILE, 'SOURCES': SOURCES})(source)


def unchanged(source, record):
    require(type(record) is dict and capture_selection(source) == record,
            'public/typed COMMON source selection changed')


def select_main(raw):
    checked_previous()
    original = previous.select_main(raw)
    selected = deepcopy(original)
    edits = (
        ('parser.add_argument("--native-source-profile", choices=("' + previous.previous.typed.PROFILE + '",), required=True)',
         'parser.add_argument("--native-source-profile", choices=("' + current.PROFILE + '",), required=True)', 1),
        ('parser.add_argument("--common-operator-profile", choices=("' + previous.PROFILE + '",), required=True)',
         'parser.add_argument("--common-operator-profile", choices=("' + PROFILE + '",), required=True)', 1),
        ('from tools.hia_common_operator_successor import generate',
         'from tools.hia_public_typed_source_profile import generate', 1),
        ('module("u64-c2-construction-check", "tools.hia_common_operator_successor", ["--source", str(source)])',
         'module("u64-c2-construction-check", "tools.hia_public_typed_source_profile", ["--source", str(source)])', 1),
        ('report["typed_current_source_successor"] = _capture_typed_selection(source)',
         'report["' + TYPED_RECORD + '"] = _capture_typed_selection(source)', 1),
        ('_unchanged_typed_selection(source, report["typed_current_source_successor"])',
         '_unchanged_typed_selection(source, report["' + TYPED_RECORD + '"])', 2),
        ('report["common_operator_source_successor"] = _capture_common_selection(source)',
         'report["' + COMMON_RECORD + '"] = _capture_common_selection(source)', 1),
        ('_unchanged_common_selection(source, report["common_operator_source_successor"])',
         '_unchanged_common_selection(source, report["' + COMMON_RECORD + '"])', 2),
    )
    replace = previous.previous.previous._replace_statements
    parsed = [(ast.parse(a).body, ast.parse(b).body, count) for a, b, count in edits]
    for before, after, count in parsed:
        replace(selected, before, after, count)
    restored = deepcopy(selected)
    for before, after, count in reversed(parsed):
        replace(restored, after, before, count)
    require(ast.dump(restored, include_attributes=False) == ast.dump(original, include_attributes=False),
            'complete original COMMON native preparation AST inverse differs')
    return selected


def preparation_function():
    checked_previous()
    return service.retained_function(previous, 'preparation_function', PREVIOUS_PIN,
        {'select_main': select_main, 'capture_typed': capture_typed,
         'unchanged_typed': unchanged_typed, 'capture_selection': capture_selection,
         'unchanged': unchanged})()


def main():
    return preparation_function()()


if __name__ == '__main__':
    main()
