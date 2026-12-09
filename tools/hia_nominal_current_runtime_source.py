"""Select the complete nominal runtime under the existing ordinary CLI contract.

The two stale silent-output expectations are projected, and the original Python
reference child disables bytecode writes. The original module remains a separate,
byte-identical historical test domain.
"""
from __future__ import annotations

from contextlib import contextmanager
from hashlib import sha256
import importlib
import json
import os
from pathlib import Path
import stat
from types import CodeType, FunctionType

ROOT = Path(__file__).resolve().parents[1]
ORIGINAL = 'tests/test_hia_nominal_constructor_runtime.py'
FIXTURE = 'tests/fixtures/hia_nominal_current_runtime_source_v1.json'
FIXTURE_SHA256 = '9eef00112e71dec638fb7bce81f028e44f3019aa7c73998073af5bc82129b917'
EXECUTED_PATH = Path(__file__).resolve()
EXECUTED_BYTES = EXECUTED_PATH.read_bytes()
SUPPORT = (
    'tools/hia_nominal_current_runtime_source.py',
    'tests/test_hia_nominal_current_runtime.py',
    'tests/test_hia_nominal_current_runtime_sources.py',
    FIXTURE,
)


def require(condition, detail):
    if not condition:
        raise ValueError('nominal current runtime source: ' + detail)


def pin(raw):
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}


def read(path):
    """Read the whole physical file and retain all original POSIX identity."""
    path = Path(path)
    before = path.lstat()
    require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1,
            'source is not one regular file: ' + str(path))
    descriptor = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
    try:
        opened = os.fstat(descriptor)
        with os.fdopen(descriptor, 'rb', closefd=False) as stream:
            raw = stream.read()
        final = os.fstat(descriptor)
    finally:
        os.close(descriptor)
    after = path.lstat()
    fields = ('st_dev', 'st_ino', 'st_mode', 'st_nlink', 'st_size',
              'st_mtime_ns', 'st_ctime_ns')
    identity = tuple(getattr(before, name) for name in fields)
    require(all(tuple(getattr(value, name) for name in fields) == identity
                for value in (opened, final, after)) and len(raw) == before.st_size,
            'source changed during complete read: ' + str(path))
    return raw, identity


def declaration():
    raw, _ = read(ROOT / FIXTURE)
    require(sha256(raw).hexdigest() == FIXTURE_SHA256, 'complete declaration differs')
    value = json.loads(raw)
    require(value['schema'] == 'hepta.hia.nominal-current-runtime-source.v1',
            'declaration schema differs')
    require(value['source'] == ORIGINAL and len(value['edits']) == 2,
            'original source or two-edit domain differs')
    require(value['reference_launch']['function'] == 'check_argument_cli',
            'reference child launch domain differs')
    return value


def project(raw):
    value = declaration()
    require(type(raw) is bytes and pin(raw) == value['original'],
            'complete original runtime differs')
    selected = raw
    for edit in (*value['edits'], value['reference_launch']):
        before, after = edit['old'].encode(), edit['new'].encode()
        require(selected.count(before) == 1, 'original expectation is not unique')
        selected = selected.replace(before, after, 1)
    require(pin(selected) == value['current'], 'complete current runtime differs')
    require(restore(selected) == raw, 'complete inverse differs')
    return selected


def restore(raw):
    value = declaration()
    require(type(raw) is bytes and pin(raw) == value['current'],
            'complete selected runtime differs')
    original = raw
    for edit in reversed((*value['edits'], value['reference_launch'])):
        before, after = edit['old'].encode(), edit['new'].encode()
        require(original.count(after) == 1, 'current expectation is not unique')
        original = original.replace(after, before, 1)
    require(pin(original) == value['original'], 'restored whole original differs')
    return original


