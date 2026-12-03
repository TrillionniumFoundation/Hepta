"""Captured-root reconstruction of the complete 494aa reference QA sources.

The original 16-file reference authority remains unchanged. The current native
callers keep their own tests and budgets. This layer retains the complete
reference-only caller bytes as independently checked historical test inputs.
"""
from hashlib import sha256
import json
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = 'tests/fixtures/hia_reference_profile_current_sources.json'
FIXTURE_SHA256 = 'f75a5fcd86447f03e9dafad18ef2aaee15f0812990ec12d36b331d5e1869f3eb'
ORIGINAL_FIXTURE = 'tests/fixtures/hia_reference_profile_successors.json'
ORIGINAL_FIXTURE_SHA256 = 'f614d56db2f1ff703ec0e6517b5950dfa24b71093eea4f89c5d7fd770f4a0a61'
HELPER = 'tests/hia_reference_profile_history.py'
HELPER_PIN = {'bytes': 2472, 'sha256': 'afd75b65a9ebaacc2c2cef918d43445b42829b66cdbce11b2c5a16e8e982d9e3'}
SCHEMA = 'hepta.hia.reference-profile-current-source-relations.v1'


def pin(raw):
    if type(raw) is not bytes:
        raise ValueError('reference migration requires complete immutable source bytes')
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}


def _name(name):
    if (type(name) is not str or not name or '\\' in name or '\x00' in name
            or PurePosixPath(name).is_absolute() or '..' in PurePosixPath(name).parts
            or str(PurePosixPath(name)) != name):
        raise ValueError('reference migration path is not canonical')
    return name


def reference_source(name, data, *, root=ROOT, take=Path.read_bytes):
    """Restore an exact reference caller while checking the physical root twice."""
    from tests import hia_reference_profile_history as history

    root = Path(root)
    name = _name(name)
    pin(data)
    captured = {}

    def capture(relative):
        relative = _name(relative)
        raw = take(root / relative)
        pin(raw)
        if relative in captured and captured[relative] != raw:
            raise ValueError('reference migration input changed between captures')
        captured[relative] = raw
        return raw

    if capture(name) != data:
        raise ValueError('reference migration source differs from the supplied physical file')
    try:
        helper = capture(HELPER)
        original_raw, relation_raw = capture(ORIGINAL_FIXTURE), capture(FIXTURE)
        if (pin(helper) != HELPER_PIN or Path(history.__file__).read_bytes() != helper
                or sha256(original_raw).hexdigest() != ORIGINAL_FIXTURE_SHA256
                or sha256(relation_raw).hexdigest() != FIXTURE_SHA256):
            raise ValueError('reference migration complete source authority changed')
        original, relation = json.loads(original_raw), json.loads(relation_raw)
        if (relation.get('schema') != SCHEMA
                or relation.get('reference_commit') != '494aa02d9b12ba2a813fef9604e809a934520a4c'
                or set(relation.get('files', {})) != set(original['files'])):
            raise ValueError('reference migration source relation scope differs')
        if name not in relation['files']:
            return data
        record = relation['files'][name]
        if record['original'] != original['files'][name]['current']:
            raise ValueError('reference migration target differs from the original complete authority')
        from tests.hia_native_default_source_history import predecessor as default_predecessor
        projected = default_predecessor(root, name, data, take=lambda path: capture(str(path.relative_to(root))))
        restored = history.restore(projected, record)
        # Exercise the original full inverse and forward replay as well.
        history.restore(restored, original['files'][name])
        return restored
    finally:
        for relative, raw in tuple(captured.items()):
            if capture(relative) != raw:
                raise ValueError('reference migration input changed at terminal readback')


def reference_sources(*, root=ROOT, take=Path.read_bytes):
    """Return all sixteen complete reference callers, never a native pass receipt."""
    root = Path(root)
    raw = take(root / ORIGINAL_FIXTURE)
    if sha256(raw).hexdigest() != ORIGINAL_FIXTURE_SHA256:
        raise ValueError('original reference profile authority changed')
    names = tuple(json.loads(raw)['files'])
    result = {name: reference_source(name, take(root / name), root=root, take=take)
              for name in names}
    if take(root / ORIGINAL_FIXTURE) != raw:
        raise ValueError('original reference authority changed during complete reconstruction')
    return result
