"""Observe unchanged frontend sources through the exact typed owner successor.

This checkout-only entry retains the complete original authoring observer. Its
single selected call admits the current release-owner file through a complete
inverse to the original input and independently compares all inherited helpers.
The original physical Git/descriptor capture and five-output comparison remain
mandatory. No native execution or distribution qualification is claimed here.
"""
from __future__ import annotations

import argparse
import ast
from copy import deepcopy
from hashlib import sha1, sha256
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
import time
import traceback
from types import FunctionType


ROOT = Path(__file__).resolve().parents[1]
SELF = 'tools/author_hia_typed_native_distribution_frontend.py'
AUTHOR = 'tools/author_hia_native_distribution_frontend.py'
ENTRY = 'tools/generate_hia_native_distribution_entry.py'
OWNER = 'tools/generate_hia_release_owner.py'
AUTHOR_PIN = (8491, 'd3fe370bffd6651f9ce6610f948f18e65520ba5d173901f139cd039e84052b54')
ENTRY_PIN = (82194, 'c38355a798077ece8b916697106eb99e904db8106bf69bc396a5025c4ee802be')
OWNER_BEFORE = (112044, 'f2f4279f5e7e4b5487713ef362e9f693e3f4a33a3be5965a7d5f098cd89a56a2')
OWNER_AFTER = (112299, 'ee2c5d797b9ec751264481ef3eb506142b1127365651f6738765c3cfb5f1f06d')
HELPERS_PIN = (6311, '0fd45fe713c6a489300e3c8599ec818d8a79eb51f0e431ed2544afaab6123620')
EXECUTED_SOURCE = Path(__file__).read_bytes()
OWNER_INSERTIONS = (
    (78336, 78336,
     b'    if size == L_COLD_REPORT_IMPORT and same(w, name, C_COLD_REPORT_IMPORT, size) == 1:\n'
     b'        put(w, 144, uint(s, 80))\n'
     b'        put(w, 152, get(w, 3032))\n'
     b'        return 1\n'),
    (101147, 101319, b"    'COLD_REPORT_IMPORT': b'hia-release-cold-report.json',\n"),
    (105200, 105431, b", 'typed_coordinator_v6'"),
)
ORIGINAL_CALL = 'generated, layout = entry.outputs(source)'
SELECTED_CALL = 'generated, layout = _typed_outputs(source, read_source)'


def need(value, message):
    if not value:
        raise ValueError(message)


def pin(raw):
    return len(raw), sha256(raw).hexdigest()


def record(value):
    return dict(zip(('bytes', 'sha256'), value))


def owner_predecessor(raw):
    """Remove only the three exact additions and recover the whole old file."""
    need(type(raw) is bytes and pin(raw) == OWNER_AFTER,
         'complete current typed release owner differs')
    result = raw
    for _, at, addition in reversed(OWNER_INSERTIONS):
        need(result[at:at + len(addition)] == addition,
             'typed release owner insertion differs')
        result = result[:at] + result[at + len(addition):]
    need(pin(result) == OWNER_BEFORE, 'complete release owner predecessor differs')
    replay = result
    for at, _, addition in reversed(OWNER_INSERTIONS):
        replay = replay[:at] + addition + replay[at:]
    need(replay == raw, 'complete release owner forward replay differs')
    return result


def selected_entry(entry, inputs):
    """Select captured input bytes in copies of the entire original functions."""
    need(set(inputs) == set(entry.INPUT_PINS), 'complete frontend author input domain differs')
    retained = dict(inputs)
    retained[OWNER] = owner_predecessor(inputs[OWNER])
    for name, raw in retained.items():
        need(type(raw) is bytes and sha256(raw).hexdigest() == entry.INPUT_PINS[name],
             'complete retained frontend input differs: ' + name)
    before = entry._common_helpers(retained[OWNER].decode('utf-8')).encode('utf-8')
    after = entry._common_helpers(inputs[OWNER].decode('utf-8')).encode('utf-8')
    need(before == after and pin(before) == HELPERS_PIN,
         'inherited frontend helpers changed in the typed owner')

    def read(root, name):
        need(Path(root) == ROOT and name in retained and name.endswith('.py'),
             'frontend author requested an uncaptured input')
        return retained[name].decode('utf-8')

    namespace = dict(vars(entry), _read=read)
    namespace['source'] = FunctionType(entry.source.__code__, namespace,
                                      entry.source.__name__, entry.source.__defaults__)
    output = FunctionType(entry.outputs.__code__, namespace,
                          entry.outputs.__name__, entry.outputs.__defaults__)
    return output


def _typed_outputs(source, read_source):
    # This call occurs inside the original main after it creates the fresh
    # empty Python cache and captures the actual checkout's complete Git tree.
    from tools import generate_hia_native_distribution_entry as entry
    need(Path(source) == ROOT and read_source(SELF) == EXECUTED_SOURCE,
         'executing typed author differs from the actual captured source')
    need(pin(read_source(AUTHOR)) == AUTHOR_PIN and pin(read_source(ENTRY)) == ENTRY_PIN,
         'complete original author or entry source differs')
    inputs = {name: read_source(name) for name in entry.INPUT_PINS}
    output = selected_entry(entry, inputs)
    generated, layout = output(source)
    layout = deepcopy(layout)
    layout['retained_input_pins'] = dict(layout['sources'])
    layout['sources'] = {name: sha256(raw).hexdigest() for name, raw in inputs.items()}
    layout['typed_owner_source_selection'] = {
        'scope': 'complete-source-inverse-and-identical-inherited-helpers',
        'current_owner': record(OWNER_AFTER), 'retained_owner': record(OWNER_BEFORE),
        'identical_inherited_helpers': record(HELPERS_PIN),
        'physical_capture_rows_rewritten': False,
        'native_executed': False, 'whole_native_distribution_qualified': False,
    }
    return generated, layout


def authoring_program():
    raw = (ROOT / AUTHOR).read_bytes()
    need(pin(raw) == AUTHOR_PIN, 'complete original frontend author observer differs')
    nodes = [node for node in ast.parse(raw).body
             if isinstance(node, ast.FunctionDef) and node.name == 'main']
    need(len(nodes) == 1, 'complete original frontend author main differs')
    program = ast.Module(body=nodes, type_ignores=[])
    old = ast.dump(ast.parse(ORIGINAL_CALL).body[0], include_attributes=False)
    matches = 0

    class SelectOutput(ast.NodeTransformer):
        def visit_Assign(self, node):
            nonlocal matches
            if ast.dump(node, include_attributes=False) == old:
                matches += 1
                return ast.copy_location(ast.parse(SELECTED_CALL).body[0], node)
            return self.generic_visit(node)

    chosen = SelectOutput().visit(program)
    need(matches == 1, 'one complete frontend author output call required')
    return ast.fix_missing_locations(chosen)


def main():
    # No repository import precedes the original observer's empty-cache guard.
    # __file__ retains the original observer identity; _typed_outputs captures
    # this executing selector separately in the same original physical capture.
    scope = dict(globals(), __file__=str(ROOT / AUTHOR))
    exec(compile(authoring_program(), '<typed-current-frontend-author>', 'exec'), scope)
    scope['main']()


if __name__ == '__main__':
    main()
