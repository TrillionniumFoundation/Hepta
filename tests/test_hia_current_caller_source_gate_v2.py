"""Refusal controls for the explicit current and retained caller source domains."""
from copy import deepcopy
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from tools import hia_current_caller_source_gate_v2 as gate

ROOT = Path(__file__).resolve().parents[1]


class CurrentCallerSourceAuthorTests(unittest.TestCase):
    def test_author_requires_committed_support_bytes_modes_and_membership(self):
        from tools import generate_hia_current_caller_source_gate_v2 as author
        name, raw = 'support.py', b'# complete committed support\n'
        index = {name: {'kind': 'blob', 'mode': '100644',
                        'blob': gate.lineage.git_hash('blob', raw)}}
        for fault in (None, 'bytes', 'mode', 'membership'):
            with self.subTest(fault=fault), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                path = root / name
                path.write_bytes(raw + (b'\n' if fault == 'bytes' else b''))
                path.chmod(0o755 if fault == 'mode' else 0o644)
                capture = gate.package.Capture(root)
                selected = {} if fault == 'membership' else index
                if fault is None:
                    self.assertEqual(author.committed_input(capture, selected, name), raw)
                    capture.verify()
                else:
                    with self.assertRaisesRegex(ValueError, 'selected Git base'):
                        author.committed_input(capture, selected, name)

    def test_author_reader_template_allows_only_the_declared_profile_binding(self):
        from tools import generate_hia_current_caller_source_gate_v2 as author
        name = 'reader.py'
        original = b"PROFILE_PIN = None\nSCHEMA = 'complete-reader'\n"
        selected = {name: {'kind': 'blob', 'mode': '100644',
                           'blob': gate.lineage.git_hash('blob', original)}}
        sealed = original.replace(b'PROFILE_PIN = None', b"PROFILE_PIN = {'bytes': 1}")
        for fault in (None, 'body', 'mode'):
            with self.subTest(fault=fault), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                raw = sealed + (b'UNCOMMITTED = True\n' if fault == 'body' else b'')
                (root / name).write_bytes(raw)
                (root / name).chmod(0o755 if fault == 'mode' else 0o644)
                capture = gate.package.Capture(root)
                with patch.object(author.author, 'blob', return_value=original):
                    if fault is None:
                        self.assertEqual(author.committed_input(capture, selected, name,
                            template=gate.reader_template), sealed)
                        capture.verify()
                    else:
                        with self.assertRaisesRegex(ValueError, 'selected Git base'):
                            author.committed_input(capture, selected, name,
                                                   template=gate.reader_template)


class CurrentCallerSourceGateTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sources = gate.RetainedSources()

    @classmethod
    def tearDownClass(cls):
        cls.sources.verify()

    def test_every_original_id_has_one_domain_and_every_retained_body_is_exact(self):
        source = self.sources
        selected = gate.partition(source.original['test_ids'])
        self.assertEqual(selected, source.profile['partitions'])
        self.assertEqual(len(selected['retained']), 117)
        self.assertEqual(len(selected['current']), 66)
        for identity, expected in source.profile['unchanged_methods'].items():
            name = identity.rsplit('.', 2)[0].replace('.', '/') + '.py'
            actual = gate.method_source((ROOT / name).read_bytes(), identity)
            retained = gate.method_source(source.sources[name][0], identity)
            self.assertEqual(actual, retained)
            self.assertEqual(gate.pin(actual), expected)
        self.assertFalse(any(source.report()['qualification'].values()))
        packaged = gate.package.manifest_names(source.sources['MANIFEST.in'][0])
        declared = gate.lineage.literal_inventory(
            source.sources['tools/hia_selfhost_contract.py'][0], 'SOURCE_FILES')
        self.assertLessEqual(set(packaged) | set(declared), set(source.sources))

    def test_missing_duplicate_and_unknown_original_methods_are_refused(self):
        ids = self.sources.original['test_ids']
        for changed in (ids[:-1], ids + ids[:1],
                        ids[:-1] + ['tests.unreviewed.Class.test_unreviewed']):
            with self.subTest(ids=len(changed)), self.assertRaises(ValueError):
                gate.partition(changed)

    def test_complete_source_inverse_refuses_changed_endpoints_and_partial_relations(self):
        name = 'hepta/hia_agent_service.py'
        row = self.sources.history['relations'][name]
        raw = (ROOT / name).read_bytes()
        self.assertEqual(gate.project_source(name, raw, row), self.sources.sources[name][0])
        for changed in (raw + b'\n', raw[:-1], raw[:-1] + bytes([raw[-1] ^ 1])):
            with self.subTest(bytes=len(changed)), self.assertRaises(ValueError):
                gate.project_source(name, changed, row)
        for fault in ('path', 'previous-pin', 'missing-edit'):
            changed = deepcopy(row)
            if fault == 'path':
                changed['path'] = 'hepta/unreviewed.py'
            elif fault == 'previous-pin':
                changed['before']['sha256'] = '0' * 64
            else:
                changed['edits'] = changed['edits'][1:]
            with self.subTest(fault=fault), self.assertRaises(ValueError):
                gate.project_source(name, raw, changed)

    def test_physical_custody_refuses_late_bytes_modes_and_equal_byte_inode_changes(self):
        for fault in ('bytes', 'mode', 'inode'):
            with self.subTest(fault=fault), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                path = root / 'source.py'
                path.write_bytes(b'# complete physical source\n')
                path.chmod(0o644)
                captured = gate.package.Capture(root)
                captured.take('source.py')
                if fault == 'bytes':
                    path.write_bytes(path.read_bytes() + b'\n')
                elif fault == 'mode':
                    path.chmod(0o755)
                else:
                    replacement = root / 'replacement.py'
                    replacement.write_bytes(path.read_bytes())
                    replacement.chmod(0o644)
                    os.replace(replacement, path)
                with self.assertRaises(ValueError):
                    captured.verify()

    def test_retained_mutable_sources_and_qualification_cannot_be_relabelled(self):
        source = self.sources
        before = source.sources
        source.sources = dict(source.sources)
        try:
            with self.assertRaises(ValueError):
                source.verify()
        finally:
            source.sources = before
        files = dict(source.capture.files)
        source.capture.files.clear()
        try:
            with self.assertRaises(ValueError):
                source.verify()
        finally:
            source.capture.files.update(files)
        value = source.profile['qualification']['native_execution_qualified']
        source.profile['qualification']['native_execution_qualified'] = True
        try:
            with self.assertRaises(ValueError):
                source.verify()
        finally:
            source.profile['qualification']['native_execution_qualified'] = value
        source.verify()

    def test_incomplete_skipped_and_out_of_order_receipts_cannot_pass(self):
        ids = self.sources.profile['partitions']['current']
        complete = {'planned_ids': list(ids), 'executed_ids': list(ids),
                    'planned': len(ids), 'executed': len(ids), 'errors': [], 'failures': [],
                    'skipped': [], 'expected_failures': 0, 'unexpected_successes': 0}
        self.assertTrue(gate.result_passed(complete))
        for fault in ('missing', 'reorder', 'skip', 'expected-failure', 'class-setup'):
            record = deepcopy(complete)
            if fault == 'missing':
                record['executed_ids'].pop()
            elif fault == 'reorder':
                record['executed_ids'].reverse()
            elif fault == 'skip':
                record['skipped'].append([ids[0], 'unavailable'])
            elif fault == 'expected-failure':
                record['expected_failures'] = 1
            else:
                record['executed'] -= 1
                record['errors'].append(['setUpClass', 'unavailable'])
            with self.subTest(fault=fault):
                self.assertFalse(gate.result_passed(record))

    def test_loaded_inverse_reader_cannot_substitute_an_unreviewed_callable(self):
        with patch.object(gate.splices, 'project', return_value=b'forged comparison'):
            with self.assertRaises(ValueError):
                self.sources.verify()
        self.sources.verify()


if __name__ == '__main__':
    unittest.main()
