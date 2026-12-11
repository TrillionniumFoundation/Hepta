"""Current report-consumer selection with exact retained comparison data.

The independent executable-release reader remains standard-library only. This
checkout observer checks its whole source relation and gives the old catalog
tests explicitly historical input data. It grants no native qualification.
"""
from __future__ import annotations

from contextlib import contextmanager
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest

from tools import hia_native_package_cli_history as capture_reader

ROOT = Path(__file__).resolve().parents[1]
SELF = 'tools/hia_current_phase_catalog_successor.py'
AUTHOR = 'tools/generate_hia_current_phase_catalog_successor.py'
TEST = 'tests/test_hia_current_phase_catalog_successor.py'
DOCUMENT = 'docs/HIA_CURRENT_PHASE_CATALOG_CONSUMER.md'
READER = 'tools/read_hia_exec_release.py'
CONTROL = 'tests/test_hia_cold_catalog_consumers.py'
METADATA = 'docs/HIA_NATIVE_SELFHOST_METADATA.json'
FIXTURE = 'tests/fixtures/hia_current_phase_catalog_reader_90b0.py.txt'
BASE_COMMIT = '589b7f63c4d0942660a85b42ebb1c3e651b4519b'
READER_PREDECESSOR = (66135, '1bef2b8985e2281c590c16fa0ffbb4fc52993dcfea6c0abd70bfe9a5f1930c7f')
RETAINED_CATALOG = (10674, '87686e9a518a7eec49575526e030ba8065910a50f183cb28154b55b5a429a36b')
CURRENT_CATALOG = (10674, '03a712b9fe260feeb2b87b7768d1a738c028ba32d8cd41deba967666265b9718')
CURRENT_METADATA = (142625, '03dbb90872448479c3fcb53ef9eb29348253e9d6ff4bd22dfc59922c71c86c8c')
CURRENT_PLAN = (64761, '2180a1c89a9fd72afd39916180e576405af998ebde22245fa04f080504a9db9f')
PLAN = 'examples/hia_bootstrap/cold_plans/reference-core.hiacases'
SCHEMA = 'hepta.hia.current-phase-catalog-consumer-successor.v1'
STATUS = 'SOURCE_CONSUMER_CHECKED_NATIVE_QUALIFICATION_HOLD'
_EXECUTED_SOURCE = Path(__file__).read_bytes()

ADDED_CONSTANTS = '''
# The retained C2 catalog above stays byte pinned. The v96 source profile has
# one exact reference-core plan successor and selects its own complete catalog.
BORROWED_U64_PHASE_CATALOG_PIN = {
    'bytes': 10674,
    'sha256': '03a712b9fe260feeb2b87b7768d1a738c028ba32d8cd41deba967666265b9718',
}
BORROWED_U64_PROFILE = 'selfhost-core-linux-x86_64-v96-borrowed-u64-flat'
RETAINED_C2_PROFILE = 'selfhost-core-linux-x86_64-v95-bounded-recursion'
'''
ADDED_FUNCTIONS = '''def reviewed_borrowed_u64_phase_catalog(entries):
    """Bind all current records and replay the single declared plan successor."""
    require(type(entries) is list and len(entries) == 60
            and all(type(row) is dict for row in entries),
            'reviewed native sixty-phase catalog required')
    raw = json.dumps(entries, sort_keys=True, separators=(',', ':'),
                     ensure_ascii=True, allow_nan=False).encode('utf-8')
    require(pin(raw) == BORROWED_U64_PHASE_CATALOG_PIN,
            'complete reviewed native phase catalog bytes differ')
    retained = [dict(row) for row in entries]
    require(retained[12]['id'] == 'reference-core'
            and retained[12]['node_count'] == 504
            and retained[12]['plan_sha256'] ==
                '2180a1c89a9fd72afd39916180e576405af998ebde22245fa04f080504a9db9f',
            'complete current reference-core successor differs')
    retained[12]['plan_sha256'] = 'c270d00e9486451cec0dcbddaaf2f9839a1818879537d449cefe82c948841125'
    return reviewed_phase_catalog(retained)


def selected_phase_catalog(entries, profile):
    """Select only the two explicit source profiles; preserve both full pins."""
    if profile == BORROWED_U64_PROFILE:
        return reviewed_borrowed_u64_phase_catalog(entries)
    require(profile == RETAINED_C2_PROFILE, 'unreviewed native phase source profile')
    return reviewed_phase_catalog(entries)


'''
CHANGES = (
    ('CURRENT_QUALIFICATION_NODES = 479890\n', 'CURRENT_QUALIFICATION_NODES = 479890\n' + ADDED_CONSTANTS),
    ('def pairs(values):\n', ADDED_FUNCTIONS + 'def pairs(values):\n'),
    ('    reviewed_phase_catalog(entries)\n', "    selected_phase_catalog(entries, contract['profile'])\n"),
)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def pin(raw):
    require(type(raw) is bytes, 'phase consumer requires complete immutable source bytes')
    return len(raw), sha256(raw).hexdigest()


