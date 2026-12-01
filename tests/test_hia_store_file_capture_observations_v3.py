"""Physical evidence and real public-behavior controls for FileCapture v3."""
from __future__ import annotations

import ast
import copy
import gc
import os
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
from unittest.mock import patch

from tests import hia_store_file_capture_observer_v3 as observer
from tests import hia_store_file_capture_owned_fd_v2_oracle as oracle
from tools import read_hia_store_file_capture_observations_v3 as reader

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = 'HEPTA_HIA_FILE_CAPTURE_V3_READER_EVIDENCE'


def _write(path, value):
    Path(path).write_bytes(reader.canonical(value) + b'\n')


def _rows(path):
    return [reader.decode(line) for line in Path(path).read_bytes().splitlines()]


def _write_rows(path, rows):
    Path(path).write_bytes(b''.join(reader.canonical(row) + b'\n' for row in rows))


def _report(path):
    return reader.decode((Path(path) / 'report.json').read_bytes())


def _rebind_public(path, name):
    report = _report(path)
    pin = reader.stream_pin(path / name)
    report['files'][name] = pin['sha256']
    report['file_sizes'][name] = pin['bytes']
    _write(path / 'report.json', report)


def _rebind_raw(path, name):
    raw_report = _report(path / 'raw-v2')
    pin = reader.stream_pin(path / 'raw-v2' / name)
    raw_report['files'][name] = pin['sha256']
    raw_report['file_sizes'][name] = pin['bytes']
    _write(path / 'raw-v2/report.json', raw_report)
    report = _report(path)
    report['raw_v2']['report'] = reader.stream_pin(path / 'raw-v2/report.json')
    report['raw_v2']['files'][name] = pin
    _write(path / 'report.json', report)


def late_source_control(test, root, baseline, inputs_raw, baseline_pin):
    """Reject an actual source change after its first successful custody read."""
    isolated = root / 'late-source-copy'
    isolated.mkdir()
    for name in (*reader.LEGACY_PINS, *reader.V3_SOURCES):
        target = isolated / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(reader.ROOT / name, target)
    target = isolated / 'docs/HIA_FILE_CAPTURE_OBSERVATIONS_V3.md'
    before = target.read_bytes()
    normal_verify = reader.verify_stream
    changed = []

    def verify_then_change_source(path, pin):
        normal_verify(path, pin)
        if Path(path) == baseline / 'observations.jsonl' and not changed:
            target.write_bytes(before + b'\nlate source change negative control\n')
            changed.append(str(target))

    try:
        with patch.object(reader, 'ROOT', isolated):
            with patch.object(reader, 'verify_stream', verify_then_change_source):
                with test.assertRaisesRegex(ValueError, 'executing source changed during terminal readback'):
                    reader.read_lane(baseline, inputs_raw, report_pin=baseline_pin, lane='original')
        test.assertEqual(changed, [str(target)])
    finally:
        target.write_bytes(before)
    with patch.object(reader, 'ROOT', isolated):
        restored = reader.read_lane(baseline, inputs_raw, report_pin=baseline_pin, lane='original')
    test.assertEqual(target.read_bytes(), before)
    test.assertEqual(restored['report_pin'], baseline_pin)
    return {'id': 'late-physical-source-after-successful-first-read', 'passed': True,
            'actual_source_changed': bool(changed), 'terminal_rejected': True,
            'restored_original_evidence_accepted': True}


