"""Preserve captured file identities during unchanged Worker regeneration.

Both original authors remain byte-identical. Their complete main functions
execute in private namespaces. The Worker selects one explicit catalog author;
that catalog retains its original write whenever the actual bytes differ.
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
from tools import generate_hia_native_worker_sources as worker
from tools import generate_hia_release_extension_catalog as catalog
from tools.hia_current_native_prepare import _replace_statements

SELF = 'tools/hia_native_final_worker_sources.py'
MODULE = 'tools.hia_native_final_worker_sources'
EXECUTED_SOURCE = Path(__file__).read_bytes()
SOURCES = (SELF, 'tools/generate_hia_native_worker_sources.py',
           'tools/generate_hia_release_extension_catalog.py',
           'tools/hia_current_native_prepare.py')
PINS = {
    'worker': (2942, '84f447570a52b8784fd676c251e8c869c547f5f4f378f0acd19048d028ada81e'),
    'catalog': (13061, '3b7bb533e29e4af932dace029ffdb120be78282537f0b5ecadc56f6905b928c2'),
}
WORKER_EDIT = (
    "command = [sys.executable, '-m', module]",
    "command = [sys.executable, '-m', module]\n"
    "if module == 'tools.generate_hia_release_extension_catalog':\n"
    "    command = [sys.executable, '-m', 'tools.hia_native_final_worker_sources', '--catalog']",
)
CATALOG_EDIT = (
    'path.write_bytes(raw)',
    'if path.read_bytes() != raw:\n    path.write_bytes(raw)',
)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def original_source(role):
    require(role in PINS, 'explicit final author role required')
    original = worker if role == 'worker' else catalog
    path = Path(original.__file__)
    raw = path.read_bytes()
    require(path.resolve() == ROOT / SOURCES[1 if role == 'worker' else 2]
            and (len(raw), sha256(raw).hexdigest()) == PINS[role],
            'complete original Worker author differs')
    require((ROOT / SELF).read_bytes() == EXECUTED_SOURCE,
            'executing final Worker selector differs')
    return original, raw


def selected_program(role):
    _, raw = original_source(role)
    nodes = [node for node in ast.parse(raw).body
             if isinstance(node, ast.FunctionDef) and node.name == 'main']
    require(len(nodes) == 1, 'complete original author main inventory differs')
    original = ast.Module(body=nodes, type_ignores=[])
    before, after = WORKER_EDIT if role == 'worker' else CATALOG_EDIT
    old, new = ast.parse(before).body, ast.parse(after).body
    selected = deepcopy(original)
    _replace_statements(selected, old, new, 1)
    restored = deepcopy(selected)
    _replace_statements(restored, new, old, 1)
    require(ast.dump(restored, include_attributes=False)
            == ast.dump(original, include_attributes=False),
            'complete original author AST inverse differs')
    return selected


def author_function(role):
    original, raw = original_source(role)
    namespace = dict(vars(original))
    exec(compile(ast.fix_missing_locations(selected_program(role)),
                 '<final-complete-idempotent-' + role + '-author>', 'exec'), namespace)
    require(Path(original.__file__).read_bytes() == raw,
            'original author changed during selection')
    return namespace['main']


def main():
    if sys.argv[1:2] == ['--catalog']:
        arguments = sys.argv
        sys.argv = [arguments[0], *arguments[2:]]
        try:
            return author_function('catalog')()
        finally:
            sys.argv = arguments
    return author_function('worker')()


if __name__ == '__main__':
    main()
