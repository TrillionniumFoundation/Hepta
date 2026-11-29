"""Physical-source custody controls for the complete 61-method transaction gate."""
from collections import Counter
from contextlib import ExitStack
from hashlib import sha256
import json
import stat
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from tools import qualify_hia_store_transaction as subject
from tools import hia_cold_caller_sources as cold
from tools import hia_native_cold_caller_history as native_history
from tools import hia_caller_view_source_history as caller_history
from tests import hia_slot_cold_selection_history as slot
from tests import hia_installed_distribution_history as installed
from tests import hia_component_authoring_history as component
from tests import hia_journal_installed_preparation as journal

ROOT = Path(subject.__file__).resolve().parents[1]


def pin(raw):
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}


class StoreTransactionSourceCustodyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.inventory, cls.proof = subject.admit_separate_inventory(
            root=ROOT, with_source_admission=True)
        cls.data = {name: (ROOT / name).read_bytes()
                    for name in cls.proof['captured_files']}
        cls.modes = {name: stat.S_IMODE((ROOT / name).stat().st_mode) for name in cls.data}
        cls.records = {row['path']: row for row in cls.inventory['modules']}
        cls.original = {subject.FIXTURE: cls.data[subject.FIXTURE]}
        _, outer = caller_history.prepare(ROOT, {journal.PATH: cls.data[journal.PATH]})
        view = outer['prior_take']
        sources = {name: view(ROOT / name) for name in cls.records}
        projected, history = native_history.prepare(ROOT, sources, take=view)
        for name, record in cls.records.items():
            if name in slot.EXPECTED:
                prior, _ = slot.reviewed(name, cls.data[name], root=ROOT)
            else:
                prior = installed.predecessor(name, projected[name], root=ROOT, take=history['prior_take'])
            if name == journal.PATH:
                prior = journal.restore_source(
                    prior, json.loads(cls.data[journal.FIXTURE]))
            expected = {key: record[key] for key in ('bytes', 'sha256')}
            if pin(prior) != expected:
                raise ValueError('the complete original caller was not reconstructed')
            cls.original[name] = prior
        native_history.verify_unchanged(history)
        caller_history.verify_unchanged(outer)

    def stage(self, files=None):
        directory = tempfile.TemporaryDirectory(prefix='hia-store-transaction-custody-')
        self.addCleanup(directory.cleanup)
        root = Path(directory.name)
        for name, raw in (self.data if files is None else files).items():
            path = root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw)
            path.chmod(self.modes[name])
        return root

    def admit(self, root):
        return subject.admit_separate_inventory(root=root, with_source_admission=True)

    def assert_original_inventory(self, value, proof):
        self.assertEqual(value, self.inventory)
        self.assertEqual(proof['original_ordered_ids'], self.inventory['ordered_ids'])
        self.assertEqual(len(proof['original_ordered_ids']), 61)
        self.assertEqual(proof['original_count'], 61)
        self.assertEqual(proof['original_module_counts'], [21, 25, 15])
        self.assertEqual(proof['original_outer_seconds'], 1800)
        self.assertEqual(proof['production_source_exceptions'], [])
        self.assertFalse(proof['whole_native'])
        self.assertTrue(proof['terminal_reread_identical'])

    def test_complete_physical_capture_is_independent_of_ambient_source_roots(self):
        root = self.stage()
        foreign = root / 'absent-ambient-root'
        original_read = Path.read_bytes
        loaded_helpers = {native_history.HISTORY_SOURCE, journal.HELPER,
            'tools/hia_caller_view_source_history.py',
            'tools/hia_journal_caller_source_history.py',
            'tools/hia_frozen_component_sources.py',
            'tests/hia_installed_distribution_history.py',
            'tests/hia_component_authoring_history.py',
            'tests/hia_slot_cold_selection_history.py'}

        def read(path):
            path = Path(path)
            if path.is_relative_to(ROOT):
                relative = path.relative_to(ROOT).as_posix()
                if relative not in loaded_helpers:
                    raise AssertionError('foreign source root was read: ' + relative)
            return original_read(path)

        with ExitStack() as scope:
            for module in (subject, installed, component):
                scope.enter_context(patch.object(module, 'ROOT', foreign))
            scope.enter_context(patch.object(Path, 'read_bytes', read))
            value, proof = self.admit(root)
        self.assert_original_inventory(value, proof)
        self.assertEqual(proof, self.proof)
        self.assertEqual(set(proof['reviewed_native_cold_caller_sources']),
                         set(self.records) - {'tests/test_hia_slot_ledger_native.py'})
        self.assertEqual(set(proof['reviewed_slot_cold_selection_sources']),
                         {'tests/test_hia_slot_ledger_native.py'})
        self.assertEqual(proof['captured_files'],
                         {name: pin(raw) for name, raw in self.data.items()})

    def test_exact_original_callers_need_no_migration_authority(self):
        root = self.stage(self.original)
        foreign = root / 'absent-ambient-root'
        with ExitStack() as scope:
            for module in (subject, installed, component):
                scope.enter_context(patch.object(module, 'ROOT', foreign))
            value, proof = self.admit(root)
        self.assert_original_inventory(value, proof)
        self.assertEqual(proof['captured_files'],
                         {name: pin(raw) for name, raw in self.original.items()})
        self.assertEqual(proof['reviewed_native_cold_caller_sources'], {})
        self.assertEqual(proof['installed_distribution_predecessors'], {})
        self.assertEqual(proof['reviewed_journal_installed_preparation_source_adjustments'], {})

    def test_current_callers_reject_missing_each_and_combined_migration_authorities(self):
        authority_names = sorted(set(self.data) - set(self.records) - {subject.FIXTURE})
        missing_sets = [(name,) for name in authority_names]
        missing_sets.extend(((cold.FIXTURE, cold.PREVIOUS_FIXTURE),
                             (installed.FIXTURE, component.FIXTURE),
                             tuple(authority_names)))
        for missing in missing_sets:
            with self.subTest(missing=missing):
                root = self.stage({name: raw for name, raw in self.data.items()
                                   if name not in missing})
                with self.assertRaises((ValueError, FileNotFoundError)):
                    self.admit(root)

    def test_every_consumed_physical_source_and_authority_rejects_byte_mutation(self):
        root = self.stage()
        for name, raw in self.data.items():
            with self.subTest(path=name):
                path = root / name
                path.write_bytes(raw + b'\n# unreviewed physical mutation\n')
                try:
                    with self.assertRaises((ValueError, FileNotFoundError)):
                        self.admit(root)
                finally:
                    path.write_bytes(raw)

    def test_every_physical_capture_has_an_effective_terminal_reread(self):
        root = self.stage()
        original_read = Path.read_bytes
        baseline = Counter()

        def measured(path):
            raw = original_read(path)
            path = Path(path)
            if path.is_relative_to(root):
                baseline[path.relative_to(root).as_posix()] += 1
            return raw

        with patch.object(Path, 'read_bytes', measured):
            self.admit(root)
        self.assertEqual(set(baseline), set(self.data))
        self.assertTrue(all(count >= 2 for count in baseline.values()))
        for name in sorted(self.data):
            with self.subTest(path=name):
                calls = Counter()

                def drift(path):
                    raw = original_read(path)
                    path = Path(path)
                    if path.is_relative_to(root):
                        relative = path.relative_to(root).as_posix()
                        calls[relative] += 1
                        if relative == name and calls[relative] == baseline[name]:
                            return raw + b'\n# terminal-only physical drift\n'
                    return raw

                with patch.object(Path, 'read_bytes', drift):
                    with self.assertRaisesRegex(
                            ValueError, 'transaction caller captured source changed'):
                        self.admit(root)
                self.assertEqual(calls[name], baseline[name])

    def test_physical_source_map_binding_requires_every_captured_dependency(self):
        digests = {name: value['sha256']
                   for name, value in self.proof['captured_files'].items()}
        subject._bind_source_admission(self.proof, digests)
        for name in sorted(digests):
            with self.subTest(path=name):
                missing = dict(digests)
                del missing[name]
                with self.assertRaises(ValueError):
                    subject._bind_source_admission(self.proof, missing)
                changed = {**digests, name: '0' * 64}
                with self.assertRaises(ValueError):
                    subject._bind_source_admission(self.proof, changed)



class CurrentTransactionSourcePlanTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from tools.run_hia_unittest_gate import load_declared_suite
        cls.inventory, cls.proof = subject.admit_separate_inventory(
            root=ROOT, with_source_admission=True)
        cls.plans = {name: list(load_declared_suite([name])[1])
                     for name in cls.inventory['modules_in_requested_order']}

    def checked(self, mode, selector, planned, proof=None):
        return subject._execution_plan(mode, selector, planned, self.inventory,
                                       self.proof if proof is None else proof)

    def test_real_current_discovery_has_62_ids_and_preserves_every_original_61_id(self):
        all_original, all_current, added = [], [], []
        counts = []
        for name, planned in self.plans.items():
            value = self.checked('current62', name, planned)
            all_original += value['original_ordered_ids']
            all_current += value['execution_ordered_ids']
            added += value['additional_current_ids']
            counts.append(len(planned))
            self.assertFalse(value['original_same_domain_61_qualification_transferred'])
            for identity, position in value['original_id_positions'].items():
                self.assertEqual(planned[position], identity)
        self.assertEqual(counts, [21, 26, 15])
        self.assertEqual(all_original, self.inventory['ordered_ids'])
        self.assertEqual(len(all_original), 61)
        self.assertEqual(len(all_current), 62)
        self.assertEqual(added, list(subject.CURRENT_ADDITIONAL_IDS))
        self.assertEqual([name for name in all_current if name not in added], all_original)

    def test_current62_cannot_be_relabelled_as_the_original61_domain(self):
        name = 'tests.test_hia_execution_budget_native'
        with self.assertRaisesRegex(ValueError, 'frozen static inventory'):
            self.checked('original61', name, self.plans[name])
        original = [identity for identity in self.inventory['ordered_ids']
                    if identity.startswith(name + '.')]
        value = self.checked('original61', name, original)
        self.assertEqual(len(value['execution_ordered_ids']), 25)
        self.assertEqual(value['additional_current_ids'], [])
        with self.assertRaisesRegex(ValueError, 'current62 inventory'):
            self.checked('current62', name, original)

    def test_each_original_and_new_id_must_start_from_the_complete_unchanged_plan(self):
        for name, planned in self.plans.items():
            variants = [planned[::-1], planned + planned[:1]]
            variants += [planned[:index] + planned[index + 1:] for index in range(len(planned))]
            variants += [planned[:index] + [planned[index] + '_unknown'] + planned[index + 1:]
                         for index in range(len(planned))]
            for changed in variants:
                with self.subTest(module=name, count=len(changed)), self.assertRaises(ValueError):
                    self.checked('current62', name, changed)

    def test_unknown_mode_or_mixed_complete_source_group_is_rejected(self):
        name = self.inventory['modules_in_requested_order'][0]
        for mode in ('unknown', '', None, True):
            with self.subTest(mode=mode), self.assertRaises(ValueError):
                self.checked(mode, name, self.plans[name])
        for path in subject.CURRENT_MODULE_SOURCES:
            for operation in ('missing', 'unknown', 'prior'):
                value = json.loads(json.dumps(self.proof))
                if operation == 'missing':
                    del value['captured_files'][path]
                elif operation == 'unknown':
                    value['captured_files'][path]['sha256'] = '0' * 64
                else:
                    row = next(row for row in self.inventory['modules'] if row['path'] == path)
                    value['captured_files'][path] = {key: row[key] for key in ('bytes', 'sha256')}
                with self.subTest(path=path, operation=operation), self.assertRaises(ValueError):
                    self.checked('current62', name, self.plans[name], value)


if __name__ == '__main__':
    unittest.main()
