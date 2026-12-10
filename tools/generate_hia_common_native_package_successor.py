"""Seal the actual COMMON producer and complete C package-source inverse.

The complete retained author checks every private owner request and every
exported evidence member. Only the exact COMMON selection is added to its
snapshot closure. Native outputs are always read from actual production.
"""
from __future__ import annotations

import ast
from copy import deepcopy
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ''):
    sys.path.insert(0, str(ROOT))
from tools import generate_hia_typed_native_package_successor as original
from tools import hia_common_native_package_successor as successor
from tools import hia_common_native_contract_production as production
from tools.hia_current_native_prepare import _replace_statements

SELF = 'tools/generate_hia_common_native_package_successor.py'
EXECUTED_SOURCE = Path(__file__).read_bytes()
ORIGINAL_PIN = (10103, '7d5a9e0733c70b3e95e27f6336d83ef59f2cb5642a0276db74237f5447e88070')


def selected_program(raw):
    production.require(production.current.pin(raw) == ORIGINAL_PIN,
                       'complete original native package author differs')
    names = ('git', 'compress', 'git_proof', 'public_record', 'main')
    nodes = [node for node in ast.parse(raw).body
             if isinstance(node, ast.FunctionDef) and node.name in names]
    production.require(tuple(node.name for node in nodes) == names,
                       'complete original native package author inventory differs')
    initial = ast.Module(body=nodes, type_ignores=[])
    before = ast.parse("for key in ('typed_current_source_successor', 'borrowed_u64_successor', "
        "'generation_composite_successor', 'background_bridge_successor'):\n"
        "    names.update(prep[key]['selection_sources'])").body
    after = ast.parse("for key in ('typed_current_source_successor', 'borrowed_u64_successor', "
        "'generation_composite_successor', 'background_bridge_successor', "
        "'common_operator_source_successor'):\n"
        "    names.update(prep[key]['selection_sources'])").body
    selected = deepcopy(initial)
    _replace_statements(selected, before, after, 1)
    restored = deepcopy(selected)
    _replace_statements(restored, after, before, 1)
    production.require(ast.dump(restored, include_attributes=False)
                       == ast.dump(initial, include_attributes=False),
                       'complete original native package author inverse differs')
    return selected


def main():
    raw = Path(original.__file__).read_bytes()
    production.require((ROOT / SELF).read_bytes() == EXECUTED_SOURCE,
                       'COMMON native package author differs from its executing source')
    scope = dict(vars(original), ROOT=ROOT, successor=successor, production=production, __doc__=__doc__)
    exec(compile(ast.fix_missing_locations(selected_program(raw)),
                 '<common-complete-native-package-author>', 'exec'), scope)
    result = scope['main']()
    production.require(Path(original.__file__).read_bytes() == raw,
                       'complete original native package author changed during publication')
    return result


if __name__ == '__main__':
    main()
