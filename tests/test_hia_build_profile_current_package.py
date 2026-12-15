"""Source/data controls for the explicitly bound current package selection."""
from hashlib import sha1
import json
from pathlib import Path
import unittest

from tools import hia_build_profile_current_package as current


ROOT = Path(__file__).resolve().parents[1]


def blob(raw):
    return sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()


class CurrentPackageSourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.selected = current.CurrentCompositionSelection(ROOT)

    @classmethod
    def tearDownClass(cls):
        cls.selected.verify()

    def test_original_reader_and_fixture_remain_complete(self):
        self.assertEqual(blob(self.selected.take(current.retained.SELF)),
                         '6920dc72e7abd5a51a966fb194090525d81d7914')
        self.assertEqual(current.pin(self.selected.take(current.retained.PROFILE)),
                         {'bytes': 1849,
                          'sha256': 'bf4da3f081a71581c844f204f6c6de95513ec0bb8ed725fd3193219b46ee5283'})
        self.assertIs(type(self.selected.physical), current.retained.Capture)
        self.assertIsNot(type(self.selected), current.retained.Selection)

    def test_actual_self_reader_returns_physical_bound_bytes(self):
        raw = (ROOT / current.SELF).read_bytes()
        self.assertEqual(self.selected.base_read(current.SELF), raw)
        self.assertEqual(blob(current.reader_template(raw)),
                         self.selected._current_index[current.SELF]['git_blob'])
        self.assertNotEqual(current.reader_template(raw), raw)
        self.assertEqual(current.pin(self.selected.take(current.PROFILE)), current.PROFILE_PIN)
        self.assertEqual(current.bind_reader(current.reader_template(raw),
                                             self.selected.take(current.PROFILE)), raw)

    def test_every_changed_endpoint_has_a_complete_named_original(self):
        observed = current.data.endpoint_domain(self.selected._retained_index,
                                                self.selected._current_index)
        self.assertEqual(observed, self.selected._source_domain)
        self.assertEqual(set(self.selected._prior_buffers),
                         set(observed['changed']) | set(observed['removed']))
        self.assertGreater(len(observed['changed']), 2)
        self.assertGreater(len(observed['added']), 2)
        name = 'examples/hia_bootstrap/selfhost.hepta'
        old = self.selected.retained_base_read(name)
        self.assertEqual((len(old), current.pin(old)['sha256']),
                         (475486, 'd128e3db025798e802847184a95f798b6d9923c5ca5deb601bb35e009e374a6b'))
        self.assertEqual(blob(old), self.selected._retained_index[name]['git_blob'])
        self.assertEqual(self.selected.base_read(name), (ROOT / name).read_bytes())

    def test_missing_relation_names_cannot_authorize_a_current_package(self):
        with self.assertRaisesRegex(ValueError, 'every changed/removed endpoint'):
            current.data.checked_relation_domain(self.selected._retained_index,
                self.selected._current_index, current.retained.REGISTRATION, ())

    def test_complete_history_transport_is_strictly_bound(self):
        packed = self.selected.take(current.HISTORY)
        with self.assertRaisesRegex(ValueError, 'history bytes differ'):
            current._payload(packed[:-1], self.selected.profile['history'])
        parsed = current._payload(packed, self.selected.profile['history'])
        self.assertEqual(current._index(parsed['current_git']), self.selected._current_index)

    def test_current_support_and_registration_are_complete_data(self):
        manifest = current.retained.manifest_names(self.selected.take(current.retained.MANIFEST))
        inventory = current.lineage.literal_inventory(
            self.selected.take(current.retained.INVENTORY), 'SOURCE_FILES')
        self.assertTrue(all(manifest.count(name) == inventory.count(name) == 1
                            for name in current.SUPPORT))
        self.assertEqual(tuple(self.selected.profile['initial_support']),
                         current.retained._caller_initial_support(self.selected))
        self.assertTrue(set(manifest) <= set(self.selected.base) | set(current.GENERATED))
        self.assertFalse(set(current.GENERATED).intersection(self.selected.base))

    def test_native_membership_is_independent_of_python_package_support(self):
        authority = json.loads(self.selected.base_read(current.native.AUTHORITY))['paths']
        cold = json.loads(self.selected.base_read(current.native.COLD_FILES))['files']
        self.assertEqual((len(authority), len(set(authority)), len(cold), len(set(cold))),
                         (1913, 1913, 1912, 1912))
        self.assertEqual(set(authority), set(cold) | {current.native.CONTRACT})
        self.assertFalse(set(current.SUPPORT).intersection(authority))

    def test_source_admission_does_not_grant_production_or_old_cache_reuse(self):
        self.assertTrue(all(value is False for value in current.QUALIFICATION.values()))
        with self.assertRaisesRegex(ValueError, 'E_HIA_COMPONENT_NATIVE_PRODUCTION_HOLD'):
            current.require_current_native_production()
        with self.assertRaisesRegex(ValueError, 'complete physical capture owner'):
            current.retained._source_epoch(self.selected)


if __name__ == '__main__':
    unittest.main()