def late_raw_control(test, root, baseline, inputs_raw, baseline_pin):
    """A later iterator must not invalidate a previously consumed raw stream."""
    candidate = root / 'late-raw-stream-after-other-iterator'
    shutil.copytree(baseline, candidate)
    target = candidate / 'raw-v2/observations.jsonl'
    trigger = candidate / 'raw-v2/raw-tracebacks.jsonl'
    before = target.read_bytes()
    normal_verify = reader.verify_stream
    changed = []

    def verify_then_change_earlier_raw(path, pin):
        normal_verify(path, pin)
        if (Path(path) == trigger
                and sys._getframe(1).f_code is reader.iter_rows.__code__
                and not changed):
            target.write_bytes(before + b'\n')
            changed.append(str(target))

    try:
        with patch.object(reader, 'verify_stream', verify_then_change_earlier_raw):
            with test.assertRaisesRegex(ValueError, 'stream bytes differ'):
                reader.read_lane(candidate, inputs_raw, report_pin=baseline_pin, lane='original')
        test.assertEqual(changed, [str(target)])
    finally:
        target.write_bytes(before)
    restored = reader.read_lane(candidate, inputs_raw, report_pin=baseline_pin, lane='original')
    test.assertEqual(target.read_bytes(), before)
    test.assertEqual(restored['report_pin'], baseline_pin)
    return {'id': 'late-raw-after-other-iterator-terminal-read', 'passed': True,
            'actual_raw_changed': bool(changed), 'terminal_rejected': True,
            'restored_original_evidence_accepted': True}


def late_prior_lane_control(test, root, baseline, inputs_path, inputs_raw, baseline_pin):
    """The outer reader must re-read every artifact from every consumed lane."""
    first = reader.read_lane(baseline, inputs_raw, report_pin=baseline_pin, lane='original')
    second_path = root / 'second-actual-original-for-outer-read'
    test.assertEqual(observer.run('original', inputs_path, second_path), 0)
    second_pin = reader.stream_pin(second_path / 'report.json')
    target = baseline / 'collector-witness.json'
    trigger = second_path / 'raw-v2/raw-tracebacks.jsonl'
    before = target.read_bytes()
    normal_verify = reader.verify_stream
    changed = []

    def verify_then_change_prior_lane(path, pin):
        normal_verify(path, pin)
        if (Path(path) == trigger and sys._getframe(1).f_code is reader.iter_rows.__code__
                and not changed):
            target.write_bytes(before + b'\n')
            changed.append(str(target))

    try:
        with patch.object(reader, 'verify_stream', verify_then_change_prior_lane):
            second = reader.read_lane(second_path, inputs_raw, report_pin=second_pin, lane='original')
        test.assertEqual(changed, [str(target)])
        closure = reader.merge_bindings(first['bindings'], second['bindings'])
        with test.assertRaisesRegex(ValueError, 'stream bytes differ'):
            reader.verify_bindings(closure)
    finally:
        target.write_bytes(before)
    reader.verify_bindings(closure)
    test.assertEqual(target.read_bytes(), before)
    return {'id': 'late-prior-lane-witness-rejected-by-complete-outer-closure', 'passed': True,
            'two_actual_original_lanes': True, 'terminal_rejected': True,
            'restored_original_evidence_accepted': True}


