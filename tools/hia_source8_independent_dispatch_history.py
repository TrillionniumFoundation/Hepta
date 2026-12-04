"""Exact independent-dispatch sources before the retained Source8 readers.

The current interpreter and its tests remain physical inputs. Only the two
complete predecessor files are placed in a private data projection before the
unchanged binding and builder readers run. This is source history, never a
qualification of current interpreter execution or the native performance gate.
"""
from __future__ import annotations
from hashlib import sha256
import json
import os
from pathlib import Path
import stat
from tempfile import TemporaryDirectory

SELF = 'tools/hia_source8_independent_dispatch_history.py'
FIXTURE = 'tests/fixtures/hia_source8_independent_dispatch_history_v1.json'
FIXTURE_PIN = {'bytes': 18365, 'sha256': 'da275c073aa0533366427ced4c5eb60c18f8b4d00d37c48151a0c33389ec1adf'}
READER = 'tools/hia_source8_dispatch_binding_history.py'
ENGINE = 'tools/hia_frozen_component_sources.py'
BUILDER = 'tools/build_hia_service_bootstrap.py'
BUILDER_PRIOR = {'bytes': 30952, 'sha256': 'd0e5f770166ed9bfb7834ccc1834404d50b1f2b7ff4e1b6172ca113813ce03f8'}
DISPATCH = 'hepta/hia_program_runtime_dispatch.py'
DISPATCH_TEST = 'tests/test_hia_program_runtime_dispatch.py'
CURRENT = {
    DISPATCH: {'bytes': 25625, 'sha256': '0031f9f93d212b4aba49f68a2d025d8a20cebaff2bc60ce6b4aadf38830c0df2'},
    DISPATCH_TEST: {'bytes': 24923, 'sha256': 'bbdd0d3fd5e2adda55b60b178e4c1895fbd69ddc701a0b837c36ac48c4477bb2'},
}
PRIOR = {
    DISPATCH: {'bytes': 23556, 'sha256': 'e81ed17349ca0e62e3a6d8d08a4ab0eab178d14d513ce93536e70fcf5db01264'},
    DISPATCH_TEST: {'bytes': 23890, 'sha256': 'be4fed7c5f6f7d956e5509184f7dce9a1143f1d3c04923f8ee39eae371f76367'},
}
AUTHORITIES = {
    READER: {'bytes': 17986, 'sha256': '05ae792931ef8ce76bdc4e6233871e79333e49046ea219f7f21bf2288e5d801f'},
    'tests/fixtures/hia_source8_dispatch_runtime_binding_v1.json': {'bytes': 1239, 'sha256': 'e262e7e4a1da8f35a13bd96e6b393709c87c53222321c5c4dca2ebf71872d1bc'},
    'hepta/hia_program_runtime.py': {'bytes': 52550, 'sha256': '639eb998926598a5af1268098667c419591c3b5da983f008d30e6f9c01f226ca'},
    'tools/hia_source8_builder_history.py': {'bytes': 10320, 'sha256': '917d3cec041891638f71f48ac931bbf3a7476ff297a062070d1dbc5d3afc185f'},
    'tests/fixtures/hia_source8_builder_successor_v1.json': {'bytes': 1892, 'sha256': '9cd63e6395238b5e0c8874649ac3969a2203cfc83d5a6c553cced4ae4f6825b1'},
    ENGINE: {'bytes': 15561, 'sha256': '60a30ab07d6c58ef0523531636a3250cc9e75402bffe75a07115012efa5d0774'},
    BUILDER: {'bytes': 31169, 'sha256': 'f2ebc4b904ad8b34ff4dac8cb9268edfcb7cf71279ce217d536fbd894648dbc6'},
    'tests/hia_runtime_dispatch_source_history.py': {'bytes': 4743, 'sha256': '6dbb1a3eb0f6790193335164a5992a35901d3a256be979644cd57f21fad2fa13'},
    'tests/fixtures/hia_runtime_dispatch_observer_successor_v1.json': {'bytes': 957, 'sha256': '58ec792c5147a85082000a8c5f7337210a3d2fa2926d3d697acf06f74b9f7883'},
}
_SCHEMA = 'hepta.hia.source8-independent-dispatch-history.v1'
_SCOPE = 'EXPLICIT_SOURCE8_INDEPENDENT_DISPATCH_SOURCE_HISTORY_ONLY'
_SOURCE_COMMIT = '7e4de80ba02c84a0889a1fb9f2ec14cf83c047ff'
_RETAINED_COMMIT = '398a5507e1b141028d8df4c5348bc968c4817dc9'
_EXECUTED_PATH = Path(__file__).resolve(strict=True)
_EXECUTED_SOURCE = _EXECUTED_PATH.read_bytes()


