"""Seal actual public/typed production and its complete pending-source inverse.

Every exported member and private native owner request is independently read.
This author changes only source-package support and registration; actual native
contracts and generated products must already exist from the native producer.
"""
from __future__ import annotations

import ast
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ''):
    sys.path.insert(0, str(ROOT))
from tools import generate_hia_common_native_package_successor as original
from tools import hia_public_typed_produced_package_successor as successor
from tools import hia_public_typed_native_contract_production as production
from tools import hia_public_typed_native_prepare as preparation
from tools import hia_public_typed_source_profile as domain

SELF = 'tools/generate_hia_public_typed_produced_package_successor.py'
EXECUTED_SOURCE = Path(__file__).read_bytes()
ORIGINAL_PIN = (3221, '0bbd605fba5f724f9e773612d6245a01ffa170aa70e34932505bd48dc355478f')


def selected_program(raw):
    production.require(domain.pin(raw) == ORIGINAL_PIN and raw == original.EXECUTED_SOURCE,
                       'complete original COMMON native package author differs')
    initial = original.selected_program(Path(original.original.__file__).read_bytes())
    edits = (
        ('typed_current_source_successor', preparation.TYPED_RECORD, 1),
        ('common_operator_source_successor', preparation.COMMON_RECORD, 1),
    )
    replace = domain.SERVICE.replace_constants
    selected = replace(initial, edits)
    restored = replace(selected, tuple((after, before, count)
                                       for before, after, count in reversed(edits)))
    production.require(ast.dump(restored, include_attributes=False)
                       == ast.dump(initial, include_attributes=False),
                       'complete original package author AST inverse differs')
    return selected


def main():
    raw = Path(original.__file__).read_bytes()
    production.require((ROOT / SELF).read_bytes() == EXECUTED_SOURCE,
                       'public/typed producer author differs from executing bytes')
    scope = dict(vars(original.original), ROOT=ROOT, successor=successor,
                 production=production, __doc__=__doc__)
    exec(compile(ast.fix_missing_locations(selected_program(raw)),
                 '<public-typed-complete-produced-package-author>', 'exec'), scope)
    result = scope['main']()
    production.require(Path(original.__file__).read_bytes() == raw,
                       'original native package author changed during publication')
    return result


if __name__ == '__main__':
    main()
