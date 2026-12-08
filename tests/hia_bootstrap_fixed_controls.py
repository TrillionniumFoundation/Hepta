"""Run fixed historical controls on an authenticated, private data view.

The discovery reader binds the actual current files first. Only its two
explicit whole-file successors are inverted here. These controls retain their
old pins and assertions; they grant no current-service behavior qualification.
"""
from __future__ import annotations
from contextlib import ExitStack, contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import mock

from tests import hia_service_bootstrap_support as support
from tools import hia_bootstrap_carrier_predecessor as carrier
from tools import hia_bootstrap_discovery_source_history as discovery
from tools import hia_bootstrap_source_history as fixed

SELF = 'tests/hia_bootstrap_fixed_controls.py'
_EXECUTED_PATH = Path(__file__).resolve()
_EXECUTED_SOURCE = _EXECUTED_PATH.read_bytes()


def _verify(root, expected, *, complete=False):
    if complete:
        names = set()
        for path in root.rglob('*'):
            if path.is_symlink():
                raise ValueError('fixed Bootstrap control view acquired a symlink')
            if path.is_file():
                names.add(path.relative_to(root).as_posix())
            elif not path.is_dir():
                raise ValueError('fixed Bootstrap control view acquired a special file')
        if names != set(expected):
            raise ValueError('fixed Bootstrap control view inventory changed')
    observed = {}
    for name, row in expected.items():
        carrier._read(root, name, Path.read_bytes, observed)
        if observed[name] != row:
            raise ValueError('fixed Bootstrap control source or mode changed: ' + name)
    if _EXECUTED_PATH.read_bytes() != _EXECUTED_SOURCE:
        raise ValueError('fixed Bootstrap control fixture changed after import')


def _physical_rows(root):
    """Capture every declared input, including this executing fixture."""
    rows = {}
    declarations = (('tools/build_hia_service_bootstrap.py', 'INPUTS'),
                    ('tests/hia_service_bootstrap_support.py', 'OBSERVATION_INPUTS'))
    names = ()
    for name, label in declarations:
        raw = carrier._read(root, name, Path.read_bytes, rows)
        names += support._literal_inputs(raw, label)
    if len(names) != len(set(names)) or SELF not in names:
        raise ValueError('fixed Bootstrap control inputs are incomplete or duplicated')
    for name in names:
        carrier._read(root, name, Path.read_bytes, rows)
    if rows[SELF][0] != _EXECUTED_SOURCE:
        raise ValueError('fixed Bootstrap control fixture differs from its executing source')
    _verify(root, rows)
    return rows


@contextmanager
def fixed_source_view(root):
    root = Path(root).resolve()
    _historical, proof, saved = discovery.capture(root)
    if (type(saved) is not discovery._Capture
            or proof['source_successor']['current_semantics_qualified'] is not False
            or proof['source_successor']['whole_native_stack_qualified'] is not False):
        raise ValueError('fixed controls require the complete current discovery relation')
    actual = _physical_rows(root)
    if any(actual.get(name) != row for name, row in saved.rows.items()):
        raise ValueError('fixed control inputs differ from admitted current discovery inputs')
    relation = discovery._relation(saved[discovery.RELATION])
    prepared = dict(actual)
    for name, row in relation['entries'].items():
        raw, mode = actual[name]
        if fixed.identity(raw) != row['current']:
            raise ValueError('fixed control successor identity differs')
        prior = fixed._record(raw, row['record'])
        if fixed.identity(prior) != row['prior']:
            raise ValueError('fixed control inverse lost its complete predecessor')
        prepared[name] = (prior, mode)
    discovery.unchanged(root, saved)
    with TemporaryDirectory(prefix='hia-bootstrap-fixed-controls-') as directory:
        stage = Path(directory).resolve()
        for name, (raw, mode) in prepared.items():
            path = stage / name
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open('xb') as stream:
                stream.write(raw)
            path.chmod(mode)
        original, old_proof, old_saved = fixed.capture(stage)
        if (fixed.identity(old_saved[fixed.SOURCE]) != fixed.CURRENT_SERVICE
                or fixed.identity(original) != fixed.HISTORICAL
                or old_proof['current_source_preparation']['current_semantics_qualified'] is not False):
            raise ValueError('fixed control view is not its original complete domain')
        fixed.unchanged(stage, old_saved)
        _verify(stage, prepared, complete=True)
        try:
            yield stage
        finally:
            _verify(stage, prepared, complete=True)
            fixed.unchanged(stage, old_saved)
            _verify(root, actual)
            discovery.unchanged(root, saved)


@contextmanager
def retained_class(namespace):
    """Bind original controls' data roots without replacing their functions."""
    from tests import hia_store_delivery_successor as delivery
    original = namespace['ROOT']
    with ExitStack() as stack:
        stage = stack.enter_context(fixed_source_view(original))
        stack.enter_context(mock.patch.object(support, 'ROOT', stage))
        stack.enter_context(mock.patch.object(delivery, 'ROOT', stage))
        stack.enter_context(mock.patch.object(delivery, 'RETAINED_READ',
                            stage / 'tests/fixtures/store_retained_read_successor.json'))
        stack.enter_context(mock.patch.object(delivery, 'COMPOSITION_SUCCESSOR',
                            stage / 'tests/fixtures/store_delivery_composition_successor.json'))
        namespace['ROOT'] = stage
        try:
            yield stage
        finally:
            namespace['ROOT'] = original