def pin(raw):
    if type(raw) is not bytes:
        raise ValueError('independent dispatch history requires complete immutable bytes')
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}


def _pairs(rows):
    result = {}
    for key, value in rows:
        if key in result:
            raise ValueError('duplicate independent dispatch history field')
        result[key] = value
    return result


def _name(root, path):
    path = Path(path)
    if not path.is_absolute():
        path = root / path
    try:
        name = path.relative_to(root).as_posix()
    except ValueError:
        raise ValueError('independent dispatch history path escapes its physical root') from None
    if (name in ('', '.') or root / name != path
            or any(part in ('', '.', '..', '.git') for part in name.split('/'))):
        raise ValueError('independent dispatch history path is not canonical')
    return path, name


def _stamp(value):
    return tuple(getattr(value, name) for name in (
        'st_dev', 'st_ino', 'st_mode', 'st_nlink', 'st_size', 'st_mtime_ns', 'st_ctime_ns'))


def _physical(root, path):
    path, name = _name(root, path)
    cursor = path.parent
    while cursor != root:
        if stat.S_ISLNK(cursor.lstat().st_mode):
            raise ValueError('independent dispatch history has a symlink ancestor: ' + name)
        cursor = cursor.parent
    before = path.lstat()
    if not stat.S_ISREG(before.st_mode) or before.st_nlink != 1:
        raise ValueError('independent dispatch history needs one regular physical file: ' + name)
    descriptor = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC | os.O_NONBLOCK)
    try:
        if _stamp(os.fstat(descriptor)) != _stamp(before):
            raise ValueError('independent dispatch descriptor differs from its named source')
        parts = []
        while True:
            raw = os.read(descriptor, 1 << 20)
            if not raw:
                break
            parts.append(raw)
        raw = b''.join(parts)
        if (len(raw) != before.st_size or _stamp(os.fstat(descriptor)) != _stamp(before)
                or _stamp(path.lstat()) != _stamp(before)):
            raise ValueError('independent dispatch source changed during capture')
        return raw, stat.S_IMODE(before.st_mode)
    finally:
        os.close(descriptor)


def restore_sources(sources, frozen):
    """Invert and forward-replay both whole files as one fixed source relation."""
    if (type(sources) is not dict or set(sources) != set(CURRENT)
            or any(pin(sources[name]) != expected for name, expected in CURRENT.items())
            or pin(frozen) != FIXTURE_PIN):
        raise ValueError('independent dispatch history is mixed or unreviewed')
    value = json.loads(frozen, object_pairs_hook=_pairs)
    claims = ('retained_test_methods_changed', 'original_fixed_authorities_changed',
              'physical_projection_is_current_source', 'current_product_execution_qualified',
              'current_test_execution_qualified')
    if (type(value) is not dict or set(value) != {
            'schema', 'scope', 'source_commit', 'retained_source_commit',
            'files', 'retained_authorities', *claims}
            or value['schema'] != _SCHEMA or value['scope'] != _SCOPE
            or value['source_commit'] != _SOURCE_COMMIT
            or value['retained_source_commit'] != _RETAINED_COMMIT
            or value['retained_authorities'] != AUTHORITIES
            or type(value['files']) is not dict or set(value['files']) != set(CURRENT)
            or any(value[name] is not False for name in claims)):
        raise ValueError('independent dispatch complete fixed relation differs')
    from tools import hia_frozen_component_sources as engine
    if pin(Path(engine.__file__).read_bytes()) != AUTHORITIES[ENGINE]:
        raise ValueError('independent dispatch imported another inverse engine')
    return {name: engine.history_inverse(sources[name], value['files'][name], PRIOR[name])
            for name in CURRENT}


