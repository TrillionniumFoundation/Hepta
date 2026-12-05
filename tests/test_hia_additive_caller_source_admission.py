"""Complete current caller inventories and source custody, without native runs."""
import builtins
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from tools import hia_additive_caller_source_admission as admission
from tools import hia_additive_caller_source_history as history
from tools import qualify_hia_emission_callers as emission
from tools import read_hia_store_file_capture_callers as reader
from tools.run_hia_unittest_gate import load_declared_suite

ROOT = Path(__file__).resolve().parents[1]


class AdditiveCallerSourceAdmissionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.original = json.loads((ROOT / emission.FIXTURE_NAME).read_bytes())
        evidence = []
        emission.admit_original_sources(ROOT, cls.original, terminal_evidence=evidence)
        if len(evidence) != 1:
            raise AssertionError('complete source admission did not produce one receipt')
        cls.proof = evidence[0]
        cls.inventory = history.complete_current_inventory(
            cls.original['ordinary_modules'], cls.original['ordinary_ordered_ids'], cls.proof)

    def assert_inventory(self, modules, original_ids, proof, expected):
        inventory = history.complete_current_inventory(modules, original_ids, proof)
        suite, actual = load_declared_suite(modules)
        self.assertEqual(suite.countTestCases(), expected)
        self.assertEqual(list(actual), inventory['complete_ordered_ids'])
        self.assertEqual([item for item in actual if item in original_ids], original_ids)
        self.assertEqual(len(inventory['additional_ordered_ids']), expected - len(original_ids))
        return inventory

    def copied_sources(self):
        temporary = tempfile.TemporaryDirectory(prefix='hia-current-caller-controls-')
        self.addCleanup(temporary.cleanup)
        root = Path(temporary.name)
        for name in self.proof['captured_files']:
            target = root / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes((ROOT / name).read_bytes())
        return root

    def test_complete_ordinary_and_separate_loaders_keep_every_original_method(self):
        self.assert_inventory(self.original['ordinary_modules'],
                              self.original['ordinary_ordered_ids'], self.proof, 121)
        separate = self.original['separate_scope_modules']
        old_ids = [item for module in separate
                   for item in self.original['callers'][module]['recorded_ids']]
        self.assertEqual(len(old_ids), 128)
        self.assert_inventory(separate, old_ids, self.proof, 130)

    def test_native_build_and_store_authorities_keep_their_complete_callers(self):
        from tools import qualify_hia_native_build_admission_callers as build
        from tools import qualify_hia_store_artifact_profile_callers as store
        original = json.loads((ROOT / build.FIXTURE_NAME).read_bytes())
        records = {record['path']: record['sha256'] for record in original['modules'].values()}
        proof = []
        build.admit_original_sources(ROOT, records, terminal_evidence=proof)
        self.assertEqual(len(records), 17)
        self.assertEqual(len(proof), 1)
        self.assert_inventory(original['ordinary_modules'], original['ordinary_ordered_ids'],
                              proof[0], 121)
        original, modules, ids = store.original_inventory()
        proof = []
        store.admit_original_sources(ROOT, original, terminal_evidence=proof)
        self.assertEqual(len(ids), 130)
        self.assertEqual(len(proof), 1)
        self.assert_inventory(modules, ids, proof[0], 139)

    def test_lease_direct_scope_includes_only_its_seven_current_additions(self):
        raw = (ROOT / 'tests/fixtures/hia_service_lease_original_r3/callers.json').read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),
                         '3e25dead1b040619826962762a40585dd956d280d2d19c9f0d4b6f2ee797df61')
        original = json.loads(raw)
        self.assertEqual(len(original['direct_ordered_ids']), 76)
        inventory = self.assert_inventory(original['direct_modules'],
            original['direct_ordered_ids'], self.proof, 83)
        self.assertTrue(all('.AgentRunnerDeadlineTests.' in name
                            for name in inventory['additional_ordered_ids']))

    def test_discovery_and_verification_keep_all_scopes_and_original_budgets(self):
        from tools import qualify_hia_service_discovery_callers as discovery
        from tools import qualify_hia_service_verification_callers as verification
        from tools.hia_selfhost_contract import file_digests
        captured = file_digests()
        for producer, scopes in ((discovery, ('ordinary', 'journal', 'context')),
                                 (verification, ('ordinary', 'journal'))):
            for name in scopes:
                with self.subTest(producer=producer.__name__, scope=name):
                    original, proof = producer.admit_original_scope(ROOT, name)
                    self.assertEqual(original['outer_seconds'], 1800)
                    self.assert_inventory(original['modules'], original['ordered_ids'], proof,
                                          {'ordinary': 121, 'journal': 21, 'context': 15}[name])
                    producer.bind_scope_admission_to_source_capture(proof, captured)
                    for path, relation in proof.get('additive_caller_source_admission', {}).items():
                        self.assertEqual(proof['captured_files'][path],
                                         relation['physical_current'])
                        prior = proof['reviewed_scope_predecessors'][path]
                        self.assertEqual(prior['physical'], relation['physical_current'])
                        self.assertFalse(prior['prior_projection_is_physical_source'])

    def test_each_physical_capture_is_in_the_complete_hosted_source_inventory(self):
        from tools.hia_selfhost_contract import file_digests
        captured = file_digests()
        history.bind_source_capture(self.proof, captured)
        for name in (admission.BASE, admission.SELF, history.SELF,
                     'tests/fixtures/evaluation_typed_store_successor.json'):
            self.assertIn(name, self.proof['captured_files'])
            changed = dict(captured)
            changed.pop(name)
            with self.subTest(path=name), self.assertRaises(ValueError):
                history.bind_source_capture(self.proof, changed)

    def test_missing_forged_or_duplicate_additive_inventory_is_rejected(self):
        for fault in ('missing-relation', 'extra-relation', 'missing-capture',
                      'false-physical', 'extra-method', 'duplicate-method'):
            proof = deepcopy(self.proof)
            name = next(iter(history.SOURCES))
            relation = proof['additive_caller_source_admission'][name]
            if fault == 'missing-relation':
                del proof['additive_caller_source_admission'][name]
            elif fault == 'extra-relation':
                proof['additive_caller_source_admission']['tests/unreviewed.py'] = relation
            elif fault == 'missing-capture':
                del proof['captured_files'][name]
            elif fault == 'false-physical':
                relation['physical_current']['sha256'] = '0' * 64
            elif fault == 'extra-method':
                relation['additional_method_ids'].append('tests.unreviewed.Class.test_unreviewed')
            else:
                relation['additional_method_ids'].append(relation['additional_method_ids'][0])
            with self.subTest(fault=fault), self.assertRaises(ValueError):
                history.complete_current_inventory(self.original['ordinary_modules'],
                    self.original['ordinary_ordered_ids'], proof)
        for ids in (self.original['ordinary_ordered_ids'][::-1],
                    self.original['ordinary_ordered_ids'] + self.original['ordinary_ordered_ids'][:1]):
            with self.assertRaises(ValueError):
                history.complete_current_inventory(self.original['ordinary_modules'], ids, self.proof)

    def test_unknown_complete_caller_or_reader_bytes_cannot_gain_admission(self):
        root = self.copied_sources()
        for name in (*history.SOURCES, admission.BASE, admission.SELF, history.SELF):
            target = root / name
            original = target.read_bytes()
            try:
                target.write_bytes(original + b'\n# unreviewed source change\n')
                with self.subTest(path=name), self.assertRaises(ValueError):
                    emission.admit_original_sources(root, self.original, terminal_evidence=[])
            finally:
                target.write_bytes(original)

    def test_current_additions_cannot_hide_changed_original_source_or_authority(self):
        root = self.copied_sources()
        for name in ('tests/test_hia_agent_buffer_lifecycle.py', emission.FIXTURE_NAME):
            target = root / name
            original = target.read_bytes()
            try:
                target.write_bytes(original + b'\n')
                with self.subTest(path=name), self.assertRaises(ValueError):
                    emission.admit_original_sources(root, self.original, terminal_evidence=[])
            finally:
                target.write_bytes(original)

    def test_each_additive_physical_source_and_inverse_is_reread_at_terminal(self):
        for name, declaration in history.SOURCES.items():
            with self.subTest(source=name):
                root = self.copied_sources()
                raw = (root / name).read_bytes()
                prior, prior_take, state = history.additive_predecessor(root, name, raw)
                self.assertIsNotNone(state)
                self.assertNotEqual(prior, raw)
                self.assertEqual(prior_take(root / name), prior)
                self.assertEqual((root / name).read_bytes(), raw)
                for changed_name in (name, history.SELF, declaration['helper']):
                    target = root / changed_name
                    original = target.read_bytes()
                    try:
                        target.write_bytes(original + b'\n')
                        with self.subTest(changed=changed_name), self.assertRaises(ValueError):
                            history.verify_unchanged(state)
                    finally:
                        target.write_bytes(original)
                history.verify_unchanged(state)

    def independent_sources(self):
        original_import = builtins.__import__
        def independent(name, globals=None, locals=None, fromlist=(), level=0):
            names = [name] + [name + '.' + item for item in (fromlist or ())]
            if any(item == 'tests.hia_caller_terminal_admission'
                   or item == 'tools.hia_additive_caller_source_admission'
                   or item.startswith('tools.qualify_hia_') for item in names):
                raise AssertionError('independent reader imported a caller producer')
            return original_import(name, globals, locals, fromlist, level)
        captures, proof = reader.Captures(), []
        with patch.object(builtins, '__import__', independent):
            original, ids, sources, adjustments = reader.original_callers(
                ROOT, captures, terminal_evidence=proof)
        self.assertEqual(len(proof), 1)
        return captures, original, ids, sources, adjustments, proof[0]

    def test_independent_reader_admits_complete_current_source_and_hosted_inventory(self):
        captures, original, old_ids, sources, _, proof = self.independent_sources()
        self.assertEqual(len(old_ids), 112)
        self.assertEqual(len(sources), 17)
        report = {'current_caller_inventory': self.inventory}
        self.assertEqual(reader.current_caller_inventory(original, old_ids, proof, report),
                         self.inventory['complete_ordered_ids'])
        from tools.hia_selfhost_contract import file_digests
        from tools.build_hia_store_file_capture import INPUTS
        expected = file_digests()
        names = {*INPUTS, *sources, *self.proof['captured_files'], reader.FIXTURE,
                 reader.QUALIFIER, 'tools/qualify_hia_emission_callers.py'}
        expected.update({name: sha256((ROOT / name).read_bytes()).hexdigest() for name in names})
        self.assertEqual(reader.hosted_source_map(ROOT, captures, original), expected)
        captures.unchanged()

    def test_independent_reader_rejects_resigned_missing_extra_and_reordered_methods(self):
        _, original, old_ids, _, _, proof = self.independent_sources()
        for fault in ('original-only', 'missing-original', 'missing-addition', 'extra',
                      'duplicate', 'reorder', 'filtered', 'missing-inventory'):
            inventory = deepcopy(self.inventory)
            ids = inventory['complete_ordered_ids']
            if fault == 'original-only':
                inventory['complete_ordered_ids'] = list(old_ids)
                inventory['additional_ordered_ids'] = []
            elif fault == 'missing-original':
                ids.remove(old_ids[0])
            elif fault == 'missing-addition':
                ids.remove(inventory['additional_ordered_ids'].pop())
            elif fault == 'extra':
                extra = 'tests.test_hia_agent_native_tools.AgentRunnerDeadlineTests.test_unreviewed'
                ids.append(extra)
                inventory['additional_ordered_ids'].append(extra)
            elif fault == 'duplicate':
                ids.append(ids[0])
            elif fault == 'reorder':
                ids[0], ids[1] = ids[1], ids[0]
            elif fault == 'filtered':
                inventory['all_current_methods_unfiltered'] = False
            report = {} if fault == 'missing-inventory' else {'current_caller_inventory': inventory}
            with self.subTest(fault=fault), self.assertRaises(ValueError):
                reader.current_caller_inventory(original, old_ids, proof, report)
        omitted = deepcopy(proof)
        omitted['additive_caller_source_admission'].clear()
        with self.assertRaises(ValueError):
            reader.current_caller_inventory(original, old_ids, omitted,
                                            {'current_caller_inventory': self.inventory})

    def test_raw_log_parser_requires_every_current_method_and_exact_terminal_count(self):
        suite, ids = load_declared_suite(self.original['ordinary_modules'])
        def flatten(selected):
            for child in selected:
                if isinstance(child, unittest.TestSuite):
                    yield from flatten(child)
                else:
                    yield child
        # These are synthetic parser inputs, never evidence that tests executed.
        result = unittest.TextTestResult(None, True, 2)
        lines = [result.getDescription(test) + ' ... ok\n' for test in flatten(suite)]
        tail = '\n' + '-' * 70 + '\nRan 121 tests in 0.001s\n\nOK\n'
        raw = (''.join(lines) + tail).encode()
        temporary = tempfile.TemporaryDirectory(prefix='hia-synthetic-caller-log-')
        self.addCleanup(temporary.cleanup)
        path = Path(temporary.name) / 'synthetic-parser-input.log'
        path.write_bytes(raw)
        self.assertEqual(reader.raw_method_log(ROOT, reader.Captures(), path, list(ids)),
                         reader.pin(raw))
        for changed in ((''.join(lines[1:]) + tail).encode(),
                        (lines[0] + ''.join(lines) + tail).encode(),
                        raw.replace(b'Ran 121 tests', b'Ran 112 tests'),
                        raw.replace(b' ... ok\n', b' ... skipped\n', 1)):
            path.write_bytes(changed)
            with self.assertRaises(ValueError):
                reader.raw_method_log(ROOT, reader.Captures(), path, list(ids))


if __name__ == '__main__':
    unittest.main()
