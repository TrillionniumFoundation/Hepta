"""Complete retained CLI inputs, original inventories and physical refusals."""
from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
import tempfile
import unittest

from tools import hia_cli_custody_source_gate as gate

ROOT = Path(__file__).resolve().parents[1]


class CliCustodySourceGateTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.held = gate.RetainedSources()

    @classmethod
    def tearDownClass(cls):
        cls.held.verify()

    def test_all_21_original_ids_keep_complete_identical_test_files(self):
        actual = {name: (ROOT / name).read_bytes() for name in gate.TEST_FILES}
        self.assertEqual(gate.test_ids(actual), self.held.profile['original_ids'])
        self.assertEqual(len(gate.test_ids(actual)), 21)
        for name, raw in actual.items():
            self.assertEqual(self.held.retained(name), raw)
            self.assertEqual(gate.pin(raw), gate.TEST_FILES[name])

    def test_whole_git_trees_and_qualification_are_separate(self):
        report = self.held.report()
        self.assertEqual(report['historical_source']['head'], gate.HISTORICAL_HEAD)
        self.assertNotEqual(report['current_source_base']['head'], gate.HISTORICAL_HEAD)
        self.assertEqual(report['original_test_input_mode'], 'COMPLETE_UNMODIFIED_PHYSICAL_MODULES')
        self.assertFalse(report['original_tests_executed_without_ast_selection'])
        self.assertTrue(all(value is False for value in report['qualification'].values()))
        self.assertEqual(gate.lineage.checked_git_index(self.held.history['historical_git']),
                         self.held.historical)
        self.assertEqual(gate.lineage.checked_git_index(self.held.history['source_base_git']),
                         self.held.base)

    def test_both_complete_source_endpoints_replay_for_old_readers_and_native_inputs(self):
        names = ('hepta/cli.py', 'hepta/hia_cli_native.py', 'MANIFEST.in',
                 'tools/hia_cli_assembly_source_history.py',
                 'tests/hia_current_caller_input_profile.py',
                 'docs/HIA_SELFHOST_CORE_SUPPORT.json')
        for name in names:
            with self.subTest(path=name):
                actual = (ROOT / name).read_bytes()
                old = self.held.retained(name)
                self.assertNotEqual(old, actual)
                row = self.held.history['relations'][name]
                self.assertEqual(gate.splices.project(actual, row, reverse=True), old)
                self.assertEqual(gate.splices.project(old, row, reverse=False), actual)
                self.assertEqual(gate.lineage.git_hash('blob', old), self.held.historical[name]['blob'])
                with self.assertRaises(ValueError):
                    gate.splices.project(actual + b'\n', row, reverse=True)
        old = self.held.retained('tools/hia_cli_assembly_source_history.py')
        self.assertIn(b"'bytes': 18503", old)
        self.assertNotIn(b'original_public_caller_source', old)
        self.assertIn(b'original_public_caller_source',
                      (ROOT / 'tools/hia_cli_assembly_source_history.py').read_bytes())

    def test_original_inventory_cannot_be_subsetted_or_modified(self):
        actual = {name: (ROOT / name).read_bytes() for name in gate.TEST_FILES}
        with self.assertRaises(ValueError):
            gate.test_ids({next(iter(actual)): next(iter(actual.values()))})
        for name in actual:
            changed = dict(actual)
            changed[name] += b'\n'
            with self.subTest(path=name), self.assertRaises(ValueError):
                gate.test_ids(changed)

    def test_changed_git_objects_relations_or_qualification_are_refused(self):
        for domain in ('historical_git', 'source_base_git'):
            changed = deepcopy(self.held.history[domain])
            changed['entries']['hepta/cli.py']['blob'] = '0' * 40
            with self.subTest(domain=domain), self.assertRaises(ValueError):
                gate.lineage.checked_git_index(changed)
        self.held.profile['qualification']['whole_native_delivery_qualified'] = True
        try:
            with self.assertRaises(ValueError):
                self.held.verify()
        finally:
            self.held.profile['qualification']['whole_native_delivery_qualified'] = False
        row = self.held.history['relations']['hepta/cli.py']
        saved = row['before']['sha256']
        row['before']['sha256'] = '0' * 64
        try:
            with self.assertRaises(ValueError):
                self.held.verify()
        finally:
            row['before']['sha256'] = saved
        self.held.verify()

    def test_archive_and_profile_have_complete_immutable_byte_bindings(self):
        profile = (ROOT / gate.PROFILE).read_bytes()
        self.assertEqual(gate.pin(profile), gate.PROFILE_PIN)
        self.assertEqual(gate.canonical(json.loads(profile)), profile)
        packed = (ROOT / gate.HISTORY).read_bytes()
        expected = self.held.profile['history']
        self.assertEqual(gate.pin(packed), expected['compressed'])
        raw = gate.package._inflate(packed, expected['raw'])
        self.assertEqual(sha256(raw).hexdigest(), expected['raw']['sha256'])
        for bad in (packed[:-1], packed + b'x'):
            with self.assertRaises(ValueError):
                gate.package._inflate(bad, expected['raw'])


