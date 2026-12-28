"""Publish an explicit native Store selection from an original qualified build.

This host-side publisher preserves the fixed HIA engine/initializer/module pins.
It does not migrate state, activate a service or certify the new Agent adapter.
"""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ''):
    sys.path.insert(0, str(ROOT))

from hepta.hia_agent_store_selection import FILES, MANIFEST, NativeStoreSelection, manifest_value
from hepta.hia_native_helpers import _read
from tools.hia_native_store_contract import DIRECT_TESTS


def publish(qualification, qualification_sha256, output):
    qualification, output = Path(qualification), Path(output)
    if (not qualification.is_absolute() or qualification != qualification.resolve(strict=True)
            or qualification.name != 'qualification.json'
            or not output.is_absolute() or output != output.resolve()
            or output == ROOT or ROOT in output.parents
            or qualification.parent == output or qualification.parent in output.parents
            or os.path.lexists(output)):
        raise ValueError('native Store selection needs a canonical original report and fresh external output')
    if (type(qualification_sha256) is not str
            or re.fullmatch('[0-9a-f]{64}', qualification_sha256) is None):
        raise ValueError('native Store selection needs the original qualification SHA256')
    captured = _read(qualification, 8 << 20)
    if sha256(captured.raw).hexdigest() != qualification_sha256:
        raise ValueError('native Store qualification pin differs')
    report = json.loads(captured.raw)
    if (report.get('schema') not in ('hepta.hia.native-store-direct-qualification.v1',
                                    'hepta.hia.native-store-direct-qualification.v2')
            or report.get('status') != 'NATIVE_STORE_DIRECT_PASS'
            or report.get('phase') != 'completed'
            or report.get('native_store_engine_qualified') is not True
            or report.get('required_test_names') != list(DIRECT_TESTS)
            or any(type(report.get(key)) is not int or report[key] != expected for key, expected in (
                ('tests_expected', 3), ('tests_run', 3), ('failures', 0), ('errors', 0),
                ('skipped', 0), ('expected_failures', 0), ('unexpected_successes', 0)))):
        raise ValueError('native Store original qualification did not complete its unchanged controls')
    folder = qualification.parent
    inputs = {
        'engine': folder / 'engine/hia-agent-store',
        'initializer': folder / 'initialize/hia-agent-store-init',
        'batch': folder / 'batch/hia-agent-batch-commit',
        'cost_sequence': folder / 'cost-sequence/hia-sqlite-agent-cost-sequence',
        **{'module-' + str(i): folder / ('engine/module-root/module-%d.bin' % i) for i in range(4)},
    }
    if set(report.get('artifacts', {})) != set(inputs):
        raise ValueError('native Store original product inventory differs')
    products = {name: _read(path, 4 << 20) for name, path in inputs.items()}
    if any(sha256(value.raw).hexdigest() != report['artifacts'][name]
           for name, value in products.items()):
        raise ValueError('native Store original products changed after qualification')
    copies = {'hia-agent-store': products['engine'], 'hia-agent-store-init': products['initializer'],
              **{'module-%d.bin' % i: products['module-' + str(i)] for i in range(4)}}
    if any(sha256(value.raw).hexdigest() != FILES[name] for name, value in copies.items()):
        raise ValueError('native Store selection does not match its fixed implementation')
    output.mkdir(mode=0o700)
    for name, value in copies.items():
        with (output / name).open('xb') as stream:
            stream.write(value.raw)
            os.fchmod(stream.fileno(), 0o500 if name.startswith('hia-') else 0o400)
            stream.flush()
            os.fsync(stream.fileno())
    raw = (json.dumps(manifest_value(), indent=2, sort_keys=True) + '\n').encode()
    path = output / MANIFEST
    with path.open('xb') as stream:
        stream.write(raw)
        os.fchmod(stream.fileno(), 0o400)
        stream.flush()
        os.fsync(stream.fileno())
    for original in (captured, *products.values()):
        after = _read(original.path, 8 << 20)
        if after.raw != original.raw or after.identity != original.identity:
            raise ValueError('native Store source custody changed before publication')
    output.chmod(0o500)
    directory = os.open(output, os.O_DIRECTORY | os.O_NOFOLLOW | os.O_RDONLY | os.O_CLOEXEC)
    try:
        os.fsync(directory)
    finally:
        os.close(directory)
    parent = os.open(output.parent, os.O_DIRECTORY | os.O_NOFOLLOW | os.O_RDONLY | os.O_CLOEXEC)
    try:
        os.fsync(parent)
    finally:
        os.close(parent)
    pin = sha256(raw).hexdigest()
    selected = NativeStoreSelection(path, pin)
    return {'status': 'NATIVE_STORE_OPERATOR_SELECTION_PUBLISHED',
            'manifest': str(path), 'manifest_sha256': pin,
            'original_qualification_sha256': qualification_sha256,
            'identity': selected.identity(), 'default_sqlite_replaced': False,
            'state_migrated': False, 'active_service_changed': False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--qualification', required=True, type=Path)
    parser.add_argument('--qualification-sha256', required=True)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    print(json.dumps(publish(args.qualification, args.qualification_sha256, args.output),
                     sort_keys=True))


if __name__ == '__main__':
    main()
