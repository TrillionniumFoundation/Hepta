"""Qualify explicit native journal selection through actual Agent/Worker APIs.

The unchanged engine qualification remains a separate pinned prerequisite.
This gate exercises current product code, independent Worker processes, native
consumer tests and durable ownership. It does not certify a fully native Worker.
"""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time
import unittest

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ''):
    sys.path.insert(0, str(ROOT))

CONSUMERS = (
    'tests.test_hia_agent_native_tools.NativeLifecycleTests.test_all_tools_and_full_u8_native_workload',
    'tests.test_hia_agent_native_tools.NativeLifecycleTests.test_published_version_lease_survives_rollback_and_release_is_checked',
    'tests.test_hia_owned_leases.ActualNativeOwnedSlotLeaseTests.test_compile_adopt_invoke_replay_release_and_restart',
)


def source_identity(root, expected_head):
    """Reject hidden Git state before importing an owner or creating output."""
    if type(expected_head) is not str or re.fullmatch('[0-9a-f]{40}', expected_head) is None:
        raise ValueError('product qualification requires the full lowercase expected commit')
    overrides = ('GIT_DIR', 'GIT_WORK_TREE', 'GIT_COMMON_DIR', 'GIT_INDEX_FILE',
                 'GIT_OBJECT_DIRECTORY', 'GIT_ALTERNATE_OBJECT_DIRECTORIES')
    if any(name in os.environ for name in overrides):
        raise ValueError('ambient Git source overrides are not admitted')
    root = Path(root)
    if not root.is_absolute() or root != root.resolve(strict=True):
        raise ValueError('source must be a canonical absolute checkout root')

    def git(*args):
        return subprocess.check_output(['git', '--no-replace-objects', '-C', str(root), *args],
                                       stderr=subprocess.PIPE, timeout=90)

    if Path(os.fsdecode(git('rev-parse', '--show-toplevel')).strip()).resolve() != root:
        raise ValueError('source must be the actual Git checkout root')
    if git('rev-parse', 'HEAD').decode().strip() != expected_head:
        raise ValueError('source commit mismatch')
    if git('status', '--porcelain=v1', '--untracked-files=all', '--ignored=matching', '-z'):
        raise ValueError('source must be clean, including untracked and ignored files')
    if any(row and (row[:1].islower() or row[:1] == b'S')
           for row in git('ls-files', '-v', '-z').split(b'\0')):
        raise ValueError('source checkout has hidden index flags')
    tree = git('rev-parse', expected_head + '^{tree}').decode().strip()
    listing = git('ls-tree', '-r', '--full-tree', '-z', tree)
    if not listing or not listing.endswith(b'\0'):
        raise ValueError('source inventory is empty or incomplete')
    from tools.hia_core_source_identity import _digest_file
    files = {}
    for record in listing.split(b'\0')[:-1]:
        metadata, separator, raw_name = record.partition(b'\t')
        fields = metadata.split(b' ')
        if not separator or len(fields) != 3:
            raise ValueError('malformed source tree member')
        mode, kind, blob = fields
        name = raw_name.decode('utf-8')
        if (mode not in (b'100644', b'100755') or kind != b'blob'
                or re.fullmatch(rb'[0-9a-f]{40}', blob) is None
                or name in files or any(part in ('', '.', '..', '.git') for part in name.split('/'))):
            raise ValueError('source tree requires unique ordinary file members')
        files[name] = _digest_file(root / name, expected_blob=blob.decode(), expected_mode=mode.decode())
    if git('rev-parse', 'HEAD').decode().strip() != expected_head:
        raise ValueError('source HEAD changed during identity read')
    return {'head': expected_head, 'tree': tree, 'files': len(files),
            'file_inventory_sha256': sha256(json.dumps(files, sort_keys=True,
                                                      separators=(',', ':')).encode()).hexdigest()}


def snapshot():
    from tools.hia_selfhost_contract import _source_paths
    paths = set(_source_paths(ROOT)) | {
        'tests/test_hia_agent_store_selection.py', 'tools/qualify_hia_native_store_product.py',
        'tools/build_hia_native_store_selection.py',
    }
    return {str(path): sha256((ROOT / path).read_bytes()).hexdigest() for path in sorted(paths)}


