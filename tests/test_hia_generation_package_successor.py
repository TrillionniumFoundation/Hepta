"""Strict successor custody and unchanged original current-package assertions.

These controls do not execute decoder instructions or claim new semantic,
cold, installed, or whole-delivery qualification. Native production is a
separate, required original preparation gate.
"""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

from tests import hia_current_caller_input_profile as caller
from tools import hia_decoder_package_successor as old
from tools import hia_generation_package_successor as current

ROOT = Path(__file__).resolve().parents[1]
SIDECAR = 'examples/hia_bootstrap/release_stage_generation_sidecar.hiastd'


class GenerationPackageSuccessorTests(unittest.TestCase):
    @staticmethod
    def read(name):
        return (ROOT / name).read_bytes()

    def test_previous_seal_and_preparation_selectors_are_physically_unchanged(self):
        selected = current.source_profile(self.read)
        self.assertEqual(selected['reviewed_inputs'], current.REVIEWED_INPUTS)
        self.assertEqual(len(current.REVIEWED_NATIVE), 4)
        self.assertEqual(len(current.ADDITIONAL_SUPPORT), 17)
        self.assertEqual(len(old.previous.ADDITIONAL_SUPPORT), 39)
        self.assertEqual(len(json.loads(self.read(old.previous.PROFILE))['source_relations']), 23)
        for name, endpoint in current.IMMUTABLE_PREDECESSOR.items():
            with self.subTest(name=name):
                self.assertEqual(current.pin(self.read(name)), endpoint)
        self.assertEqual(len(old.ADDITIONAL_SUPPORT), 6)
        self.assertEqual(len(json.loads(self.read(old.PROFILE))['source_relations']), 6)

    def test_all_relations_replay_complete_previous_and_current_bytes(self):
        selected = current.source_profile(self.read)
        retained = current.retained_decoder_reader(self.read, selected=selected)
        for name, row in selected['source_relations'].items():
            with self.subTest(name=name):
                physical = self.read(name)
                before = current.roundtrip(physical, row)
                self.assertEqual(current.pin(before), row['before'])
                self.assertEqual(current.native_validator.audit.project(before, row, reverse=False), physical)
                self.assertEqual(retained(name), before)
        self.assertEqual(current.pin(retained(current.CONTRACT)), current.PRIOR_CONTRACT)
        self.assertEqual(old.source_profile(retained), json.loads(self.read(old.PROFILE)))

    def test_actual_physical_capture_is_never_rewritten_by_predecessor_view(self):
        capture = caller.Capture(ROOT)
        selected = current.source_profile(capture.read)
        physical = dict(capture.rows)
        retained = current.retained_decoder_reader(capture.read, selected=selected)
        old.profile(retained)
        for name, row in physical.items():
            self.assertEqual(capture.rows[name], row)
        self.assertEqual(capture.rows[SIDECAR][0], self.read(SIDECAR))
        self.assertNotEqual(retained(SIDECAR), self.read(SIDECAR))
        capture.verify()

    def test_pending_source_review_cannot_admit_new_package(self):
        selected = current.source_profile(self.read)
        if selected['status'] == 'pending_native_contract':
            with self.assertRaisesRegex(ValueError, 'pending actual native-produced'):
                current.profile(self.read)
            with self.assertRaisesRegex(ValueError, 'pending actual native-produced'):
                caller.profile(current_package=True)
        else:
            self.assertEqual(current.profile(self.read), selected)
            physical = caller.profile(current_package=True)
            self.assertEqual(physical['current_manifest'], current.pin(self.read(current.MANIFEST)))
            self.assertFalse(physical['generation_package_input_successor']['physical_capture_rewritten'])

    def test_initial_source_and_final_source_mutations_are_refused(self):
        names = (current.SELF, current.PROFILE, current.EVIDENCE, SIDECAR,
                 current.composite.SELF, current.composite.PROFILE, current.AUTHORITY,
                 current.CALLER, old.SELF, old.PROFILE, old.EVIDENCE, *current.REVIEWED_INPUTS)
        for changed in names:
            for initial in (True, False):
                counts = {}
                def read(name):
                    raw = self.read(name)
                    counts[name] = counts.get(name, 0) + 1
                    return raw + b'\n' if name == changed and (initial or counts[name] > 1) else raw
                with self.subTest(name=changed, initial=initial), self.assertRaises(ValueError):
                    current.source_profile(read)

    def test_selected_relation_object_cannot_be_changed_in_memory(self):
        selected = current.source_profile(self.read)
        selected['source_relations'][SIDECAR]['before']['sha256'] = '0' * 64
        with self.assertRaises(ValueError):
            current.retained_decoder_reader(self.read, selected=selected)

    def test_membership_and_original_native_limits_cannot_change(self):
        selected = current.source_profile(self.read)
        retained = current.retained_decoder_reader(self.read, selected=selected)
        prior = retained(current.CONTRACT)
        value = json.loads(prior)
        for name, endpoint in current.REVIEWED_NATIVE.items():
            value['source_identity']['files'][name] = endpoint['sha256']
        current.validate_contract_successor(prior, current.canonical(value), self.read(current.AUTHORITY))
        changed = deepcopy(value)
        changed['source_identity']['files']['examples/hia_bootstrap/unreviewed.hepta'] = '0' * 64
        with self.assertRaises(ValueError):
            current.validate_contract_successor(prior, current.canonical(changed), self.read(current.AUTHORITY))
        changed = deepcopy(value)
        changed['native_cold_qualification']['qualification_wall_limit_seconds'] += 1
        with self.assertRaises(ValueError):
            current.validate_contract_successor(prior, current.canonical(changed), self.read(current.AUTHORITY))
        with self.assertRaises(ValueError):
            current.validate_contract_successor(prior, current.canonical(value), self.read(current.AUTHORITY) + b'\n')

    def test_historical_producer_record_cannot_be_relabelled(self):
        selected = current.source_profile(self.read)
        retained = current.retained_decoder_reader(self.read, selected=selected)
        fabricated = {
            'schema': 'hepta.hia.generation-native-contract-production.v1', 'status': 'native_produced',
            'whole_native_delivery_qualified': False,
            'predecessor_production_record': current.IMMUTABLE_PREDECESSOR[old.EVIDENCE],
            'actual_production': json.loads(self.read(old.EVIDENCE))['actual_production'],
        }
        with self.assertRaisesRegex(ValueError, 'historical decoder production'):
            current.validate_production(fabricated, self.read(current.CONTRACT),
                                        selected, retained, read=self.read)

    def test_original_producer_deadline_and_physical_selection_refusals_still_apply(self):
        selected = current.source_profile(self.read)
        retained = current.retained_decoder_reader(self.read, selected=selected)
        # Deliberately invalid records reach the unchanged original validator.
        # These labels never stand in for actual new producer evidence.
        old_raw = self.read(old.EVIDENCE)
        original = json.loads(old_raw)['actual_production']
        for case, message in (('deadline', 'original process deadline'),
                              ('selection', 'selected physical source differs'),
                              ('before', 'omitted a source capture')):
            actual = deepcopy(original)
            actual['preparation_record'] = {'bytes': 1, 'sha256': '0' * 64}
            actual['preparation']['base_commit'] = '0' * 40
            if case == 'deadline':
                row = next(row for row in actual['preparation']['calls']
                           if row['label'] == 'native-contract-producer')
                row['process_ownership']['work_deadline_ns'] += 1
            elif case == 'selection':
                record = actual['preparation']['current_native_source_successor']
                row = next(iter(record['selection_sources'].values()))
                row['sha256'] = '0' * 64
            else:
                actual['before_sources'].pop(current.CONTRACT)
            fabricated = {
                'schema': 'hepta.hia.generation-native-contract-production.v1', 'status': 'native_produced',
                'whole_native_delivery_qualified': False,
                'predecessor_production_record': current.IMMUTABLE_PREDECESSOR[old.EVIDENCE],
                'actual_production': actual,
            }
            with self.subTest(case=case), self.assertRaisesRegex(ValueError, message):
                current.validate_production(fabricated, retained(current.CONTRACT),
                                            selected, retained, read=self.read)
        self.assertEqual(self.read(old.EVIDENCE), old_raw)

    def test_manifest_and_caller_selection_are_exact(self):
        selected = current.source_profile(self.read)
        retained = current.retained_decoder_reader(self.read, selected=selected)
        current.validate_catalogs(self.read, retained)
        for changed in (current.MANIFEST, current.SOURCE_INVENTORY, current.CALLER):
            def read(name):
                raw = self.read(name)
                if name != changed:
                    return raw
                if name == current.MANIFEST:
                    return raw + b'include undeclared.txt\n'
                return raw.replace(b'from ', b'import ', 1)
            with self.subTest(name=changed), self.assertRaises((ValueError, SyntaxError)):
                current.validate_catalogs(read, retained)

    def test_all_eleven_unchanged_decoder_assertions_including_ten_current_assertions(self):
        selected = current.source_profile(self.read)
        retained = current.retained_decoder_reader(self.read, selected=selected)
        original = 'tests/test_hia_decoder_package_successor.py'
        self.assertEqual(current.pin(self.read(original)), current.IMMUTABLE_PREDECESSOR[original])
        with tempfile.TemporaryDirectory(prefix='hia-generation-decoder-package-predecessor-') as directory:
            fixture = Path(directory) / 'source'
            shutil.copytree(ROOT, fixture, ignore=shutil.ignore_patterns('.git', '__pycache__', '*.pyc'))
            for name in selected['source_relations']:
                path = fixture / name
                path.chmod(path.stat().st_mode | 0o200)
                path.write_bytes(retained(name))
            for name in current.ADDITIONAL_SUPPORT:
                (fixture / name).unlink()
            self.assertEqual((fixture / original).read_bytes(), self.read(original))
            code = (
                'import json,sys,unittest;sys.path.insert(0,' + repr(str(fixture)) + ');'
                'suite=unittest.defaultTestLoader.loadTestsFromName("tests.test_hia_decoder_package_successor");'
                'assert suite.countTestCases()==11;'
                'result=unittest.TextTestRunner(verbosity=2).run(suite);'
                'assert result.testsRun==11 and result.wasSuccessful() and not result.skipped;'
                'print(json.dumps({"tests":result.testsRun,"failures":len(result.failures),'
                '"errors":len(result.errors),"skips":len(result.skipped)}))'
            )
            completed = subprocess.run([sys.executable, '-I', '-B', '-c', code],
                cwd=fixture, capture_output=True, timeout=240)
            self.assertEqual(completed.returncode, 0, completed.stderr.decode(errors='replace'))
            observed = json.loads(completed.stdout)
            self.assertEqual(observed, {'tests': 11, 'failures': 0, 'errors': 0, 'skips': 0})
            self.assertEqual((fixture / original).read_bytes(), self.read(original))


if __name__ == '__main__':
    unittest.main()