def catalog_bytes(rows):
    return json.dumps(rows, sort_keys=True, separators=(',', ':'),
                      ensure_ascii=True, allow_nan=False).encode()


def compose_reader(before):
    require(pin(before) == READER_PREDECESSOR, 'complete retained phase reader differs')
    result = before
    for old, new in CHANGES:
        old, new = old.encode(), new.encode()
        require(result.count(old) == 1, 'phase consumer selection anchor differs')
        result = result.replace(old, new, 1)
    return result


def reader_predecessor(actual):
    result = actual
    pin(result)
    for old, new in reversed(CHANGES):
        old, new = old.encode(), new.encode()
        require(result.count(new) == 1, 'phase consumer complete inverse anchor differs')
        result = result.replace(new, old, 1)
    require(pin(result) == READER_PREDECESSOR and compose_reader(result) == actual,
            'phase consumer complete source inverse or forward replay differs')
    return result


def capture_current():
    from tools import hia_common_operator_successor as common
    from tools import hia_borrowed_u64_operator_profile as operator
    from tools import hia_borrowed_u64_cold_profile as borrowed
    from tools import read_hia_exec_release as reader
    capture = capture_reader._Capture(ROOT)
    require(capture.take(SELF) == _EXECUTED_SOURCE,
            'phase consumer observer differs from executing source')
    for module in (common, operator, borrowed):
        path = Path(module.__file__).resolve(strict=True)
        require(path.parent == ROOT / 'tools', 'phase consumer metadata helper came from another root')
        capture.take(path.relative_to(ROOT).as_posix())
    actual = capture.take(READER)
    previous = reader_predecessor(actual)
    require(Path(reader.__file__).resolve(strict=True) == ROOT / READER
            and capture.take(FIXTURE) == previous,
            'phase consumer complete source fixture differs')
    metadata = capture.take(METADATA)
    require(pin(metadata) == CURRENT_METADATA, 'phase consumer current metadata differs')
    current = json.loads(metadata)
    rows = current['native_cold_qualification']['phase_plan_catalog']
    require(pin(catalog_bytes(rows)) == CURRENT_CATALOG and pin(capture.take(PLAN)) == CURRENT_PLAN,
            'phase consumer current catalog or physical reference plan differs')
    u64 = operator.metadata_retained(common.metadata_operator(metadata))
    c2 = borrowed.metadata_predecessor(u64)
    retained_rows = json.loads(c2)['native_cold_qualification']['phase_plan_catalog']
    require(pin(catalog_bytes(retained_rows)) == RETAINED_CATALOG
            and reader.selected_phase_catalog(rows, current['profile']) == 479890,
            'phase consumer selected another full current catalog')
    capture.verify()
    return capture, actual, previous, metadata, u64


