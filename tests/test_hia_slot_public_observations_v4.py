"""Actual original-stream and refusal controls for the explicit Slot v4 reader."""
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

from tests.hia_slot_operations_qualification_support import (
    ORACLE_PREFIX, DERIVED_FILE, ORIGINAL_SECONDS, admit_cases, admit_originals,
    canonical, clean_environment, pin, product_snapshot, read_json, regular_bytes,
    run_owned, sha, successful_exit, write_json,
)
from tools import read_hia_slot_public_observations_v4 as reader

ROOT = Path(__file__).resolve().parents[1]
BASE_SOURCES = (
    'tests/hia_slot_operations_observer.py', 'tests/hia_slot_observer_capture.py',
    'tests/hia_slot_operations_qualification_support.py',
    'tools/read_hia_slot_operations_observations.py',
    'tools/read_hia_slot_mechanical_observations.py',
    *reader.V4_SOURCES,
)


class SlotPublicObservationV4Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temporary = tempfile.TemporaryDirectory(prefix='hia-slot-public-v4-controls-')
        cls.directory = Path(cls.temporary.name)
        cls.oracle = ROOT / ORACLE_PREFIX
        cls.sources = admit_originals(cls.oracle)
        cls.cases, cls.input_pin = admit_cases(cls.oracle, ROOT / DERIVED_FILE, 'original248')
        files = set(BASE_SOURCES) | {ORACLE_PREFIX + '/' + name for name in cls.sources}
        files.add(ORACLE_PREFIX + '/source-freeze.json')
        cls.product = product_snapshot(ROOT, sorted(files))
        cls.freeze = cls.directory / 'source-freeze.json'
        write_json(cls.freeze, {'schema': 'hepta.slot-operations.qualification-source-freeze.v1',
                               'files': cls.product})
        cls.freeze_sha = sha(regular_bytes(cls.freeze))
        cls.lane = cls.directory / 'actual-original248'
        cls.observed = cls.lane / 'observation'
        cls.command = [str(Path(sys.executable).resolve()), '-I', '-B',
            str(ROOT / reader.WRAPPER), '--root', str(ROOT), '--oracle-root', str(cls.oracle),
            '--derived-inputs', str(ROOT / DERIVED_FILE), '--group', 'original248',
            '--backend', 'original', '--capture-version', reader.CAPTURE_VERSION,
            '--product-freeze', str(cls.freeze), '--product-freeze-sha256', cls.freeze_sha,
            '--output', str(cls.observed)]
        cls.result = run_owned(cls.command, cwd=ROOT, directory=cls.lane,
            timeout_seconds=ORIGINAL_SECONDS, environment=clean_environment())
        if not successful_exit(cls.result):
            raise AssertionError('actual original248 wrapper failed: '
                                 + (cls.lane / 'stderr.log').read_text())
        cls.witness = read_json(cls.observed / 'collector-witness.json')
        cls.counts = reader.witness_counts(cls.witness, cls.cases, cls.input_pin, cls.oracle)
        cls.rows = list(reader.read_lines(cls.observed / 'observations.jsonl'))
        cls.collect_case = next(case for case in cls.cases if case['settings'].get('collect'))
        cls.collect_row = next(row for row in cls.rows if row['id'] == cls.collect_case['id'])
        cls.other_case = cls.cases[0]
        cls.other_row = cls.rows[0]

    @classmethod
    def tearDownClass(cls):
        cls.temporary.cleanup()

    def new_directory(self, label):
        return Path(tempfile.mkdtemp(prefix=label + '-', dir=self.directory))

    def test_actual_original248_supervised_child_and_all_raw_public_records(self):
        captures = reader.Captures()
        result = reader.child(self.lane, expected=[case['id'] for case in self.cases],
            input_pin=self.input_pin, source_pins=self.sources, product_pins=self.product,
            backend='original', group='original248', parent_pid=os.getpid(), cases=self.cases,
            oracle_root=self.oracle, captures=captures, expected_command=self.command, root=ROOT)
        self.assertEqual(result['records'], 248)
        self.assertEqual(len(result['collector_counts']), 4)
        self.assertEqual(len(self.witness['events']), 8)
        captures.stable()
        self.assertEqual(admit_originals(self.oracle), self.sources)

    def test_only_the_declared_builtin_counter_is_projected(self):
        public, selector = reader.public_record(self.collect_row, self.collect_case, self.counts)
        changes = list(reader.leaves(self.collect_row, public))
        self.assertEqual(changes, [{'path': '/events/' + str(selector['end']) + '/values',
            'expected_keys': ['collected'], 'actual_keys': [], 'reason': 'keys'}])
        self.assertEqual(reader.public_record(self.other_row, self.other_case, self.counts),
                         (self.other_row, None))
        raw = copy.deepcopy(self.collect_row)
        number = raw['events'][selector['end']]['values']['collected'] + 123
        raw['events'][selector['end']]['values']['collected'] = number
        counts = {**self.counts, raw['id']: number}
        self.assertEqual(reader.public_record(raw, self.collect_case, counts, selector)[0], public)

    def test_every_other_lifetime_exception_and_event_field_stays_compared(self):
        original, selector = reader.public_record(self.collect_row, self.collect_case, self.counts)
        mutations = []
        for key, value in [('alive_at_seal', ['unexpected-live-object']),
                           ('outcome', {'changed': True}), ('fault_hits', True),
                           ('sql_prefix_length', -1), ('extra', 1)]:
            changed = copy.deepcopy(self.collect_row); changed[key] = value; mutations.append(changed)
        changed = copy.deepcopy(self.collect_row);changed['events'][0]['event'] += '-changed';mutations.append(changed)
        changed = copy.deepcopy(self.collect_row);changed['events'][0]['phase'] = 'changed';mutations.append(changed)
        changed = copy.deepcopy(self.collect_row);changed['events'][0]['values'] = {'collected': 1};mutations.append(changed)
        for changed in mutations:
            with self.subTest(changed=changed):
                public, _ = reader.public_record(changed, self.collect_case, self.counts, selector)
                self.assertFalse(reader.typed_equal(public, original))
                self.assertTrue(list(reader.leaves(original, public)))

    def test_counter_type_shape_position_or_declaration_drift_rejects(self):
        _, selector = reader.public_record(self.collect_row, self.collect_case, self.counts)
        for value in (True, -1, 1.0, None, '1', self.counts[self.collect_case['id']] + 1):
            with self.subTest(value=value):
                changed = copy.deepcopy(self.collect_row)
                changed['events'][selector['end']]['values']['collected'] = value
                with self.assertRaises(ValueError):
                    reader.public_record(changed, self.collect_case, self.counts, selector)
        for mutation in ('extra-key', 'wrong-phase', 'missing', 'duplicate', 'moved'):
            with self.subTest(mutation=mutation):
                changed = copy.deepcopy(self.collect_row)
                if mutation == 'extra-key': changed['events'][selector['end']]['values']['extra'] = 0
                elif mutation == 'wrong-phase': changed['events'][selector['end']]['phase'] = 'other'
                elif mutation == 'missing': del changed['events'][selector['end']]
                elif mutation == 'duplicate': changed['events'].append(copy.deepcopy(changed['events'][selector['end']]))
                else: changed['events'].insert(0, {'event': 'extra'})
                with self.assertRaises(ValueError):
                    reader.public_record(changed, self.collect_case, self.counts, selector)
        case = copy.deepcopy(self.collect_case); case['settings']['collect'] = False
        with self.assertRaises(ValueError): reader.public_record(self.collect_row, case, self.counts)
        case['settings']['collect'] = 1
        with self.assertRaises(ValueError): reader.public_record(self.collect_row, case, self.counts)

    def test_actual_witness_count_order_input_and_builtin_refusals(self):
        bad = []
        for key, value in [('events', []), ('builtin_unchanged', False),
                           ('other_callbacks_unchanged', False), ('own_callback_removed', False),
                           ('errors', ['skipped actual collection']), ('collector_line', 1),
                           ('oracle_sha256', '0' * 64), ('input', {})]:
            item = copy.deepcopy(self.witness);item[key] = value;bad.append(item)
        for key, value in [('generation', 0), ('collected', True), ('uncollectable', -1),
                           ('id', 'unobserved-case'), ('phase', 'start')]:
            item = copy.deepcopy(self.witness);item['events'][1][key] = value;bad.append(item)
        item = copy.deepcopy(self.witness);item['gc_after']['enabled'] = not item['gc_after']['enabled'];bad.append(item)
        item = copy.deepcopy(self.witness);item['events'] = item['events'][2:] + item['events'][:2];bad.append(item)
        for value in bad:
            with self.subTest(value=value), self.assertRaises(ValueError):
                reader.witness_counts(value, self.cases, self.input_pin, self.oracle)

    def test_raw_public_missing_extra_reordered_or_rewritten_record_rejects(self):
        for mutation in ('missing-raw', 'missing-public', 'extra', 'reordered', 'rewritten'):
            with self.subTest(mutation=mutation):
                directory = self.new_directory(mutation)
                for name in ('observations.jsonl', 'public-observations.jsonl'):
                    shutil.copyfile(self.observed / name, directory / name)
                path = directory / ('observations.jsonl' if mutation == 'missing-raw'
                                    else 'public-observations.jsonl')
                lines = path.read_bytes().splitlines(keepends=True)
                if mutation.startswith('missing'): lines.pop()
                elif mutation == 'extra': lines.append(lines[-1])
                elif mutation == 'reordered': lines[0], lines[1] = lines[1], lines[0]
                else:
                    import json
                    value = json.loads(lines[0]);value['alive_at_seal'] = ['changed']
                    lines[0] = canonical(value) + b'\n'
                path.write_bytes(b''.join(lines))
                with self.assertRaises(ValueError):
                    reader.verify_public_stream(directory, self.cases, self.counts, reader.Captures())

    def test_complete_terminal_set_rejects_late_raw_source_witness_and_other_lane_changes(self):
        directory = self.new_directory('late')
        files = [directory / name for name in ('observations.jsonl', 'raw-exceptions.jsonl',
            'post-seal-gc.json', 'public-observations.jsonl', 'collector-witness.json',
            'previous-lane.json', 'source.py', 'expected.json')]
        for number, path in enumerate(files): path.write_bytes(canonical({'id': str(number)}) + b'\n')
        for target in files:
            with self.subTest(path=target):
                before = target.read_bytes(); captures = reader.Captures()
                for path in files:
                    self.assertEqual(len(list(captures.rows(path))), 1)
                target.write_bytes(before + b'\n')
                with self.assertRaises(ValueError): captures.stable()
                target.write_bytes(before)
                captures.stable()
        link = directory / 'symlink.json';link.symlink_to(files[0])
        with self.assertRaises(ValueError): reader.Captures().capture(link)

    def test_late_earlier_raw_change_after_public_iterator_is_not_accepted(self):
        directory = self.new_directory('late-raw')
        for name in ('observations.jsonl', 'public-observations.jsonl'):
            shutil.copyfile(self.observed / name, directory / name)
        raw = directory / 'observations.jsonl'; before = raw.read_bytes()
        original = reader.read_lines
        def changed_after(path):
            yield from original(path)
            if Path(path).name == 'public-observations.jsonl': raw.write_bytes(before + b'\n')
        captures = reader.Captures()
        with patch.object(reader, 'read_lines', changed_after):
            reader.verify_public_stream(directory, self.cases, self.counts, captures)
        with self.assertRaises(ValueError): captures.stable()
        raw.write_bytes(before);captures.stable()

    def test_actual_callback_refuses_skipped_collector_and_replacement(self):
        # No synthetic successful witness is created: the production wrapper's
        # 248 real original records above are the positive source of authority.
        from tests import hia_slot_operations_observer as base
        from tests.hia_slot_public_observer_v4 import CollectorWitness
        namespace = base.load_observer(self.oracle, reader.CAPTURE_VERSION)
        callbacks = tuple(gc.callbacks)
        config = (gc.isenabled(), gc.get_threshold(), gc.get_debug())
        with self.assertRaises(ValueError):
            with CollectorWitness(namespace, self.cases, self.input_pin, self.oracle):
                pass
        self.assertEqual(tuple(gc.callbacks), callbacks)
        self.assertEqual((gc.isenabled(), gc.get_threshold(), gc.get_debug()), config)
        with patch.object(gc, 'collect', lambda: 0):
            with self.assertRaises(ValueError):
                with CollectorWitness(namespace, self.cases, self.input_pin, self.oracle): pass
        original = namespace['World'].observe
        def altered(self): return None
        altered.__code__ = altered.__code__.replace(co_filename=original.__code__.co_filename)
        namespace['World'].observe = altered
        try:
            with self.assertRaises(ValueError):
                CollectorWitness(namespace, self.cases, self.input_pin, self.oracle)
        finally:
            namespace['World'].observe = original

    def test_consumed_transient_jsonl_change_is_rejected_even_after_restore(self):
        directory = self.new_directory('transient-stream')
        path = directory / 'record.jsonl'
        before = canonical({'id': 'fixed', 'alive': 0}) + b'\n'
        changed = canonical({'id': 'fixed', 'alive': 1}) + b'\n'
        path.write_bytes(before)
        original = reader.read_lines
        def switched(name):
            Path(name).write_bytes(changed)
            try:
                yield from original(name)
            finally:
                Path(name).write_bytes(before)
        with patch.object(reader, 'read_lines', switched), self.assertRaises(ValueError):
            list(reader.Captures().rows(path))
        self.assertEqual(path.read_bytes(), before)

    def test_consumed_json_bytes_remain_bound_and_exact_code_cannot_be_spoofed(self):
        directory = self.new_directory('transient-json')
        path = directory / 'record.json'
        before = canonical({'id': 'fixed', 'alive': 0}) + b'\n'
        path.write_bytes(before)
        changed = canonical({'id': 'fixed', 'alive': 1}) + b'\n'
        with patch.object(reader, 'regular_bytes', return_value=changed), self.assertRaises(ValueError):
            reader.Captures().json(path)
        self.assertEqual(path.read_bytes(), before)


if __name__ == '__main__':
    unittest.main()
