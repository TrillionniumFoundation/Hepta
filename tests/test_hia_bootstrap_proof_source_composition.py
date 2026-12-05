"""Current bootstrap proof readers remain a complete, separate physical pair."""
from pathlib import Path
import tempfile
import unittest

from tools import hia_current_source_generation as generation
from tools import hia_frozen_component_sources as inverse

ROOT = Path(__file__).resolve().parents[1]


class BootstrapProofSourceCompositionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pair = (generation.BOOTSTRAP_QUALIFIER, generation.BOOTSTRAP_QUALIFIER_READER)
        cls.names = (*cls.pair, generation.ENGINE)
        cls.physical = {name: (ROOT / name).read_bytes() for name in cls.names}
        cls.previous = {}
        cls.prior_proof_pair = {}
        for name in cls.pair:
            closure = generation.PROOF_SUPPORT_SOURCE_SUCCESSORS[name]
            cls.prior_proof_pair[name] = inverse.history_inverse(cls.physical[name], closure, {
                'bytes': closure['old_bytes'], 'sha256': closure['old_sha256']})
            relation = generation.BOOTSTRAP_PROOF_SOURCE_SUCCESSORS[name]
            cls.previous[name] = inverse.history_inverse(cls.prior_proof_pair[name], relation, {
                'bytes': relation['old_bytes'], 'sha256': relation['old_sha256']})

    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix='hia-bootstrap-proof-pair-')
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        for name, raw in self.physical.items():
            target = self.root / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(raw)
            target.chmod(0o644)

    def admit(self, names=None, take=Path.read_bytes):
        history = generation.PhysicalHistory(self.root, take)
        sources, review = generation._bootstrap_source_predecessor(
            history, self.names if names is None else names)
        generation._terminal_physical(history)
        return sources, review, history

    def test_current_pair_restores_both_complete_prior_readers_without_rewriting_inputs(self):
        sources, review, history = self.admit()
        relation = generation.BOOTSTRAP_QUALIFIER_SOURCE_RELATION
        self.assertEqual(generation.pin(sources[self.pair[0]]), {
            'bytes': relation['old_bytes'], 'sha256': relation['old_sha256']})
        self.assertEqual(sources[self.pair[1]], self.previous[self.pair[1]])
        self.assertEqual(review['physical_current'], generation.pin(self.physical[self.pair[0]]))
        self.assertEqual(review['physical_independent_reader'], generation.pin(self.physical[self.pair[1]]))
        successor = review['proof_caller_source_successor']
        self.assertEqual(successor['complete_physical_current'], {
            name: generation.pin(self.physical[name]) for name in self.pair})
        self.assertEqual(successor['complete_retained_pair'], {
            name: generation.pin(self.previous[name]) for name in self.pair})
        self.assertEqual(successor['complete_prior_proof_pair'], {
            name: generation.pin(self.prior_proof_pair[name]) for name in self.pair})
        self.assertTrue(successor['complete_inverse_and_forward_replay_verified'])
        self.assertFalse(successor['historical_readers_executed_as_current'])
        self.assertFalse(review['physical_capture_rewritten'])
        self.assertFalse(review['current_product_execution_qualified'])
        self.assertFalse(review['whole_native_stack_qualified'])
        for name in self.names:
            self.assertEqual(history.captures[name], self.physical[name])
            self.assertEqual((self.root / name).read_bytes(), self.physical[name])

    def test_complete_previous_pair_retains_its_original_admission(self):
        for name, raw in self.previous.items():
            (self.root / name).write_bytes(raw)
        sources, review, history = self.admit()
        self.assertEqual(set(sources), {self.pair[0]})
        self.assertIsNone(review['proof_caller_source_successor'])
        self.assertEqual(review['physical_independent_reader'],
                         generation.BOOTSTRAP_QUALIFIER_READER_PIN)
        self.assertEqual(history.captures[self.pair[1]], self.previous[self.pair[1]])

    def test_each_mixed_missing_changed_and_truncated_pair_is_refused(self):
        for name in self.pair:
            target = self.root / name
            for label, replacement in (
                    ('preclosure', self.prior_proof_pair[name]),
                    ('reverted', self.previous[name]), ('missing', None),
                    ('changed', self.physical[name] + b'\n'),
                    ('truncated', self.physical[name][:-1])):
                try:
                    if replacement is None:
                        target.unlink()
                    else:
                        target.write_bytes(replacement)
                    with self.subTest(path=name, fault=label):
                        with self.assertRaises((ValueError, OSError)):
                            self.admit()
                finally:
                    target.write_bytes(self.physical[name])
            with self.subTest(omitted=name):
                if name == self.pair[1]:
                    with self.assertRaisesRegex(ValueError, 'omitted its independent reader'):
                        self.admit(names=[p for p in self.names if p != name])

    def test_late_pair_bytes_and_mode_changes_cannot_survive_terminal_readback(self):
        for name in self.pair:
            target = self.root / name
            for fault in ('bytes', 'mode'):
                fired = []
                def take(path):
                    raw = path.read_bytes()
                    if path == self.root / generation.ENGINE and not fired:
                        if fault == 'bytes':
                            target.write_bytes(self.physical[name] + b'\n')
                        else:
                            target.chmod(0o600)
                        fired.append(True)
                    return raw
                try:
                    with self.subTest(path=name, fault=fault), self.assertRaises(ValueError):
                        self.admit(take=take)
                    self.assertEqual(fired, [True])
                finally:
                    target.write_bytes(self.physical[name])
                    target.chmod(0o644)

    def test_the_preexisting_source_domain_borrows_no_new_pair(self):
        relation = generation.BOOTSTRAP_QUALIFIER_SOURCE_RELATION
        original = inverse.history_inverse(self.previous[self.pair[0]], relation, {
            'bytes': relation['old_bytes'], 'sha256': relation['old_sha256']})
        (self.root / self.pair[0]).write_bytes(original)
        (self.root / self.pair[1]).unlink()
        (self.root / generation.ENGINE).unlink()
        sources, review, history = self.admit(names=[self.pair[0]])
        self.assertEqual(sources, {})
        self.assertIsNone(review)
        self.assertEqual(history.captures, {self.pair[0]: original})


if __name__ == '__main__':
    unittest.main()
