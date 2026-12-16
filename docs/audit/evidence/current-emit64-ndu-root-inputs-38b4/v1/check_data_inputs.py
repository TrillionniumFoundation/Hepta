#!/usr/bin/env python3
"""Data-only independent binding of the retained NDU inputs and CI content path.

Creates a local public-path fixture from the already fixed archive. It does not
fetch a checkout, execute a root, or claim that the fixture is a Git checkout.
"""

import ast
import hashlib
import json
import os
from pathlib import Path
import stat


BASE = Path('/tmp/hia-emit64-ndu-bootstrap-001')
ARCHIVE = Path('/tmp/hia-native-budgeted-normal1920-001/originals/ORIGINALS.zip')
WRAPPER = Path('/tmp/hia-root-recovery-38b4-001/NDU_SEVEN_ROOTS_PUBLIC_MANIFEST.json')
OLD_NDU = Path('/tmp/hia-root-recovery-38b4-001/NDU_ORIGINAL_REPORT.json')


def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}


def physical(info):
    return [info.st_dev, info.st_ino, info.st_size, info.st_mode, info.st_nlink,
            info.st_uid, info.st_gid, info.st_mtime_ns, info.st_ctime_ns]


inputs = {}


def take(path):
    assert path.is_absolute() and all(not q.is_symlink() for q in (path, *path.parents))
    a = path.lstat()
    assert stat.S_ISREG(a.st_mode) and a.st_nlink == 1
    raw = path.read_bytes()
    b = path.lstat()
    assert physical(a) == physical(b) and len(raw) == b.st_size
    row = {**pin(raw), 'physical': physical(b)}
    if str(path) in inputs:
        assert inputs[str(path)] == row
    else:
        inputs[str(path)] = row
    return raw


def save(path, raw, mode=0o400):
    with path.open('xb') as stream:
        stream.write(raw)
    os.chmod(path, mode)
    assert take(path) == raw


take(Path(__file__).absolute())
source = take(BASE / 'prepare_roots.py')
constants = {}
for node in ast.parse(source).body:
    if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
        name = node.targets[0].id
        if name in ('ARCHIVE', 'MANIFEST', 'ROOTS', 'CUSTODY_COMMIT', 'PREFIX'):
            constants[name] = ast.literal_eval(node.value)
assert set(constants) == {'ARCHIVE', 'MANIFEST', 'ROOTS', 'CUSTODY_COMMIT', 'PREFIX'}
wrapper = json.loads(take(WRAPPER))
assert wrapper['isError'] is False
manifest = wrapper['structuredContent']['content'].encode()
assert pin(manifest) == constants['MANIFEST']
assert take(BASE / 'ARTIFACT_MANIFEST.json') == manifest
ndu_raw = take(OLD_NDU)
assert len(ndu_raw) == 219917
assert hashlib.sha256(ndu_raw).hexdigest() == '135030c7e8ea9e98062bda1eb7f3d990720ada51d052eb0d0009b9efaf2c3e57'
ndu = json.loads(ndu_raw)
old_root_rows = {Path(name).name: {'old_path': name, **row}
                 for name, row in ndu['captured_inputs'].items() if '/roots/' in name}
assert len(old_root_rows) == 7 and set(old_root_rows) == {row['name'] for row in constants['ROOTS']}
for row in constants['ROOTS']:
    old = old_root_rows[row['name']]
    assert {key: old[key] for key in ('bytes', 'sha256')} == {key: row[key] for key in ('bytes', 'sha256')}
    assert str(Path(old['old_path']).parent) == '/home/runner/work/_temp/hia-current-base-ndu-38b4-v1/roots'
    current = take(BASE / 'local001/roots' / row['name'])
    assert pin(current) == {key: row[key] for key in ('bytes', 'sha256', 'git_blob')}
    assert stat.S_IMODE((BASE / 'local001/roots' / row['name']).stat().st_mode) == 0o500

archive = take(ARCHIVE)
assert pin(archive) == constants['ARCHIVE']
fixture = BASE / 'public-content-fixture'
fixture.mkdir(mode=0o700, exist_ok=False)
prefix = fixture / constants['PREFIX']
prefix.mkdir(mode=0o700, parents=True)
(prefix / 'artifact').mkdir(mode=0o700)
save(prefix / 'ARTIFACT_MANIFEST.json', manifest)
parts = []
for index, offset in enumerate(range(0, len(archive), 3145728)):
    raw = archive[offset:offset + 3145728]
    path = prefix / 'artifact' / ('part-%03d.bin' % index)
    save(path, raw)
    parts.append({'path': str(path), **pin(raw)})
assert len(parts) == 4
before = dict(inputs)
for name in before:
    take(Path(name))
assert inputs == before
report = {
    'schema': 'hepta.hia.emit64-ndu-original-input-binding.v1', 'passed': True,
    'scope': 'DATA_BINDING_ONLY', 'original_ndu_report': pin(ndu_raw),
    'original_ndu_report_complete_captured_inputs': len(ndu['captured_inputs']),
    'original_ndu_root_receipt_pin_not_reused': ndu['root_receipt'],
    'seven_old_root_rows': old_root_rows, 'seven_prepared_contents_match': True,
    'fixture_path': str(fixture), 'fixture_is_git_checkout': False,
    'fixture_is_complete_pinned_public_data_layout': True,
    'fixture_parts': parts, 'fixture_derived_from': str(ARCHIVE),
    'current_inputs_before': before, 'current_inputs_after': dict(inputs),
    'complete_hash_and_physical_readback_unchanged': True,
    'product_calls': 0, 'network_calls': 0,
    'historical_qualification_reused': False,
}
raw = (json.dumps(report, sort_keys=True, indent=2) + '\n').encode()
with (BASE / 'ORIGINAL_INPUT_BINDING.json').open('xb') as stream:
    stream.write(raw)
print(json.dumps({'passed': True, 'report': pin(raw), 'fixture': str(fixture),
                  'seven_old_ndu_inputs_match': True, 'product_calls': 0}, sort_keys=True))
