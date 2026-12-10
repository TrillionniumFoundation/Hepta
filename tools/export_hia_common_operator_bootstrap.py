"""Read original bootstrap evidence through the exact COMMON/operator inverse.

The complete previous exporter and its physical source checks remain intact.
Only the additional metadata relation and explicit current preparation receipt
are selected. Native roots, products, stages, deadlines and output publication
remain the original implementation.
"""
from __future__ import annotations

import ast
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ''):
    sys.path.insert(0, str(ROOT))
from tools import export_hia_borrowed_u64_bootstrap as previous
from tools import hia_common_operator_successor as current
from tools import hia_common_operator_native_prepare as preparation

SELF = 'tools/export_hia_common_operator_bootstrap.py'
EXECUTED_SOURCE = Path(__file__).read_bytes()
PREVIOUS_PIN = (6507, '6060729e58aebe82272be44554fb1d2dccc14d89f1dbfb743afa8c08635b3f77')
require, pin = current.require, current.pin


def checked_previous():
    require(pin(Path(previous.__file__).read_bytes()) == PREVIOUS_PIN,
            'complete operator bootstrap export reader differs')


def reviewed_metadata(raw):
    checked_previous()
    return previous.reviewed_metadata(current.metadata_operator(raw))


def check_executed_sources(source):
    checked_previous()
    previous.check_executed_sources(source)
    for name, raw in ((SELF, EXECUTED_SOURCE),
                      (current.SELF, current.EXECUTED_SOURCE),
                      (preparation.SELF, preparation.EXECUTED_SOURCE)):
        require(source.read(name) == raw, 'COMMON/operator executing export source differs: ' + name)


def check_preparation_selection(source, prep):
    checked_previous()
    previous.check_preparation_selection(source, prep)
    require('common_operator_source_successor' in prep,
            'actual COMMON/operator preparation record is missing')
    record = prep['common_operator_source_successor']
    preparation.unchanged(source.root, record)
    for name, row in record['selection_sources'].items():
        raw = source.read(name, row)
        retained = previous.retained.git(source.root, 'show', prep['base_commit'] + ':' + name)
        require(raw == retained and pin(raw) == (row['bytes'], row['sha256']),
                'COMMON/operator export differs from its complete preparation commit: ' + name)


def export_function():
    checked_previous()
    selected = previous.select_program(Path(previous.retained.__file__).read_bytes())
    scope = dict(vars(previous.retained))
    scope.update(_check_u64_export_sources=check_executed_sources,
        _check_u64_preparation_selection=check_preparation_selection,
        _reviewed_u64_metadata=reviewed_metadata)
    exec(compile(ast.fix_missing_locations(selected),
                 '<common-operator-complete-bootstrap-export>', 'exec'), scope)
    return scope['main']


def main():
    return export_function()()


if __name__ == '__main__':
    main()
