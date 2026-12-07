"""Whole-group and late-read controls for the explicit original Delivery Source9."""
from copy import deepcopy
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from tools import hia_current_source_generation as current
from tools import hia_delivery_source9_history as subject

ROOT = Path(__file__).resolve().parents[1]


class DeliverySource9HistoryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        _, history = current.prepare(ROOT, project_reader=True)
        cls.frozen = (ROOT / subject.FIXTURE).read_bytes()
        cls.relation = subject.relation(cls.frozen)
        names = sorted(set(cls.relation['files']) | {subject.SELF, subject.FIXTURE, subject.ENGINE})
        cls.prior, _, _ = subject.prepare(history, names)
        current.verify_unchanged(history)
        cls.sources = dict(history.captures)
        # These original controls exercise the immutable 153-file endpoint.
        # Keep that fixture distinct from the current physical proof caller;
        # the added composition controls exercise the physical successor.
        caller = current.PROOF_CALLER_SOURCE
        expected = {key: cls.relation['files'][caller]['new'][key]
                    for key in ('bytes', 'sha256')}
        if current.pin(cls.sources[caller]) != expected:
            cls.sources[caller], _ = current.proof_caller_source_predecessor(
                history, cls.sources[caller])
        if current.pin(cls.sources[caller]) != expected:
            raise ValueError('original Delivery Source9 fixture has another complete caller')
        current.verify_unchanged(history)
        # This fixture retains the exact old Journal endpoint. Current physical
        # journal custody is covered separately before any history projection.
        journal = current.JOURNAL_SOURCE
        expected_journal = {key: cls.relation['files'][journal]['new'][key]
                            for key in ('bytes', 'sha256')}
        if current.pin(cls.sources[journal]) != expected_journal:
            cls.sources[journal], _ = current.journal_catalog_source_predecessor(cls.sources[journal])
        if current.pin(cls.sources[journal]) != expected_journal:
            raise ValueError('original Delivery Source9 fixture has another complete journal')
        gates, gate_history = current.additive_caller_gate_predecessors(history, cls.relation['files'])
        cls.sources.update(gates)
        deadline, _ = current._retained_deadline_caller_source(history, cls.relation['files'])
        cls.sources.update(deadline)
        current.verify_additive_caller_gate_sources(history, gate_history)
        current.verify_unchanged(history)
        cls.modes = {name: row[1] for name, row in history._initial.items()}

    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix='hia-delivery-source9-control-')
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name) / 'source'
        self.root.mkdir()
        for name, raw in self.sources.items():
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw)
            path.chmod(self.modes[name])
        self.names = sorted(self.sources)
        self.serial = 0

    def view(self, **options):
        self.serial += 1
        return current.original_source_view(
            self.root, self.root.parent / ('view-' + str(self.serial)), self.names,
            project_delivery_source9=True, **options)

    def group(self):
        return ({name: self.sources[name] for name in self.relation['files']},
                {name: self.modes[name] for name in self.relation['files']})

    def test_all_153_whole_sources_replay_both_directions_and_keep_all_original_controls(self):
        sources, modes = self.group()
        prior, value = subject.restore_group(sources, modes, self.frozen)
        self.assertEqual(prior, self.prior)
        self.assertEqual(len(prior), 153)
        self.assertEqual(sum('relation' in row for row in value['files'].values()), 49)
        for name, row in value['files'].items():
            self.assertEqual(subject.blob(prior[name]), row['old']['blob'], name)
            self.assertEqual(subject.blob(sources[name]), row['new']['blob'], name)
            if 'relation' in row:
                self.assertEqual(subject._independent_forward(prior[name], row['relation']), sources[name], name)
        for name in subject.CONTROL_PATHS:
            self.assertEqual(prior[name], sources[name])
        with self.view() as (view, record, history):
            for name, raw in self.sources.items():
                self.assertEqual(history.captures[name], raw, name)
                self.assertEqual((view / name).read_bytes(), self.prior.get(name, raw), name)
            self.assertEqual(len(record['materialized_projection_paths']), 49)
            self.assertFalse(record['delivery_source9_history']['current_product_execution_qualified'])
            self.assertFalse(record['terminal_reread_identical'])
        self.assertTrue(record['terminal_reread_identical'])
        self.assertEqual(record['complete_physical_sources'], record['actual_after'])

    def test_every_changed_or_unchanged_input_rejects_drift_omission_modes_and_mixed_old_bytes(self):
        sources, modes = self.group()
        for name in sources:
            for variant in ('bytes', 'missing', 'mode'):
                changed, changed_modes = dict(sources), dict(modes)
                if variant == 'bytes': changed[name] += b'\n'
                elif variant == 'missing': del changed[name]
                else: changed_modes[name] ^= 0o100
                with self.subTest(path=name, variant=variant), self.assertRaises(ValueError):
                    subject.restore_group(changed, changed_modes, self.frozen)
            if self.prior[name] != sources[name]:
                changed = dict(sources, **{name: self.prior[name]})
                with self.subTest(path=name, variant='old-in-current-group'), self.assertRaises(ValueError):
                    subject.restore_group(changed, modes, self.frozen)
        for changed in (dict(sources, foreign=b'x'), self.prior):
            with self.assertRaises(ValueError):
                subject.restore_group(changed, modes, self.frozen)
        one = next(iter(sources))
        with self.assertRaises(ValueError):
            subject.restore_group(dict(sources, **{one: bytearray(sources[one])}), modes, self.frozen)

    def test_fixed_authority_executing_reader_and_independent_forward_cannot_be_replaced(self):
        sources, modes = self.group()
        for raw in (self.frozen + b'\n', self.frozen[:-1], bytearray(self.frozen)):
            with self.assertRaises(ValueError):
                subject.restore_group(sources, modes, raw)
        with patch.object(subject, '_independent_forward', lambda raw, row: raw), self.assertRaises(ValueError):
            subject.restore_group(sources, modes, self.frozen)
        for name in (subject.SELF, subject.FIXTURE, subject.ENGINE):
            path = self.root / name
            try:
                path.write_bytes(self.sources[name] + b'\n')
                with self.subTest(path=name), self.assertRaises(ValueError):
                    with self.view(): pass
            finally:
                path.write_bytes(self.sources[name])

    def test_complete_physical_and_retained_bytes_modes_reviews_and_late_callback_close(self):
        for name in ('tests/test_hia_agent_native_tools.py', 'hepta/hia_agent_service.py'):
            path = self.root / name
            for kind in ('bytes', 'mode'):
                try:
                    with self.subTest(path=name, kind=kind), self.assertRaises(ValueError):
                        with self.view():
                            if kind == 'bytes': path.write_bytes(self.sources[name] + b'\n')
                            else: path.chmod(0o600)
                finally:
                    path.write_bytes(self.sources[name]); path.chmod(self.modes[name])
        for kind in ('view-bytes', 'view-mode', 'review', 'capture'):
            with self.subTest(kind=kind), self.assertRaises(ValueError):
                with self.view() as (view, record, held):
                    if kind == 'review': record['delivery_source9_history']['complete_source_count'] = 152
                    elif kind == 'capture': held.captures['hepta/hia_agent_service.py'] += b'\n'
                    elif kind == 'view-bytes': (view / subject.CONTROL_PATHS[0]).write_bytes(b'foreign')
                    else: (view / subject.CONTROL_PATHS[0]).chmod(0o600)
        real_verify = current.verify_unchanged
        armed = False
        target = subject.CONTROL_PATHS[0]
        def after_last_callback(held):
            real_verify(held)
            if armed: (self.root / target).write_bytes(self.sources[target] + b'\n')
        with patch.object(current, 'verify_unchanged', after_last_callback), self.assertRaises(ValueError):
            with self.view(): armed = True

    def test_explicit_nine_scope_cannot_mix_other_domains_or_omit_complete_inputs(self):
        for flag in ('project_registration', 'project_store_sources', 'project_qualifier_caller',
                     'project_caller_entries', 'project_artifact_inventory'):
            with self.subTest(flag=flag), self.assertRaises(ValueError):
                with self.view(**{flag: True}): pass
        names = self.names
        for changed in (names + [names[0]], [name for name in names if name != subject.FIXTURE],
                        [name for name in names if name != subject.CONTROL_PATHS[0]]):
            self.names = changed
            with self.assertRaises(ValueError):
                with self.view(): pass
        self.names = names
        with self.assertRaises(ValueError):
            with current.original_source_view(self.root, self.root.parent / 'bad-flag', names,
                                              project_delivery_source9=1): pass


if __name__ == '__main__':
    unittest.main()
