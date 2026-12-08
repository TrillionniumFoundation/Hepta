"""Prepare exact historical Bootstrap matrix data from current physical sources.

The retained diagnostic/installed readers and their fixed authorities stay
unchanged. Only this test-data adapter unwraps the separately reviewed current
callers; no reconstructed test module or product source is executed here.
"""
from hashlib import sha256
import importlib
import json
from pathlib import Path
import stat


SELF = 'tests/hia_bootstrap_historical_matrix.py'
_EXECUTED_PATH = Path(__file__).resolve(strict=True)
_EXECUTED_SOURCE = _EXECUTED_PATH.read_bytes()
TOOLS = 'tests/test_hia_agent_native_tools.py'
PROOF = 'tests/test_hia_agent_native_proof_contract.py'
JOURNAL = 'tests/test_hia_agent_journal_native.py'
AUTHORITY = 'tests/fixtures/hia_service_bootstrap_original_r12/caller-scopes.json'
AUTHORITY_PIN = {'bytes': 28102, 'sha256': 'b8056f8c056409952ff219d4e1b789d40d754de4718023c9fcb467c02c893af4'}
DEADLINE_CURRENT = {'bytes': 57234, 'sha256': 'fb115d1cd664cbecf0825591b487895b51ae7022e00d409fd5f5752a1c477769'}
DEADLINE_FIXTURE_READER = 'tools.hia_agent_deadline_fixture_source_history'
CURRENT = {
    TOOLS: {'bytes': 57719, 'sha256': 'dc45d1f6f0ab0106b1fbcf01bd8d5165cac4be07cfaf157099f0a261105f19eb'},
    PROOF: {'bytes': 25975, 'sha256': 'b11263806603e5c3c28c14f2ff5a3633bdf18405444744cdac99d2c013936bcb'},
    JOURNAL: {'bytes': 49278, 'sha256': 'ddbde0d7acad16eb5b5229078dafe53e93cc527377de95951f047f27a9c32d64'},
}
REVIEWED = {
    TOOLS: {'bytes': 46518, 'sha256': 'b98c24327639363d266eb5e263c042e0a20d82a8f2e8cc08ffafb8f34f73f355'},
    PROOF: {'bytes': 23396, 'sha256': '0a9a3feb8444d33ec97afb4259a847cd6b738fc3a77cf07980b4772096c112a6'},
    JOURNAL: {'bytes': 48798, 'sha256': '7d5cebde72523ade809346a30916a48611e18a157230b4f2f6129c0d16b8715c'},
}
READERS = {
    DEADLINE_FIXTURE_READER: (4697, 'dca374a29554acfa0fd3768c43771fc1acfd4716a212bca39e8c699015efb9f5'),
    'tools.hia_agent_deadline_source_history': (13604, 'f2ba8868d80e0902842965eb0b1cf376f0253e460e223df80a22ae8f99637cf8'),
    'tools.hia_agent_proof_source_history': (4000, '96cbd4f82fd93212e7dd726aaecb575c0390b4223b2a86e8cefc9b6ede5f92b7'),
    'tools.hia_scoped_caller_source_history': (7154, '608b2a291cfe41d5314d15da320d835c03ee5453b9987e76d383a80ce94fe773'),
    'tools.hia_caller_view_source_history': (12966, 'b3d3046167f13d7a5a61e07c64b7159f2c670beabf4ef5141e1997f087da59e5'),
    'tools.hia_native_cold_caller_history': (44659, '0beac4d7b6f9ca0f87aa7b8f6b63cf2ec0a234228e7358d8ff0f33f8e78ee6e1'),
    'tests.hia_installed_distribution_history': (5991, '383bb1438318495782d0112349fe1be7284b7034093949f394cf658aba787fdb'),
    'tests.hia_historical_diagnostic_controls': (8738, '8afce85916d74d45fb3f2f984dd4898ea54e3dcc97947037f22fd2c2f7e96824'),
}


def pin(raw):
    if type(raw) is not bytes:
        raise ValueError('historical Bootstrap input must be complete immutable bytes')
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}


