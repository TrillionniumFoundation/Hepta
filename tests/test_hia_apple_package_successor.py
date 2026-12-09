"""Current optional-source custody and all unchanged generation assertions."""
from copy import deepcopy
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from tests import hia_current_caller_input_profile as caller
from tools import hia_apple_package_successor as current
from tools import hia_generation_package_successor as old

ROOT = Path(__file__).resolve().parents[1]


class ApplePackageSuccessorTests(unittest.TestCase):
    @staticmethod
    def read(name):
        return (ROOT / name).read_bytes()

    def test_source_support_scope_keeps_exact_native_authority_and_contract(self):
        selected = current.profile(self.read)
        self.assertEqual(selected['status'], 'source_support_bound')
        self.assertEqual(len(current.PAYLOAD_PINS), 6)
        self.assertEqual(len(current.ADDITIONAL_SUPPORT), 10)
        self.assertEqual(set(selected['source_relations']),
                         {current.MANIFEST, current.SOURCE_INVENTORY, current.CALLER})
        for name, expected in {**current.IMMUTABLE_GENERATION, **current.DEFAULT_INPUTS}.items():
            self.assertEqual(current.pin(self.read(name)), expected, name)
        self.assertEqual(len(json.loads(self.read(current.AUTHORITY))['paths']), 1912)
        self.assertEqual(len(json.loads(self.read(current.COLD_FILES))['files']), 1911)
        self.assertFalse(selected['native_contract_written'])
        self.assertFalse(selected['native_execution_claimed'])
        self.assertFalse(selected['whole_native_delivery_qualified'])

    def test_full_three_file_inverse_and_forward_are_exact(self):
        selected = current.profile(self.read)
        retained = current.retained_generation_reader(self.read, selected=selected)
        for name, row in selected['source_relations'].items():
            before = current.roundtrip(self.read(name), row)
            self.assertEqual(current.pin(before), current.PREVIOUS_INPUTS[name])
            self.assertEqual(old.native_validator.audit.project(before, row, reverse=False), self.read(name))
            self.assertEqual(retained(name), before)
        self.assertEqual(old.profile(retained), json.loads(self.read(old.PROFILE)))

    def test_actual_physical_capture_is_not_rewritten(self):
        capture = caller.Capture(ROOT)
        selected = current.profile(capture.read)
        physical = dict(capture.rows)
        retained = current.retained_generation_reader(capture.read, selected=selected)
        old.profile(retained)
        self.assertTrue(all(capture.rows[name] == row for name, row in physical.items()))
        self.assertNotEqual(retained(current.MANIFEST), self.read(current.MANIFEST))
        self.assertEqual(retained(current.CONTRACT), self.read(current.CONTRACT))
        capture.verify()

    def test_current_caller_registers_exact_payload_and_observer_members(self):
        value = caller.profile(current_package=True)
        self.assertEqual(value['current_manifest'], current.pin(self.read(current.MANIFEST)))
        self.assertEqual(value['additional_sdist_support'][-10:], list(current.ADDITIONAL_SUPPORT))
        self.assertEqual(len(value['additional_sdist_support']), len(set(value['additional_sdist_support'])))
        self.assertIn('generation_package_input_successor', value)
        self.assertFalse(value['apple_optional_source_package_successor']['physical_capture_rewritten'])
        self.assertFalse(value['apple_optional_source_package_successor']['native_contract_written'])

    def test_each_added_payload_source_is_physically_bound(self):
        for changed in current.PAYLOAD_PINS:
            def read(name):
                raw = self.read(name)
                return raw + b'\n' if name == changed else raw
            with self.subTest(path=changed), self.assertRaises(ValueError):
                current.profile(read)

    def test_original_generation_seal_and_native_inputs_cannot_change(self):
        for changed in {**current.IMMUTABLE_GENERATION, **current.DEFAULT_INPUTS}:
            def read(name):
                raw = self.read(name)
                return raw + b'\n' if name == changed else raw
            with self.subTest(path=changed), self.assertRaises(ValueError):
                current.profile(read)

    def test_terminal_source_mutations_are_rejected(self):
        for changed in (current.SELF, current.PROFILE, current.MANIFEST, current.CALLER,
                        current.TEST, current.AUTHOR, current.CONTRACT):
            counts = {}
            def read(name):
                raw = self.read(name)
                counts[name] = counts.get(name, 0) + 1
                return raw + b'\n' if name == changed and counts[name] > 1 else raw
            with self.subTest(path=changed), self.assertRaises(ValueError):
                current.profile(read)

    def test_selected_profile_cannot_be_changed_in_memory(self):
        selected = current.profile(self.read)
        changed = deepcopy(selected)
        changed['source_relations'][current.MANIFEST]['before']['sha256'] = '0' * 64
        with self.assertRaises(ValueError):
            current.retained_generation_reader(self.read, selected=changed)
        changed = deepcopy(selected)
        changed['native_execution_claimed'] = True
        with self.assertRaises(ValueError):
            current.retained_generation_reader(self.read, selected=changed)

    def test_catalog_rejects_undeclared_files_and_noninventory_source_edits(self):
        selected = current.profile(self.read)
        retained = current.retained_generation_reader(self.read, selected=selected)
        for changed in (current.MANIFEST, current.SOURCE_INVENTORY, current.CALLER):
            def read(name):
                raw = self.read(name)
                if name == changed:
                    return raw + (b'include undeclared.txt\n' if name == current.MANIFEST else b'\n# unreviewed\n')
                return raw
            with self.subTest(path=changed), self.assertRaises(ValueError):
                current.validate_catalogs(read, retained)

    def test_catalog_composition_does_not_change_other_statements(self):
        selected = current.profile(self.read)
        retained = current.retained_generation_reader(self.read, selected=selected)
        self.assertEqual(current.compose_catalogs(retained),
                         {name: self.read(name) for name in current.PREVIOUS_INPUTS})
        current.validate_catalogs(self.read, retained)

    def test_all_eleven_unchanged_generation_controls_and_nested_predecessors(self):
        selected = current.profile(self.read)
        retained = current.retained_generation_reader(self.read, selected=selected)
        original = 'tests/test_hia_generation_package_successor.py'
        self.assertEqual(current.pin(self.read(original)), current.IMMUTABLE_GENERATION[original])
        with tempfile.TemporaryDirectory(prefix='hia-apple-generation-package-predecessor-') as directory:
            fixture = Path(directory) / 'source'
            shutil.copytree(ROOT, fixture, ignore=shutil.ignore_patterns('.git', '__pycache__', '*.pyc'))
            for name in current.PREVIOUS_INPUTS:
                path = fixture / name
                path.chmod(path.stat().st_mode | 0o200)
                path.write_bytes(retained(name))
            for name in current.ADDITIONAL_SUPPORT:
                (fixture / name).unlink()
            self.assertEqual((fixture / original).read_bytes(), self.read(original))
            code = (
                'import json,sys,unittest;sys.path.insert(0,' + repr(str(fixture)) + ');'
                'suite=unittest.defaultTestLoader.loadTestsFromName("tests.test_hia_generation_package_successor");'
                'assert suite.countTestCases()==11;'
                'result=unittest.TextTestRunner(verbosity=2).run(suite);'
                'assert result.testsRun==11 and result.wasSuccessful() and not result.skipped;'
                'print(json.dumps({"tests":result.testsRun,"failures":len(result.failures),'
                '"errors":len(result.errors),"skips":len(result.skipped)}))'
            )
            completed = subprocess.run([sys.executable, '-I', '-B', '-c', code],
                cwd=fixture, capture_output=True, timeout=360)
            self.assertEqual(completed.returncode, 0, completed.stderr.decode(errors='replace'))
            self.assertEqual(json.loads(completed.stdout),
                             {'tests': 11, 'failures': 0, 'errors': 0, 'skips': 0})
            self.assertEqual((fixture / original).read_bytes(), self.read(original))


if __name__ == '__main__':
    unittest.main()