class IndependentDispatchHistory:
    def __init__(self, root, take):
        self.root = Path(root).resolve(strict=True)
        self.take = take
        self.captures = {}
        self._initial = {}
        self._inventory = ()
        self.prior_sources = {}
        self._prior = {}
        self._restored = {}
        self._projected = {}
        self._projection = None
        self._projection_root = None
        self._legacy = None

    def capture(self, path):
        path, name = _name(self.root, path)
        actual, mode = _physical(self.root, path)
        supplied = self.take(path)
        if type(supplied) is not bytes or supplied != actual or _physical(self.root, path) != (actual, mode):
            raise ValueError('independent dispatch callback differs from its physical source')
        if name in self._initial and self._initial[name] != (actual, mode):
            raise ValueError('independent dispatch physical source changed: ' + name)
        if name in self.captures and self.captures[name] != actual:
            raise ValueError('independent dispatch capture was relabeled: ' + name)
        if self._inventory and name not in self._inventory:
            raise ValueError('independent dispatch acquired an undeclared late input')
        self._initial[name] = actual, mode
        self.captures[name] = actual
        return actual

    def prior_take(self, path):
        path, name = _name(self.root, path)
        verify_unchanged(self)
        raw = self.capture(path)
        value = self._prior.get(name, raw)
        verify_physical_unchanged(self)
        return value

    def review(self):
        verify_unchanged(self)
        return {
            'schema': 'hepta.hia.source8-independent-dispatch-review.v1',
            'scope': _SCOPE,
            'physical_root': str(self.root),
            'actual_builder': pin(self.captures[BUILDER]),
            'explicit_prior_builder': pin(self._prior[BUILDER]),
            'actual_dispatch_sources': {name: pin(self.captures[name]) for name in CURRENT},
            'retained_dispatch_sources': {name: pin(raw) for name, raw in self._restored.items()},
            'retained_authorities': {name: pin(self.captures[name]) for name in AUTHORITIES},
            'retained_binding_history': self._legacy.review(),
            'complete_physical_sources': {name: {**pin(raw), 'mode': mode}
                for name, (raw, mode) in sorted(self._initial.items())},
            'full_inverse_and_forward_replay': True,
            'retained_reader_and_authorities_unchanged': True,
            'retained_reader_executed_on_separate_data_projection': True,
            'physical_capture_rewritten': False,
            'prior_projection_is_physical_source': False,
            'current_test_execution_qualified': False,
            'current_product_execution_qualified': False,
        }