class _Capture:
    def __init__(self, root, take=Path.read_bytes):
        self.root = Path(root).resolve(strict=True)
        self.read = take
        self.saved = {}
        if (self.take(self.root / SELF) != _EXECUTED_SOURCE
                or _EXECUTED_PATH.read_bytes() != _EXECUTED_SOURCE):
            raise ValueError('historical Bootstrap executing data adapter changed')

    def take(self, path):
        path = Path(path)
        name = path.relative_to(self.root).as_posix()
        if name in ('', '.') or any(part in ('', '.', '..', '.git') for part in name.split('/')):
            raise ValueError('historical Bootstrap input escaped its source root')
        current = path
        while current != self.root:
            if stat.S_ISLNK(current.lstat().st_mode):
                raise ValueError('historical Bootstrap input uses a symlink')
            current = current.parent
        before = path.lstat()
        if not stat.S_ISREG(before.st_mode) or before.st_nlink != 1:
            raise ValueError('historical Bootstrap input is not a private regular source')
        raw = self.read(path)
        pin(raw)
        after = path.lstat()
        stamp = lambda item: (item.st_dev, item.st_ino, item.st_mode, item.st_nlink,
                              item.st_size, item.st_mtime_ns, item.st_ctime_ns)
        if (stamp(before) != stamp(after) or len(raw) != before.st_size
                or path.read_bytes() != raw):
            raise ValueError('historical Bootstrap source changed during capture')
        if name in self.saved and self.saved[name] != raw:
            raise ValueError('historical Bootstrap source changed between captures')
        self.saved[name] = raw
        return raw

    def current(self, name, supplied):
        actual = self.take(self.root / name)
        expected = (DEADLINE_CURRENT if name == TOOLS and pin(actual) == DEADLINE_CURRENT
                    else CURRENT[name])
        if supplied != actual or pin(actual) != expected:
            raise ValueError('historical Bootstrap supplied source is not its complete current file')
        return actual

    def reader(self, module_name):
        raw = self.take(self.root / (module_name.replace('.', '/') + '.py'))
        length, digest = READERS[module_name]
        if pin(raw) != {'bytes': length, 'sha256': digest}:
            raise ValueError('historical Bootstrap complete source reader changed')
        module = importlib.import_module(module_name)
        if Path(module.__file__).read_bytes() != raw:
            raise ValueError('historical Bootstrap imported another source reader')
        return module

    def verify(self):
        for name, raw in tuple(self.saved.items()):
            if self.take(self.root / name) != raw:
                raise ValueError('historical Bootstrap input changed at terminal reread')


def _additive_predecessor(capture, name, physical):
    selected = physical
    if name == TOOLS:
        if pin(selected) == CURRENT[TOOLS]:
            fixture = capture.reader(DEADLINE_FIXTURE_READER)
            helper = capture.take(capture.root / fixture.SELF)
            if (fixture.SELF != DEADLINE_FIXTURE_READER.replace('.', '/') + '.py'
                    or fixture.CALLER != TOOLS or fixture.CURRENT != CURRENT[TOOLS]
                    or fixture.PRIOR != DEADLINE_CURRENT):
                raise ValueError('historical Bootstrap deadline successor relation endpoints differ')
            fixture.verify_executed_source(helper)
            selected, _ = fixture.predecessor(selected)
        if pin(selected) != DEADLINE_CURRENT:
            raise ValueError('historical Bootstrap complete deadline predecessor differs')
    module = ('tools.hia_agent_deadline_source_history' if name == TOOLS
              else 'tools.hia_agent_proof_source_history')
    addition = capture.reader(module)
    helper = capture.take(capture.root / addition.SELF)
    addition.verify_executed_source(helper)
    prior, _ = addition.predecessor(selected)

    def take(path):
        raw = capture.take(path)
        if Path(path) == capture.root / name:
            if raw != physical:
                raise ValueError('historical Bootstrap additive input changed between layers')
            return prior
        return raw

    scoped = capture.reader('tools.hia_scoped_caller_source_history')
    result, review = scoped.predecessor(
        capture.root, name, prior, scoped.ORIGINAL[name], take=take)
    if review is None or pin(result) != REVIEWED[name]:
        raise ValueError('historical Bootstrap additive chain lost its complete old endpoint')
    return result


