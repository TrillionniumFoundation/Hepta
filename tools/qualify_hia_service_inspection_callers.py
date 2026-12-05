"""Run every original ordinary inspection caller with its retained body forbidden.

Both complete original bodies are poisoned in this test process. Actual child
processes inherit the selector, not Python monkeypatches. The eight original
separate administrator-bundle modules retain their separate
gates. Their original inputs are not changed to acquire this new helper.
This command cannot establish whole-project dynamic-caller closure.

Current additive caller methods are included under the unchanged original budgets.
"""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from contextlib import ExitStack
import ctypes
from hashlib import sha256
import json
import os
from pathlib import Path
import struct
import sys
import time
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ''):
    sys.path.insert(0, str(ROOT))
FIXTURE_NAME = 'tests/fixtures/hia_emission_original_73f1634/original-freeze.json'
FIXTURE_SHA256 = 'dec08c099ea1d262f1a3d32dc34801c816484bda6724fac60f5a8a1d5d8c4048'


def admit_original_sources(root, inventory, *, terminal_evidence=None):
    """Preserve original source pins with exact reviewed terminal-test admission."""
    from hepta.hia_native_helpers import HELPERS
    records = {record['path']: record['sha256'] for record in inventory['callers'].values()}
    count = len(HELPERS)
    if count < 37:
        raise ValueError('the original native helper registry lost an owner')
    original_line = b'        self.assertEqual(len(HELPERS), 37)\n'
    current_line = ('        self.assertEqual(len(HELPERS), ' + str(count) + ')\n').encode()
    from tools.hia_additive_caller_source_admission import capture_caller_terminal_admission
    if terminal_evidence is not None and type(terminal_evidence) is not list:
        raise ValueError('terminal admission evidence must be an explicit list')
    terminal = capture_caller_terminal_admission(root, records, authority=FIXTURE_NAME)
    adjustments = []
    for name, digest in records.items():
        raw = terminal.raw(name)
        actual = sha256(raw).hexdigest()
        if actual == digest:
            continue
        if terminal.permits(name, digest, raw):
            continue
        if (name != 'tests/test_hia_worker_native_helpers.py'
                or raw.count(current_line) != 1
                or sha256(raw.replace(current_line, original_line, 1)).hexdigest() != digest):
            raise ValueError('original caller source differs: ' + name)
        adjustments.append({'path': name, 'original_sha256': digest, 'current_sha256': actual,
            'original_helper_count': 37, 'current_helper_count': count,
            'sole_permitted_change': 'one exact registry-count assertion decimal literal',
            'all_other_source_bytes_unchanged': True})
    proof = terminal.finish()
    if terminal_evidence is not None:
        terminal_evidence.append(proof)
    return adjustments


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    choice = parser.add_mutually_exclusive_group(required=True)
    choice.add_argument('--cold-report', type=Path)
    choice.add_argument('--development-manifest', type=Path)
    parser.add_argument('--evidence', type=Path, required=True)
    args = parser.parse_args()
    from tools.run_hia_unittest_gate import load_declared_suite
    from tools.hia_additive_caller_source_admission import complete_current_inventory, bind_source_capture
    from tools.hia_selfhost_contract import file_digests
    from tools.build_hia_service_inspection import INPUTS
    raw = (ROOT / FIXTURE_NAME).read_bytes()
    if sha256(raw).hexdigest() != FIXTURE_SHA256:
        raise ValueError('original inspection caller inventory changed')
    original = json.loads(raw)
    modules = original['ordinary_modules']
    original_files = {record['path']: record['sha256'] for record in original['callers'].values()}
    terminal_evidence = []
    count_adjustments = admit_original_sources(ROOT, original, terminal_evidence=terminal_evidence)
    if (len(modules) != 9 or original['ordinary_count'] != 112
            or len(original['ordinary_ordered_ids']) != 112
            or len(original['callers']) != 17 or sum(len(row['recorded_ids']) for row in original['callers'].values()) != 240
            or original['separate_scope_count'] != 128):
        raise ValueError('the complete original inspection caller modules differ')
    if len(terminal_evidence) != 1:
        raise ValueError('current callers require one complete source admission')
    inventory = complete_current_inventory(modules, original['ordinary_ordered_ids'], terminal_evidence[0])
    suite, planned = load_declared_suite(modules)
    planned = list(planned)
    if planned != inventory['complete_ordered_ids']:
        raise ValueError('original complete 112-method caller inventory differs')
    def source_pins():
        paths = {*INPUTS, *original_files, *terminal_evidence[0]['captured_files'], FIXTURE_NAME,
                 'tools/qualify_hia_service_inspection_callers.py'}
        return {**file_digests(), **{name: sha256((ROOT / name).read_bytes()).hexdigest()
                                    for name in sorted(paths)}}
    before = source_pins()
    bind_source_capture(terminal_evidence[0], before)
    args.evidence.mkdir(mode=0o700, parents=True, exist_ok=False)
    if args.cold_report is not None:
        from tools.build_hia_service_inspection import build
        from tools.hia_cold_compiler import compiler_from_cold_report
        manifest = build(args.evidence / 'qualified',
                         compiler_from_cold_report(args.cold_report), args.cold_report)
        scope = 'MATCHING_SOURCE_COLD_NINE_ORDINARY_SERVICE_INSPECTION_CALLER_MODULES'
    else:
        manifest = args.development_manifest.resolve(strict=True)
        scope = 'EXPLICIT_DEVELOPMENT_NINE_ORDINARY_SERVICE_INSPECTION_CALLER_MODULES'
    from hepta import hia_agent_service as service_api
    HIAAgentService = service_api.HIAAgentService
    from hepta.hia_service_inspection_native import (ServiceInspectionFrame, SELECTOR, REQUEST_MAGIC,
        OUTPUT_BYTES, installed_service_inspection)
    image = installed_service_inspection(str(manifest))
    bundle = {str(path): sha256(path.read_bytes()).hexdigest()
              for path in sorted(manifest.parent.rglob('*')) if path.is_file()}
    started, stopped, reference_calls = [], [], []
    entries, frame_counts, mode_counts, per_test_entries = Counter(), Counter(), Counter(), defaultdict(Counter)
    active = ['outside-test']

    class Result(unittest.TextTestResult):
        def startTest(self, test):
            active[0] = test.id()
            started.append(test.id())
            super().startTest(test)

        def stopTest(self, test):
            stopped.append(test.id())
            super().stopTest(test)
            active[0] = 'outside-test'

    initializer, actual_entry = ServiceInspectionFrame.__init__, image._entry

    def counted_frame(frame, selected, *arguments, **keywords):
        if selected is not image:
            raise AssertionError('ordinary caller selected another inspection image')
        initializer(frame, selected, *arguments, **keywords)
        frame_counts[active[0]] += 1
        mode_counts[str(frame.mode)] += 1

    def counted_entry(source, size, output, capacity, state, extent):
        magic, event = struct.unpack('<2Q', ctypes.string_at(source, 16))
        code = actual_entry(source, size, output, capacity, state, extent)
        if magic == REQUEST_MAGIC and code == OUTPUT_BYTES:
            key = 'continuation:' + str(event)
        else:
            raise AssertionError('inspection machine return differs from its declared ABI')
        entries[key] += 1
        per_test_entries[active[0]][key] += 1
        return code

    def forbidden(*arguments, **keywords):
        reference_calls.append(active[0])
        raise AssertionError('ordinary caller entered the retained Python inspect/candidate bodies')

    begin = time.monotonic()
    with ExitStack() as stack:
        stack.enter_context(patch.dict(os.environ, {SELECTOR: str(manifest)}))
        for method in ('_hia_inspect_reference', '_hia_candidate_reference'):
            stack.enter_context(patch.object(HIAAgentService, method, forbidden))
        stack.enter_context(patch.object(service_api, '_SERVICE_INSPECTION_INSPECT_REFERENCE', forbidden))
        stack.enter_context(patch.object(service_api, '_SERVICE_INSPECTION_CANDIDATE_REFERENCE', forbidden))
        stack.enter_context(patch.object(ServiceInspectionFrame, '__init__', counted_frame))
        stack.enter_context(patch.object(image, '_entry', counted_entry))
        with (args.evidence / 'tests.log').open('x') as stream:
            result = unittest.TextTestRunner(stream=stream, verbosity=2, resultclass=Result).run(suite)
    stable = source_pins() == before and all(
        sha256(Path(name).read_bytes()).hexdigest() == digest for name, digest in bundle.items())
    anomalies = ('errors', 'failures', 'skipped', 'expectedFailures', 'unexpectedSuccesses')
    clean = result.wasSuccessful() and all(not getattr(result, name) for name in anomalies)
    passed = (clean and stable and started == stopped == planned and result.testsRun == len(planned)
              and not reference_calls and sum(frame_counts.values()) > 0
              and entries['continuation:0'] > 0 and entries['continuation:1'] > 0
              and entries['continuation:2'] > 0 and entries['continuation:4'] > 0
              and mode_counts['1'] > 0 and mode_counts['2'] > 0)
    report = {
        'schema': 'hepta.hia.service-inspection-nine-ordinary-callers.v1',
        'status': 'PASS' if passed else 'FAIL', 'scope': scope,
        'original_caller_inventory_baseline_commit': original['base_commit'],
        'inspection_original_tree': 'f44fef8ff1c38e4f5207b1622960c4b2e79eb05c',
        'inspection_original_local_commit': 'bc011d8daf7ae0c026953eea222ecafd525b2655',
        'inspection_original_published_same_tree_commit': '255a056c626ba7cecc8aaf7982ef059eb56778c0',
        'original_modules': modules, 'planned': planned, 'started': started, 'stopped': stopped,
        'current_caller_inventory': inventory,
        'actual_tests': result.testsRun, 'wall_seconds': time.monotonic() - begin,
        'errors': [(test.id(), error) for test, error in result.errors],
        'failures': [(test.id(), error) for test, error in result.failures],
        'skipped': [(test.id(), reason) for test, reason in result.skipped],
        'expected_failures': [(test.id(), error) for test, error in result.expectedFailures],
        'unexpected_successes': [test.id() for test in result.unexpectedSuccesses],
        'actual_inspection_frames': sum(frame_counts.values()),
        'frames_by_original_test': dict(frame_counts), 'frames_by_mode': dict(mode_counts),
        'actual_native_event_counts': dict(entries),
        'native_event_counts_by_original_test': dict(per_test_entries),
        'native_image_sha256': image.image_sha256,
        'reference_calls': reference_calls, 'retained_inspection_bodies_forbidden': True,
        'reference_poison_scope': 'test process; subprocesses inherit selector, not Python patches',
        'all_nine_ordinary_modules_unfiltered': True, 'original_test_budgets_changed': False,
        'source_and_bundle_unchanged': stable, 'source_pins': before, 'bundle_pins': bundle,
        'original_registry_count_assertion_adjustments': count_adjustments,
        'original_terminal_test_source_admission': terminal_evidence,
        'separate_original_administrator_scope_gates': original['separate_scope_modules'],
        'whole_project_dynamic_caller_closure_claimed': False,
        'whole_native_delivery_qualified': False,
    }
    (args.evidence / 'report.json').write_text(json.dumps(report, indent=2, sort_keys=True) + '\n')
    print(json.dumps({key: report[key] for key in ('status', 'scope', 'actual_tests', 'wall_seconds',
                                                 'actual_inspection_frames')}))
    return 0 if passed else 1


if __name__ == '__main__':
    raise SystemExit(main())
