"""Run exactly the original four source modules and the separately pinned current observer."""
import importlib.util
import json
from pathlib import Path
import sys
import time
import unittest

BASE = Path(__file__).resolve().parents[1]
SOURCE = BASE / 'source'
OUTPUT = BASE / 'actual-source-controls-v1'
sys.path.insert(0, str(SOURCE))
spec = importlib.util.spec_from_file_location('current_comparison_controls', BASE / 'controls/test_current_comparison.py')
current = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = current
spec.loader.exec_module(current)
plan = json.loads((BASE / 'controls/plan.json').read_bytes())
modules = ['tests.test_hia_program_runtime_prepared', 'tests.test_hia_program_runtime_arithmetic',
           'tests.test_hia_program_runtime_dispatch', 'tests.test_hia_program_runtime_opcode_membership',
           'current_comparison_controls']
suite = unittest.defaultTestLoader.loadTestsFromNames(modules)


def ids(suite):
    result = []
    for value in suite:
        result.extend(ids(value) if isinstance(value, unittest.TestSuite) else [value.id()])
    return result


actual_ids = ids(suite)
expected_ids = plan['original_source_test_ids'] + plan['new_current_test_ids']
assert len(actual_ids) == 60 and len(set(actual_ids)) == 60
assert sorted(actual_ids) == sorted(expected_ids), (actual_ids, expected_ids)
with (OUTPUT / 'actual-test-ids.json').open('x') as stream:
    json.dump(actual_ids, stream, sort_keys=True, indent=2)
    stream.write('\n')
events = []


class RecordedResult(unittest.TextTestResult):
    def startTest(self, test):
        events.append({'event': 'start', 'id': test.id(), 'monotonic_ns': time.monotonic_ns()})
        return super().startTest(test)

    def stopTest(self, test):
        events.append({'event': 'stop', 'id': test.id(), 'monotonic_ns': time.monotonic_ns()})
        return super().stopTest(test)


try:
    result = unittest.TextTestRunner(verbosity=2, resultclass=RecordedResult).run(suite)
finally:
    with (OUTPUT / 'test-events.json').open('x') as stream:
        json.dump(events, stream, sort_keys=True, indent=2)
        stream.write('\n')
summary = {'tests_run': result.testsRun, 'failures': [test.id() for test, _ in result.failures],
           'errors': [test.id() for test, _ in result.errors], 'skipped': [(test.id(), reason) for test, reason in result.skipped],
           'was_successful': result.wasSuccessful()}
with (OUTPUT / 'test-summary.json').open('x') as stream:
    json.dump(summary, stream, sort_keys=True, indent=2)
    stream.write('\n')
raise SystemExit(not result.wasSuccessful())