def diagnostic_predecessor(root, raw):
    """Return the exact 46,518-byte diagnostic fixture, never current code."""
    capture = _Capture(root)
    try:
        physical = capture.current(TOOLS, raw)
        return _additive_predecessor(capture, TOOLS, physical)
    finally:
        capture.verify()


MATRIX_SOURCES = (
    'tests/test_hia_service_bootstrap_caller_admission.py',
    'tests/test_hia_service_bootstrap_caller_readback.py',
    'tests/test_hia_service_bootstrap_journal_preparation.py',
)
MATRIX_FIXTURE = 'tests/fixtures/hia_bootstrap_historical_matrix_sources_v1.json'
MATRIX_FIXTURE_PIN = {'bytes': 4185,
    'sha256': '56a5b08157e3ed0bec5bc737098c2484eed6e4ad91826cc385f149d39fcf41d1'}
PAIR_SOURCES = ('tools/qualify_hia_service_bootstrap_callers.py',
                'tools/read_hia_service_bootstrap.py')
PAIR_FIXTURE = 'tests/fixtures/hia_bootstrap_current_caller_reader_sources_v1.json'
PAIR_FIXTURE_PIN = {'bytes': 25649,
    'sha256': 'b31cb5b0d97d285eae21fa4922ec85ab8472ffecaec88a2c010df6f206d24bc8'}


def _pairs(rows):
    value = {}
    for key, item in rows:
        if key in value:
            raise ValueError('historical Bootstrap source relation repeats a field')
        value[key] = item
    return value


def _apply_splices(raw, splices, *, reverse=False):
    """Apply only the already pinned relation; every replaced byte must match."""
    direction, replacement = ('new', 'old') if reverse else ('old', 'new')
    out, position = bytearray(), 0
    for row in splices:
        if set(row) != {'old_offset', 'new_offset', 'old_hex', 'new_hex'}:
            raise ValueError('historical Bootstrap source splice fields differ')
        start = row[direction + '_offset']
        old = bytes.fromhex(row[direction + '_hex'])
        new = bytes.fromhex(row[replacement + '_hex'])
        if (type(start) is not int or start < position or start > len(raw)
                or raw[start:start + len(old)] != old):
            raise ValueError('historical Bootstrap source splice differs')
        out.extend(raw[position:start])
        out.extend(new)
        position = start + len(old)
    out.extend(raw[position:])
    return bytes(out)


def _complete_source_predecessors(root, names, *, fixture, expected, sources, take):
    """Separate physical capture from the exact complete historical data view."""
    selected = set(names).intersection(sources)
    if not selected:
        return {}, None
    capture = _Capture(root, take)
    merged = custody = None
    try:
        frozen = capture.take(capture.root / fixture)
        if pin(frozen) != expected:
            raise ValueError('historical Bootstrap complete source authority changed')
        relation = json.loads(frozen, object_pairs_hook=_pairs)
        if set(relation['files']) != set(sources):
            raise ValueError('historical Bootstrap complete source group differs')
        physical = {name: capture.take(capture.root / name) for name in sources}
        observed = {name: pin(raw) for name, raw in physical.items()}
        prior = {name: row['original'] for name, row in relation['files'].items()}
        current = {name: row['current'] for name, row in relation['files'].items()}
        if observed == prior:
            return {}, None
        relation_inputs = physical
        if observed != current:
            if tuple(sources) != PAIR_SOURCES:
                raise ValueError('historical Bootstrap complete source group is mixed or unreviewed')
            from tools import hia_merge_source_history as merged
            relation_inputs, custody = merged.source_predecessors(
                capture.root, physical, current, take=capture.take)
            merged_rows = merged.relation(capture.saved[merged.FIXTURE])['entries']
            complete_current = {
                name: ({key: merged_rows[name]['current'][key] for key in ('bytes', 'sha256')}
                       if name in merged_rows else current[name]) for name in sources}
            if (observed != complete_current
                    or {name: pin(raw) for name, raw in relation_inputs.items()} != current):
                raise ValueError('historical Bootstrap complete source group is mixed or unreviewed')
        restored = {}
        for name, row in relation['files'].items():
            old = _apply_splices(relation_inputs[name], row['splices'], reverse=True)
            if (pin(old) != prior[name]
                    or _apply_splices(old, row['splices']) != relation_inputs[name]):
                raise ValueError('historical Bootstrap complete source replay differs')
            restored[name] = old
        return {name: restored[name] for name in selected}, {
            'schema': relation['schema'], 'scope': relation['scope'],
            'reader': {'path': SELF, **pin(_EXECUTED_SOURCE)},
            'authority': {'path': fixture, **pin(frozen)},
            'complete_physical_sources': observed,
            'complete_fixed_relation_inputs': current,
            'merged_source_data': (None if custody is None else
                                   json.loads(json.dumps(custody.review))),
            'complete_original_sources': prior,
            'complete_inverse_and_forward_replay_verified': True,
            'physical_capture_rewritten': False,
            'current_product_execution_qualified': False,
            'whole_native_stack_qualified': False,
        }
    finally:
        capture.verify()
        if custody is not None:
            merged.verify_source_predecessors(custody)


