"""Run unchanged original modules and the separate new source binding controls."""
import importlib.util
import json
from pathlib import Path
import sys
import time
import unittest

BASE = Path(__file__).resolve().parent
SOURCE = BASE.parent / 'f29-candidate'
OUTPUT = BASE.parent / 'actual-source-controls-v1'
GROUP = sys.argv[1]
MODULES = {
    'original-derivation': [
        'tests.test_hia_seed_direct_edges',
        'tests.test_hia_native_source_manifest',
        'tests.test_hia_artifact_page_native_source_profile',
        'tests.test_hia_caller_qualifier_source_gate',
        'tests.test_hia_service_bootstrap_sources',
        'tests.test_hia_agent_proof_source_history'],
    'original-history': [
        'tests.test_hia_bootstrap_carrier_predecessor',
        'tests.test_hia_source8_builder_history',
        'tests.test_hia_current_source_generation'],
    'new-comparison-binding': ['exact_comparison_history_controls'],
}
sys.path.insert(0, str(SOURCE))
if GROUP == 'new-comparison-binding':
    spec = importlib.util.spec_from_file_location('exact_comparison_history_controls', BASE / 'test_exact_comparison_history.py')
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)


def ids(suite):
    result = []
    for value in suite:
        result.extend(ids(value) if isinstance(value, unittest.TestSuite) else [value.id()])
    return result


suite = unittest.defaultTestLoader.loadTestsFromNames(MODULES[GROUP])
actual_ids = ids(suite)
assert actual_ids and len(set(actual_ids)) == len(actual_ids)
assert all('_FailedTest' not in name for name in actual_ids)
if GROUP == 'new-comparison-binding':
    assert len(actual_ids) == 12
with (OUTPUT / (GROUP + '.ids.json')).open('x') as stream:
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
    with (OUTPUT / (GROUP + '.events.json')).open('x') as stream:
        json.dump(events, stream, sort_keys=True, indent=2)
        stream.write('\n')
summary = {'group': GROUP, 'modules': MODULES[GROUP], 'planned_test_ids': actual_ids,
           'tests_run': result.testsRun, 'failures': [(test.id(), detail) for test, detail in result.failures],
           'errors': [(test.id(), detail) for test, detail in result.errors],
           'skipped': [(test.id(), reason) for test, reason in result.skipped],
           'was_successful': result.wasSuccessful()}
with (OUTPUT / (GROUP + '.summary.json')).open('x') as stream:
    json.dump(summary, stream, sort_keys=True, indent=2)
    stream.write('\n')
raise SystemExit(not (result.wasSuccessful() and result.testsRun == len(actual_ids) and not result.skipped))
