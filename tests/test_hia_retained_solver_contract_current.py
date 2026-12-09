"""Complete original and current retained-contract controls with explicit views."""
import ast
from contextlib import contextmanager
import tempfile
import json
from pathlib import Path
import sys
import unittest
from tests import hia_retained_solver_contract_data as subject
from tests import hia_retained_solver_contract_domains as domains
from tools import hia_additive_caller_gate_history as gates

ROOT = Path(__file__).resolve().parents[1]


class CurrentContractSourceRelationTests(unittest.TestCase):
    def test_third_hunk_and_two_original_edits_replay_the_actual_whole_contract(self):
        relation = domains._relation()['contract_source_successor']
        raw = (ROOT / subject.CONTRACT).read_bytes()
        previous = subject.compiler_predecessor(raw)
        self.assertEqual(subject.pin(previous), subject.PREVIOUS_CURRENT)
        self.assertEqual(subject.compiler_current(previous), raw)
        prior = subject.predecessor(raw, {'bytes': subject.PRIOR[0], 'sha256': subject.PRIOR[1]})
        self.assertEqual(gates.pin(prior), relation['original'])
        self.assertEqual(gates.blob(prior), relation['original_git_blob'])
        replay = prior.replace(subject.OLD_DOC, subject.NEW_DOC, 1).replace(
            subject.ANCHOR, subject.ANCHOR + subject.ADDITION, 1)
        self.assertEqual(replay, previous)
        self.assertEqual(subject.compiler_current(replay), raw)
        self.assertEqual(subject.predecessor(previous, {
            'bytes': subject.PRIOR[0], 'sha256': subject.PRIOR[1]}), prior)
        self.assertEqual(len(relation['compiler_splices']), 1)

    def test_current_test_program_only_adds_the_explicit_third_forward_step(self):
        relation = domains._relation()
        original = (ROOT / domains.SOLVER).read_bytes()
        current = domains.current_test_source(original, relation)
        added = b'            replay = subject.compiler_current(replay)\n'
        self.assertEqual(current.count(added), 1)
        self.assertEqual(current.replace(added, b'', 1), original)
        self.assertEqual(domains._inverse(current,
                         relation['contract_source_successor']['test_program']), original)
        ast.parse(original)
        ast.parse(current)
        self.assertEqual(subject.pin(original), domains.ORIGINAL_TEST_PINS[domains.SOLVER])

    def test_optional_compiler_source_rejects_unknown_bytes_and_partial_edits(self):
        current = (ROOT / subject.CONTRACT).read_bytes()
        previous = subject.compiler_predecessor(current)
        for raw in (current + b'\n', current[:-1], previous + b'\n',
                    current.replace(subject.COMPILER_NEW, subject.COMPILER_OLD, 1) + b' ',
                    current.replace(b'selfhost_aarch64.hepta', b'selfhost_aarch65.hepta', 1)):
            with self.subTest(bytes=len(raw)), self.assertRaises(ValueError):
                subject.compiler_predecessor(raw)
        for raw in (current, previous + b'\n', previous[:-1]):
            with self.subTest(bytes=len(raw)), self.assertRaises(ValueError):
                subject.compiler_current(raw)
        for raw in (current + b'\n', previous + b'\n'):
            with self.subTest(bytes=len(raw)), self.assertRaises(ValueError):
                subject.predecessor(raw, {'bytes': subject.PRIOR[0], 'sha256': subject.PRIOR[1]})

    def test_domain_scope_restores_modules_on_normal_and_exception_paths(self):
        from types import ModuleType
        import tests
        name = 'tests.hia_retained_solver_contract_data'
        original, attribute = sys.modules[name], tests.hia_retained_solver_contract_data
        for fail in (False, True):
            replacement = ModuleType(name + '_explicit_scope')
            try:
                with domains.aliases([(name, replacement)]):
                    self.assertIs(sys.modules[name], replacement)
                    self.assertIs(tests.hia_retained_solver_contract_data, replacement)
                    if fail:
                        raise RuntimeError('expected scope exit')
            except RuntimeError:
                self.assertTrue(fail)
            self.assertIs(sys.modules[name], original)
            self.assertIs(tests.hia_retained_solver_contract_data, attribute)

        with self.assertRaisesRegex(ValueError, 'alias is not a module'):
            with domains.aliases([(name, ModuleType(name + '_partial')),
                                  ('tests.hia403_invalid_second_alias', None)]):
                self.fail('a partial domain alias installation reached its body')
        self.assertIs(sys.modules[name], original)
        self.assertIs(tests.hia_retained_solver_contract_data, attribute)


    def test_store_delivery_relation_matches_the_complete_original_git_source(self):
        relation = domains._relation()['store_delivery_source_successor']
        raw = (ROOT / subject.STORE).read_bytes()
        prior, review = subject.store_delivery_predecessor(raw)
        self.assertEqual(gates.pin(prior), relation['original'])
        self.assertEqual(gates.blob(prior), relation['original_git_blob'])
        self.assertEqual(gates.pin(raw), relation['current'])
        self.assertEqual(gates.blob(raw), relation['current_git_blob'])
        self.assertEqual(gates._splice(raw, relation['splices'], reverse=True), prior)
        self.assertEqual(gates._splice(prior, relation['splices']), raw)
        self.assertEqual(prior.replace(subject.STORE_OLD_BLOCK,
                                      subject.STORE_NEW_BLOCK, 1), raw)
        self.assertEqual(len(relation['splices']), 1)
        self.assertTrue(review['complete_inverse_and_forward_replay_verified'])
        self.assertFalse(review['physical_capture_rewritten'])
        self.assertFalse(review['current_product_execution_qualified'])
        retained, old_review = subject.store_delivery_predecessor(prior)
        self.assertEqual(retained, prior)
        self.assertEqual(old_review['scope'], 'EXACT_RETAINED_STORE_DELIVERY_DATA')
        self.assertFalse(old_review['current_product_execution_qualified'])

    def test_store_delivery_rejects_unknown_whole_source_bytes(self):
        raw = (ROOT / subject.STORE).read_bytes()
        prior, _ = subject.store_delivery_predecessor(raw)
        for candidate in (raw + b'\n', raw[:-1], prior + b'\n',
                          raw.replace(b'279188', b'279189', 1),
                          raw.replace(b'retained_bootstrap_service',
                                      b'retained_bootstrap_servicf', 1)):
            with self.subTest(bytes=len(candidate)), self.assertRaises(ValueError):
                subject.store_delivery_predecessor(candidate)

    @contextmanager
    def _store_fixture(self):
        with tempfile.TemporaryDirectory(prefix='hia-store-data-current-') as directory:
            root = Path(directory)
            for name in (*subject.INPUTS, subject.STORE):
                raw, mode = subject._physical(ROOT / name)
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(raw)
                path.chmod(mode)
            capture = {name: subject._physical(root / name)
                       for name in (subject.CONTRACT, subject.PROOF, subject.TOOLS, subject.STORE)}
            yield root, capture

    def _store_scope(self, root, capture, **kwargs):
        return subject.prepare(root, capture,
            expected_prior={'bytes': subject.PRIOR[0], 'sha256': subject.PRIOR[1]},
            expected_proof={'bytes': subject.PROOF_PRIOR[0], 'sha256': subject.PROOF_PRIOR[1]},
            expected_tools={'bytes': subject.TOOLS_PRIOR[0], 'sha256': subject.TOOLS_PRIOR[1]},
            **kwargs)

    def test_store_delivery_private_data_keeps_the_complete_physical_capture(self):
        with self._store_fixture() as (root, capture):
            original = dict(capture)
            with self._store_scope(root, capture) as stage:
                self.assertEqual(capture, original)
                self.assertEqual(subject.pin(stage.sources[subject.STORE][0]), subject.STORE_PRIOR)
                self.assertEqual(subject.pin((root / subject.STORE).read_bytes()), subject.STORE_CURRENT)
                self.assertEqual(stage.sources[subject.STORE][1], 0o644)
                self.assertEqual(stage.physical[subject.STORE], original[subject.STORE])
                review = stage.report['store_delivery_source_data']
                self.assertEqual(review['scope'], 'PRIVATE_COMPLETE_STORE_DELIVERY_PREDECESSOR')
                self.assertFalse(review['physical_capture_rewritten'])
                self.assertFalse(review['current_product_execution_qualified'])
                stage.verify()
            self.assertEqual(capture, original)

    def test_store_delivery_rejects_initial_bytes_modes_and_detached_callbacks(self):
        for mutation in ('bytes', 'mode', 'callback'):
            with self.subTest(mutation=mutation), self._store_fixture() as (root, capture):
                path = root / subject.STORE
                original = capture[subject.STORE]
                if mutation == 'bytes':
                    path.write_bytes(original[0] + b'\n')
                elif mutation == 'mode':
                    path.chmod(0o640)
                    capture[subject.STORE] = (original[0], 0o640)
                def take(candidate):
                    raw = candidate.read_bytes()
                    return raw + b'\n' if mutation == 'callback' and candidate == path else raw
                with self.assertRaises(ValueError):
                    with self._store_scope(root, capture, take=take):
                        self.fail('changed Store delivery input entered a historical scope')

    def test_store_delivery_rechecks_complete_terminal_bytes_mode_and_detached_data(self):
        for mutation in ('bytes', 'mode', 'detached'):
            with self.subTest(mutation=mutation), self._store_fixture() as (root, capture):
                path = root / subject.STORE
                original = capture[subject.STORE]
                with self.assertRaises(ValueError):
                    with self._store_scope(root, capture) as stage:
                        if mutation == 'bytes':
                            path.write_bytes(original[0] + b'\n')
                        elif mutation == 'mode':
                            path.chmod(0o640)
                        else:
                            old = stage.sources[subject.STORE]
                            stage.sources[subject.STORE] = (old[0] + b'\n', old[1])



def load_tests(loader, tests, pattern):
    suite = unittest.TestSuite([tests, domains.complete_suites()])
    return suite


if __name__ == '__main__':
    unittest.main()
