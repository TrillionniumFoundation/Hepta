"""Complete actual deadline sources, unchanged old refusals, and current inventories."""
from copy import deepcopy
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from tools import hia_current_deadline_caller as current
from tools import hia_additive_caller_source_admission as additive
from tools import hia_additive_caller_source_history as history
from tools import hia_agent_deadline_source_history as deadline
from tools import qualify_hia_emission_callers as emission
from tools.run_hia_unittest_gate import load_declared_suite

ROOT = Path(__file__).resolve().parents[1]


class CurrentDeadlineCallerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.actual = (ROOT / current.PATH).read_bytes()
        cls.state = current.prepare(ROOT, cls.actual)
        cls.original = json.loads((ROOT / emission.FIXTURE_NAME).read_bytes())
        proof = []
        with patch.object(additive, 'capture_caller_terminal_admission',
                          current.capture_caller_terminal_admission):
            emission.admit_original_sources(ROOT, cls.original, terminal_evidence=proof)
        if len(proof) != 1:
            raise AssertionError('one complete actual source admission required')
        cls.proof = proof[0]
        cls.modules = cls.original['ordinary_modules']
        cls.original_ids = cls.original['ordinary_ordered_ids']

    def copied(self):
        temporary = tempfile.TemporaryDirectory(prefix='hia-current-deadline-domain-')
        self.addCleanup(temporary.cleanup)
        root = Path(temporary.name)
        for name, raw in self.state.captures.items():
            target = root / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(raw)
        return root

    def inventory(self, proof=None, ids=None):
        return current.complete_current_inventory(
            self.modules, self.original_ids if ids is None else ids,
            self.proof if proof is None else proof)

    def test_actual_files_keep_complete_inverse_and_forward_relationships(self):
        self.assertEqual(current.pin(self.state.captures[current.PATH]), current.CURRENT)
        self.assertEqual(current.pin(self.state.prior), current.PRIOR)
        self.assertEqual(current.pin(self.state.retained_caller), current.RETAINED)
        self.assertEqual(current.pin(self.state.companion_prior), current.COMPANION_PRIOR)
        self.assertEqual(self.state.prior_take(ROOT / current.PATH), self.state.prior)
        self.assertEqual(self.state.retained_take(ROOT / current.PATH), self.state.retained_caller)
        self.assertEqual(self.state.captures[current.PATH], self.actual)
        self.state.verify()

    def test_real_unfiltered_loader_has_all_112_original_and_20_additional_ids(self):
        inventory = current.observe_current_inventory(self.modules, self.original_ids, self.proof)
        suite, actual = load_declared_suite(self.modules)
        self.assertEqual(suite.countTestCases(), 132)
        self.assertEqual(list(actual), inventory['complete_ordered_ids'])
        self.assertEqual(len(inventory['additional_ordered_ids']), 20)
        self.assertEqual([name for name in actual if name in self.original_ids], self.original_ids)
        self.assertEqual(self.proof['original_source_count'], 17)
        for name in (current.PATH, current.COMPANION):
            self.assertEqual(self.proof['captured_files'][name], current.pin((ROOT / name).read_bytes()))
        for key, expected in current.QUALIFICATION.items():
            self.assertIs(inventory[key], expected)

    def test_every_prior_method_remains_and_only_the_declared_budget_method_changes(self):
        old = current.methods(self.state.prior)
        actual = current.methods(self.actual)
        self.assertEqual((len(old), len(actual)), (39, 49))
        changed = [name for name in old if old[name] != actual[name]]
        self.assertEqual(changed, ['CandidateAndVerificationTests.test_equivalence_search_uses_remaining_frozen_context_budget'])
        self.assertEqual(len(set(actual) - set(old)), 10)
        for method in deadline.ADDED_METHODS:
            name = 'AgentRunnerDeadlineTests.' + method
            self.assertEqual(old[name], actual[name])
        diagnostic = 'NativeLifecycleTests.test_native_timeout_is_incomplete_terminated_and_not_adoptable'
        self.assertEqual(old[diagnostic], actual[diagnostic])
        review = self.state.review()
        self.assertEqual(review['original_diagnostics_deadline_seconds'], 5)
        self.assertEqual(review['original_diagnostics_native_budget_ms'], 1)

    def test_old_deadline_and_diagnostic_readers_keep_their_original_refusals(self):
        from tests import hia_caller_diagnostics_admission as diagnostics
        with self.assertRaises(ValueError):
            deadline.predecessor(self.actual)
        with self.assertRaises(ValueError):
            diagnostics.restore(self.actual, (ROOT / diagnostics.FIXTURE).read_bytes())
        with self.assertRaises(ValueError):
            current.prepare(ROOT, self.state.prior)
        original_pin = current.pin(self.state.prior)
        predecessor, _review = deadline.predecessor(self.state.prior)
        self.assertEqual(original_pin, current.PRIOR)
        self.assertEqual(current.pin(predecessor), current.RETAINED)

    def test_missing_or_forged_complete_review_and_physical_captures_are_rejected(self):
        for fault in ('missing-review', 'missing-capture', 'wrong-physical', 'false-qualification',
                      'missing-method', 'changed-method', 'missing-reader'):
            proof = deepcopy(self.proof)
            review = proof['current_deadline_source_admission']
            if fault == 'missing-review':
                del proof['current_deadline_source_admission']
            elif fault == 'missing-capture':
                del proof['captured_files'][current.COMPANION]
            elif fault == 'wrong-physical':
                proof['captured_files'][current.PATH] = dict(current.PRIOR)
            elif fault == 'false-qualification':
                review['whole_native_qualified'] = True
            elif fault == 'missing-method':
                review['complete_method_definitions'][current.PATH]['additional'].pop()
            elif fault == 'changed-method':
                review['complete_method_definitions'][current.PATH]['changed'] = []
            else:
                del proof['captured_files'][current.FIXTURE]
            with self.subTest(fault=fault), self.assertRaises(ValueError):
                self.inventory(proof)

    def test_original_ids_cannot_be_removed_added_duplicated_or_reordered(self):
        cases = [self.original_ids[1:], self.original_ids + ['tests.unreviewed.Class.test_added'],
                 self.original_ids + self.original_ids[:1], self.original_ids[::-1]]
        for ids in cases:
            with self.subTest(ids=len(ids)), self.assertRaises(ValueError):
                self.inventory(ids=ids)
        with self.assertRaises(ValueError):
            current.complete_current_inventory(self.modules + self.modules[:1], self.original_ids, self.proof)

    def test_retained_additive_relations_cannot_be_forged_or_omitted(self):
        for fault in ('missing', 'extra', 'changed-physical', 'extra-id', 'duplicate-id'):
            proof = deepcopy(self.proof)
            relation = proof['additive_caller_source_admission'][current.PATH]
            if fault == 'missing':
                del proof['additive_caller_source_admission'][current.PATH]
            elif fault == 'extra':
                proof['additive_caller_source_admission']['tests/unreviewed.py'] = relation
            elif fault == 'changed-physical':
                relation['physical_current'] = dict(current.CURRENT)
            elif fault == 'extra-id':
                relation['additional_method_ids'].append('tests.unreviewed.Class.test_added')
            else:
                relation['additional_method_ids'].append(relation['additional_method_ids'][0])
            with self.subTest(fault=fault), self.assertRaises(ValueError):
                self.inventory(proof)

    def test_every_complete_source_reader_and_fixed_authority_is_checked(self):
        for name in self.state.captures:
            with self.subTest(path=name):
                root = self.copied()
                target = root / name
                target.write_bytes(target.read_bytes() + b'\n')
                with self.assertRaises((ValueError, OSError)):
                    current.prepare(root, (root / current.PATH).read_bytes())

    def test_callback_and_terminal_changes_cannot_replace_physical_sources(self):
        root = self.copied()
        def substituted(path):
            return self.state.prior if path == root / current.PATH else path.read_bytes()
        with self.assertRaises(ValueError):
            current.prepare(root, (root / current.PATH).read_bytes(), take=substituted)
        for kind in ('source', 'inode', 'capture', 'comparison', 'review'):
            with self.subTest(kind=kind):
                root = self.copied()
                state = current.prepare(root, (root / current.PATH).read_bytes())
                target = root / current.COMPANION
                if kind == 'source':
                    target.write_bytes(target.read_bytes() + b'\n')
                elif kind == 'inode':
                    other = target.with_suffix('.replacement')
                    other.write_bytes(target.read_bytes())
                    other.replace(target)
                elif kind == 'capture':
                    state.captures[current.PATH] = state.prior
                elif kind == 'comparison':
                    state.prior += b'\n'
                else:
                    state._retained_review['whole_native_qualified'] = True
                with self.assertRaises(ValueError):
                    state.verify()

    def test_physical_source_binding_rejects_missing_or_wrong_digest(self):
        actual = {name: pin['sha256'] for name, pin in self.proof['captured_files'].items()}
        history.bind_source_capture(self.proof, actual)
        for name in (current.SELF, current.FIXTURE, current.PATH, current.COMPANION):
            for fault in ('missing', 'wrong'):
                changed = dict(actual)
                if fault == 'missing':
                    changed.pop(name)
                else:
                    changed[name] = '0' * 64
                with self.subTest(path=name, fault=fault), self.assertRaises(ValueError):
                    history.bind_source_capture(self.proof, changed)


if __name__ == '__main__':
    unittest.main()