def qualify(manifest, manifest_sha256, qualification, qualification_sha256, expected_head, output):
    checkout = source_identity(ROOT, expected_head)
    from hepta.hia_agent_store_selection import NativeStoreSelection, native_store_scope
    from hepta.hia_native_helpers import _read
    from tools.hia_native_store_contract import DIRECT_TESTS
    output, qualification = Path(output), Path(qualification)
    if (not output.is_absolute() or output != output.resolve() or os.path.lexists(output)
            or output == ROOT or ROOT in output.parents):
        raise ValueError('product qualification requires a fresh canonical external output')
    original = _read(qualification, 8 << 20)
    engine = json.loads(original.raw)
    if (sha256(original.raw).hexdigest() != qualification_sha256
            or engine.get('status') != 'NATIVE_STORE_DIRECT_PASS'
            or engine.get('phase') != 'completed'
            or engine.get('native_store_engine_qualified') is not True
            or engine.get('required_test_names') != list(DIRECT_TESTS)
            or any(type(engine.get(key)) is not int or engine[key] != expected for key, expected in (
                ('tests_expected', 3), ('tests_run', 3), ('failures', 0), ('errors', 0),
                ('skipped', 0), ('expected_failures', 0), ('unexpected_successes', 0)))):
        raise ValueError('original Store engine qualification is missing or differs')
    selected = NativeStoreSelection(manifest, manifest_sha256)
    output.mkdir(mode=0o700)
    before = snapshot()
    report = {'schema': 'hepta.hia.native-store-product-qualification.v1', 'status': 'HOLD',
              'phase': 'testing', 'source_head': expected_head, 'source_dirty': False,
              'source_checkout': checkout,
              'source_manifest': before, 'selection': selected.identity(),
              'original_qualification_sha256': qualification_sha256,
              'scope': {'native_durable_engine': True, 'hosted_transport': True,
                        'hosted_managed_projection': True, 'whole_worker_native': False,
                        'sqlite_migration': False, 'managed_projection_bytes': 262144},
              'suites': []}
    record = output / 'qualification.json'

    def save():
        record.write_text(json.dumps(report, sort_keys=True, indent=2) + '\n')

    save()
    started = time.monotonic()
    previous = {name: os.environ.get(name) for name in (
        'HEPTA_NATIVE_STORE_TEST_MANIFEST', 'HEPTA_NATIVE_STORE_TEST_SHA256',
        'HEPTA_NATIVE_STORE_TEST_QUALIFICATION')}
    os.environ.update(HEPTA_NATIVE_STORE_TEST_MANIFEST=str(manifest),
                      HEPTA_NATIVE_STORE_TEST_SHA256=manifest_sha256,
                      HEPTA_NATIVE_STORE_TEST_QUALIFICATION=str(qualification))
    try:
        with (output / 'tests.log').open('w') as log:
            for name, names, native, expected in (
                ('product', ['tests.test_hia_agent_store_selection'], False, 13),
                ('original-consumers', CONSUMERS, True, 3),
            ):
                suite = unittest.TestLoader().loadTestsFromNames(names)
                if suite.countTestCases() != expected:
                    raise ValueError('product gate test inventory differs: ' + name)
                with native_store_scope(manifest if native else None,
                                        manifest_sha256 if native else None):
                    result = unittest.TextTestRunner(stream=log, verbosity=2).run(suite)
                summary = {'name': name, 'tests_expected': expected, 'tests_run': result.testsRun,
                           'failures': len(result.failures), 'errors': len(result.errors),
                           'skipped': len(result.skipped), 'expected_failures': len(result.expectedFailures),
                           'unexpected_successes': len(result.unexpectedSuccesses)}
                report['suites'].append(summary)
                log.flush()
                save()
                if (result.testsRun != expected or not result.wasSuccessful()
                        or result.skipped or result.expectedFailures or result.unexpectedSuccesses):
                    raise ValueError('native Store product controls did not all pass: ' + name)
        selected.check()
        after = _read(qualification, 8 << 20)
        if (after.raw != original.raw or after.identity != original.identity or snapshot() != before
                or source_identity(ROOT, expected_head) != checkout):
            raise ValueError('qualified source, selection or original receipt changed')
        report.update(status='NATIVE_STORE_PRODUCT_PASS', phase='completed',
                      source_stable=True, original_receipt_stable=True, selection_stable=True)
    except BaseException as error:
        report['error'] = type(error).__name__ + ': ' + str(error)
        raise
    finally:
        for name, value in previous.items():
            if value is None:
                os.environ.pop(name, None)
            else:
                os.environ[name] = value
        report['wall_seconds'] = time.monotonic() - started
        save()
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--manifest', required=True, type=Path)
    parser.add_argument('--manifest-sha256', required=True)
    parser.add_argument('--qualification', required=True, type=Path)
    parser.add_argument('--qualification-sha256', required=True)
    parser.add_argument('--expected-head', required=True)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    if (not sys.flags.isolated or sys.flags.no_site or not sys.dont_write_bytecode
            or sys.flags.optimize):
        raise ValueError('product qualification requires isolated normal-site python -I -B')
    if any(name.startswith(('HEPTA_', 'HIA_', 'GIT_')) for name in os.environ):
        raise ValueError('product qualification requires an environment without ambient selectors')
    result = qualify(args.manifest, args.manifest_sha256, args.qualification,
                     args.qualification_sha256, args.expected_head, args.output)
    print(json.dumps({key: result[key] for key in ('status', 'suites', 'scope', 'wall_seconds')}, sort_keys=True))


if __name__ == '__main__':
    main()
