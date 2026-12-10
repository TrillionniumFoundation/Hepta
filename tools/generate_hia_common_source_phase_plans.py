"""Retain the complete phase author without rewriting unchanged input metadata.

The COMMON selector holds the metadata's original physical identity across
preparation. The old author rewrites that same input even when all bytes are
identical. Only this no-op publication is suppressed; every phase, comparison,
budget and other output write remains the original author's operation.
"""
from __future__ import annotations

import ast
from copy import deepcopy
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ''):
    sys.path.insert(0, str(ROOT))
from tools import generate_hia_cold_source_phase_plans as original
from tools import hia_common_operator_successor as current
from tools.hia_current_native_prepare import _replace_statements

SELF = 'tools/generate_hia_common_source_phase_plans.py'
ORIGINAL_PIN = (10943, 'cf76f32c37123edbff9bea88040448cd7627a32164c0d320eb698d33a652243c')
EXECUTED_SOURCE = Path(__file__).read_bytes()


def publish_phase(root, name, raw):
    if name != current.METADATA:
        return (Path(root) / name).write_bytes(raw)
    read = current.receipt_function('read_source', sources=(current.METADATA,))
    before, identity = read(root, name)
    current.metadata_predecessor(before)
    current.require(type(raw) is bytes and raw == before,
                    'phase author changed the selected complete COMMON metadata')
    current.require(read(root, name) == (before, identity),
                    'COMMON metadata changed during its no-op publication')
    return len(raw)


def generation_program(raw):
    current.require(current.pin(raw) == ORIGINAL_PIN,
                    'complete original source phase author differs')
    nodes = [node for node in ast.parse(raw).body
             if isinstance(node, ast.FunctionDef) and node.name == 'generate']
    current.require(len(nodes) == 1, 'original phase generation body differs')
    selected = ast.Module(body=deepcopy(nodes), type_ignores=[])
    before = ast.parse('(root / name).write_bytes(raw)').body
    after = ast.parse('_publish_phase(root, name, raw)').body
    _replace_statements(selected, before, after, 1)
    restored = deepcopy(selected)
    _replace_statements(restored, after, before, 1)
    current.require(ast.dump(restored, include_attributes=False)
                    == ast.dump(ast.Module(body=nodes, type_ignores=[]), include_attributes=False),
                    'complete original phase author inverse differs')
    return selected


def generate(root=ROOT, *, check=False):
    raw = Path(original.__file__).read_bytes()
    selected = generation_program(raw)
    current.require((ROOT / SELF).read_bytes() == EXECUTED_SOURCE,
                    'COMMON phase author differs from its executing source')
    scope = dict(vars(original), _publish_phase=publish_phase)
    exec(compile(ast.fix_missing_locations(selected), '<common-phase-author>', 'exec'), scope)
    result = scope['generate'](root, check=check)
    current.require(Path(original.__file__).read_bytes() == raw,
                    'original phase author changed during generation')
    return result


def main():
    return current.SERVICE.retained_function(original, 'main', ORIGINAL_PIN,
                                             {'generate': generate})()


if __name__ == '__main__':
    main()
