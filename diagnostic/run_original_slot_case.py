"""Execute one unchanged original Slot full-matrix test in an explicit overlay.

The original supervisor owns all 248+7574 inputs, both original repetitions,
all VM observations, independent readback, and its original 1800/5 deadlines.
Normal-author/default selection and native ABI remain separate qualifications.
"""
from __future__ import annotations
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
import time
import traceback
import unittest

TEST = ('tests.test_hia_slot_operations_native.SlotOperationsSourceTests.'
        'test_01_complete_original248_and_derived7574_via_independent_VM')


def main():
    cli = argparse.ArgumentParser()
    cli.add_argument('--source', type=Path, required=True)
    cli.add_argument('--output', type=Path, required=True)
    args = cli.parse_args()
    root, out = args.source.resolve(strict=True), args.output.resolve(strict=True)
    activation = json.loads((out / 'activate-report.json').read_bytes())
    if activation['status'] != 'PRIVATE_COMPONENT_SOURCE_READY' or (out / 'activate-failure.json').exists():
        raise ValueError('full original matrix requires complete source and VM-control admission')
    source = root / 'tests/test_hia_slot_operations_native.py'
    raw = source.read_bytes()
    blob = sha256(raw).hexdigest()
    if __import__('hashlib').sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest() != '7fd11cf37b52f9e4a9f94f627ee9b4af4d25a2a9':
        raise ValueError('complete original test module is not the exact D93 Git object')
    # The complete held-FD/Git map has already admitted this immutable module.
    # Record the actual whole text again so the selected original method cannot
    # be confused with a newly written imitation.
    os.environ['HEPTA_HIA_SLOT_OPERATIONS_SOURCE_EVIDENCE'] = str(out / 'original-source-test')
    os.environ['PYTHONDONTWRITEBYTECODE'] = '1'
    os.chdir(root)
    sys.path.insert(0, str(root))
    started = time.monotonic()
    report = {'status': 'HOLD', 'test_id': TEST, 'runtime': sys.version,
              'original_test_file': {'bytes': len(raw), 'sha256': blob},
              'original_total_seconds': 1800, 'original_cleanup_seconds': 5,
              'normal_generator_test_executed': False, 'native_execution': False}
    try:
        suite = unittest.defaultTestLoader.loadTestsFromName(TEST)
        if suite.countTestCases() != 1:
            raise ValueError('one exact original full-matrix method')
        result = unittest.TextTestRunner(verbosity=2).run(suite)
        report.update(tests_run=result.testsRun, failures=len(result.failures),
                      errors=len(result.errors), skips=len(result.skipped))
        if source.read_bytes() != raw:
            raise ValueError('original full test module changed')
        passed = result.wasSuccessful() and result.testsRun == 1 and not result.skipped
        report.update(status='PASS' if passed else 'HOLD', elapsed_seconds=time.monotonic() - started)
        code = 0 if passed else 1
    except BaseException as error:
        report.update(error={'type': type(error).__name__, 'message': str(error), 'traceback': traceback.format_exc()},
                      elapsed_seconds=time.monotonic() - started)
        code = 1
    raw_report = (json.dumps(report, sort_keys=True, indent=2) + '\n').encode()
    with (out / 'matrix-invocation-result.json').open('xb') as stream:
        stream.write(raw_report)
        stream.flush()
        os.fsync(stream.fileno())
    print(json.dumps({'status': report['status'], 'report_bytes': len(raw_report),
                      'report_sha256': sha256(raw_report).hexdigest()}), flush=True)
    return code


if __name__ == '__main__':
    raise SystemExit(main())
