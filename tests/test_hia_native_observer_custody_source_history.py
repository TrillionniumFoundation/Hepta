"""Exact observer-custody successors with the original 47-method domain intact."""
from contextlib import contextmanager
from copy import deepcopy
from hashlib import sha256
import ast
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from tools import hia_cold_native_transport_evidence as producer
from tools import read_hia_cold_native_transport as independent

ROOT = Path(__file__).resolve().parents[1]
NAME = 'tools/hia_selfhost_native_observer.py'
GATES = 'tests/fixtures/cold_native_transport_original_gates_v3.json'
PRIOR = {'bytes': 17694, 'sha256': '9d5e19b938712079aceefffdcd98d01991962d9c840339adad4ab2af5e39c3f4'}
CURRENT = {'bytes': 19715, 'sha256': 'd5086d67b62a89c760a27590625aa433c21b9a9f5adcfde21fdbe24a7413fba2'}


class ObserverCustodySourceHistoryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.full = (ROOT / NAME).read_bytes()
        if producer.data_pin(cls.full) != CURRENT:
            raise AssertionError('observer controls require exact recovered source')
        cls.plan = json.loads((ROOT / GATES).read_bytes())
        cls.item = next(row for row in cls.plan['original_observers'] if row['path'] == NAME)
        cls.tail = cls.item['selection_tail'].encode()
        if not cls.full.endswith(cls.tail):
            raise AssertionError('original observer selection tail differs')
        cls.body = cls.full[:-len(cls.tail)]
        cls.prior_body = producer._custody_observer_predecessor(NAME, cls.body)
        cls.prior = cls.prior_body + cls.tail
        if producer.data_pin(cls.prior) != PRIOR:
            raise AssertionError('complete predecessor differs')

    @contextmanager
    def tree(self, *, legacy=False):
        names = {*self.plan['original_tests'],
                 *(row['path'] for row in self.plan['original_observers']), GATES}
        with tempfile.TemporaryDirectory(prefix='hia-observer-custody-history-') as directory:
            root = Path(directory)
            for name in names:
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(self.prior if legacy and name == NAME else (ROOT / name).read_bytes())
            yield root

    def test_complete_current_and_predecessor_bytes_have_independent_exact_inverses(self):
        self.assertEqual(independent._custody_observer_predecessor(NAME, self.body), self.prior_body)
        self.assertEqual(producer.data_pin(self.prior), PRIOR)
        self.assertEqual(producer.data_pin(self.full), CURRENT)
        for reader in (producer, independent):
            original = reader.restore_observer_source(NAME, self.body, self.item['before'])
            self.assertEqual(producer.data_pin(original), self.item['before'])
            self.assertEqual(original, reader.restore_observer_source(NAME, self.prior_body, self.item['before']))
        self.assertEqual(producer.OBSERVER_CUSTODY_SUCCESSOR, independent.OBSERVER_CUSTODY_SUCCESSOR)

    def test_only_the_three_reviewed_author_functions_change(self):
        def functions(raw):
            return {node.name: ast.dump(node, include_attributes=False)
                    for node in ast.parse(raw).body if isinstance(node, ast.FunctionDef)}
        old, current = functions(self.prior), functions(self.full)
        self.assertEqual(set(old), set(current))
        self.assertEqual({name for name in old if old[name] != current[name]},
                         {'build', 'independent_reference', 'invoke'})
        self.assertEqual(old['execute'], current['execute'])
        self.assertEqual(self.body.count(self.item['execute_source'].encode()), 1)
        self.assertEqual(producer.data_pin((ROOT / 'tests/test_hia_selfhost_native_observer.py').read_bytes()),
                         {'bytes': 14102, 'sha256': 'abb072533dcde5a042e8e522f881a8b2402fc035dbae61cecc30a8e1850e1d3f'})
        self.assertEqual(sha256((ROOT / GATES).read_bytes()).hexdigest(), producer.OBSERVER_GATE_SHA)

    def test_each_partial_function_reversion_is_refused_by_both_readers(self):
        def spans(raw):
            lines = raw.splitlines(keepends=True)
            offsets = [0]
            for line in lines:
                offsets.append(offsets[-1] + len(line))
            return {node.name: (offsets[node.lineno-1], offsets[node.end_lineno])
                    for node in ast.parse(raw).body if isinstance(node, ast.FunctionDef)}
        old, current = spans(self.prior_body), spans(self.body)
        for name in ('build', 'independent_reference', 'invoke'):
            a, b = current[name]
            c, d = old[name]
            changed = self.body[:a] + self.prior_body[c:d] + self.body[b:]
            for reader in (producer, independent):
                with self.subTest(function=name, reader=reader.__name__), self.assertRaises(ValueError):
                    reader.restore_observer_source(NAME, changed, self.item['before'])

    def test_unreviewed_bytes_and_wrong_original_pin_are_refused(self):
        variants = (self.body + b'\n', self.body[:-1],
                    self.body.replace(b'def build(', b'def changed_build(', 1))
        wrong = (dict(self.item['before'], sha256='0' * 64),
                 producer.OBSERVER_CUSTODY_SUCCESSOR['current'],
                 producer.OBSERVER_CUSTODY_SUCCESSOR['predecessor'])
        for reader in (producer, independent):
            for raw in variants:
                with self.subTest(reader=reader.__name__, raw=sha256(raw).hexdigest()), self.assertRaises(ValueError):
                    reader.restore_observer_source(NAME, raw, self.item['before'])
            for expected in wrong:
                with self.subTest(reader=reader.__name__, expected=expected), self.assertRaises(ValueError):
                    reader.restore_observer_source(NAME, self.body, expected)

    def test_nonexact_byte_objects_cannot_borrow_the_new_source_relation(self):
        class ByteSubclass(bytes):
            pass
        for reader in (producer, independent):
            for body in (self.body, self.prior_body):
                for value in (None, body.decode(), bytearray(body), memoryview(body), ByteSubclass(body)):
                    with self.subTest(reader=reader.__name__, bytes=len(body), type=type(value).__name__), self.assertRaises(ValueError):
                        reader.restore_observer_source(NAME, value, self.item['before'])

    def test_numeric_aliases_and_changed_relation_bytes_are_refused(self):
        original = producer.OBSERVER_CUSTODY_SUCCESSOR
        changes = []
        value = deepcopy(original); value['current']['bytes'] = True; changes.append(value)
        value = deepcopy(original); value['predecessor']['sha256'] = '0' * 64; changes.append(value)
        value = deepcopy(original); value['splices'][0]['old_offset'] = True; changes.append(value)
        value = deepcopy(original); value['splices'][0]['new_offset'] += 1; changes.append(value)
        value = deepcopy(original); value['splices'][0]['new_hex'] += '00'; changes.append(value)
        for reader in (producer, independent):
            for value in changes:
                with self.subTest(reader=reader.__name__, value=value), \
                        patch.object(reader, 'OBSERVER_CUSTODY_SUCCESSOR', value), \
                        self.assertRaises(ValueError):
                    reader.restore_observer_source(NAME, self.body, self.item['before'])

    def test_actual_and_legacy_profiles_keep_all_original_47_ids_and_exact_source_pins(self):
        values = []
        for legacy in (False, True):
            with self.tree(legacy=legacy) as root:
                actual = producer.observer_source_profile(root, producer.Captures())
                other = independent.observer_source_profile(root, independent.Raw())
                self.assertEqual(actual, other)
                plan, ids, profile = actual
                self.assertEqual(plan['original_method_count'], 44)
                self.assertEqual(len(ids), 47)
                self.assertEqual(len(profile['additional_method_ids']), 3)
                self.assertEqual(profile['current_method_ids'], ids)
                self.assertEqual(profile['original_method_ids'], plan['original_method_ids'])
                expected = (producer.OBSERVER_SUCCESSORS[NAME]['current'] if legacy
                            else producer.OBSERVER_CUSTODY_SUCCESSOR['current'])
                self.assertEqual(profile['source_relations'][NAME]['current'], expected)
                values.append(actual)
        self.assertEqual(values[0][:2], values[1][:2])
        for name in producer.OBSERVER_SUCCESSORS:
            if name != NAME:
                self.assertEqual(values[0][2]['source_relations'][name], values[1][2]['source_relations'][name])
        self.assertEqual(values[0][2]['source_relations'][NAME]['exact_splices'],
                         values[1][2]['source_relations'][NAME]['exact_splices']
                         + len(producer.OBSERVER_CUSTODY_SUCCESSOR['splices']))

    def test_both_profile_captures_refuse_late_actual_source_changes(self):
        for reader, capture in ((producer, producer.Captures), (independent, independent.Raw)):
            with self.subTest(reader=reader.__name__), self.tree() as root:
                captured = capture()
                reader.observer_source_profile(root, captured)
                path = root / NAME
                path.write_bytes(path.read_bytes() + b'\n')
                with self.assertRaises(ValueError):
                    captured.unchanged()

    def test_independent_reader_never_calls_the_producer_inverse_or_profile(self):
        with self.tree() as root, \
                patch.object(producer, '_custody_observer_predecessor', side_effect=AssertionError('producer dependency')), \
                patch.object(producer, 'restore_observer_source', side_effect=AssertionError('producer dependency')), \
                patch.object(producer, 'observer_source_profile', side_effect=AssertionError('producer dependency')):
            plan, ids, profile = independent.observer_source_profile(root, independent.Raw())
            self.assertEqual(len(ids), 47)
            self.assertEqual(plan['original_method_count'], 44)
            self.assertEqual(profile['source_relations'][NAME]['current'], independent.OBSERVER_CUSTODY_SUCCESSOR['current'])


if __name__ == '__main__':
    unittest.main()
