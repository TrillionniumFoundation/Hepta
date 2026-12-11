"""Collect ordinary combined-source tests while prohibiting process creation."""
from pathlib import Path
import argparse
import hashlib
import io
import json
import subprocess
import sys
import time
import unittest

parser = argparse.ArgumentParser()
parser.add_argument('mode', choices=('consumer', 'source'))
parser.add_argument('--evidence', required=True)
args = parser.parse_args()
root = Path.cwd()
sys.path.insert(0, str(root))
destination = Path(args.evidence)
destination.mkdir(parents=True, exist_ok=True)
head = subprocess.check_output(['git', 'rev-parse', 'HEAD'], text=True).strip()
tree = subprocess.check_output(['git', 'rev-parse', 'HEAD^{tree}'], text=True).strip()
assert not subprocess.check_output(['git', 'status', '--porcelain'], text=True)
files = [
    'MANIFEST.in', 'hepta/hia_agent_contract.py', 'tools/hia_selfhost_contract.py',
    '.github/workflows/hia-retained-native-default-controls.yml',
    'tools/hia_native_final_native_prepare.py', 'tools/hia_native_final_policy_prepare.py',
    'tests/test_hia_native_final_publication.py',
    'docs/HIA_NATIVE_FINAL_CONSUMER_SOURCE_MIGRATION.md',
    'tests/fixtures/hia_native_final_consumer_predecessors_v1.json.gz',
    'tests/fixtures/hia_native_final_consumer_successor_v1.json',
    'tests/test_hia_native_final_consumer_successor.py',
    'tools/generate_hia_native_final_consumer_successor.py',
    'tools/hia_native_final_consumer_successor.py',
    'docs/HIA_SELFHOST_CORE_SUPPORT.json', 'docs/HIA_NATIVE_SOURCE_AUTHORITY.json',
    'docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json', 'docs/HIA_CORE_NATIVE_RETIREMENT.json',
    'tests/test_hia_agent_schema_native.py', 'tests/test_hia_discovery_bootstrap.py',
    'tests/test_hia_composite_diagnostic_sources.py',
    'tools/generate_hia_composite_constructor.py',
    'tools/generate_hia_composite_functions.py',
    'examples/hia_bootstrap/worker_artifact_authority.hepta',
    *['examples/hia_bootstrap/agent_' + prefix + 'schema.hepta'
      for prefix in ('', 'payload_', 'plan_', 'response_', 'verify_response_')],
]

def snapshot():
    return {name: {'bytes': (root / name).stat().st_size,
                   'sha256': hashlib.sha256((root / name).read_bytes()).hexdigest()}
            for name in files}

before = snapshot()
blocked = []

def guard(event, _arguments):
    if event.startswith(('subprocess.', 'os.exec', 'os.spawn', 'os.posix_spawn', 'os.fork')) or event in ('os.system', 'pty.spawn'):
        blocked.append(event)
        raise RuntimeError('source-only check does not launch processes: ' + event)

sys.addaudithook(guard)
selectors = ['tests.test_hia_native_final_consumer_successor'] if args.mode == 'consumer' else [
    'tests.test_hia_discovery_bootstrap.DiscoveryBootstrapTests.test_context_consumer_accepts_current_discovery_metadata',
    'tests.test_hia_discovery_bootstrap.DiscoveryBootstrapTests.test_manifest_and_worker_metadata_publish_both_retained_resources',
    'tests.test_hia_discovery_bootstrap.DiscoveryDocumentPackTests.test_artifact_authority_source_matches_current_generator',
    'tests.test_hia_agent_schema_native.AgentSchemaSourceTests',
    'tests.test_hia_composite_diagnostic_sources.CompositeDiagnosticSourceTests',
    'tests.test_hia_native_final_publication.NativeFinalPublicationSelectionTests.test_native_preparation_emits_the_exact_final_cold_catalog',
    'tests.test_hia_native_final_publication.NativeFinalPublicationSelectionTests.test_canonical_selection_keeps_original_process_and_writer_bodies',
    'tests.test_hia_native_final_publication.NativeFinalPublicationSelectionTests.test_original_publication_asts_select_explicit_final_entries',
]
started = time.monotonic()
suite = unittest.defaultTestLoader.loadTestsFromNames(selectors)
expected = suite.countTestCases()
stream = io.StringIO()
result = unittest.TextTestRunner(stream=stream, verbosity=2).run(suite)
after = snapshot()
observation = None
if args.mode == 'consumer' and result.wasSuccessful():
    from tests.test_hia_native_final_consumer_successor import NativeFinalConsumerSourceTests
    observation = NativeFinalConsumerSourceTests.result
summary = {
    'schema': 'hepta.audit.combined-current-source-check.v1', 'mode': args.mode,
    'head': head, 'tree': tree, 'selectors': selectors, 'expected_tests': expected,
    'tests_run': result.testsRun, 'failures': len(result.failures), 'errors': len(result.errors),
    'skipped': len(result.skipped), 'successful': result.wasSuccessful(),
    'complete': expected > 0 and result.testsRun == expected,
    'elapsed_seconds': time.monotonic() - started, 'blocked_process_events': blocked,
    'source_only': True, 'native_execution': False, 'native_qualification': False,
    'files_unchanged': before == after, 'files': before,
    'failure_records': [{'test': str(test), 'traceback': detail} for test, detail in result.failures],
    'error_records': [{'test': str(test), 'traceback': detail} for test, detail in result.errors],
    'consumer_observation': observation,
}
(destination / (args.mode + '-tests.log')).write_text(stream.getvalue())
(destination / (args.mode + '-tests.json')).write_text(json.dumps(summary, indent=2) + '\n')
print(stream.getvalue())
print(json.dumps({key: value for key, value in summary.items()
                  if key not in ('files', 'consumer_observation', 'failure_records', 'error_records')}))
raise SystemExit(0 if summary['successful'] and summary['complete'] and not result.skipped
                 and not blocked and summary['files_unchanged'] else 1)