def exercise_controls(test):
    selected = os.environ.get(EVIDENCE)
    if selected == '':
        raise ValueError('empty explicit v3 reader evidence directory')
    temporary = None
    if selected is None:
        temporary = tempfile.TemporaryDirectory(prefix='hia-file-capture-v3-controls-')
        root = Path(temporary.name)
    else:
        root = Path(selected).absolute()
        root.mkdir(mode=0o700, parents=True)
    results = []
    source_before = reader.source_snapshot()
    try:
        inputs_path = ROOT / 'tests/fixtures/hia_store_file_capture_inputs_v1.json'
        inputs_raw = inputs_path.read_bytes()
        _, cases = reader.input_cases(inputs_raw)
        baseline = root / 'actual-original'
        test.assertEqual(observer.run('original', inputs_path, baseline), 0)
        baseline_pin = reader.stream_pin(baseline / 'report.json')
        captured = reader.read_lane(baseline, inputs_raw, report_pin=baseline_pin, lane='original')
        test.assertEqual(captured['report']['count'], 124)
        test.assertEqual(len(reader.decode((baseline / 'collector-witness.json').read_bytes())['events']), 16)
        results.append({'id': 'actual-124-original-with-eight-builtin-collections', 'passed': True})
        results.append(late_source_control(test, root, baseline, inputs_raw, baseline_pin))
        results.append(late_raw_control(test, root, baseline, inputs_raw, baseline_pin))
        results.append(late_prior_lane_control(test, root, baseline, inputs_path, inputs_raw, baseline_pin))

        def rejected(label, mutate, *, rebind=False):
            candidate = root / label
            shutil.copytree(baseline, candidate)
            mutate(candidate)
            # Several controls deliberately re-sign every changed self-reported
            # hash. The independent semantic/witness checks must still refuse.
            pin = reader.stream_pin(candidate / 'report.json') if rebind else baseline_pin
            with test.assertRaises((ValueError, OSError), msg=label):
                reader.read_lane(candidate, inputs_raw, report_pin=pin, lane='original')
            results.append({'id': label, 'passed': True})

        rejected('missing-raw-observations', lambda p: (p / 'raw-v2/observations.jsonl').unlink())
        rejected('missing-raw-report', lambda p: (p / 'raw-v2/report.json').unlink())
        rejected('missing-raw-tracebacks', lambda p: (p / 'raw-v2/raw-tracebacks.jsonl').unlink())
        rejected('missing-raw-differences', lambda p: (p / 'raw-v2/differences.jsonl').unlink())

        def final_byte(path):
            target = path / 'raw-v2/observations.jsonl'
            target.write_bytes(target.read_bytes()[:-1])
        rejected('raw-final-byte-change', final_byte)
        def rebound_final_byte(path):
            final_byte(path)
            _rebind_raw(path, 'observations.jsonl')
        rejected('raw-final-byte-change-resigned', rebound_final_byte, rebind=True)

        def raw_change(path, change):
            target = path / 'raw-v2/observations.jsonl'
            rows = _rows(target)
            change(rows)
            _write_rows(target, rows)
            _rebind_raw(path, 'observations.jsonl')

        explicit_index = next(i for i, case in enumerate(cases) if case.get('explicit_gc'))
        def count_changed(rows):
            rows[explicit_index][reader.TELEMETRY_FIELD] += 1
        rejected('raw-collector-integer-tamper-resigned',
                 lambda p: raw_change(p, count_changed), rebind=True)
        rejected('raw-collector-member-missing-resigned',
                 lambda p: raw_change(p, lambda rows: rows[explicit_index].pop(reader.TELEMETRY_FIELD)),
                 rebind=True)
        rejected('raw-collector-bool-resigned',
                 lambda p: raw_change(p, lambda rows: rows[explicit_index].update({reader.TELEMETRY_FIELD: True})),
                 rebind=True)
        rejected('raw-collector-none-resigned',
                 lambda p: raw_change(p, lambda rows: rows[explicit_index].update({reader.TELEMETRY_FIELD: None})),
                 rebind=True)
        rejected('raw-undeclared-collection-resigned',
                 lambda p: raw_change(p, lambda rows: rows[0].update({reader.TELEMETRY_FIELD: 0})),
                 rebind=True)
        rejected('raw-case-omission-resigned',
                 lambda p: raw_change(p, lambda rows: rows.pop()), rebind=True)
        def reordered(rows):
            rows[0], rows[1] = rows[1], rows[0]
        rejected('raw-row-order-resigned',
                 lambda p: raw_change(p, reordered), rebind=True)

        def wrong_size(path):
            report = _report(path)
            report['raw_v2']['files']['observations.jsonl']['bytes'] -= 1
            _write(path / 'report.json', report)
        rejected('raw-size-claim-resigned', wrong_size, rebind=True)
        def wrong_returncode(path):
            report = _report(path)
            report['raw_v2']['returncode'] = 1
            _write(path / 'report.json', report)
        rejected('raw-actual-return-code-resigned', wrong_returncode, rebind=True)

        rejected('collector-witness-missing', lambda p: (p / 'collector-witness.json').unlink())
        def witness_change(path, change):
            target = path / 'collector-witness.json'
            witness = reader.decode(target.read_bytes())
            change(witness)
            _write(target, witness)
            _rebind_public(path, 'collector-witness.json')
        rejected('collector-call-skipped-resigned',
                 lambda p: witness_change(p, lambda w: w['events'].__delitem__(slice(0, 2))),
                 rebind=True)
        def reorder_witness(witness):
            events = witness['events']
            events[:4] = events[2:4] + events[:2]
        rejected('collector-call-order-resigned',
                 lambda p: witness_change(p, reorder_witness), rebind=True)
        rejected('collector-stop-counter-resigned',
                 lambda p: witness_change(p, lambda w: w['events'][1].update(
                     collected=w['events'][1]['collected'] + 1)), rebind=True)
        rejected('collector-builtin-identity-resigned',
                 lambda p: witness_change(p, lambda w: w.update(collector_builtin_unchanged=False)),
                 rebind=True)
        rejected('collector-configuration-change-resigned',
                 lambda p: witness_change(p, lambda w: w['gc_configuration_after'].update(
                     debug=w['gc_configuration_after']['debug'] ^ 1)), rebind=True)

        def public_change(path, change):
            target = path / 'observations.jsonl'
            rows = _rows(target)
            change(rows)
            _write_rows(target, rows)
            _rebind_public(path, 'observations.jsonl')
        rejected('public-member-drop-resigned',
                 lambda p: public_change(p, lambda rows: rows[0].pop('alive')), rebind=True)
        rejected('public-alive-change-resigned',
                 lambda p: public_change(p, lambda rows: rows[0]['alive'].append('not-observed')),
                 rebind=True)
        rejected('public-event-change-resigned',
                 lambda p: public_change(p, lambda rows: rows[0]['events'].append(
                     ['not-observed', None, 'consumer-release', None])), rebind=True)
        rejected('public-exception-change-resigned',
                 lambda p: public_change(p, lambda rows: rows[0].update(
                     outcome={'error': {'type': 'builtins.RuntimeError', 'args': ['not-observed']}})),
                 rebind=True)
        rejected('public-extra-field-resigned',
                 lambda p: public_change(p, lambda rows: rows[0].update(omitted_public_field=1)),
                 rebind=True)

        # A fabricated collector number without the actual builtin must fail
        # before the unchanged oracle can be misrepresented as having run it.
        stub_calls = []
        def skipped_collect(*args, **kwargs):
            stub_calls.append(True)
            return 0
        one = [{'id': 'negative.collector', 'explicit_gc': True}]
        with patch.object(gc, 'collect', skipped_collect):
            with test.assertRaises(ValueError):
                with observer.CollectorWitness(one, reader.pin_bytes(inputs_raw)):
                    pass
        test.assertEqual(stub_calls, [])
        results.append({'id': 'actual-builtin-replaced-with-no-collection', 'passed': True})

        with test.assertRaises(ValueError):
            with observer.CollectorWitness(one, reader.pin_bytes(inputs_raw)):
                pass
        results.append({'id': 'actual-explicit-call-omitted', 'passed': True})

        # Check real behavior changes, not synthetic PASS records. Each record
        # below is produced by the unchanged literal oracle and real providers.
        case = {'id': 'v3.control.public-effects', 'mode': 'stable',
                'outer': False, 'opaque_limit': True}
        expected, _ = oracle.observe(case)
        held = []
        def retaining_factory(namespace, mode):
            original = namespace['stable_read']
            def changed(path, limit, *, dir_fd=None):
                held.append(limit)
                return original(path, limit, dir_fd=dir_fd)
            return changed
        actual, _ = oracle.observe(case, factory=retaining_factory)
        test.assertNotEqual(expected['alive'], actual['alive'])
        with test.assertRaises(ValueError):
            reader.compare_public_records(case, expected, actual, require_equal=True)
        held.clear()
        results.append({'id': 'actual-retained-token-alive-difference', 'passed': True})

        def event_factory(namespace, mode):
            original = namespace['stable_read']
            world = object.__getattribute__(namespace['os'], 'world')()
            def changed(path, limit, *, dir_fd=None):
                value = original(path, limit, dir_fd=dir_fd)
                world.record('v3-control-extra-public-event')
                return value
            return changed
        actual, _ = oracle.observe(case, factory=event_factory)
        test.assertNotEqual(expected['events'], actual['events'])
        with test.assertRaises(ValueError):
            reader.compare_public_records(case, expected, actual, require_equal=True)
        results.append({'id': 'actual-provider-event-difference', 'passed': True})

        def exception_factory(namespace, mode):
            def changed(*args, **kwargs):
                raise RuntimeError('v3 control changed actual public exception')
            return changed
        actual, _ = oracle.observe(case, factory=exception_factory)
        test.assertNotEqual(expected['outcome'], actual['outcome'])
        with test.assertRaises(ValueError):
            reader.compare_public_records(case, expected, actual, require_equal=True)
        results.append({'id': 'actual-provider-exception-difference', 'passed': True})

        # The projection alone accepts exactly its declared telemetry change;
        # the raw evidence reader above still refuses a tampered collector value.
        raw_rows = _rows(baseline / 'raw-v2/observations.jsonl')
        left = raw_rows[explicit_index]
        right = copy.deepcopy(left)
        right[reader.TELEMETRY_FIELD] += 1
        test.assertTrue(reader.compare_public_records(cases[explicit_index], left, right,
                                                     require_equal=True)['equal_bytes'])
        results.append({'id': 'fixed-single-top-level-telemetry-projection', 'passed': True})

        callbacks_before = tuple(gc.callbacks)
        configuration_before = observer._configuration()
        external_events = []
        def external(phase, info):
            external_events.append(phase)
        gc.callbacks.append(external)
        explicit_case = {'id': 'v3.control.callback-custody', 'mode': 'stable',
                         'outer': False, 'explicit_gc': True, 'manager': 'detached'}
        monitor = observer.CollectorWitness([explicit_case], reader.pin_bytes(inputs_raw))
        try:
            with monitor:
                observed, _ = oracle.observe(explicit_case)
            test.assertIn(external, gc.callbacks)
            test.assertEqual(tuple(gc.callbacks), (*callbacks_before, external))
            test.assertEqual(observer._configuration(), configuration_before)
            values = reader.witness_counts(monitor.document(), [explicit_case],
                                           reader.pin_bytes(inputs_raw))
            test.assertEqual(values[explicit_case['id']], observed[reader.TELEMETRY_FIELD])
            test.assertIn('stop', external_events)
        finally:
            for index in reversed([i for i, callback in enumerate(gc.callbacks) if callback is external]):
                del gc.callbacks[index]
        test.assertEqual(tuple(gc.callbacks), callbacks_before)
        results.append({'id': 'other-callbacks-and-gc-configuration-preserved', 'passed': True})

        old_tree = ast.parse((ROOT / 'tools/qualify_hia_store_file_capture_owned_fd_v2.py').read_bytes())
        new_tree = ast.parse((ROOT / 'tools/qualify_hia_store_file_capture_observations_v3.py').read_bytes())
        for name in ('group_members', 'stop_owned'):
            old = next(node for node in old_tree.body if isinstance(node, ast.FunctionDef) and node.name == name)
            new = next(node for node in new_tree.body if isinstance(node, ast.FunctionDef) and node.name == name)
            test.assertEqual(ast.dump(old, include_attributes=False), ast.dump(new, include_attributes=False))
        test.assertEqual(reader.source_snapshot(), source_before)
        results.append({'id': 'frozen-v2-sources-and-original-cleanup-code-unchanged', 'passed': True})
        _write(root / 'controls.json', {
            'schema': 'hepta.hia.store-file-capture-v3-reader-controls.v1',
            'passed': True, 'controls': results, 'count': len(results),
            'actual_original_report': baseline_pin,
            'source_before': source_before, 'source_after': reader.source_snapshot(),
            'whole_stack_qualified': False,
        })
        return len(results)
    finally:
        if temporary is not None:
            temporary.cleanup()


class FileCaptureObservationV3ReaderTests(unittest.TestCase):
    def test_physical_evidence_and_actual_public_behavior_controls(self):
        self.assertEqual(exercise_controls(self), 38)


if __name__ == '__main__':
    unittest.main()