class CliCustodyPhysicalCaptureTests(unittest.TestCase):
    def test_missing_partial_and_callback_substitution_are_refused(self):
        with tempfile.TemporaryDirectory(prefix='hia-cli-custody-capture-') as temporary:
            root = Path(temporary)
            path = root / 'source.py'
            path.write_bytes(b'complete source\n')
            path.chmod(0o644)
            with self.assertRaises(OSError):
                gate.Capture(root).read('missing.py')
            with self.assertRaises(ValueError):
                gate.Capture(root, take=lambda p: p.read_bytes()[:-1]).read('source.py')
            captured = gate.Capture(root)
            self.assertEqual(captured.read('source.py'), path.read_bytes())
            path.write_bytes(b'changed source\n')
            with self.assertRaises(ValueError):
                captured.verify()

    def test_original_bytes_with_new_inode_modes_or_links_are_refused(self):
        for kind in ('replacement', 'mode', 'hardlink', 'symlink'):
            with self.subTest(kind=kind), tempfile.TemporaryDirectory(prefix='hia-cli-custody-inode-') as temporary:
                root = Path(temporary)
                path = root / 'source.py'
                path.write_bytes(b'complete source\n')
                path.chmod(0o644)
                captured = gate.Capture(root)
                captured.read('source.py')
                sibling = root / 'other.py'
                if kind == 'mode':
                    path.chmod(0o755)
                elif kind == 'hardlink':
                    os.link(path, sibling)
                else:
                    sibling.write_bytes(path.read_bytes())
                    sibling.chmod(0o644)
                    if kind == 'replacement':
                        sibling.replace(path)
                    else:
                        path.unlink()
                        path.symlink_to(sibling.name)
                with self.assertRaises((OSError, ValueError)):
                    captured.verify()

    def test_initial_aliases_and_late_callback_changes_are_refused(self):
        for kind in ('hardlink', 'symlink', 'callback'):
            with self.subTest(kind=kind), tempfile.TemporaryDirectory(prefix='hia-cli-custody-initial-') as temporary:
                root = Path(temporary)
                path, other = root / 'source.py', root / 'other.py'
                path.write_bytes(b'complete source\n')
                path.chmod(0o644)
                if kind == 'hardlink':
                    os.link(path, other)
                elif kind == 'symlink':
                    path.rename(other)
                    path.symlink_to(other.name)
                if kind != 'callback':
                    with self.assertRaises((OSError, ValueError)):
                        gate.Capture(root).read('source.py')
                else:
                    calls = []
                    def take(p):
                        calls.append(p)
                        return p.read_bytes() + (b'x' if len(calls) > 1 else b'')
                    captured = gate.Capture(root, take=take)
                    captured.read('source.py')
                    with self.assertRaises(ValueError):
                        captured.verify()


if __name__ == '__main__':
    unittest.main()
