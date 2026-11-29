"""Exact native-source predecessors for explicit reference QA additions.

All existing native assertions and archived authorities remain unchanged. This
reader checks the physical input, restores the complete reviewed base bytes,
replays every change, and rereads every consumed input before returning.
"""
from hashlib import sha256
import json
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parents[1]
SOURCE = 'tests/hia_reference_profile_native_history.py'
EXECUTED_SOURCE = Path(__file__).read_bytes()
FIXTURE = 'tests/fixtures/hia_reference_profile_native_base_sources.json'
FIXTURE_SHA256 = '53f637a0fbaac148de2469fc351cdafacce252a9fe0627c09070ac89129a1e27'
BASE_COMMIT = 'df1b50c504b9d705ae6afe1e7001a5f95e72c88c'
HELPER = 'tests/hia_reference_profile_history.py'
HELPER_PIN = {'bytes': 2472, 'sha256': 'afd75b65a9ebaacc2c2cef918d43445b42829b66cdbce11b2c5a16e8e982d9e3'}
PATHS = (
    'tests/hia_distribution_fixture.py',
    'tests/test_hia_distribution_pin_successor.py',
    'tools/hia_wheel_backend.py',
)


def pin(raw):
    if type(raw) is not bytes:
        raise ValueError('reference/native source history requires immutable bytes')
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}


def predecessor(root, name, data, *, take=Path.read_bytes):
    from tests import hia_reference_profile_history as history

    root = Path(root)
    if (type(name) is not str or name not in PATHS
            or PurePosixPath(name).is_absolute() or '..' in PurePosixPath(name).parts):
        raise ValueError('reference/native source history path is outside its exact scope')
    pin(data)
    captured = {}

    def capture(relative):
        value = take(root / relative)
        pin(value)
        if relative in captured and captured[relative] != value:
            raise ValueError('reference/native history input changed between captures')
        captured[relative] = value
        return value

    if capture(name) != data:
        raise ValueError('reference/native supplied source is not its physical capture')
    try:
        if capture(SOURCE) != EXECUTED_SOURCE:
            raise ValueError('reference/native reader differs from its executed source')
        helper, authority = capture(HELPER), capture(FIXTURE)
        if (pin(helper) != HELPER_PIN or Path(history.__file__).read_bytes() != helper
                or sha256(authority).hexdigest() != FIXTURE_SHA256):
            raise ValueError('reference/native complete source authority changed')
        value = json.loads(authority)
        if (value.get('schema') != 'hepta.hia.reference-qa-native-base-inverses.v1'
                or value.get('base_commit') != BASE_COMMIT
                or set(value.get('files', {})) != set(PATHS)):
            raise ValueError('reference/native whole-source scope differs')
        from tests.hia_native_default_source_history import predecessor as default_predecessor
        projected = default_predecessor(root, name, data, take=lambda path: capture(str(path.relative_to(root))))
        record = value['files'][name]
        if pin(projected) == record['original']:
            return projected
        return history.restore(projected, record)
    finally:
        for relative, expected in tuple(captured.items()):
            if capture(relative) != expected:
                raise ValueError('reference/native physical input changed at terminal readback')
