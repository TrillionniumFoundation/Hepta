"""Complete data-only source relations for the D6056/U26 integration.

The physical current source is always captured and retained. Only an exact
reviewed successor is projected to its complete prior comparison bytes; the
existing readers still apply their unchanged original authority afterward.
No projected source is a current program, receipt, or native qualification.
"""
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path, PurePosixPath
import stat

ROOT = Path(__file__).resolve().parents[1]
SELF = 'tests/hia_branch_integration_history.py'
FIXTURE = 'tests/fixtures/hia_branch_integration_history_v1.json'
FIXTURE_SHA256 = '7145f734f796437d1442b0400fe21d6bd5c62730f9be8417c741f3e6a2d9c0ee'
D6056 = '6056b159a3a9201017976f9f2d6b37910c72ac51'
U26 = '3e09c2e943706e049a8bfdc65a85aaa705ce9e6b'
VM = 'tests/hia_independent_vm.py'
VM_PIN = {'bytes': 331, 'sha256': 'f51700bc8bb36f3eaacc1fdb092c19d9db2d498342e8fbd4f73f6b5b416cb3cb'}
FILES = (
    'tests/hia_bootstrap_observer_recovery_history.py',
    'tests/hia_independent_vm_blocks.py',
    'tests/hia_service_bootstrap_observer.py',
    'tests/hia_service_bootstrap_support.py',
    'tests/hia_slot_operations_observer.py',
    'tests/hia_slot_terminal_source_fixture.py',
    'tests/hia_slot_worker_terminal.py',
    'tests/test_hia_bootstrap_observer_exception_retention.py',
    'tests/test_hia_slot_vm_oracle_independence.py',
    'tests/test_hia_slot_terminal_source_fixture.py',
    'tools/build_hia_slot_operations.py',
    'tools/read_hia_slot_worker_terminal.py',
)
_SELF_PATH = Path(__file__).resolve()
_SELF_BYTES = _SELF_PATH.read_bytes()


def pin(raw):
    if type(raw) is not bytes:
        raise ValueError('integration source must be exact bytes')
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}


def _name(value):
    if (type(value) is not str or not value or PurePosixPath(value).is_absolute()
            or any(part in ('', '.', '..') for part in value.split('/'))):
        raise ValueError('integration source path is not normalized')
    return value


def _pairs(items):
    result = {}
    for key, value in items:
        if key in result:
            raise ValueError('duplicate integration history field')
        result[key] = value
    return result


def _pin_shape(value):
    if (type(value) is not dict or set(value) != {'bytes', 'sha256'}
            or type(value['bytes']) is not int or value['bytes'] < 0
            or type(value['sha256']) is not str or len(value['sha256']) != 64
            or any(c not in '0123456789abcdef' for c in value['sha256'])):
        raise ValueError('integration history has an incomplete source identity')


@lru_cache(maxsize=1)
def records(frozen):
    if type(frozen) is not bytes or sha256(frozen).hexdigest() != FIXTURE_SHA256:
        raise ValueError('fixed complete integration history differs')
    value = json.loads(frozen, object_pairs_hook=_pairs)
    if (type(value) is not dict or set(value) != {
            'schema', 'source_commits', 'retained_vm_authority', 'files',
            'physical_sources_rewritten', 'native_qualification_transferred'}
            or value['schema'] != 'hepta.hia.branch-integration-history.v1'
            or value['source_commits'] != {'D6056': D6056, 'U26': U26}
            or value['retained_vm_authority'] != {'path': VM, **VM_PIN}
            or value['physical_sources_rewritten'] is not False
            or value['native_qualification_transferred'] is not False
            or type(value['files']) is not dict or set(value['files']) != set(FILES)):
        raise ValueError('integration history complete domain differs')
    for name, row in value['files'].items():
        _name(name)
        if (type(row) is not dict or set(row) != {
                'prior_commit', 'prior_path', 'prior', 'current', 'splices'}
                or row['prior_commit'] not in (D6056, U26)
                or type(row['splices']) is not list or not row['splices']):
            raise ValueError('integration history relation shape differs')
        _name(row['prior_path'])
        _pin_shape(row['prior'])
        _pin_shape(row['current'])
        for splice in row['splices']:
            if (type(splice) is not dict or set(splice) != {
                    'prior_offset', 'current_offset', 'prior_hex', 'current_hex'}
                    or type(splice['prior_offset']) is not int or splice['prior_offset'] < 0
                    or type(splice['current_offset']) is not int or splice['current_offset'] < 0
                    or type(splice['prior_hex']) is not str
                    or type(splice['current_hex']) is not str):
                raise ValueError('integration history splice shape differs')
            before, after = bytes.fromhex(splice['prior_hex']), bytes.fromhex(splice['current_hex'])
            if (before == after or before.hex() != splice['prior_hex']
                    or after.hex() != splice['current_hex']):
                raise ValueError('integration history splice encoding differs')
    return value['files']


