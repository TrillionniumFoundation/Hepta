"""Current caller input views and their exact historical-source custody."""
from contextlib import contextmanager
from hashlib import sha256
import ast
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from tools import hia_caller_view_source_history as history
from tests import hia_caller_terminal_admission as terminal
from tests import hia_native_transport_worker_successor as delivery
from tools import qualify_hia_service_read_callers as callers

ROOT = Path(__file__).resolve().parents[1]


class CallerViewSourceHistoryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.names = (*history.CURRENT, history.SELF, history.FIXTURE, history.PREVIOUS_FIXTURE)
        cls.actual = {name: (ROOT / name).read_bytes() for name in cls.names}
        for name, expected in history.CURRENT.items():
            if history.pin(cls.actual[name]) != expected:
                raise AssertionError('current caller control source differs')

    @contextmanager
    def tree(self):
        with tempfile.TemporaryDirectory(prefix='hia-caller-view-') as directory:
            root = Path(directory)
            for name, raw in self.actual.items():
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(raw)
            yield root

    def test_exact_complete_predecessors_and_original_budget_cases_are_retained(self):
        with self.tree() as root:
            supplied = {name: self.actual[name] for name in history.CURRENT}
            old, proof = history.prepare(root, supplied)
            self.assertEqual({name: history.pin(raw) for name, raw in old.items()}, history.PRIOR)
            self.assertEqual(proof['captures'], proof['_state']._initial)
            for name, raw in supplied.items():
                self.assertEqual((root / name).read_bytes(), raw)
            name = 'tests/test_hia_execution_budget_native.py'
            def cases(raw):
                module = ast.parse(raw)
                return {(owner.name, node.name): ast.dump(node, include_attributes=False)
                    for owner in module.body if isinstance(owner, ast.ClassDef)
                    for node in owner.body if isinstance(node, ast.FunctionDef) and node.name.startswith('test_')}
            before, after = cases(old[name]), cases(supplied[name])
            self.assertEqual({key: after[key] for key in before}, before)
            self.assertEqual(set(after) - set(before), {
                ('ExecutionBudgetSourceTests',
                 'test_fixture_cold_refusals_keep_cause_and_precede_all_effects')})
            history.verify_unchanged(proof)
            self.assertTrue(proof['review']['terminal_reread_identical'])
            self.assertFalse(proof['review']['whole_native_delivery_qualified'])

    def test_every_captured_dependency_rejects_late_changes(self):
        for name in self.names:
            with self.subTest(path=name), self.tree() as root:
                supplied = {n: self.actual[n] for n in history.CURRENT}
                _, proof = history.prepare(root, supplied)
                (root / name).write_bytes(self.actual[name] + b'\n')
                with self.assertRaises(ValueError):
                    history.verify_unchanged(proof)

    def test_current_argument_cannot_be_replaced_by_a_prior_view(self):
        with self.tree() as root:
            current = {name: self.actual[name] for name in history.CURRENT}
            old, proof = history.prepare(root, current)
            for name in current:
                supplied = dict(current)
                supplied[name] = old[name]
                with self.subTest(path=name), self.assertRaises(ValueError):
                    history.prepare(root, supplied)
            history.verify_unchanged(proof)

    def test_authorities_must_exist_and_equal_the_executed_fixed_reader(self):
        for name in (history.SELF, history.FIXTURE, history.PREVIOUS_FIXTURE):
            for missing in (False, True):
                with self.subTest(path=name, missing=missing), self.tree() as root:
                    path = root / name
                    if missing:
                        path.unlink()
                    else:
                        path.write_bytes(self.actual[name] + b'\n')
                    with self.assertRaises((ValueError, OSError)):
                        history.prepare(root, {n: self.actual[n] for n in history.CURRENT})

    def test_source_view_cannot_escape_or_rewrite_its_retained_capture(self):
        with self.tree() as root:
            _, proof = history.prepare(root, {n: self.actual[n] for n in history.CURRENT})
            with self.assertRaises(ValueError):
                proof['prior_take'](root / '..' / 'outside.py')
            name = next(iter(history.CURRENT))
            proof['captures'][name] = b'forged capture'
            with self.assertRaises(ValueError):
                history.verify_unchanged(proof)

    def test_legacy_or_unknown_input_borrows_no_new_authority(self):
        def forbidden(path):
            self.fail('unselected legacy input read a new authority')
        supplied = {'unlisted.py': b'legacy source'}
        self.assertEqual(history.prepare(ROOT, supplied, take=forbidden), (supplied, None))

    def test_current_caller_uses_explicit_root_not_delivery_default_root(self):
        inventory = json.loads((ROOT / callers.FIXTURE_NAME).read_bytes())
        with tempfile.TemporaryDirectory(prefix='hia-wrong-caller-root-') as directory:
            wrong = Path(directory)
            proof = []
            with patch.object(delivery, 'ROOT', wrong):
                callers.admit_original_sources(ROOT, inventory, terminal_evidence=proof)
            self.assertEqual(list(wrong.iterdir()), [])
        self.assertEqual(len(proof), 1)
        self.assertTrue(proof[0]['terminal_reread_identical'])
        self.assertEqual(proof[0]['production_source_exceptions'], [])

    def test_single_source_view_keeps_all_other_dependencies_physical(self):
        inventory = json.loads((ROOT / callers.FIXTURE_NAME).read_bytes())
        records = {row['path']: row['sha256'] for row in inventory['callers'].values()}
        subject = terminal.capture_caller_terminal_admission(ROOT, records, authority=callers.FIXTURE_NAME)
        name = terminal.TRANSPORT
        self.assertNotEqual(subject._physical[name], subject._captured[name])
        take = subject._source_view(name)
        self.assertEqual(take(ROOT / name), subject._captured[name])
        other = 'hepta/hia_agent_service.py'
        self.assertEqual(take(ROOT / other), (ROOT / other).read_bytes())
        with self.assertRaises(ValueError):
            take(ROOT.parent / 'escaped.py')

    def test_single_source_view_rereads_after_factory_creation(self):
        inventory = json.loads((ROOT / callers.FIXTURE_NAME).read_bytes())
        records = {row['path']: row['sha256'] for row in inventory['callers'].values()}
        actual = terminal.capture_caller_terminal_admission(ROOT, records, authority=callers.FIXTURE_NAME)
        with tempfile.TemporaryDirectory(prefix='hia-caller-physical-copy-') as directory:
            root = Path(directory)
            for name, raw in actual._physical.items():
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(raw)
            subject = terminal.capture_caller_terminal_admission(root, records, authority=callers.FIXTURE_NAME)
            name = terminal.TRANSPORT
            take = subject._source_view(name)
            (root / name).write_bytes(subject._physical[name] + b'\n')
            with self.assertRaises(ValueError):
                take(root / name)