def observation():
    capture, actual, previous, metadata, u64 = capture_current()
    capture.verify()
    return {'schema': SCHEMA, 'status': STATUS, 'base_commit': BASE_COMMIT,
            'physical_reader': dict(zip(('bytes', 'sha256'), pin(actual))),
            'retained_reader': dict(zip(('bytes', 'sha256'), pin(previous))),
            'physical_metadata': dict(zip(('bytes', 'sha256'), pin(metadata))),
            'retained_u64_metadata': dict(zip(('bytes', 'sha256'), pin(u64))),
            'current_catalog': dict(zip(('bytes', 'sha256'), CURRENT_CATALOG)),
            'retained_catalog': dict(zip(('bytes', 'sha256'), RETAINED_CATALOG)),
            'phase_count': 60, 'qualification_nodes': 479890,
            'qualification_wall_limit_seconds': 180, 'cleanup_wall_limit_seconds': 3,
            'stdlib_reader_preserved': True, 'complete_reader_source_inverse_verified': True,
            'current_contract_overridden': False, 'native_execution_qualified': False,
            'cold_qualified': False, 'whole_native_delivery_qualified': False}


@contextmanager
def retained_catalog_view():
    """Keep current captures while materializing the complete old test data."""
    capture, actual, previous, metadata, u64 = capture_current()
    names = (
        CONTROL, 'tools/export_hia_native_cold_bootstrap.py',
        'tools/hia_borrowed_u64_cold_profile.py',
        'tests/fixtures/hia_cold_catalog_consumers/export_hia_native_cold_bootstrap_150231d.py.txt',
        'tests/fixtures/hia_cold_catalog_consumers/read_hia_exec_release_150231d.py.txt',
    )
    prepared = {name: capture.take(name) for name in names}
    prepared.update({READER: previous, METADATA: u64})
    capture.verify()
    with TemporaryDirectory(prefix='hia-retained-catalog-consumer-data-') as directory:
        stage = Path(directory).resolve()
        for name, raw in prepared.items():
            path = stage / name
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open('xb') as output:
                output.write(raw)
            path.chmod(0o644)
        materialized = capture_reader._Capture(stage)
        for name, raw in prepared.items():
            require(materialized.take(name) == raw, 'retained phase comparison data differs')
        try:
            yield stage
        finally:
            materialized.verify()
            capture.verify()


class RetainedCatalogSuite(unittest.TestSuite):
    def __init__(self, suite, namespace):
        super().__init__([suite])
        self.namespace = namespace

    def run(self, result, debug=False):
        namespace = self.namespace
        saved = {name: namespace[name] for name in ('ROOT', 'FIXTURES', 'reader')}
        require(saved['ROOT'] == ROOT and Path(namespace['__file__']).resolve() == ROOT / CONTROL,
                'retained catalog suite selected another actual test module')
        with retained_catalog_view() as stage:
            proxy = SimpleNamespace(**dict(vars(saved['reader']), __file__=str(stage / READER)))
            namespace.update(ROOT=stage, FIXTURES=stage / 'tests/fixtures/hia_cold_catalog_consumers', reader=proxy)
            nested = getattr(result, '_testRunEntered', False)
            try:
                super().run(result, debug=debug)
            finally:
                # An outer multi-module suite would otherwise defer the last
                # class cleanup until after this named data view is gone.
                if nested:
                    self._tearDownPreviousClass(None, result)
                    self._handleModuleTearDown(result)
                    result._previousTestClass = None
                intact = namespace['ROOT'] == stage and namespace['reader'] is proxy
                namespace.update(saved)
                require(intact, 'retained catalog suite input selection changed')
        return result


def retained_catalog_suite(suite, namespace):
    selected = RetainedCatalogSuite(suite, namespace)
    require(selected.countTestCases() == suite.countTestCases(),
            'retained catalog suite changed the original method count')
    return selected
