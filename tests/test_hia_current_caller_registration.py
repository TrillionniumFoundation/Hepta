"""Additional registration controls; original caller controls stay unchanged."""
from copy import deepcopy
from pathlib import Path
import unittest

from tools import hia_current_caller_registration as registration
from tools import hia_current_encoder_caller as current


class CurrentCallerRegistrationTests(unittest.TestCase):
    def test_actual_manifest_and_complete_named_predecessor_are_distinct(self):
        actual = (registration.ROOT / registration.MANIFEST).read_bytes()
        previous = registration.manifest_predecessor(actual)
        self.assertEqual(registration.pin(previous), registration.MANIFEST_PIN)
        self.assertEqual(previous + registration.ADDITIONS, actual)
        self.assertNotEqual(previous, actual)

    def test_unknown_partial_repeated_or_changed_registration_is_refused(self):
        actual = (registration.ROOT / registration.MANIFEST).read_bytes()
        for raw in (actual[:-1], actual + b'include tools/unreviewed.py\n',
                    actual + registration.ADDITIONS, actual.replace(b'include ', b'include  ', 1)):
            with self.subTest(bytes=len(raw)), self.assertRaises(ValueError):
                registration.manifest_predecessor(raw)

    def test_original_v1_fixture_remains_immutable_beside_versioned_v2(self):
        previous = registration.ROOT / 'tests/fixtures/hia_current_encoder_caller_v1.json'
        self.assertEqual(registration.pin(previous.read_bytes()),
                         {'bytes': 60595, 'sha256': 'dcf6972bf1ccd53b3dc72d7ad40565a9cc196603b023743535dacf8dd9a7c8fe'})
        self.assertEqual(current.PROFILE, 'tests/fixtures/hia_current_encoder_caller_v2.json')
        self.assertEqual(current.SCHEMA, 'hepta.hia.current-encoder-caller.v2')

    def test_retained_reader_and_all_physical_inventory_remain_exact(self):
        domain = current.CurrentDomain()
        self.assertEqual(domain.take(registration.MANIFEST),
                         (registration.ROOT / registration.MANIFEST).read_bytes())
        self.assertEqual(domain.registration.take(registration.MANIFEST),
                         registration.manifest_predecessor(domain.take(registration.MANIFEST)))
        self.assertEqual(domain.registration.take(current.SELF),
                         registration.reader_predecessor(domain.take(current.SELF)))
        self.assertEqual(len(domain.native), 1890)
        self.assertEqual(len(domain.profile['ordinary_ids']), 132)
        self.assertFalse(any(domain.registration.report['qualification'].values()))
        self.assertFalse(domain.registration.report['physical_capture_rewritten'])
        domain.close()

    def test_comparison_state_and_report_tamper_are_refused(self):
        capture = current.package.Capture(registration.ROOT)
        selected = registration.Registration(capture)
        old = selected.previous
        selected.previous = old[:-1]
        with self.assertRaises(ValueError):
            selected.verify()
        selected.previous = old
        old_report = deepcopy(selected.report)
        selected.report['physical_capture_rewritten'] = True
        with self.assertRaises(ValueError):
            selected.verify()
        selected.report = old_report
        selected.verify()
        capture.verify()

    def test_complete_reader_inverse_and_forward_replay_preserve_v1(self):
        actual = Path(current.__file__).read_bytes()
        previous = registration.reader_predecessor(actual)
        self.assertEqual(registration.pin(previous), registration.READER_PIN)
        self.assertEqual(registration.git_blob(previous), registration.READER_BLOB)
        for raw in (actual[:-1], actual + b'\n', previous):
            with self.subTest(bytes=len(raw)), self.assertRaises(ValueError):
                registration.reader_predecessor(raw)


if __name__ == '__main__':
    unittest.main()
