"""Prepare the explicit 1912-source authority with the unchanged native owner.

The borrowed-u64 preparer and every original subprocess, phase, source recapture
and deadline remain intact. This successor selects one current construction
import and records the physical selection sources. Its complete AST inverse is
the borrowed-u64 main, whose own inverse retains the original native preparer.
"""
from __future__ import annotations

import ast
from copy import deepcopy
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ""):
    sys.path.insert(0, str(ROOT))
from tools import hia_borrowed_u64_prepare as borrowed
from tools import hia_current_native_source_profile as current

BORROWED_PREPARATION_PIN = (6571, "7c85c82b006b9ecbb98bada0899852a57aefdb1c6af1e78cf412bd02572de812")
PREPARATION_RECEIPT_PIN = (5404, "5306dbdad0c28c1bf8a64fbf75d10f9929e8a2c93a93b0dbf8ed19d1892f7775")
SCHEMA = "hepta.hia.current-native-source-selection.v1"
SOURCES = (
    "tools/hia_current_native_source_profile.py",
    "tools/hia_current_native_prepare.py",
    "tests/test_hia_current_native_source_profile.py",
)
EXECUTED_SOURCE = Path(__file__).read_bytes()
require, pin, dump = current.require, current.pin, borrowed.dump


def _replace_statements(tree, before, after, count):
    require(len(before) >= 1 and len(after) >= 1, "complete selection statements required")
    matches = []
    for parent in ast.walk(tree):
        for _, value in ast.iter_fields(parent):
            if type(value) is list:
                for index, node in enumerate(value):
                    if isinstance(node, ast.stmt) and dump(node) == dump(before[0]):
                        require([dump(item) for item in value[index:index + len(before)]]
                                == [dump(item) for item in before],
                                "complete current preparation statement sequence differs")
                        matches.append((value, index))
    require(len(matches) == count, "current preparation selection anchor inventory differs")
    for body, index in reversed(matches):
        body[index:index + len(before)] = deepcopy(after)


def select_main(raw):
    require(pin(Path(borrowed.__file__).read_bytes()) == BORROWED_PREPARATION_PIN,
            "complete borrowed-u64 preparation selection differs")
    original = borrowed.select_main(raw)
    selected = deepcopy(original)
    changes = (
        ('args = parser.parse_args()',
         'parser.add_argument("--native-source-profile", choices=("' + current.PROFILE + '",), required=True)\n'
         'args = parser.parse_args()', 1),
        ('from tools.hia_borrowed_u64_cold_profile import generate',
         'from tools.hia_current_native_source_profile import generate', 1),
        ('report["borrowed_u64_successor"] = _capture_u64_selection(source)',
         'report["borrowed_u64_successor"] = _capture_u64_selection(source)\n'
         'report["current_native_source_successor"] = _capture_current_selection(source)', 1),
        ('_unchanged_u64_selection(source, report["borrowed_u64_successor"])',
         '_unchanged_u64_selection(source, report["borrowed_u64_successor"])\n'
         '_unchanged_current_selection(source, report["current_native_source_successor"])', 2),
    )
    parsed = [(ast.parse(before).body, ast.parse(after).body, count)
              for before, after, count in changes]
    for before, after, count in parsed:
        _replace_statements(selected, before, after, count)
    restored = deepcopy(selected)
    for before, after, count in reversed(parsed):
        _replace_statements(restored, after, before, count)
    require(dump(restored) == dump(original),
            "complete borrowed-u64 preparation main inverse differs")
    return selected


def capture_selection(source):
    source = Path(source)
    require(source == ROOT and Path(current.__file__).resolve()
            == source / "tools/hia_current_native_source_profile.py",
            "current preparation imported another physical source selection")
    reader = current.service.retained_function(
        borrowed.selection, "read_source", PREPARATION_RECEIPT_PIN,
        {"SOURCES": SOURCES})
    captures = {name: reader(source, name) for name in SOURCES}
    require(captures[SOURCES[0]][0] == current.EXECUTED_SOURCE
            and captures[SOURCES[1]][0] == EXECUTED_SOURCE,
            "current preparation selection differs from executing source")
    authority = (source / current.AUTHORITY).read_bytes()
    current.inverse_authority(authority)
    return {"schema": SCHEMA, "profile": current.PROFILE,
            "selection_sources": {name: row[1] for name, row in captures.items()},
            "source_authority": {"bytes": len(authority), "sha256": pin(authority)[1]},
            "native_execution_claimed": False, "whole_cold_qualified": False,
            "whole_native_delivery_qualified": False}


def unchanged(source, record):
    require(type(record) is dict and capture_selection(source) == record,
            "current native preparation selection changed")


def preparation_function():
    selected = select_main(Path(borrowed.retained.__file__).read_bytes())
    scope = dict(vars(borrowed.retained))
    scope.update(_capture_u64_selection=borrowed.capture_selection,
                 _unchanged_u64_selection=borrowed.selection.unchanged,
                 _capture_current_selection=capture_selection,
                 _unchanged_current_selection=unchanged)
    exec(compile(ast.fix_missing_locations(selected),
                 "<current-native-source-preparation-selection>", "exec"), scope)
    return scope["main"]


def main():
    return preparation_function()()


if __name__ == "__main__":
    main()