def workflow_predecessor(raw):
    value = declaration()['workflow']
    require(type(raw) is bytes and pin(raw) == value['current'],
            'complete current workflow differs')
    before, after = value['old_command'].encode(), value['new_command'].encode()
    require(raw.count(after) == 1, 'current runtime command is not unique')
    predecessor = raw.replace(after, before, 1)
    require(pin(predecessor) == value['original']
            and predecessor.count(before) == 1
            and predecessor.replace(before, after, 1) == raw,
            'complete workflow inverse differs')
    return predecessor


def verify_inputs(root=ROOT):
    value = declaration()
    rows = {}
    for name, expected in value['unchanged_inputs'].items():
        raw, identity = read(Path(root) / name)
        require(pin(raw) == expected, 'fixed complete input differs: ' + name)
        require(stat.S_IMODE(identity[2]) == 0o644,
                'fixed source mode differs: ' + name)
        rows[name] = (raw, identity)
    return rows


def snapshot():
    names = sorted(set(declaration()['unchanged_inputs']) | set(SUPPORT)
                   | {p.relative_to(ROOT).as_posix() for p in (ROOT / 'hepta').rglob('*.py')})
    rows = {name: read(ROOT / name) for name in names}
    directories = {ROOT}
    for name in names:
        parent = (ROOT / name).parent
        while parent.is_relative_to(ROOT):
            directories.add(parent)
            if parent == ROOT:
                break
            parent = parent.parent
    domain = {}
    for path in sorted(directories):
        item = path.lstat()
        require(stat.S_ISDIR(item.st_mode), 'source directory became a link or file')
        domain[str(path)] = (item.st_dev, item.st_ino, item.st_mode, item.st_nlink,
                             item.st_mtime_ns, item.st_ctime_ns)
    return rows, domain


def reference_identity(raw):
    module = importlib.import_module('hepta.cli')
    path = ROOT / 'hepta/cli.py'
    require(Path(module.__file__).resolve() == path, 'reference module origin differs')
    function = module._reference_hia_main
    require(type(function) is FunctionType and function.__globals__ is vars(module)
            and Path(function.__code__.co_filename).resolve() == path,
            'reference function origin differs')
    candidates = [value for value in compile(raw, str(path), 'exec', dont_inherit=True).co_consts
                  if type(value) is CodeType and value.co_name == '_reference_hia_main']
    require(len(candidates) == 1 and candidates[0] == function.__code__,
            'reference function differs from its complete physical source')
    return module, function, function.__code__


@contextmanager
def current_scope():
    verify_inputs()
    before = snapshot()
    require(read(EXECUTED_PATH)[0] == EXECUTED_BYTES, 'executing selector changed')
    original = before[0][ORIGINAL][0]
    identity = reference_identity(before[0]['hepta/cli.py'][0])
    namespace = {'__name__': 'tests._hia_nominal_current_runtime',
                 '__package__': 'tests', '__file__': str(ROOT / ORIGINAL)}
    try:
        exec(compile(project(original), str(ROOT / ORIGINAL), 'exec',
                     dont_inherit=True), namespace)
        yield namespace
    finally:
        require(reference_identity(before[0]['hepta/cli.py'][0]) == identity,
                'reference function changed during complete runtime')
        verify_inputs()
        require(snapshot() == before, 'complete source bytes, modes, identities or directory domain changed')
        require(read(EXECUTED_PATH)[0] == EXECUTED_BYTES, 'executing selector changed')


def source_relation():
    value = declaration()
    original = verify_inputs()[ORIGINAL][0]
    selected = project(original)
    return {'schema': value['schema'], 'original': pin(original), 'current': pin(selected),
            'changed_expectations': [edit['function'] for edit in value['edits']],
            'reference_launch_function': value['reference_launch']['function'],
            'reference_bytecode_writes_disabled': True,
            'complete_inverse_identical': restore(selected) == original,
            'original_native_call_timeout_seconds': 20,
            'historical_silent_domain_passed': False,
            'current_runtime_executed': False, 'cold_qualification_transferred': False}
