"""Exact current package registration, retained comparison and producer custody."""
from copy import deepcopy
import json
from pathlib import Path
import unittest

from tools import hia_integrated_package_successor as integration
from tests import hia_current_caller_input_profile as custody

ROOT = Path(__file__).resolve().parents[1]


class IntegratedPackageSourceTests(unittest.TestCase):
    def capture(self):
        capture = custody.Capture(ROOT)
        selected = integration.profile(capture.read)
        return capture, selected

    def test_complete_previous_package_replays_without_relabelling_physical_inputs(self):
        capture, selected = self.capture()
        old = integration.retained_reader(capture.read, selected)
        integration.previous.profile(old)
        self.assertEqual(integration.compose_registration(old),
                         {name: capture.read(name) for name in integration.REGISTRATION})
        for name, row in selected['source_relations'].items():
            self.assertEqual(integration.pin(capture.rows[name][0]), row['after'])
            self.assertEqual(integration.pin(old(name)), row['before'])
        self.assertNotEqual(capture.rows[integration.CONTRACT][0], old(integration.CONTRACT))
        capture.verify()

    def test_current_caller_observes_complete_support_and_real_trace_source(self):
        capture = custody.Capture(ROOT)
        value = custody.profile(capture, current_package=True)
        names = [line.removeprefix('include ') for line in capture.read(integration.MANIFEST).decode().splitlines()
                 if line.startswith('include ')]
        self.assertEqual(len(names), len(set(names)))
        self.assertTrue(set(integration.ADDITIONAL_SUPPORT) <= set(value['additional_sdist_support']))
        self.assertEqual(value['current_manifest'], integration.pin(capture.read(integration.MANIFEST)))
        self.assertEqual(value['current_trace_sources'][integration.TRACE], integration.TRACE_CURRENT)
        self.assertEqual(capture.rows[integration.TRACE][0], (ROOT / integration.TRACE).read_bytes())
        record = value['integrated_package_successor']
        self.assertFalse(record['physical_capture_rewritten'])
        self.assertFalse(record['native_execution_claimed'])
        self.assertFalse(record['whole_native_delivery_qualified'])
        capture.verify()

    def test_native_domain_is_unchanged_and_actual_contract_producer_is_required(self):
        capture, selected = self.capture()
        old = integration.retained_reader(capture.read, selected)
        integration.validate_native_record(capture.read, old)
        native = set(json.loads(capture.read(integration.AUTHORITY))['paths'])
        cold = set(json.loads(capture.read(integration.COLD_FILES))['files'])
        self.assertEqual((len(native), len(cold)), (1912, 1911))
        self.assertEqual(native - cold, {integration.CONTRACT})
        self.assertFalse(native.intersection(integration.ADDITIONAL_SUPPORT))
        capture.verify()

    def test_every_changed_source_and_new_support_refuses_initial_tampering(self):
        capture, selected = self.capture()
        names = sorted(set(selected['source_relations']) | set(integration.ADDITIONAL_SUPPORT))
        physical = {name: capture.read(name) for name in names}
        for target in names:
            with self.subTest(path=target):
                def read(name):
                    raw = physical[name] if name in physical else (ROOT / name).read_bytes()
                    return raw + b'\n' if name == target else raw
                with self.assertRaises(ValueError):
                    integration.profile(read)

    def test_authority_and_cold_membership_cannot_change_in_a_package_only_successor(self):
        for target in (integration.AUTHORITY, integration.COLD_FILES):
            with self.subTest(path=target):
                def read(name):
                    raw = (ROOT / name).read_bytes()
                    return raw + b'\n' if name == target else raw
                with self.assertRaises(ValueError):
                    integration.profile(read)

    def test_forged_profile_cannot_grant_execution_or_omit_a_source(self):
        _, selected = self.capture()
        for field in ('native_execution_claimed', 'whole_native_delivery_qualified', 'source_relations'):
            forged = deepcopy(selected)
            if field == 'source_relations':
                forged[field].pop(integration.CALLER)
            else:
                forged[field] = True
            with self.subTest(field=field):
                def read(name):
                    return integration.canonical(forged) if name == integration.PROFILE else (ROOT / name).read_bytes()
                with self.assertRaises(ValueError):
                    integration.profile(read)

    def test_terminal_reader_change_is_rejected_after_complete_capture(self):
        counts = {}
        def read(name):
            counts[name] = counts.get(name, 0) + 1
            raw = (ROOT / name).read_bytes()
            return raw + b'\n' if name == integration.SELF and counts[name] > 1 else raw
        with self.assertRaisesRegex(ValueError, 'terminal readback'):
            integration.profile(read)
        self.assertGreater(counts.get(integration.SELF, 0), 1)


if __name__ == '__main__':
    unittest.main()
