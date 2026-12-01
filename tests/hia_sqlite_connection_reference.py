"""Explicit source successor for the original SQLite metadata-reference scope.

The old adapter, original test methods and original scanner remain complete
unchanged files. This layer captures all 47 declared current inputs, verifies
both complete source relations, and then uses the old generator code with one
private, explicitly admitted current Store identity. Current bytes are never
reported as historical bytes. It is a serial QA scope, not a product selector.
"""
from __future__ import annotations

from contextlib import contextmanager
from hashlib import sha256
import json
from pathlib import Path
import stat
import sys
import types
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
SELF = 'tests/hia_sqlite_connection_reference.py'
FIXTURE = 'tests/fixtures/hia_sqlite_connection_source_successor_v1.json'
FIXTURE_BYTES = 94712
FIXTURE_SHA = '24c6e255f78bde29de07abca245936e537d6edee064b0e4ffde1e6216e2612a3'
PREVIOUS = 'tests/hia_sqlite_current_reference.py'
PREVIOUS_SHA = '57d4fe8c77809a178a76cb45e08b49428aea7c706f91685d5174e5206152ed88'
PRIOR = {
    'hepta/hia_agent_store.py': 'b66af50d2b6a7459b849ac6263186c57cad1c0940822219366845b1391cfadfd',
    'hepta/hia_execution_budget_native.py': '5e8465ae1c7b293f1a48437683a2ddd4b5b70b67d988cedf5bb2ca6464dcf67f',
}
_EXECUTED_PATH = Path(__file__).resolve()
_EXECUTED_BYTES = _EXECUTED_PATH.read_bytes()
_ACTIVE = False


def _pin(raw):
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}


def _read(path):
    path = Path(path)
    before = path.lstat()
    if not stat.S_ISREG(before.st_mode) or before.st_nlink != 1:
        raise ValueError('connection reference needs a complete regular input')
    raw = path.read_bytes()
    after = path.lstat()
    key = lambda s: (s.st_dev, s.st_ino, s.st_size, s.st_mode,
                     s.st_mtime_ns, s.st_ctime_ns)
    if key(before) != key(after) or len(raw) != before.st_size:
        raise ValueError('connection reference input changed during capture')
    return raw, key(after)


def _relation(current, row, prior_sha):
    old = row['prior_utf8'].encode('utf-8')
    if _pin(old) != row['prior'] or sha256(old).hexdigest() != prior_sha:
        raise ValueError('connection reference prior whole file differs')
    if _pin(current) != row['current']:
        raise ValueError('connection reference current whole file differs')
    forward = old
    for edit in row['replacements']:
        a, b = edit['prior'].encode('utf-8'), edit['current'].encode('utf-8')
        if not a or not b or forward.count(a) != 1:
            raise ValueError('connection reference forward site differs')
        forward = forward.replace(a, b)
    if forward != current:
        raise ValueError('connection reference has undeclared source changes')
    inverse = current
    for edit in reversed(row['replacements']):
        a, b = edit['prior'].encode('utf-8'), edit['current'].encode('utf-8')
        if inverse.count(b) != 1:
            raise ValueError('connection reference inverse site differs')
        inverse = inverse.replace(b, a)
    if inverse != old:
        raise ValueError('connection reference inverse is not the complete prior file')
    return old


class SourceCapture:
    def __init__(self, root=ROOT):
        self.root = Path(root).resolve(strict=True)
        self.captured = {}
        raw, identity = _read(self.root / FIXTURE)
        if len(raw) != FIXTURE_BYTES or sha256(raw).hexdigest() != FIXTURE_SHA:
            raise ValueError('connection reference complete relation fixture differs')
        self.captured[FIXTURE] = raw, identity
        value = json.loads(raw)
        if (value['schema'] != 'hepta.qa.sqlite-ordinary-source-successor.v1'
                or value['prior_head'] != '8f17f91c032dfccbc1180e33ef81d710b9ed246f'
                or value['prior_reference_sha256'] != PREVIOUS_SHA
                or value['test_methods_changed'] is not False
                or value['native_qualification_claimed'] is not False
                or len(value['required_sources']) != 47
                or set(value['relations']) != set(PRIOR)):
            raise ValueError('connection reference declared source domain differs')
        self.required = value['required_sources']
        for name, pin in sorted(self.required.items()):
            path = Path(name)
            if path.is_absolute() or '..' in path.parts or str(path) != name:
                raise ValueError('connection reference source escaped its root')
            raw, identity = _read(self.root / name)
            if (_pin(raw) != {key: pin[key] for key in ('bytes', 'sha256')}
                    or pin['physical_modes'] != [0o600, 0o644]
                    or stat.S_IMODE(identity[3]) not in pin['physical_modes']):
                raise ValueError('connection reference fixed current input differs: ' + name)
            self.captured[name] = raw, identity
        self.prior = {name: _relation(self.captured[name][0], row, PRIOR[name])
                      for name, row in value['relations'].items()}
        raw, identity = _read(self.root / SELF)
        if raw != _EXECUTED_BYTES or _read(_EXECUTED_PATH)[0] != _EXECUTED_BYTES:
            raise ValueError('connection reference executing source differs')
        self.captured[SELF] = raw, identity
        self.review = {
            'schema': 'hepta.qa.sqlite-ordinary-current-reference-capture.v1',
            'physical_root': str(self.root),
            'actual_current_sources': {name: {**_pin(raw), 'mode': stat.S_IMODE(identity[3])}
                                       for name, (raw, identity) in self.captured.items()},
            'complete_prior_sources': {name: _pin(raw) for name, raw in self.prior.items()},
            'old_reference_sha256': PREVIOUS_SHA,
            'physical_capture_rewritten': False,
            'old_reference_file_or_constants_changed': False,
            'current_product_qualification_claimed': False,
            'terminal_sources_unchanged': False,
        }

    def verify(self):
        for name, original in self.captured.items():
            if _read(self.root / name) != original:
                raise ValueError('connection reference source changed before completion: ' + name)
        if _read(_EXECUTED_PATH)[0] != _EXECUTED_BYTES:
            raise ValueError('connection reference executing source changed before completion')
        self.review['terminal_sources_unchanged'] = True


