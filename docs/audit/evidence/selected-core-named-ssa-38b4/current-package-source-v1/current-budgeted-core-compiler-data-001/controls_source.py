"""Run only the eight actual-build source/data controls, with no skipped acceptance."""
import json
import os
from pathlib import Path
import sys
import time
import unittest

root, output = (Path(a).resolve() for a in sys.argv[1:])
sys.path.insert(0, str(root))
os.environ['HIA_CURRENT_CORE_BUILD_EVIDENCE'] = '/workspace/scratch/38b49c2e4241/platform-38b4/current-budgeted-core-build-001/attempt001'
suite = unittest.defaultTestLoader.loadTestsFromName('tests.test_hia_current_budgeted_core_compiler.CurrentCoreCompilerDataControls')

def ids(item):
    if isinstance(item, unittest.TestSuite):
        return [name for child in item for name in ids(child)]
    return [item.id()]

selected = ids(suite)
if len(selected) != 8 or len(set(selected)) != 8:
    raise ValueError('source control inventory differs')
start = time.monotonic_ns()
result = unittest.TextTestRunner(stream=sys.stderr, verbosity=2).run(suite)
value = {'selected': selected, 'tests_run': result.testsRun,
         'errors': [(x.id(), trace) for x, trace in result.errors],
         'failures': [(x.id(), trace) for x, trace in result.failures],
         'skipped': [(x.id(), reason) for x, reason in result.skipped],
         'elapsed_ns': time.monotonic_ns() - start, 'native_components_run': 0,
         'target_executed': False, 'executed_python_code_attested': False,
         'success': result.wasSuccessful() and result.testsRun == 8 and not result.skipped}
with (output / 'CONTROLS_RESULT.json').open('xb') as stream:
    stream.write(json.dumps(value, sort_keys=True, indent=2).encode() + b'\n')
print(json.dumps({'success': value['success'], 'tests_run': value['tests_run'],
                  'errors': len(value['errors']), 'failures': len(value['failures']),
                  'skipped': len(value['skipped']), 'native_components_run': 0}), flush=True)
raise SystemExit(0 if value['success'] else 1)
