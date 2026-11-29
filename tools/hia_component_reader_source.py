"""Bind the extended component reader to its complete retained source relation.

The current reader remains the executed implementation. Recovered older bytes
are comparison data only; this receipt grants no caller or native qualification.
"""
from hashlib import sha256
import json
import os
from pathlib import Path
import stat

SOURCE = 'tools/hia_component_reader_source.py'
COMPONENT = 'tests/hia_component_authoring_history.py'
HISTORY = 'tests/hia_installed_resource_history.py'
FIXTURE = 'tests/fixtures/hia_installed_resource_component_history_v1.json'
ORIGINAL = {'bytes': 8216, 'sha256': '123e60ae86247238f758979f0022aefbbe584835afad19a43e9410f9c7b371f3'}
CURRENT = {'bytes': 8720, 'sha256': '50dc9ccf3cfca3f157fa4abdcac099e2b4c3a43879e25319f970d86ebf4d049a'}
HISTORY_PIN = {'bytes': 17692, 'sha256': 'f981d0522dfe72668fcd0669b68b79a024be1f62dc533300b1265bc81148c2f3'}
FIXTURE_PIN = {'bytes': 1142, 'sha256': 'dd3169a58463be8e4e8b7c37d78e1dd34d2f56dbf7e87dfc7263538fcc6ceb18'}


def pin(raw):
    if type(raw) is not bytes:
        raise ValueError('component reader source must be complete immutable bytes')
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}


def _physical(path):
    path = Path(path).absolute()
    if '..' in path.parts:
        raise ValueError('component reader input is not a normalized physical path')
    directory = os.open(path.anchor, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    leaf = None
    try:
        for part in path.parts[1:-1]:
            following = os.open(part, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW,
                                dir_fd=directory)
            os.close(directory)
            directory = following
        leaf = os.open(path.name, os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW,
                       dir_fd=directory)
        before = os.fstat(leaf)
        if (not stat.S_ISREG(before.st_mode) or before.st_nlink != 1
                or not 0 <= before.st_size <= 1 << 20):
            raise ValueError('component reader input must be one bounded regular file')
        with os.fdopen(leaf, 'rb') as stream:
            leaf = None
            raw = stream.read(before.st_size + 1)
            after = os.fstat(stream.fileno())
        fields = ('st_dev', 'st_ino', 'st_mode', 'st_nlink', 'st_size',
                  'st_mtime_ns', 'st_ctime_ns')
        if len(raw) != before.st_size or any(
                getattr(before, key) != getattr(after, key) for key in fields):
            raise ValueError('component reader input changed during physical capture')
        return raw, stat.S_IMODE(before.st_mode)
    except OSError as error:
        raise ValueError('component reader physical input is unavailable: ' + str(path)) from error
    finally:
        if leaf is not None:
            os.close(leaf)
        os.close(directory)


_EXECUTED_PATH = Path(__file__).absolute()
_EXECUTED_SOURCE, _EXECUTED_MODE = _physical(_EXECUTED_PATH)


def _verify_executed_source():
    origin = globals().get('__file__')
    if (type(origin) is not str or Path(origin).absolute() != _EXECUTED_PATH
            or _physical(_EXECUTED_PATH) != (_EXECUTED_SOURCE, _EXECUTED_MODE)):
        raise ValueError('component reader differs from its complete import-time source')


class Admission:
    def __init__(self, root, take):
        self.root = Path(root).absolute()
        if self.root != self.root.resolve(strict=True):
            raise ValueError('component reader root is redirected')
        self.take = take
        self.captured = {}
        self.loaded = {}
        self.sealed = None
        self.review_raw = None
        self.scope = None

    def read(self, path):
        path = Path(path).absolute()
        try:
            name = path.relative_to(self.root).as_posix()
        except ValueError as error:
            raise ValueError('component reader input escaped its explicit root') from error
        actual = _physical(path)
        raw = self.take(path)
        if (type(raw) is not bytes or raw != actual[0]
                or name in self.captured and self.captured[name] != actual):
            raise ValueError('component reader capture differs from its physical source')
        self.captured[name] = actual
        return raw

    def bind(self, name, module):
        origin = getattr(module, '__file__', None)
        if type(origin) is not str:
            raise ValueError('component reader execution has no physical source')
        path = Path(origin).absolute()
        physical = _physical(path)
        if physical[0] != self.captured[name][0]:
            raise ValueError('component reader executed a foreign source')
        self.loaded[name] = (path, physical)

    def seal(self):
        self.scope = (self.root, self.take)
        self.sealed = (tuple(sorted(self.captured.items())),
                       tuple(sorted(self.loaded.items())))
        self.review_raw = json.dumps({
            'schema': 'hepta.hia.component-reader-source.v1',
            'physical': CURRENT, 'comparison': ORIGINAL,
            'inputs': {name: pin(raw) for name, (raw, _) in sorted(self.captured.items())},
            'historical_bytes_executed': False,
            'original_caller_qualification_transferred': False,
            'native_distribution_qualified': False,
        }, sort_keys=True, separators=(',', ':'))
        verify_unchanged(self)

    @property
    def review(self):
        return json.loads(self.review_raw)


def verify_unchanged(admission):
    if admission is None:
        return
    _verify_executed_source()
    if type(admission) is not Admission or admission.sealed is None:
        raise ValueError('component reader admission is not sealed')
    if (tuple(sorted(admission.captured.items())),
            tuple(sorted(admission.loaded.items()))) != admission.sealed:
        raise ValueError('component reader capture aliases changed')
    if admission.root != admission.scope[0] or admission.take is not admission.scope[1]:
        raise ValueError('component reader captured scope changed')
    expected = dict(admission.sealed[0])
    # Finish all caller callbacks before the final direct physical read. A late
    # callback cannot change an earlier file after its last custody check.
    for name, (raw, _) in expected.items():
        if admission.take(admission.root / name) != raw:
            raise ValueError('component reader source changed at terminal callback')
    for name, value in expected.items():
        if _physical(admission.root / name) != value:
            raise ValueError('component reader source changed at terminal readback')
    for name, (path, value) in admission.sealed[1]:
        if _physical(path) != value or value[0] != expected[name][0]:
            raise ValueError('component reader loaded source changed at terminal readback')
    _verify_executed_source()


def prepare(root, data, *, take=Path.read_bytes):
    """Admit only the complete 8720-byte extension against its unchanged 8216-byte predecessor."""
    _verify_executed_source()
    if pin(data) != CURRENT:
        raise ValueError('unrecognized complete extended component reader')
    state = Admission(root, take)
    if state.read(state.root / COMPONENT) != data:
        raise ValueError('component reader argument differs from the selected physical source')
    for name, fixed in ((HISTORY, HISTORY_PIN), (FIXTURE, FIXTURE_PIN)):
        if pin(state.read(state.root / name)) != fixed:
            raise ValueError('component reader fixed source-history authority changed: ' + name)
    if state.read(state.root / SOURCE) != _EXECUTED_SOURCE:
        raise ValueError('component reader selected source differs from its import-time source')
    from tests import hia_component_authoring_history as component
    from tests import hia_installed_resource_history as history
    import sys
    for name, module in ((SOURCE, sys.modules[__name__]),
                         (COMPONENT, component), (HISTORY, history)):
        state.bind(name, module)
    original = history.component_authoring_predecessor(
        COMPONENT, data, root=state.root, take=state.read)
    if pin(original) != ORIGINAL:
        raise ValueError('complete component reader predecessor differs')
    state.seal()
    return original, state
