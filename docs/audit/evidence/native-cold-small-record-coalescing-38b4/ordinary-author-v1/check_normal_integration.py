"""Run source-only author integration controls in the explicit partial overlay."""
from pathlib import Path
import hashlib
import json
import os
import signal
import subprocess
import sys
import time
import traceback
import unittest

HERE = Path(__file__).resolve().parent
STAGE = HERE / 'normal-integration'
SOURCE = Path('/tmp/runtime-aa912-journal-component-38b4/source')
TESTS = (
    'tests.test_hia_cold_small_records',
    'tests.test_hia_cold_lz_dictionary',
    'tests.test_hia_cold_journal_raw_bypass',
    'tests.test_hia_cold_codec_word_reductions',
    'tests.test_hia_cold_driver_frame',
    'tests.test_hia_cold_codec_loops',
    'tests.test_hia_cold_bulk_word.ColdBulkWordScopeTests.test_driver_only_put_changes_and_original_partial_trap_order_remains',
)


def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}


def snapshot(paths):
    result = {}
    for path in paths:
        info = path.lstat()
        assert path.is_file() and not path.is_symlink() and info.st_nlink == 1
        result[str(path)] = {'pin': pin(path.read_bytes()),
                            'physical': [str(getattr(info, field)) for field in
                                         ('st_dev', 'st_ino', 'st_mode', 'st_size', 'st_mtime_ns', 'st_ctime_ns')]}
    return result


if '--worker' in sys.argv:
    sys.dont_write_bytecode = True
    sys.path[:0] = [str(STAGE), str(SOURCE)]
    paths = [p for root in (STAGE, SOURCE / 'hepta', SOURCE / 'tools')
             for p in root.rglob('*.py')]
    paths.extend(STAGE.glob('examples/hia_bootstrap/*'))
    before = snapshot(paths)
    report = {'schema': 'hepta.audit.small-record-normal-author-source-controls.v1',
              'partial_development_overlay': True, 'native_executed': False,
              'whole_product_qualified': False, 'tests': list(TESTS)}
    start = time.monotonic_ns()
    try:
        suite = unittest.defaultTestLoader.loadTestsFromNames(TESTS)
        result = unittest.TextTestRunner(verbosity=2).run(suite)
        report.update(passed=result.wasSuccessful(), tests_run=result.testsRun,
                      failures=len(result.failures), errors=len(result.errors), skipped=len(result.skipped))
    except BaseException:
        report.update(passed=False, traceback=traceback.format_exc())
    finally:
        after = snapshot(paths)
        report['all_observed_source_bytes_and_physical_unchanged'] = before == after
        report['passed'] = report.get('passed', False) and before == after
        report['observed_files'] = len(paths)
        report['observed_map'] = pin((json.dumps(before, sort_keys=True) + '\n').encode())
        report['elapsed_ns'] = time.monotonic_ns() - start
        report['module_origins'] = {
            name: str(Path(module.__file__).resolve())
            for name, module in sorted(sys.modules.items())
            if getattr(module, '__file__', None)
            and (Path(module.__file__).resolve().is_relative_to(STAGE)
                 or Path(module.__file__).resolve().is_relative_to(SOURCE))}
        (HERE / 'NORMAL_INTEGRATION_RESULT.json').write_text(json.dumps(report, sort_keys=True, indent=2) + '\n')
        print(json.dumps({k: v for k, v in report.items() if k != 'module_origins'}, sort_keys=True))
    raise SystemExit(0 if report['passed'] else 1)

start = time.monotonic_ns()
with (HERE / 'NORMAL_INTEGRATION.stdout').open('wb') as out, (HERE / 'NORMAL_INTEGRATION.stderr').open('wb') as err:
    child = subprocess.Popen([sys.executable, '-B', str(Path(__file__).resolve()), '--worker'],
                             stdout=out, stderr=err, start_new_session=True)
    timed_out = False
    try:
        status = child.wait(timeout=180)
    except subprocess.TimeoutExpired:
        timed_out = True
        os.killpg(child.pid, signal.SIGTERM)
        try:
            status = child.wait(timeout=3)
        except subprocess.TimeoutExpired:
            os.killpg(child.pid, signal.SIGKILL)
            status = child.wait(timeout=3)
owner = {'schema': 'hepta.audit.small-record-normal-author-source-owner.v1',
         'source_only': True, 'native_executed': False, 'timeout_seconds': 180,
         'cleanup_seconds': 3, 'timed_out': timed_out, 'returncode': status,
         'child_pid': child.pid, 'elapsed_ns': time.monotonic_ns() - start}
(HERE / 'NORMAL_INTEGRATION_OWNER.json').write_text(json.dumps(owner, sort_keys=True, indent=2) + '\n')
print(json.dumps(owner, sort_keys=True))
raise SystemExit(status or int(timed_out))
