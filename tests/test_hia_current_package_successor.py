"""Current source membership, complete F7 predecessors and native-seal refusals."""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import unittest

from tests import hia_current_caller_input_profile as caller
from tools import hia_current_package_successor as current
from tools import hia_f7_package_successor as f7
from tools import hia_audit_package_successor as audit

ROOT = Path(__file__).resolve().parents[1]


class CurrentPackageSuccessorTests(unittest.TestCase):
    def read(self, name):
        return (ROOT / name).read_bytes()

    def test_complete_predecessors_preserve_every_immutable_old_authority(self):
        selected = current.source_profile(self.read)
        expected = current.baseline_inputs(self.read)
        self.assertEqual(set(selected['source_relations']), set(expected))
        for name, row in selected['source_relations'].items():
            with self.subTest(name=name):
                physical = self.read(name)
                previous = current.roundtrip(physical, row)
                self.assertEqual(current.pin(previous), expected[name])
                self.assertEqual(audit.project(previous, row, reverse=False), physical)
        for name, endpoint in current.IMMUTABLE_F7.items():
            self.assertEqual(current.pin(self.read(name)), endpoint)

    def test_current_package_membership_is_exact_and_every_added_file_exists(self):
        from tools.hia_selfhost_contract import SOURCE_FILES
        selected = current.source_profile(self.read)
        retained = current.retained_f7_reader(self.read, selected=selected)
        old = retained(current.MANIFEST)
        self.assertEqual(self.read(current.MANIFEST), old + b''.join(
            ('include ' + name + '\n').encode() for name in current.ADDITIONAL_SUPPORT))
        self.assertEqual(len(current.ADDITIONAL_SUPPORT), len(set(current.ADDITIONAL_SUPPORT)))
        for name in current.ADDITIONAL_SUPPORT:
            self.assertEqual(self.read(current.MANIFEST).decode().splitlines().count('include ' + name), 1)
            self.assertEqual(SOURCE_FILES.count(name), 1)
            self.assertTrue((ROOT / name).is_file(), name)

    def test_complete_original_f7_reader_consumes_labelled_predecessor_data(self):
        capture = caller.Capture(ROOT)
        selected = current.source_profile(capture.read)
        retained = current.retained_f7_reader(capture.read, selected=selected)
        physical = dict(capture.rows)
        original = f7.source_profile(retained)
        self.assertEqual(current.pin(f7.canonical(original)), current.IMMUTABLE_F7[f7.PROFILE])
        self.assertEqual(capture.rows, physical)
        self.assertEqual(capture.rows[current.MANIFEST][0], self.read(current.MANIFEST))
        self.assertNotEqual(retained(current.MANIFEST), capture.rows[current.MANIFEST][0])
        self.assertEqual(len(original['source_relations']), 10)
        self.assertEqual(len(original['additional_sdist_support']), 12)
        capture.verify()

    def test_original_package_constructor_keeps_current_reader_source_custody(self):
        from tools import hia_borrowed_u64_ndu as borrowed
        capture = caller.Capture(ROOT)
        base = caller.profile(capture)
        retained = current.retained_f7_reader(capture.read)
        observed = {}
        def package_inputs(value, historical):
            def read(name):
                raw = historical(name) if name == current.MANIFEST else capture.read(name)
                observed[name] = raw
                return raw
            return borrowed.extend_caller_profile(value, read)
        selected = f7.extend_caller_profile(base, retained, package_inputs)
        self.assertEqual(observed[borrowed.SELF], self.read(borrowed.SELF))
        self.assertEqual(selected['current_manifest'], current.pin(retained(current.MANIFEST)))
        self.assertFalse(selected['f7_package_input_successor']['whole_native_delivery_qualified'])
        self.assertFalse(selected['f7_package_input_successor']['physical_capture_rewritten'])
        self.assertEqual(capture.rows[current.MANIFEST][0], self.read(current.MANIFEST))
        capture.verify()

    def test_pending_source_inspection_never_grants_current_package_admission(self):
        capture = caller.Capture(ROOT)
        selected = current.source_profile(capture.read)
        if selected['status'] == 'pending_native_contract':
            with self.assertRaisesRegex(ValueError, 'pending actual current native-produced'):
                current.profile(capture.read)
            with self.assertRaisesRegex(ValueError, 'pending actual current native-produced'):
                caller.profile(capture, current_package=True)
        else:
            self.assertEqual(current.profile(capture.read), selected)
            result = caller.profile(capture, current_package=True)
            self.assertEqual(result['current_manifest'], current.pin(self.read(current.MANIFEST)))
            self.assertFalse(result['current_package_input_successor']['physical_capture_rewritten'])
            self.assertTrue(set(current.ADDITIONAL_SUPPORT) <= set(result['additional_sdist_support']))
        capture.verify()

    def test_initial_source_and_terminal_source_mutations_are_refused(self):
        names = (current.SELF, current.PROFILE, current.EVIDENCE, current.MANIFEST,
                 current.AUTHORITY, current.CONTRACT, current.SOURCE_INVENTORY,
                 current.ADDED_NATIVE, f7.PROFILE, f7.SELF,
                 'tools/hia_current_native_prepare.py')
        for changed in names:
            for first in (True, False):
                counts = {}
                def read(name):
                    raw = self.read(name)
                    counts[name] = counts.get(name, 0) + 1
                    return raw + b'\n' if name == changed and (first or counts[name] > 1) else raw
                with self.subTest(name=changed, first=first), self.assertRaises(ValueError):
                    current.source_profile(read)

    def test_complete_selected_source_profile_cannot_be_changed_in_memory(self):
        selected = current.source_profile(self.read)
        changed = deepcopy(selected)
        changed['source_relations'][current.MANIFEST]['before']['sha256'] = '0' * 64
        with self.assertRaises(ValueError):
            current.retained_f7_reader(self.read, selected=changed)

    def test_native_contract_domain_and_old_metadata_are_still_strict(self):
        selected = current.source_profile(self.read)
        retained = current.retained_f7_reader(self.read, selected=selected)
        previous = retained(current.CONTRACT)
        with self.assertRaises(ValueError):
            current.validate_contract_successor(previous, previous, self.read(current.AUTHORITY))
        value = json.loads(previous)
        value['source_identity']['files'][current.ADDED_NATIVE] = sha256(self.read(current.ADDED_NATIVE)).hexdigest()
        value['source_identity']['files']['unexpected.hepta'] = '0' * 64
        with self.assertRaises(ValueError):
            current.validate_contract_successor(previous, current.canonical(value), self.read(current.AUTHORITY))
        del value['source_identity']['files']['unexpected.hepta']
        value['native_cold_qualification']['qualification_wall_limit_seconds'] += 1
        with self.assertRaises(ValueError):
            current.validate_contract_successor(previous, current.canonical(value), self.read(current.AUTHORITY))

    def test_historical_f7_production_cannot_be_relabelled_as_current_native_output(self):
        selected = current.source_profile(self.read)
        retained = current.retained_f7_reader(self.read, selected=selected)
        previous = {name: retained(name) for name in selected['source_relations']}
        original = json.loads(self.read(f7.EVIDENCE))
        with self.assertRaises(ValueError):
            current.validate_production(original, self.read(current.CONTRACT), selected, previous)
        original['schema'] = 'hepta.hia.current-native-contract-production.v1'
        with self.assertRaises(ValueError):
            current.validate_production(original, self.read(current.CONTRACT), selected, previous)

    def test_current_release_source_closure_contains_the_explicit_status_packer(self):
        from tools.hia_native_release_dependencies import release_dependencies, check_authorities
        observed = release_dependencies(ROOT)
        self.assertIn(current.ADDED_NATIVE, observed['required_sources'])
        inventories = check_authorities(ROOT, observed['required_sources'])
        self.assertEqual(inventories['native_source_paths'], 1912)
        self.assertEqual(inventories['cold_source_paths'], 1911)


if __name__ == '__main__':
    unittest.main()