def restore(raw, row):
    """Check both complete identities, every changed byte, and full replay."""
    if pin(raw) != row['current']:
        raise ValueError('unreviewed complete integration successor')
    pieces, prior_at, current_at = [], 0, 0
    for splice in row['splices']:
        before, after = bytes.fromhex(splice['prior_hex']), bytes.fromhex(splice['current_hex'])
        old_at, new_at = splice['prior_offset'], splice['current_offset']
        gap = new_at - current_at
        if (gap < 0 or old_at != prior_at + gap
                or raw[new_at:new_at + len(after)] != after):
            raise ValueError('integration source inverse splice differs')
        pieces.extend((raw[current_at:new_at], before))
        prior_at, current_at = old_at + len(before), new_at + len(after)
    prior = b''.join((*pieces, raw[current_at:]))
    if pin(prior) != row['prior']:
        raise ValueError('complete integration predecessor differs')
    pieces, prior_at, current_at = [], 0, 0
    for splice in row['splices']:
        before, after = bytes.fromhex(splice['prior_hex']), bytes.fromhex(splice['current_hex'])
        old_at, new_at = splice['prior_offset'], splice['current_offset']
        gap = old_at - prior_at
        if (gap < 0 or new_at != current_at + gap
                or prior[old_at:old_at + len(before)] != before):
            raise ValueError('integration source forward splice differs')
        pieces.extend((prior[prior_at:old_at], after))
        prior_at, current_at = old_at + len(before), new_at + len(after)
    if b''.join((*pieces, prior[prior_at:])) != raw:
        raise ValueError('complete integration forward replay differs')
    return prior


def _stamp(info):
    return tuple(getattr(info, name) for name in (
        'st_dev', 'st_ino', 'st_mode', 'st_nlink', 'st_size', 'st_mtime_ns', 'st_ctime_ns'))


def predecessor(name, raw, *, root=ROOT, take=Path.read_bytes):
    """Project known current bytes; older versions still face the old reader."""
    _name(name)
    pin(raw)
    if name not in FILES:
        return raw
    root = Path(root).absolute()
    if root.resolve(strict=True) != root:
        raise ValueError('integration history root is redirected')
    captured = {}

    def capture(relative):
        path = root / relative
        before = path.lstat()
        if (not stat.S_ISREG(before.st_mode) or before.st_nlink != 1
                or path.resolve() != path):
            raise ValueError('integration history requires a physical regular source')
        data = take(path)
        pin(data)
        after = path.lstat()
        if _stamp(before) != _stamp(after):
            raise ValueError('integration history source changed during capture')
        value = data, _stamp(after)
        if relative in captured and captured[relative] != value:
            raise ValueError('integration history source changed between captures')
        captured[relative] = value
        return data

    try:
        if (_SELF_PATH.read_bytes() != _SELF_BYTES or capture(SELF) != _SELF_BYTES
                or pin(capture(VM)) != VM_PIN):
            raise ValueError('integration reader or original VM authority differs')
        row = records(capture(FIXTURE))[name]
        if pin(raw) != row['current']:
            return raw
        if capture(name) != raw:
            raise ValueError('integration argument is not the captured physical source')
        return restore(raw, row)
    finally:
        if _SELF_PATH.read_bytes() != _SELF_BYTES:
            raise ValueError('executed integration history reader changed')
        for relative, expected in tuple(captured.items()):
            if (capture(relative), captured[relative][1]) != expected:
                raise ValueError('integration source changed at terminal readback')