def _code_child(code, name):
    rows = [value for value in code.co_consts
            if type(value) is types.CodeType and value.co_name == name]
    if len(rows) != 1:
        raise ValueError('connection reference original code is not unique')
    return rows[0]


def _delegate(capture, previous):
    from hepta.hia_loaded_source import _code_shape
    if (type(previous) is not types.ModuleType
            or previous.__name__ != 'tests.hia_sqlite_current_reference'
            or sys.modules.get(previous.__name__) is not previous
            or Path(previous.__file__).resolve() != capture.root / PREVIOUS
            or capture.root != ROOT):
        raise ValueError('connection reference imported a different predecessor root')
    raw = capture.captured[PREVIOUS][0]
    if sha256(raw).hexdigest() != PREVIOUS_SHA or previous.CURRENT_STORE_SHA != PRIOR['hepta/hia_agent_store.py']:
        raise ValueError('connection reference predecessor source or original fixed pin changed')
    compiled = compile(raw, str(capture.root / PREVIOUS), 'exec',
                       dont_inherit=True, optimize=sys.flags.optimize)
    original = previous.original_metadata_reference
    generator = getattr(original, '__wrapped__', None)
    for name, actual in (('_capture', previous._capture),
                         ('_code_child', previous._code_child),
                         ('retained_preflight', previous.retained_preflight),
                         ('original_metadata_reference', generator)):
        expected = _code_child(compiled, name)
        if (type(actual) is not types.FunctionType
                or actual.__globals__ is not previous.__dict__
                or actual.__closure__ is not None
                or _code_shape(actual.__code__) != _code_shape(expected)):
            raise ValueError('connection reference predecessor executed code differs: ' + name)
    from hepta import hia_agent_store as store
    if Path(store.__file__).resolve() != capture.root / 'hepta/hia_agent_store.py':
        raise ValueError('connection reference imported another ordinary Store')
    store_code = compile(capture.captured['hepta/hia_agent_store.py'][0],
                         str(capture.root / 'hepta/hia_agent_store.py'), 'exec',
                         dont_inherit=True, optimize=sys.flags.optimize)
    class_code = _code_child(store_code, 'AgentStore')
    for name in ('__init__', '_initialize_reference'):
        actual = getattr(store.AgentStore, name)
        if (type(actual) is not types.FunctionType or actual.__globals__ is not store.__dict__
                or _code_shape(actual.__code__) != _code_shape(_code_child(class_code, name))):
            raise ValueError('connection reference current Store executed code differs: ' + name)
    namespace = dict(previous.__dict__)
    # This is a private binding after full inverse/forward verification. The
    # predecessor module, its whole file, and its original fixed pin stay intact.
    namespace['CURRENT_STORE_SHA'] = capture.required['hepta/hia_agent_store.py']['sha256']
    cloned = types.FunctionType(generator.__code__, namespace, generator.__name__,
                                generator.__defaults__, generator.__closure__)
    cloned.__kwdefaults__ = generator.__kwdefaults__
    capture.verify()
    return contextmanager(cloned), original


@contextmanager
def current_connection_reference(*, evidence):
    """Expose the unchanged old QA API only for this complete current source."""
    global _ACTIVE
    if _ACTIVE:
        raise ValueError('connection reference scope cannot nest or overlap')
    from tests import hia_sqlite_current_reference as previous
    capture = SourceCapture()
    delegated, original = _delegate(capture, previous)
    directory = Path(evidence)
    directory.mkdir(mode=0o700)
    record = {'schema': 'hepta.qa.sqlite-ordinary-reference-scope.v1',
              'status': 'RUNNING', 'calls': [], 'capture': capture.review,
              'old_api_restored': False, 'original_methods_changed': False,
              'native_qualification_claimed': False}

    @contextmanager
    def admitted(test_module, *, evidence):
        capture.verify()
        with delegated(test_module, evidence=evidence) as inner:
            current = {'actual_current_sources': capture.review['actual_current_sources'],
                       'complete_prior_sources': capture.review['complete_prior_sources'],
                       'old_reference_sha256': PREVIOUS_SHA,
                       'old_fixed_store_sha256': PRIOR['hepta/hia_agent_store.py'],
                       'terminal_sources_unchanged': False}
            inner['explicit_connection_source_successor'] = current
            record['calls'].append(current)
            try:
                yield inner
            finally:
                capture.verify()
                current['terminal_sources_unchanged'] = True

    _ACTIVE = True
    try:
        with patch.object(previous, 'original_metadata_reference', admitted):
            yield record
        capture.verify()
        record['status'] = 'PASS'
    except BaseException:
        record['status'] = 'FAIL'
        raise
    finally:
        _ACTIVE = False
        try:
            if previous.original_metadata_reference is not original:
                record['status'] = 'FAIL'
                raise ValueError('connection reference old API was not restored')
            record['old_api_restored'] = True
            capture.verify()
        except BaseException:
            record['status'] = 'FAIL'
            raise
        finally:
            with (directory / 'scope.json').open('x') as stream:
                json.dump(record, stream, indent=2, sort_keys=True)
                stream.write('\n')
