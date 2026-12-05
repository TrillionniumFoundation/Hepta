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
CURRENT = {
    TOOLS: {'bytes': 58298, 'sha256': '807ec3a9c8c46e482e94efa401734811f00a5d401e958207833053e61e2034d3'},
    PROOF: {'bytes': 25975, 'sha256': 'b11263806603e5c3c28c14f2ff5a3633bdf18405444744cdac99d2c013936bcb'},
    JOURNAL: {'bytes': 49278, 'sha256': 'ddbde0d7acad16eb5b5229078dafe53e93cc527377de95951f047f27a9c32d64'},
}
REVIEWED = {
    TOOLS: {'bytes': 46518, 'sha256': 'b98c24327639363d266eb5e263c042e0a20d82a8f2e8cc08ffafb8f34f73f355'},
    PROOF: {'bytes': 23396, 'sha256': '0a9a3feb8444d33ec97afb4259a847cd6b738fc3a77cf07980b4772096c112a6'},
    JOURNAL: {'bytes': 48798, 'sha256': '7d5cebde72523ade809346a30916a48611e18a157230b4f2f6129c0d16b8715c'},
}
READERS = {
    'tools.hia_agent_deadline_source_history': (18808, '68b03d2222d7a75e317afab1f20729608fe0a0afbcad311db5431b2531adb3a9'),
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
        if supplied != actual or pin(actual) != CURRENT[name]:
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
    module = ('tools.hia_agent_deadline_source_history' if name == TOOLS
              else 'tools.hia_agent_proof_source_history')
    addition = capture.reader(module)
    helper = capture.take(capture.root / addition.SELF)
    addition.verify_executed_source(helper)
    prior, _ = addition.predecessor(physical)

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


# The original pair fixture remains fixed; this complete relation only removes
# the new deadline fixture/source-reader pins before that unchanged inverse.
PAIR_DEADLINE_SUCCESSOR = {'tools/qualify_hia_service_bootstrap_callers.py': {'original': {'bytes': 34301, 'sha256': '43effb9a2a12cc55464b1c5a132d4bd0e2ae3fc17b28497fc974706ea1fd2670'}, 'current': {'bytes': 34301, 'sha256': '28c603cb4cd7725a3db527b616305ae374da24cbe8759e38f0948582d9202559'}, 'splices': [{'old_offset': 2965, 'new_offset': 2965, 'old_hex': '5f444541444c494e455f43555252454e54203d207b226279746573223a2035373233342c0a2020202022736861323536223a202266623131356431636436363463626563663038323535393162343837383935623531616537303232653030643430396664356635373532613163343737373639227d0a', 'new_hex': '5f444541444c494e455f43555252454e54203d207b226279746573223a2035383239382c0a2020202022736861323536223a202238303765633361396338633436653438326539346566613430313733343831316630306135643430316539353832303738333330353365363165323033346433227d0a'}, {'old_offset': 3149, 'new_offset': 3149, 'old_hex': '5f444541444c494e455f484953544f52595f50494e203d207b226279746573223a2031333630342c0a2020202022736861323536223a202266326261383836386438306530393032383432393635656230623163663337366630323533653436306532323364663830613232616538663939363337636638227d0a', 'new_hex': '5f444541444c494e455f484953544f52595f50494e203d207b226279746573223a2031383830382c0a2020202022736861323536223a202236386230336432323232643761373565333137616661623166323037323936303866653061306166626361643331316462353433316232353331616462336139227d0a'}]}, 'tools/read_hia_service_bootstrap.py': {'original': {'bytes': 139800, 'sha256': 'd191fb050d1dc26beea027cb57a00ffcbb37eba2b1a68dca3e6668a49e72ffee'}, 'current': {'bytes': 139800, 'sha256': 'f194508a2fed79d10d6ff40e44566cd1636322584856af477a5874c727aa5759'}, 'splices': [{'old_offset': 106119, 'new_offset': 106119, 'old_hex': '5f444541444c494e455f43555252454e54203d207b226279746573223a2035373233342c0a2020202022736861323536223a202266623131356431636436363463626563663038323535393162343837383935623531616537303232653030643430396664356635373532613163343737373639227d0a', 'new_hex': '5f444541444c494e455f43555252454e54203d207b226279746573223a2035383239382c0a2020202022736861323536223a202238303765633361396338633436653438326539346566613430313733343831316630306135643430316539353832303738333330353365363165323033346433227d0a'}, {'old_offset': 106303, 'new_offset': 106303, 'old_hex': '5f444541444c494e455f484953544f52595f50494e203d207b226279746573223a2031333630342c0a2020202022736861323536223a202266326261383836386438306530393032383432393635656230623163663337366630323533653436306532323364663830613232616538663939363337636638227d0a', 'new_hex': '5f444541444c494e455f484953544f52595f50494e203d207b226279746573223a2031383830382c0a2020202022736861323536223a202236386230336432323232643761373565333137616661623166323037323936303866653061306166626361643331316462353433316232353331616462336139227d0a'}]}}


def _complete_source_predecessors(root, names, *, fixture, expected, sources, take):
    """Separate physical capture from the exact complete historical data view."""
    selected = set(names).intersection(sources)
    if not selected:
        return {}, None
    capture = _Capture(root, take)
    try:
        frozen = capture.take(capture.root / fixture)
        if pin(frozen) != expected:
            raise ValueError('historical Bootstrap complete source authority changed')
        relation = json.loads(frozen, object_pairs_hook=_pairs)
        if set(relation['files']) != set(sources):
            raise ValueError('historical Bootstrap complete source group differs')
        physical = {name: capture.take(capture.root / name) for name in sources}
        observed = {name: pin(raw) for name, raw in physical.items()}
        comparison = dict(physical)
        fixture_successor = None
        if sources == PAIR_SOURCES:
            wanted = {name: row['current'] for name, row in PAIR_DEADLINE_SUCCESSOR.items()}
            if observed == wanted:
                comparison = {}
                for name, row in PAIR_DEADLINE_SUCCESSOR.items():
                    old = _apply_splices(physical[name], row['splices'], reverse=True)
                    if (pin(old) != row['original']
                            or _apply_splices(old, row['splices']) != physical[name]):
                        raise ValueError('Bootstrap deadline pair successor replay differs')
                    comparison[name] = old
                fixture_successor = {
                    'scope': 'EXACT_DEADLINE_FIXTURE_PAIR_DATA_ONLY',
                    'complete_physical_sources': observed,
                    'complete_pre_fixture_sources': {
                        name: pin(raw) for name, raw in comparison.items()},
                    'complete_inverse_and_forward_replay_verified': True,
                    'physical_capture_rewritten': False,
                    'current_product_execution_qualified': False}
        compared = {name: pin(raw) for name, raw in comparison.items()}
        prior = {name: row['original'] for name, row in relation['files'].items()}
        current = {name: row['current'] for name, row in relation['files'].items()}
        if compared == prior:
            return {}, None
        if compared != current:
            raise ValueError('historical Bootstrap complete source group is mixed or unreviewed')
        restored = {}
        for name, row in relation['files'].items():
            old = _apply_splices(comparison[name], row['splices'], reverse=True)
            if (pin(old) != prior[name]
                    or _apply_splices(old, row['splices']) != comparison[name]):
                raise ValueError('historical Bootstrap complete source replay differs')
            restored[name] = old
        return {name: restored[name] for name in selected}, {
            'schema': relation['schema'], 'scope': relation['scope'],
            'reader': {'path': SELF, **pin(_EXECUTED_SOURCE)},
            'authority': {'path': fixture, **pin(frozen)},
            'complete_physical_sources': observed,
            'complete_comparison_sources': compared,
            'deadline_fixture_pair_source_relation': fixture_successor,
            'complete_original_sources': prior,
            'complete_inverse_and_forward_replay_verified': True,
            'physical_capture_rewritten': False,
            'current_product_execution_qualified': False,
            'whole_native_stack_qualified': False,
        }
    finally:
        capture.verify()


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