class CallerViewBudgetSuccessorTerminalTests(unittest.TestCase):
    """Keep the original eighteen-caller gate strict for the merged budget source."""

    @classmethod
    def setUpClass(cls):
        from tools import qualify_hia_store_artifact_profile_callers as store
        cls.store = store
        cls.original = json.loads((ROOT / store.FIXTURE_NAME).read_bytes())
        evidence = []
        store.admit_original_sources(ROOT, cls.original, terminal_evidence=evidence)
        if len(evidence) != 1:
            raise AssertionError('Store caller admission omitted its complete evidence')
        cls.reference = evidence[0]
        cls.physical = {}
        for name, expected in cls.reference['captured_files'].items():
            raw = (ROOT / name).read_bytes()
            if history.pin(raw) != expected:
                raise AssertionError('current caller control input changed: ' + name)
            cls.physical[name] = raw

    @contextmanager
    def tree(self):
        with tempfile.TemporaryDirectory(prefix='hia-budget-caller-terminal-') as directory:
            root = Path(directory)
            for name, raw in self.physical.items():
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(raw)
            yield root

    def test_original_eighteen_callers_bind_both_complete_budget_predecessors(self):
        from tools import hia_native_cold_caller_history as cold
        name = history.UPDATED_PATH
        with self.tree() as root:
            evidence = []
            self.store.admit_original_sources(root, self.original, terminal_evidence=evidence)
            self.assertEqual(len(evidence), 1)
            proof = evidence[0]
            self.assertEqual(proof['original_source_count'], 18)
            self.assertEqual(proof['production_source_exceptions'], [])
            self.assertTrue(proof['original_inventory_bytes_unchanged'])
            self.assertTrue(proof['terminal_reread_identical'])
            self.assertEqual(proof['captured_files'],
                             {path: history.pin(raw) for path, raw in self.physical.items()})
            viewed = proof['caller_view_source_admission'][name]
            self.assertEqual(viewed['captured_inputs'][name], history.CURRENT[name])
            self.assertEqual(viewed['complete_predecessors'][name], history.PRIOR[name])
            self.assertEqual(viewed['original_authority'],
                             {'path': history.PREVIOUS_FIXTURE, **history.PREVIOUS_FIXTURE_PIN})
            self.assertFalse(viewed['prior_projection_is_physical_source'])
            self.assertFalse(viewed['physical_capture_rewritten'])
            self.assertFalse(viewed['whole_native_delivery_qualified'])
            native = proof['native_cold_caller_source_admission'][name]
            relation = native['native_cold_caller_sources'][name]
            self.assertEqual(relation['physical_current'], history.PRIOR[name])
            self.assertEqual(history.PRIOR[name], cold.KNOWN_CURRENT[name])
            expected = cold.KNOWN_PINS[name][1]
            self.assertEqual(relation['predecessor'],
                             {'bytes': expected[0], 'sha256': expected[1]})
            self.assertTrue(relation['complete_predecessor_restored'])
            self.assertTrue(relation['complete_current_replayed'])
            self.assertTrue(native['terminal_reread_identical'])

    def test_known_budget_path_unknown_hash_and_truncations_receive_no_terminal_admission(self):
        name = history.UPDATED_PATH
        raw = self.physical[name]
        mutations = {
            'unknown-extra-byte': raw + b'\n',
            'truncated-last-byte': raw[:-1],
            'truncated-middle': raw[:len(raw) // 2],
            'unknown-same-length': bytes([raw[0] ^ 1]) + raw[1:],
        }
        for label, changed in mutations.items():
            with self.subTest(fault=label), self.tree() as root:
                (root / name).write_bytes(changed)
                selected, borrowed = history.prepare(root, {name: changed})
                self.assertEqual(selected, {name: changed})
                self.assertIsNone(borrowed)
                evidence = []
                with self.assertRaisesRegex(ValueError, 'original Store caller source differs'):
                    self.store.admit_original_sources(root, self.original, terminal_evidence=evidence)
                self.assertEqual(evidence, [])
                self.assertEqual((root / name).read_bytes(), changed)

    def test_exact_reader_and_both_authorities_cannot_drift_at_terminal(self):
        finish = terminal._CapturedAdmission.finish
        for name in (history.UPDATED_PATH, history.SELF, history.FIXTURE, history.PREVIOUS_FIXTURE):
            with self.subTest(path=name), self.tree() as root:
                def change_then_finish(subject):
                    path = root / name
                    path.write_bytes(path.read_bytes() + b'\n')
                    return finish(subject)
                evidence = []
                with patch.object(terminal._CapturedAdmission, 'finish', change_then_finish):
                    with self.assertRaises(ValueError):
                        self.store.admit_original_sources(root, self.original, terminal_evidence=evidence)
                self.assertEqual(evidence, [])

    def test_previous_authority_and_two_other_relations_are_unchanged(self):
        previous_raw = self.physical[history.PREVIOUS_FIXTURE]
        previous = json.loads(previous_raw)
        current = json.loads(self.physical[history.FIXTURE])
        self.assertEqual(history.pin(previous_raw), history.PREVIOUS_FIXTURE_PIN)
        self.assertEqual(current['updated_paths'], [history.UPDATED_PATH])
        self.assertEqual(current['updated_source_commit'],
                         'e6e3c12d6563b66eb22b030c12b4b0dd5febe39c')
        for name in history.CURRENT:
            self.assertEqual(current['files'][name]['prior'], previous['files'][name]['prior'])
            if name != history.UPDATED_PATH:
                self.assertEqual(current['files'][name], previous['files'][name])


if __name__ == '__main__':
    unittest.main()
