"""Exact Artifact inventory custody; current behavior controls remain physical."""
from copy import deepcopy
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from tools import hia_artifact_inventory_source_history as subject
from tools import hia_current_source_generation as current
from tools import hia_native_cold_caller_history as cold

ROOT = Path(__file__).resolve().parents[1]


class ArtifactInventorySourceHistoryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        _, history = current.prepare(ROOT, project_reader=True)
        cls.prior, held, _ = subject.prepare(history, subject.REQUIRED)
        for name in subject.REQUIRED:
            history.capture(ROOT / name)
        cold.verify_unchanged(held)
        current.verify_unchanged(history)
        cls.sources = dict(history.captures)

    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix='hia-artifact-inventory-control-')
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name) / 'source'
        self.root.mkdir()
        for name, raw in self.sources.items():
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw)
            path.chmod(0o644)
        self.names = sorted(self.sources)
        self.serial = 0

    def view(self, **options):
        self.serial += 1
        return current.original_source_view(
            self.root, self.root.parent / ('view-' + str(self.serial)), self.names,
            project_artifact_inventory=True, **options)

    def test_complete_fixed_route_inverse_and_independent_full_forward_replay(self):
        raw = self.sources[subject.DIRECT[2]]
        prior = subject.route_predecessor(raw)
        self.assertEqual(subject.pin(prior), {
            'bytes': 14759,
            'sha256': '55b8c074a57a58e66ea561a89f930f0302f877182f9597f67d7db40b1425d765'})
        self.assertEqual(prior.replace(subject.ROUTE_BEFORE, subject.ROUTE_AFTER, 1), raw)
        for changed in (raw + b'\n', raw[:-1], raw[:99] + b'X' + raw[100:], prior, bytearray(raw)):
            with self.subTest(kind=type(changed).__name__, length=len(changed)), self.assertRaises(ValueError):
                subject.route_predecessor(changed)
        for variant in ('offset', 'old-byte', 'new-byte', 'missing', 'old-pin'):
            row = deepcopy(subject.ROUTE_RELATION)
            if variant == 'offset': row['hunks'][0]['new_offset'] += 1
            elif variant == 'old-byte': row['hunks'][0]['old_hex'] += '00'
            elif variant == 'new-byte': row['hunks'][0]['new_hex'] += '00'
            elif variant == 'missing': row['hunks'] = []
            else: row['old_sha256'] = '0' * 64
            with self.subTest(variant=variant), patch.object(subject, 'ROUTE_RELATION', row), self.assertRaises(ValueError):
                subject.route_predecessor(raw)

    def test_exact_four_callers_are_retained_while_all_other_inputs_stay_physical(self):
        with self.view() as (view, record, history):
            for name, raw in self.sources.items():
                self.assertEqual((view / name).read_bytes(), self.prior.get(name, raw), name)
                self.assertEqual(history.captures[name], raw, name)
            self.assertEqual((view / current.SERVICE).read_bytes(), self.sources[current.SERVICE])
            proof = record['artifact_inventory_source_history']
            self.assertEqual(proof['direct_caller_modules'], list(subject.DIRECT))
            self.assertEqual(len(proof['declared_original_test_ids']), 63)
            self.assertFalse(proof['current_product_execution_qualified'])
            self.assertFalse(proof['whole_native_stack_qualified'])
            self.assertFalse(record['terminal_reread_identical'])
        self.assertTrue(record['terminal_reread_identical'])
        self.assertEqual(record['complete_physical_sources'], record['actual_after'])

    def test_mixed_or_unknown_current_group_and_changed_fixed_authority_are_refused(self):
        for name in (*subject.DIRECT, subject.FIXTURE, subject.SELF):
            path = self.root / name
            replacements = [self.sources[name] + b'\n']
            if name in subject.DIRECT[1:3]: replacements.append(self.prior[name])
            for replacement in replacements:
                path.write_bytes(replacement)
                try:
                    with self.subTest(path=name, bytes=len(replacement)), self.assertRaises(ValueError):
                        with self.view(): pass
                finally:
                    path.write_bytes(self.sources[name])
        path = self.root / subject.FIXTURE
        path.unlink()
        with self.assertRaises(FileNotFoundError):
            with self.view(): pass
        path.write_bytes(self.sources[subject.FIXTURE])

    def test_actual_bytes_modes_historical_files_and_source_review_close_at_terminal(self):
        for name in (subject.DIRECT[2], current.SERVICE):
            for kind in ('bytes', 'mode'):
                path = self.root / name
                try:
                    with self.subTest(path=name, kind=kind), self.assertRaises(ValueError):
                        with self.view():
                            if kind == 'bytes': path.write_bytes(self.sources[name] + b'\n')
                            else: path.chmod(0o600)
                finally:
                    path.write_bytes(self.sources[name]); path.chmod(0o644)
        for kind in ('view-bytes', 'view-mode', 'review'):
            with self.subTest(kind=kind), self.assertRaises(ValueError):
                with self.view() as (view, record, _):
                    if kind == 'review':
                        record['artifact_inventory_source_history']['current_product_execution_qualified'] = True
                    elif kind == 'view-bytes':
                        (view / subject.DIRECT[0]).write_bytes(b'foreign')
                    else: (view / subject.DIRECT[0]).chmod(0o600)
        real_verify = current.verify_unchanged
        armed = False
        def after_last_callback(history):
            real_verify(history)
            if armed:
                (self.root / subject.DIRECT[0]).write_bytes(self.sources[subject.DIRECT[0]] + b'\n')
        with patch.object(current, 'verify_unchanged', after_last_callback), self.assertRaises(ValueError):
            with self.view(): armed = True

    def test_explicit_scope_cannot_mix_other_domains_or_omit_required_inventory(self):
        for flag in ('project_registration', 'project_store_sources', 'project_qualifier_caller', 'project_caller_entries'):
            with self.subTest(flag=flag), self.assertRaises(ValueError):
                with self.view(**{flag: True}): pass
        names = self.names
        for changed in (names + [names[0]], [n for n in names if n != subject.FIXTURE]):
            self.names = changed
            with self.assertRaises(ValueError):
                with self.view(): pass
        self.names = names
