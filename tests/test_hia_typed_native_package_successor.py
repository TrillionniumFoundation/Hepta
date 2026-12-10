"""Actual native output provenance, complete source inverses and refusal controls."""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import tempfile
import unittest

from tests import hia_current_caller_input_profile as custody
from tools import hia_typed_native_package_successor as successor
from tools import hia_typed_native_contract_production as production

ROOT = Path(__file__).resolve().parents[1]


class TypedNativePackageSourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        capture = custody.Capture(ROOT)
        cls.selected = successor.profile(capture.read)
        capture.verify()
        cls.physical = {name: row[0] for name, row in capture.rows.items()}
        cls.record = successor.decode_production(cls.physical[successor.EVIDENCE])
        cls.before = staticmethod(successor.retained_reader(cls.physical.__getitem__, cls.selected))
        cls.prior = successor.previous.profile(cls.before)

    def doc(self, name):
        return production.unique(bytes.fromhex(self.record['raw_files'][name]))

    def test_every_complete_inverse_matches_the_actual_frozen_A_git_object(self):
        self.assertEqual(len(self.selected['source_relations']), 29)
        self.assertEqual(len(successor.NATIVE_OUTPUTS), 24)
        for name, row in self.selected['source_relations'].items():
            with self.subTest(path=name):
                actual = subprocess.check_output(['git', '--no-replace-objects', 'show',
                    successor.BASE_COMMIT + ':' + name], cwd=ROOT, timeout=30)
                self.assertEqual(self.before(name), actual)
                self.assertEqual(successor.pin(actual), row['before'])
                self.assertEqual(successor.pin(self.physical[name]), row['after'])
        self.assertEqual(successor.compose_registration(self.before),
                         {name: self.physical[name] for name in successor.REGISTRATION})
        self.assertEqual(self.prior['status'], successor.previous.STATUS)
        self.assertIsNone(self.prior['native_state']['production_record'])
        self.assertIs(self.prior['native_state']['existing_contract_qualifies_current_sources'], False)

    def test_actual_native_contract_and_complete_1924_1923_domain_are_bound_without_delivery_status(self):
        actual = production.validate(self.record, self.physical.__getitem__, self.before, self.prior)
        self.assertEqual(actual, self.selected['native_production'])
        self.assertEqual(actual['native_contract'], {
            'bytes': 376111, 'sha256': 'cc39b7bc05e3f4b5bc4f5f25f89a5834d9a04c82c41968606ad163c71ad5cd4a'})
        self.assertEqual(actual['source_manifest'], {
            'bytes': 192903, 'sha256': '80613cc07ff63af623d0ec9909e52e87f345761de97c622397146168c1d43c2f'})
        self.assertEqual((actual['native_source_count'], actual['cold_source_count']), (1924, 1923))
        self.assertEqual((actual['original_preseed_invocations'], actual['original_preparation_calls']), (61, 15))
        self.assertIs(actual['native_contract_provenance_bound'], True)
        self.assertIs(actual['whole_cold_qualified'], False)
        self.assertIs(actual['whole_native_delivery_qualified'], False)
        old = production.unique(self.before(successor.CONTRACT))
        current = production.unique(self.physical[successor.CONTRACT])
        self.assertEqual(len(old['source_identity']['files']), 1911)
        self.assertEqual(len(current['source_identity']['files']), 1923)
        current['source_identity']['files'] = old['source_identity']['files']
        self.assertEqual(current, old)

    def test_package_caller_keeps_pending_history_and_actual_current_provenance_distinct(self):
        capture = custody.Capture(ROOT)
        actual = custody.profile(capture, current_package=True)
        capture.verify()
        self.assertIs(actual['typed_borrowed_package_successor']['native_production_pending'], True)
        current = actual['typed_native_package_successor']
        self.assertIs(current['actual_native_production']['native_contract_provenance_bound'], True)
        self.assertIs(current['prior_pending_profile_preserved'], True)
        self.assertIs(current['whole_cold_qualified'], False)
        self.assertIs(current['whole_native_delivery_qualified'], False)
        self.assertEqual(actual['current_manifest'], successor.pin(self.physical[successor.MANIFEST]))
        self.assertTrue(set(successor.ADDITIONAL_SUPPORT) <= set(actual['additional_sdist_support']))
        self.assertFalse(set(capture.rows).intersection(successor.CHECKOUT_ONLY))

    def test_current_sources_are_not_replaced_by_frozen_snapshots_or_author_environments(self):
        self.assertEqual(set(self.record['raw_files']), production.PUBLIC_FILES)
        requests = [name for name in self.record['raw_files'] if name.endswith('.request.json')]
        self.assertEqual(requests, ['observation/preparation/native-contract-producer.owner.json.request.json'])
        request = self.doc(requests[0])
        self.assertEqual(request['env'], {'PATH': ''})
        self.assertFalse(set(self.physical).intersection(successor.CHECKOUT_ONLY))
        self.assertIn('tools/derive_hia_typed_current_publication.py', self.record['source_snapshots'])
        self.assertEqual(len(self.record['private_request_pins']), 15)
        self.assertEqual(self.before(successor.AUTHORITY), self.physical[successor.AUTHORITY])
        self.assertEqual(self.before(successor.COLD_FILES), self.physical[successor.COLD_FILES])

    def test_every_current_relation_and_new_support_source_refuses_initial_byte_changes(self):
        for target in sorted(set(successor.RELATION_PATHS) | set(successor.ADDITIONAL_SUPPORT)):
            with self.subTest(path=target):
                def changed(name):
                    return self.physical[name] + (b'\n' if name == target else b'')
                with self.assertRaises(ValueError):
                    successor.profile(changed)

    def test_actual_producer_packet_refuses_contract_self_reference_and_missing_member(self):
        before = self.doc('observation/preparation/before-source-pins.json')
        after = self.doc('observation/preparation/after-source-pins.json')
        packet = bytes.fromhex(self.record['raw_files']['observation/preparation/native-contract-producer.input'])
        metadata = self.physical['docs/HIA_NATIVE_SELFHOST_METADATA.json']
        production.producer_packet(packet, metadata, before, after)
        prior = bytes.fromhex(before[successor.CONTRACT]['sha256'])
        self.assertEqual(packet.count(prior), 1)
        forged = packet.replace(prior, bytes.fromhex(after[successor.CONTRACT]['sha256']))
        with self.assertRaisesRegex(ValueError, 'actual source bytes'):
            production.producer_packet(forged, metadata, before, after)
        with self.assertRaisesRegex(ValueError, 'metadata/frame|truncated|extent'):
            production.producer_packet(packet[:-1], metadata, before, after)

    def test_actual_owner_refuses_timeout_unreaped_children_and_changed_source_implementation(self):
        prep = self.doc('observation/preparation/report.json')
        obs = self.doc('observation/observation.json')
        row = next(row for row in prep['calls'] if row['label'] == 'native-contract-producer')
        owner = self.doc('observation/preparation/native-contract-producer.owner.json')
        implementation = bytes.fromhex(self.record['source_snapshots']['tools/hia_selfhost_process_owner.py'])
        parent = next(row['pid'] for row in obs['commands'] if row['label'] == 'preparation')
        for label in ('timeout', 'child', 'source'):
            changed = deepcopy(owner)
            if label == 'timeout':
                changed['timed_out'] = True
            elif label == 'child':
                changed['cleanup']['observed_echild'] = False
            else:
                changed['implementation_sha256'] = '0' * 64
            with self.subTest(case=label), self.assertRaisesRegex(ValueError, 'terminal custody'):
                production.validate_owner(successor.canonical(changed), row,
                    self.record['private_request_pins'][row['label']],
                    parent_pid=parent, implementation=implementation)

    def test_native_request_cannot_expand_environment_or_deadline(self):
        from tools import hia_selfhost_process_owner as process
        prep, obs = self.doc('observation/preparation/report.json'), self.doc('observation/observation.json')
        row = next(row for row in prep['calls'] if row['label'] == 'native-contract-producer')
        request = self.doc('observation/preparation/native-contract-producer.owner.json.request.json')
        owner = self.doc('observation/preparation/native-contract-producer.owner.json')
        implementation = bytes.fromhex(self.record['source_snapshots']['tools/hia_selfhost_process_owner.py'])
        parent = next(row['pid'] for row in obs['commands'] if row['label'] == 'preparation')
        for label in ('environment', 'deadline'):
            changed = deepcopy(request)
            if label == 'environment':
                changed['env']['PATH'] = '/usr/bin'
            else:
                changed['deadline_ns'] += 1_000_000_000
            raw = process.wire(changed)
            corresponding_owner = dict(owner, request_sha256=sha256(raw).hexdigest())
            with self.subTest(case=label), self.assertRaises(ValueError):
                production.owner_request(raw, successor.canonical(corresponding_owner), row,
                    source=obs['source'], directory=obs['output'] + '/preparation', parent_pid=parent,
                    implementation=implementation)

    def test_complete_git_source_proof_refuses_substitution_and_changed_native_bytes(self):
        objects = deepcopy(self.record['source_git_objects'])
        objects[production.SOURCE_HEAD]['hex'] += '00'
        with self.assertRaisesRegex(ValueError, 'complete Git object'):
            production.git_source(objects, successor.CONTRACT)
        current = dict(self.physical)
        current[successor.NATIVE_OUTPUTS[0]] += b'\n'
        with self.assertRaisesRegex(ValueError, 'current native package source changed|actual before/after'):
            production.validate(self.record, current.__getitem__, self.before, self.prior)
        altered = deepcopy(self.record)
        altered['whole_cold_qualified'] = True
        with self.assertRaisesRegex(ValueError, 'actual source-bound production'):
            production.validate(altered, self.physical.__getitem__, self.before, self.prior)

    def test_current_terminal_changes_and_same_bytes_inode_replacement_are_rejected(self):
        calls = {}
        def current(name):
            calls[name] = calls.get(name, 0) + 1
            return self.physical[name] + (b'\n' if name == successor.SELF and calls[name] > 1 else b'')
        with self.assertRaisesRegex(ValueError, 'terminal readback'):
            successor.profile(current)
        mutable = dict(self.physical)
        retained = successor.retained_reader(mutable.__getitem__, self.selected)
        mutable[successor.CONTRACT] += b'\n'
        with self.assertRaisesRegex(ValueError, 'current native package source changed'):
            retained(successor.CONTRACT)
        with tempfile.TemporaryDirectory(prefix='hia-native-package-physical-') as directory:
            root = Path(directory)
            path = root / 'producer.record'
            path.write_bytes(b'actual physical source\n')
            fake = custody.Capture(root, take=lambda _: b'projection\n')
            with self.assertRaisesRegex(ValueError, 'callback differs from physical bytes'):
                fake.read(path.name)
            capture = custody.Capture(root)
            capture.read(path.name)
            replacement = root / 'next.record'
            replacement.write_bytes(path.read_bytes())
            replacement.replace(path)
            with self.assertRaisesRegex(ValueError, 'terminal physical source differs'):
                capture.verify()


if __name__ == '__main__':
    unittest.main()
