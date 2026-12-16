"""Run only the fixed corrected source/data control, with no skipped acceptance."""
import json
from pathlib import Path
import sys
import time
import unittest

root, output = (Path(a).resolve() for a in sys.argv[1:])
sys.path.insert(0, str(root))
suite = unittest.defaultTestLoader.loadTestsFromName('tests.test_hia_current_budgeted_cfg_profile.CurrentBudgetedCfgTests.test_packet_and_linker_keep_closed_profile_boundaries')

def ids(item):
    if isinstance(item, unittest.TestSuite):
        return [name for child in item for name in ids(child)]
    return [item.id()]

selected = ids(suite)
if len(selected) != 1 or len(set(selected)) != 1:
    raise ValueError('source control inventory differs')
start = time.monotonic_ns()
result = unittest.TextTestRunner(stream=sys.stderr, verbosity=2).run(suite)
value = {'selected': selected, 'tests_run': result.testsRun,
         'errors': [(x.id(), trace) for x, trace in result.errors],
         'failures': [(x.id(), trace) for x, trace in result.failures],
         'skipped': [(x.id(), reason) for x, reason in result.skipped],
         'elapsed_ns': time.monotonic_ns() - start, 'native_components_run': 0,
         'target_executed': False, 'executed_python_code_attested': False,
         'success': result.wasSuccessful() and result.testsRun == 1 and not result.skipped}
with (output / 'CONTROLS_RESULT.json').open('xb') as stream:
    stream.write(json.dumps(value, sort_keys=True, indent=2).encode() + b'\n')
print(json.dumps({'success': value['success'], 'tests_run': value['tests_run'],
                  'errors': len(value['errors']), 'failures': len(value['failures']),
                  'skipped': len(value['skipped']), 'native_components_run': 0}), flush=True)
raise SystemExit(0 if value['success'] else 1)
