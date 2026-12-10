"""Export original native bootstrap evidence for the explicit public/typed domain."""
from __future__ import annotations
import ast
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ''):
    sys.path.insert(0, str(ROOT))
from tools import export_hia_common_operator_bootstrap as previous
from tools import hia_public_typed_source_profile as current
from tools import hia_public_typed_native_prepare as preparation

SELF = 'tools/export_hia_public_typed_bootstrap.py'
EXECUTED_SOURCE = Path(__file__).read_bytes()
PREVIOUS_PIN = (2972, '21ca4bf375fdd19afffb03fab20a8497e73fc611831b10ebc4a19e3376dfb2ac')
require, pin = current.require, current.pin


def checked_previous():
    current.checked_previous()
    require(pin(Path(previous.__file__).read_bytes()) == PREVIOUS_PIN,
            'complete retained COMMON bootstrap export reader differs')
    previous.checked_previous()
    require((ROOT / SELF).read_bytes() == EXECUTED_SOURCE,
            'public/typed bootstrap export differs from executing bytes')


def reviewed_metadata(raw):
    checked_previous()
    return previous.reviewed_metadata(raw)


def check_executed_sources(source):
    checked_previous()
    previous.check_executed_sources(source)
    for name, raw in ((SELF, EXECUTED_SOURCE),
                     (current.SELF, current.EXECUTED_SOURCE),
                     (preparation.SELF, preparation.EXECUTED_SOURCE)):
        require(source.read(name) == raw, 'public/typed export source differs: ' + name)


def check_preparation_selection(source, prep):
    checked_previous()
    # The original full 17-file physical selection still runs as itself.
    previous.previous.check_preparation_selection(source, prep)
    for field, unchanged in ((preparation.TYPED_RECORD, preparation.unchanged_typed),
                             (preparation.COMMON_RECORD, preparation.unchanged)):
        require(field in prep, 'actual public/typed preparation record is missing')
        record = prep[field]
        unchanged(source.root, record)
        for name, row in record['selection_sources'].items():
            raw = source.read(name, row)
            retained = previous.previous.retained.git(source.root, 'show', prep['base_commit'] + ':' + name)
            require(raw == retained and pin(raw) == (row['bytes'], row['sha256']),
                    'public/typed export differs from full committed physical input: ' + name)


def export_function():
    checked_previous()
    original = previous.previous
    tree = original.select_program(Path(original.retained.__file__).read_bytes())
    scope = dict(vars(original.retained))
    scope.update(_check_u64_export_sources=check_executed_sources,
                 _check_u64_preparation_selection=check_preparation_selection,
                 _reviewed_u64_metadata=reviewed_metadata)
    exec(compile(ast.fix_missing_locations(tree), '<public-typed-complete-bootstrap-export>', 'exec'), scope)
    return scope['main']


def main():
    return export_function()()


if __name__ == '__main__':
    main()
