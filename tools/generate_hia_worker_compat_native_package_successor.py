"""Seal the repaired worker's own actual native production and complete history."""
from __future__ import annotations

import ast
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ''):
    sys.path.insert(0, str(ROOT))
from tools import generate_hia_common_native_package_successor as original
from tools import hia_worker_compat_native_package_successor as successor
from tools import hia_worker_compat_native_contract_production as production

SELF = 'tools/generate_hia_worker_compat_native_package_successor.py'
EXECUTED_SOURCE = Path(__file__).read_bytes()
ORIGINAL_PIN = (3221, '0bbd605fba5f724f9e773612d6245a01ffa170aa70e34932505bd48dc355478f')


def selected_program(raw):
    production.require(production.current.pin(raw) == ORIGINAL_PIN
                       and raw == original.EXECUTED_SOURCE,
                       'complete COMMON native package author differs')
    return original.selected_program(Path(original.original.__file__).read_bytes())


def main():
    raw = Path(original.__file__).read_bytes()
    production.require((ROOT / SELF).read_bytes() == EXECUTED_SOURCE,
                       'worker native package author differs from executing source')
    scope = dict(vars(original.original), ROOT=ROOT, successor=successor,
                 production=production, __doc__=__doc__)
    exec(compile(ast.fix_missing_locations(selected_program(raw)),
                 '<worker-compat-complete-native-package-author>', 'exec'), scope)
    result = scope['main']()
    production.require(Path(original.__file__).read_bytes() == raw,
                       'COMMON native package author changed during publication')
    return result


if __name__ == '__main__':
    main()
