"""Current deadline fixture custody; historical projections never execute."""
import ast
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from tools import hia_agent_deadline_fixture_source_history as fixture
from tools import hia_agent_deadline_source_history as fixed
from tools import hia_additive_caller_source_history as additive
from tools import qualify_hia_service_bootstrap_callers as producer
from tools import read_hia_service_bootstrap as reader
from tools.run_hia_unittest_gate import load_declared_suite

ROOT = Path(__file__).resolve().parents[1]


class DeadlineFixtureSourceHistoryTests(unittest.TestCase):
    def current(self):
        return (ROOT / fixture.CALLER).read_bytes()

    def admitted(self):
        scope, proof = producer.admit_original_scope(ROOT, 'ordinary')
        inventory = producer.current_caller_inventory(scope, proof)
        ids = inventory['complete_ordered_ids']
        digests = {name: pin['sha256'] for name, pin in proof['captured_files'].items()}
        return scope, proof, {
            'caller_source_admission': proof, 'source_before': digests,
            'source_after': dict(digests), 'current_caller_inventory': inventory,
            'planned': list(ids), 'started': list(ids), 'stopped': list(ids),
            'tests_run': len(ids),
        }

    def test_two_complete_edits_restore_the_unchanged_fixed_additive_input(self):
        raw = self.current()
        prior, review = fixture.predecessor(raw)
        self.assertEqual(fixture.pin(raw), fixture.CURRENT)
        self.assertEqual(fixture.pin(prior), fixed.CURRENT)
        self.assertEqual(fixture.PRIOR, fixed.CURRENT)
        original, additive_review = fixed.predecessor(prior)
        self.assertEqual(fixed.pin(original), fixed.PRIOR)
        self.assertEqual(additive_review['additional_test_bytes'], 10182)
        self.assertEqual(len(additive_review['exact_additional_test_methods']), 7)
        self.assertEqual(review['exact_edit_count'], 2)
        self.assertFalse(review['physical_capture_rewritten'])
        self.assertFalse(review['prior_projection_is_physical_source'])
        self.assertFalse(review['current_product_execution_qualified'])
        self.assertEqual(self.current(), raw)
        with self.assertRaises(ValueError):
            fixed.predecessor(raw)

    def test_only_one_fixture_method_changes_and_all_deadline_controls_remain(self):
        raw = self.current()
        prior, _ = fixture.predecessor(raw)
        def methods(source):
            return {cls.name + '.' + method.name: ast.dump(method)
                    for cls in ast.parse(source).body if isinstance(cls, ast.ClassDef)
                    for method in cls.body if isinstance(method, ast.FunctionDef)}
        old, current = methods(prior), methods(raw)
        self.assertEqual(set(old), set(current))
        self.assertEqual([name for name in old if old[name] != current[name]], [fixture.METHOD])
        for token in (b'"max_total_wall_ms": 3000', b'"max_native_wall_ms": 1000',
                      b'deadline = datetime.fromisoformat(frozen["sampled_at"]).timestamp() + 3.0',
                      b'self.assertLess(time.time(), deadline + 0.650)',
                      b'patch.object(self.service, "_wall_window", side_effect=observe_window)',
                      b'SELECT created_ns FROM contexts WHERE id=?'):
            self.assertEqual(raw.count(token), prior.count(token))
            self.assertGreater(raw.count(token), 0)
        for old_at, new_at, before, after in fixture.HUNKS:
            self.assertEqual(prior[old_at:old_at + len(before)], before)
            self.assertEqual(raw[new_at:new_at + len(after)], after)

    def test_changed_hunks_comments_surroundings_and_other_types_are_rejected(self):
        raw = self.current()
        positions = {0, len(raw) - 1}
        for _, offset, _, after in fixture.HUNKS:
            positions.update((offset - 1, offset, offset + len(after) - 1, offset + len(after)))
        for position in sorted(positions):
            changed = bytearray(raw)
            changed[position] ^= 1
            with self.subTest(position=position), self.assertRaises(ValueError):
                fixture.predecessor(bytes(changed))
        prior, _ = fixture.predecessor(raw)
        for changed in (prior, raw + b'\n', raw[:-1], bytearray(raw), memoryview(raw)):
            with self.subTest(kind=type(changed).__name__), self.assertRaises(ValueError):
                fixture.predecessor(changed)

    def test_imported_relation_is_bound_to_its_complete_executed_source(self):
        own = (ROOT / fixture.SELF).read_bytes()
        fixture.verify_executed_source(own)
        for changed in (own + b'\n', own[:-1], bytearray(own)):
            with self.assertRaises(ValueError):
                fixture.verify_executed_source(changed)
        with patch.object(Path, 'read_bytes', return_value=own + b'\n'):
            with self.assertRaises(ValueError):
                fixture.verify_executed_source(own)

    def test_current_full_inventory_rejects_missing_or_forged_successor(self):
        scope, proof, inner = self.admitted()
        self.assertEqual(len(scope['ordered_ids']), 112)
        self.assertEqual(scope['outer_seconds'], 1800)
        self.assertEqual(inner['tests_run'], 121)
        self.assertEqual(proof['captured_files'][fixture.CALLER], fixture.CURRENT)
        self.assertEqual(proof['captured_files'][fixture.SELF], producer._DEADLINE_FIXTURE_HISTORY_PIN)
        slot = 'additive_deadline_caller_source_history'
        for fault in ('missing', 'old-physical', 'changed-predecessor', 'qualified', 'helper'):
            forged = deepcopy(proof)
            relation = forged['reviewed_scope_predecessors'][fixture.CALLER][slot]
            successor = relation['fixture_successor']
            if fault == 'missing':
                del relation['fixture_successor']
            elif fault == 'old-physical':
                successor['physical_current'] = dict(fixture.PRIOR)
            elif fault == 'changed-predecessor':
                successor['complete_predecessor']['sha256'] = '0' * 64
            elif fault == 'qualified':
                successor['current_product_execution_qualified'] = True
            else:
                del forged['captured_files'][fixture.SELF]
            with self.subTest(fault=fault):
                with self.assertRaises(ValueError):
                    producer.current_caller_inventory(scope, forged)
                with self.assertRaises(ValueError):
                    reader._read_current_caller_inventory(scope, forged, inner)

    def test_new_relation_is_recaptured_and_late_changes_fail_independently(self):
        scope, proof, inner = self.admitted()
        with tempfile.TemporaryDirectory(prefix='hia-deadline-fixture-source-') as directory:
            root = Path(directory).resolve()
            for name in proof['captured_files']:
                target = root / name
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes((ROOT / name).read_bytes())
            with patch.object(reader, 'ROOT', root):
                captured = []
                self.assertEqual(reader._read_caller_source_admission(
                    'ordinary', scope, inner, captured), proof)
                target = root / fixture.SELF
                raw = target.read_bytes()
                try:
                    target.write_bytes(raw + b'\n')
                    forged = deepcopy(inner)
                    pin = fixture.pin(raw + b'\n')
                    forged['caller_source_admission']['captured_files'][fixture.SELF] = pin
                    for field in ('source_before', 'source_after'):
                        forged[field][fixture.SELF] = pin['sha256']
                    with self.assertRaises(ValueError):
                        producer.admit_original_scope(root, 'ordinary')
                    with self.assertRaises(ValueError):
                        reader._read_caller_source_admission('ordinary', scope, forged, [])
                    with self.assertRaises(ValueError):
                        reader.unchanged(captured)
                finally:
                    target.write_bytes(raw)
                real_read, calls = Path.read_bytes, []
                def changed_on_reread(path):
                    observed = real_read(path)
                    if path == target:
                        calls.append(path)
                        if len(calls) > 1:
                            return observed + b'\n'
                    return observed
                with patch.object(Path, 'read_bytes', changed_on_reread):
                    with self.assertRaises(ValueError):
                        producer.admit_original_scope(root, 'ordinary')
                self.assertGreaterEqual(len(calls), 2)

    def test_additive_reader_retains_current_and_fixed_domains_without_dropping_methods(self):
        raw = self.current()
        predecessor, _, state = additive.additive_predecessor(ROOT, fixture.CALLER, raw)
        self.assertIsNotNone(state)
        self.assertEqual(fixture.pin(predecessor), fixed.PRIOR)
        self.assertEqual(state['review']['physical_current'], fixture.CURRENT)
        self.assertIn(fixture.SELF, state['captured'])
        module = fixture.CALLER[:-3].replace('/', '.')
        _, ids = load_declared_suite([module])
        added = set(state['review']['additional_method_ids'])
        original_ids = [name for name in ids if name not in added]
        admission = {
            'captured_files': {name: fixture.pin(data) for name, data in state['captured'].items()},
            'additive_caller_source_admission': {fixture.CALLER: state['review']},
        }
        inventory = additive.complete_current_inventory([module], original_ids, admission)
        self.assertEqual(inventory['complete_ordered_ids'], list(ids))
        self.assertEqual(len(inventory['additional_ordered_ids']), 7)
        additive.verify_unchanged(state)
        with tempfile.TemporaryDirectory(prefix='hia-deadline-retained-data-') as directory:
            root = Path(directory)
            for name, data in state['captured'].items():
                target = root / name
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(data)
            prior, _ = fixture.predecessor(raw)
            (root / fixture.CALLER).write_bytes(prior)
            original, _, retained = additive.additive_predecessor(root, fixture.CALLER, prior)
            self.assertEqual(original, predecessor)
            self.assertNotIn('fixture_successor', retained['review'])
            self.assertEqual(retained['review']['physical_current'], fixed.CURRENT)
            additive.verify_unchanged(retained)

    def test_new_history_and_its_controls_have_one_whole_source_inventory_entry(self):
        from tools.hia_selfhost_contract import SOURCE_FILES
        for name in (fixture.SELF, 'tests/test_hia_agent_deadline_fixture_source_history.py'):
            self.assertEqual(SOURCE_FILES.count(name), 1)


if __name__ == '__main__':
    unittest.main()
