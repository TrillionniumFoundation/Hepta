"""Use both original continuation suites and the two original multi-family no-child callers."""
from contextlib import redirect_stdout
from io import StringIO
import json
import os
from pathlib import Path
import subprocess
import sys
from types import SimpleNamespace
import unittest
import tempfile
from unittest.mock import patch

sys.path[:0] = [str(Path.cwd()), str(Path(__file__).resolve().parent)]
from audit import Observe, inputs, observed, builder, need, read, pin, compare, ORIGINAL
from tools import qualify_hia_continuation_no_child as callers
from tools.run_hia_unittest_gate import complete_result
from tests import test_hia_continuation_native as native, test_hia_continuation as continuation


def main(work):
    _, cold, options = inputs(work)
    observer = Observe()
    results, ids = {}, []
    issued = work / 'selected-execution-observation'
    compare(work / 'ordinary', 'execution-observation')

    class Result(unittest.TextTestResult):
        def startTest(self, test):
            ids.append(test.id())
            super().startTest(test)

    qualified = Path(os.environ.get('QUALIFICATION_DIR', work / 'no-child'))
    os.environ['HEPTA_HIA_NATIVE_CONTINUATION_COLD_REPORT'] = str(cold)
    selected = observed(builder.build, observer, options, work, results)
    # Keep the two large bounded outputs of the dedicated temporary fixture on
    # a separate volume when requested. Subsequent fixture directories use TMPDIR.
    temporary = tempfile.tempdir
    if 'PACK_TMPDIR' in os.environ:
        tempfile.tempdir = os.environ['PACK_TMPDIR']

    def fresh(*args, **kwargs):
        if len(args) >= 3 and args[2] == cold:
            tempfile.tempdir = temporary
        return selected(*args, **kwargs)

    with patch.object(builder, 'build', fresh):
        suite = unittest.TestSuite(unittest.defaultTestLoader.loadTestsFromModule(m) for m in (native, continuation))
        total = suite.countTestCases()
        result = unittest.TextTestRunner(verbosity=2, resultclass=Result).run(suite)
        need(complete_result(result, total) and len(set(ids)) == total, 'original acceptance incomplete')
        args = ['qualify_hia_continuation_no_child.py', '--cold-report', str(cold), '--evidence', str(qualified)]
        with patch.object(sys, 'argv', args), redirect_stdout(StringIO()):
            need(callers.main() == 0, 'no-child qualification')
    original = read(qualified / 'report.json')
    need(original['status'] == 'PASS' and original['scope'].startswith('MATCHING_SOURCE_COLD')
         and original['source_and_bundle_unchanged'] and original['actual_internal_handoffs_covered_by_both_original_scripts']
         and len(original['rows']) == 2 and set(results) == set(ORIGINAL), 'missing multi-family coverage')
    checks = []
    run = subprocess.run

    def record(*args, **kwargs):
        result = run(*args, **kwargs)
        checks.append(result.returncode)
        return result

    # Repeat each installed-wheel test with the exact CLI release paths. The original
    # suite above still exercises its own independent fixture construction unchanged.
    wheels = work / 'direct-wheels'
    wheels.mkdir(mode=0o700)
    case = native.ContinuationNativeTests()
    case.directory = SimpleNamespace(name=str(wheels))
    with patch.object(subprocess, 'run', side_effect=record):
        for in_process in (False, True):
            leaf = issued / ('inprocess-manifest.json' if in_process else 'manifest.json')
            with patch.object(case, 'development_selected_bundle', return_value=leaf):
                case.installed_wheel_case(in_process=in_process)
    need(checks == [0]*4, 'wheel commands')
    report = {'schema': 'hepta.hia.native-continuation-consumers.v1', 'status': 'PASS',
              'test_count': total, 'tests': sorted(ids), 'direct_wheel_exit_codes': checks,
              'wheel_sha256': sorted(pin(p) for p in wheels.glob('*/wheels/*.whl')),
              'cold_report_sha256': pin(cold), 'cold_elapsed_ns': read(cold)['wall_elapsed_ns'],
              'source_builder_manifest_sha256': options['source_builder_manifest_sha256'],
              'families': results, 'production_activated': False,
              'original_callers': [{k: row[k] for k in ('module', 'method', 'original_script_sha256',
                                   'original_test_source_sha256', 'returncode', 'native_counts')} for row in original['rows']],
              'combined_native_counts': original['combined_native_counts']}
    print(json.dumps(report, sort_keys=True, indent=2))


if __name__ == '__main__':
    main(Path(sys.argv[1]).resolve(strict=True))
