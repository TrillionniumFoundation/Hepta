"""Slot public-v4 full original-first supervisor.

All 248 + 7,574 original inputs, 180/1,800 second child budgets, the 1,800
second total bound and 5 second cleanup remain. Existing snapshot-v3 raw
records and their full differences are mandatory; original-v1 is not relabelled.
"""
from __future__ import annotations
import argparse
from pathlib import Path
import os
import sys
import time
import traceback

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ''):
    sys.path.insert(0, str(ROOT))
from tests.hia_slot_operations_qualification_support import (
    ORIGINAL_SECONDS, CANDIDATE_SECONDS, TOTAL_SECONDS, CLEANUP_SECONDS,
    ORACLE_PREFIX, DERIVED_FILE, admit_originals, admit_cases, admit_product,
    canonical, clean_environment, pin, read_json, regular_bytes, run_owned,
    successful_exit, write_json,
)
from tools.read_hia_slot_public_observations_v4 import RAW_FILES, CONTRACT, CAPTURE_VERSION, V4_SOURCES


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=ROOT)
    parser.add_argument('--oracle-root', type=Path)
    parser.add_argument('--derived-inputs', type=Path)
    parser.add_argument('--product-freeze', type=Path, required=True)
    parser.add_argument('--product-freeze-sha256', required=True)
    parser.add_argument('--python', type=Path, default=Path(sys.executable))
    parser.add_argument('--backend', action='append', choices=('vm', 'native'), required=True)
    parser.add_argument('--manifest', type=Path)
    parser.add_argument('--evidence', type=Path, required=True)
    parser.add_argument('--ld-library-path')
    options = parser.parse_args(argv)
    root = options.root.resolve(strict=True)
    python = options.python.resolve(strict=True)
    oracle_root = (options.oracle_root or root / ORACLE_PREFIX).resolve(strict=True)
    derived = (options.derived_inputs or root / DERIVED_FILE).resolve(strict=True)
    if options.backend not in (['vm'], ['native'], ['vm', 'native']):
        raise ValueError('backends must be vm, native, or vm then native once each')
    if ('native' in options.backend) != (options.manifest is not None):
        raise ValueError('only the actual native backend needs an explicit compiled manifest')
    evidence = options.evidence.resolve()
    evidence.mkdir(mode=0o700, parents=True, exist_ok=False)
    sources = admit_originals(oracle_root)
    product = admit_product(root, options.product_freeze, options.product_freeze_sha256)
    if not all(name in product for name in V4_SOURCES):
        raise ValueError('public-v4 source is outside the complete component freeze')
    cases = {group: admit_cases(oracle_root, derived, group)
             for group in ('original248', 'derived7574')}
    environment = clean_environment()
    if options.ld_library_path is not None:
        environment['LD_LIBRARY_PATH'] = options.ld_library_path
    plan = {'schema': CONTRACT + '.plan', 'observer_capture_version': CAPTURE_VERSION,
        'original_v1_relabelled_as_pass': False,
        'manifest': None if options.manifest is None else str(options.manifest.resolve(strict=True)),
        'parent_pid': os.getpid(), 'groups': list(cases), 'backends': options.backend,
        'original_repetitions': 2, 'source_freeze': pin(options.product_freeze),
        'original_seconds': ORIGINAL_SECONDS, 'candidate_seconds': CANDIDATE_SECONDS,
        'total_seconds': TOTAL_SECONDS, 'cleanup_seconds': CLEANUP_SECONDS,
        'original_cases': {name: {'count': len(value[0]), 'input': value[1],
                                 'ordered_ids': [case['id'] for case in value[0]]}
                           for name, value in cases.items()},
        'same_runtime': str(python),
        'source_before': sources, 'product_before': product,
        'scope': 'explicit VM/native finite controls; original complete caller gates remain separate',
        'no_expected_read_by_candidate_children': True,
        'old_248_and_7574_bytes_unchanged': True}
    write_json(evidence / 'plan.json', plan)
    started = time.monotonic()
    child_results, failure = {}, None

    def launch(group, backend, name):
        if time.monotonic() - started >= TOTAL_SECONDS:
            raise TimeoutError('new complete observation supervisor exhausted its declared 1800s bound')
        command = [str(python), '-I', '-B',
                   str(root / 'tests/hia_slot_public_observer_v4.py'),
                   '--root', str(root), '--oracle-root', str(oracle_root),
                   '--derived-inputs', str(derived), '--group', group, '--backend', backend,
                   '--capture-version', CAPTURE_VERSION,
                   '--product-freeze', str(options.product_freeze.resolve()),
                   '--product-freeze-sha256', options.product_freeze_sha256,
                   '--output', str(evidence / name / 'observation')]
        if backend == 'native':
            command += ['--manifest', str(options.manifest.resolve(strict=True))]
        seconds = ORIGINAL_SECONDS if backend == 'original' else CANDIDATE_SECONDS
        result = run_owned(command, cwd=root, directory=evidence / name,
                           timeout_seconds=seconds, environment=environment, deadline=started + TOTAL_SECONDS)
        child_results[name] = result
        if not successful_exit(result):
            raise RuntimeError('complete observation child did not naturally pass: ' + name)
        if time.monotonic() - started >= TOTAL_SECONDS:
            raise TimeoutError('complete observations exceed the 1800s supervisor bound')
        if (admit_product(root, options.product_freeze, options.product_freeze_sha256) != product
                or admit_originals(oracle_root) != sources):
            raise AssertionError('complete observation source changed after child')
        return evidence / name / 'observation'

    try:
        expected = {}
        # All independent original expectations exist before the first candidate.
        for group in cases:
            expected[group] = {'originals': {}}
            first = None
            for repetition in (1, 2):
                directory = launch(group, 'original', group + '-original-' + str(repetition))
                report = read_json(directory / 'report.json')
                if (report['status'] != 'RECORDED' or report['planned'] != len(cases[group][0])
                        or report['started'] != report['stopped']
                        or report['stopped'] != [case['id'] for case in cases[group][0]]):
                    raise AssertionError('complete original expectation missing identities')
                expected[group]['originals'][str(repetition)] = {
                    name: pin(directory / name) for name in RAW_FILES}
                if first is None:
                    first = directory
                elif (regular_bytes(first / 'observations.jsonl') != regular_bytes(directory / 'observations.jsonl')
                        or regular_bytes(first / 'raw-exceptions.jsonl') != regular_bytes(directory / 'raw-exceptions.jsonl')):
                    raise AssertionError('fresh same-runtime original observations are not stable')
        write_json(evidence / 'expectations-frozen.json', {
            'schema': CONTRACT + '.independent-expectations',
            'observer_capture_version': CAPTURE_VERSION,
            'candidate_started': False, 'groups': expected,
            'product_freeze': pin(options.product_freeze), 'source': sources,
            'observer_expected_source': 'immutable original class and fake providers only'})
        frozen_bytes = regular_bytes(evidence / 'expectations-frozen.json')
        for backend in options.backend:
            for group in cases:
                launch(group, backend, group + '-' + backend)
                if regular_bytes(evidence / 'expectations-frozen.json') != frozen_bytes:
                    raise AssertionError('candidate phase changed independent expectation freeze')
    except BaseException as error:
        failure = {'type': type(error).__module__ + '.' + type(error).__qualname__,
                   'message': str(error), 'traceback': traceback.format_exc()}
    finally:
        # A custody readback failure must still leave a nonzero/HOLD supervisor
        # record; it must not erase the already captured child evidence.
        product_after = None
        custody_failure = None
        try:
            source_after = admit_originals(oracle_root)
            product_after = admit_product(root, options.product_freeze, options.product_freeze_sha256)
            stable = source_after == sources and product_after == product
        except BaseException as error:
            stable = False
            custody_failure = {'type': type(error).__module__ + '.' + type(error).__qualname__,
                               'message': str(error), 'traceback': traceback.format_exc()}
        report = {'schema': CONTRACT + '.supervisor',
            'status': 'RECORDED' if failure is None and stable else 'HOLD',
            'failure': failure, 'children': child_results, 'wall_seconds': time.monotonic() - started,
            'source_stable': stable, 'product_after': product_after,
            'custody_failure': custody_failure,
            'comparison_pending_independent_reader': failure is None,
            'old_deadlines_inputs_cases_tests_modified': False}
        write_json(evidence / 'supervisor.json', report)
    if failure is not None or not stable:
        return 1
    # Pure-data reader runs after all children; its rejection cannot be hidden
    # by an outer zero exit. Its complete diff files are retained on failure.
    from tools.read_hia_slot_public_observations_v4 import read_evidence
    try:
        readback = read_evidence(root, oracle_root, derived,
            options.product_freeze, options.product_freeze_sha256,
            evidence, evidence / 'independent-readback')
    except BaseException as error:
        write_json(evidence / 'independent-readback-HOLD.json', {
            'status': 'HOLD', 'type': type(error).__module__ + '.' + type(error).__qualname__,
            'message': str(error), 'traceback': traceback.format_exc()})
        return 1
    elapsed = time.monotonic() - started
    completed = (readback['status'] == 'PASS' and elapsed < TOTAL_SECONDS)
    # Retain the original bound conservatively across independent readback as
    # well. A slow reader must not turn a completed capture into a late PASS.
    write_json(evidence / 'complete-supervision.json', {
        'schema': CONTRACT + '.complete-supervision',
        'status': 'PASS' if completed else 'HOLD',
        'wall_seconds_including_independent_readback': elapsed,
        'total_seconds': TOTAL_SECONDS,
        'cleanup_seconds': CLEANUP_SECONDS,
        'independent_readback': pin(evidence / 'independent-readback/report.json'),
        'capture_supervisor': pin(evidence / 'supervisor.json'),
        'original_v1_relabelled_as_pass': False})
    if not completed:
        return 1
    return 0 if readback['status'] == 'PASS' else 1


if __name__ == '__main__':
    raise SystemExit(main())