def prepare(root, supplied, *, take=Path.read_bytes):
    if (type(supplied) is not dict or set(supplied) != {BUILDER}
            or pin(supplied[BUILDER]) != AUTHORITIES[BUILDER]):
        raise ValueError('independent dispatch accepts only its complete current builder')
    h = IndependentDispatchHistory(root, take)
    if h.capture(h.root / SELF) != _EXECUTED_SOURCE or _EXECUTED_PATH.read_bytes() != _EXECUTED_SOURCE:
        raise ValueError('independent dispatch executing reader differs')
    frozen = h.capture(h.root / FIXTURE)
    for name, expected in AUTHORITIES.items():
        if pin(h.capture(h.root / name)) != expected:
            raise ValueError('independent dispatch retained authority differs: ' + name)
    from tools import hia_source8_dispatch_binding_history as retained
    if (Path(retained.__file__).read_bytes() != h.captures[READER]
            or retained._EXECUTED_SOURCE != h.captures[READER]
            or retained.CURRENT_DISPATCH != PRIOR[DISPATCH]
            or retained.CURRENT_DISPATCH_TEST != PRIOR[DISPATCH_TEST]):
        raise ValueError('independent dispatch imported another retained binding reader')
    sources = {name: h.capture(h.root / name) for name in CURRENT}
    h._restored = restore_sources(sources, frozen)
    if h.captures[BUILDER] != supplied[BUILDER]:
        raise ValueError('independent dispatch argument is not its actual builder capture')
    h._projected = {name: h.captures[name] for name in AUTHORITIES} | h._restored
    h._projection = TemporaryDirectory(prefix='hia-source8-independent-dispatch-prior-')
    h._projection_root = Path(h._projection.name).resolve(strict=True)
    try:
        for name, raw in h._projected.items():
            target = h._projection_root / name
            target.parent.mkdir(parents=True, exist_ok=True)
            with target.open('xb') as stream:
                stream.write(raw)
            target.chmod(h._initial[name][1])
        projected, h._legacy = retained.prepare(h._projection_root, supplied)
        h.prior_sources = dict(projected)
        h._prior = dict(projected)
        h._inventory = tuple(sorted(h._initial))
        verify_unchanged(h)
        return dict(projected), h
    except BaseException:
        if h._legacy is not None:
            h._legacy._projection.cleanup()
        h._projection.cleanup()
        raise


def _structure(h):
    from tools import hia_source8_dispatch_binding_history as retained
    expected = {SELF, FIXTURE, *AUTHORITIES, *CURRENT}
    if (type(h) is not IndependentDispatchHistory or set(h._initial) != expected
            or tuple(sorted(h._initial)) != h._inventory
            or h.captures != {name: row[0] for name, row in h._initial.items()}
            or h.prior_sources != h._prior or set(h._prior) != {BUILDER}
            or pin(h._prior[BUILDER]) != BUILDER_PRIOR
            or h.captures[SELF] != _EXECUTED_SOURCE
            or any(pin(h.captures[name]) != expected for name, expected in AUTHORITIES.items())
            or type(h._legacy) is not retained.BindingHistory
            or h._legacy.root != h._projection_root
            or h._projection_root != Path(h._projection.name)
            or h._legacy.prior_sources != h._prior
            or Path(retained.__file__).read_bytes() != h.captures[READER]
            or retained._EXECUTED_SOURCE != h.captures[READER]):
        raise ValueError('independent dispatch complete current/prior custody differs')
    restored = restore_sources({name: h.captures[name] for name in CURRENT}, h.captures[FIXTURE])
    if (h._restored != restored
            or h._projected != {name: h.captures[name] for name in AUTHORITIES} | restored
            or h._legacy.captures != h._projected):
        raise ValueError('independent dispatch private predecessor was changed or relabeled')


def verify_unchanged(history):
    _structure(history)
    for name in history._inventory:
        history.capture(history.root / name)
    from tools import hia_source8_dispatch_binding_history as retained
    retained.verify_unchanged(history._legacy)
    verify_physical_unchanged(history)


def verify_physical_unchanged(history):
    """End after all caller callbacks with both physical projection inventories."""
    _structure(history)
    from tools import hia_source8_dispatch_binding_history as retained
    retained.verify_physical_unchanged(history._legacy)
    for name in history._inventory:
        if _physical(history.root, history.root / name) != history._initial[name]:
            raise ValueError('independent dispatch actual input changed after final take: ' + name)
    if _EXECUTED_PATH.read_bytes() != _EXECUTED_SOURCE:
        raise ValueError('independent dispatch executed reader changed after final take')