def matrix_source_predecessors(root, names, *, take=Path.read_bytes):
    return _complete_source_predecessors(
        root, names, fixture=MATRIX_FIXTURE, expected=MATRIX_FIXTURE_PIN,
        sources=MATRIX_SOURCES, take=take)


def caller_pair_source_predecessors(root, names, *, take=Path.read_bytes):
    if set(names).intersection(PAIR_SOURCES) != set(PAIR_SOURCES):
        raise ValueError('historical Bootstrap source pair omitted its independent reader')
    return _complete_source_predecessors(
        root, names, fixture=PAIR_FIXTURE, expected=PAIR_FIXTURE_PIN,
        sources=PAIR_SOURCES, take=take)


def historical_bootstrap_dependencies(root, sources, scopes):
    """Feed the unchanged original matrix adapter its exact old proof data."""
    capture = _Capture(root)
    try:
        frozen = capture.take(capture.root / AUTHORITY)
        if pin(frozen) != AUTHORITY_PIN or json.loads(frozen)['scopes'] != scopes:
            raise ValueError('historical Bootstrap complete original authority differs')
        physical = capture.current(PROOF, sources[PROOF])
        sources[PROOF] = _additive_predecessor(capture, PROOF, physical)
        if pin(sources[PROOF]) != scopes['ordinary']['files'][PROOF]:
            raise ValueError('historical Bootstrap proof fixture differs from its old authority')
        original = capture.reader('tests.hia_historical_diagnostic_controls')
        original.historical_bootstrap_dependencies(capture.root, sources, scopes)
        if pin(sources[PROOF]) != REVIEWED[PROOF]:
            raise ValueError('historical Bootstrap old adapter changed the fixed proof endpoint')
    finally:
        capture.verify()


def journal_preparation_predecessor(root, raw):
    """Return the unchanged Journal preparation fixture via its complete chain."""
    capture = _Capture(root)
    journal_history = cold_history = None
    caller_view = native_cold = None
    try:
        physical = capture.current(JOURNAL, raw)
        caller_view = capture.reader('tools.hia_caller_view_source_history')
        projected, journal_history = caller_view.prepare(
            capture.root, {JOURNAL: physical}, take=capture.take)
        if journal_history is None:
            raise ValueError('historical Bootstrap Journal caller relation is absent')
        native_cold = capture.reader('tools.hia_native_cold_caller_history')
        projected, cold_history = native_cold.prepare(
            capture.root, projected, take=journal_history['prior_take'])
        if cold_history is None:
            raise ValueError('historical Bootstrap Journal cold relation is absent')
        installed = capture.reader('tests.hia_installed_distribution_history')
        result = installed.predecessor(JOURNAL, projected[JOURNAL],
            root=capture.root, take=cold_history['prior_take'])
        if pin(result) != REVIEWED[JOURNAL]:
            raise ValueError('historical Bootstrap Journal chain lost its fixed old endpoint')
        return result
    finally:
        if cold_history is not None:
            native_cold.verify_unchanged(cold_history)
        if journal_history is not None:
            caller_view.verify_unchanged(journal_history)
        capture.verify()
