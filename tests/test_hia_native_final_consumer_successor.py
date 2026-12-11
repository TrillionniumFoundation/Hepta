"""Ordinary source/discovery checks; no native product or diagnostic execution."""
from pathlib import Path
import os
import unittest

from tools import hia_native_final_consumer_successor as successor

ROOT = Path(__file__).resolve().parents[1]


class NativeFinalConsumerSourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = successor.profile()

    def test_complete_source_package_inverse_preserves_native_hold(self):
        value = self.result
        self.assertTrue(value['source_inventory_checked'])
        self.assertTrue(value['historical_package_reader_checked'])
        self.assertEqual(value['historical_native_sources'], 1934)
        self.assertEqual(value['native_sources'], 1878)
        self.assertEqual(value['retired_sources'], 58)
        self.assertEqual(value['consumer_relations'], 3)
        self.assertEqual(value['hosted_retirement_base_sources'], 4828)
        self.assertEqual(value['additional_audit_support_count'], 6)
        self.assertEqual(value['hosted_construction_sources'], 4834)
        self.assertEqual(set(value['audit_support']), set(successor.AUDIT_SUPPORT))
        extra = value['additional_current_source_observations']
        self.assertEqual(value['additional_current_source_count'], len(extra))
        self.assertEqual(value['observed_current_sources'], 4834 + len(extra))
        self.assertIn('tools/hia_native_final_source_profile.py', extra)
        self.assertIn(successor.current.AUTHORITY, extra)
        self.assertIn(successor.current.CONTRACT, extra)
        self.assertFalse(set(extra) & set(successor.current.RETIRED))
        self.assertEqual(value['status'], successor.STATUS)
        self.assertTrue(value['native_production_required'])
        self.assertFalse(value['physical_capture_rewritten'])
        self.assertFalse(value['historical_qualification_transferred'])
        self.assertFalse(value['python_installation_authorized_by_native_contract'])
        self.assertTrue(all(flag is False for flag in value['qualification'].values()))

    def test_literal_roles_and_ordinary_installation_identity_are_readable(self):
        self.assertFalse(any(name.startswith('HEPTA_HIA_') for name in os.environ),
                         'source-only test requires no explicit native selectors')
        from hepta.hia_agent_contract import NATIVE_SOURCE_FILES, catalog, installation_manifest
        from hepta.hia_current_checker_sources import build_source_roles
        from tools.hia_selfhost_contract import source_file_digests
        self.assertEqual(len(NATIVE_SOURCE_FILES), 199)
        self.assertFalse(set(NATIVE_SOURCE_FILES) & set(successor.current.RETIRED))
        self.assertTrue(set(successor.current.ADDITIONS) <= set(NATIVE_SOURCE_FILES))
        self.assertTrue(all((ROOT / name).is_file() for paths in build_source_roles().values() for name in paths))
        hosted = source_file_digests()
        self.assertEqual(len(hosted), 4834)
        self.assertNotIn(successor.current.CONTRACT, hosted)
        self.assertTrue(set(successor.AUDIT_SUPPORT) <= set(hosted))
        self.assertTrue(all(path.relative_to(ROOT).as_posix() in hosted for path in (ROOT / 'hepta').rglob('*.py')))
        tools, digest = catalog()
        self.assertEqual(len(tools['tools']), 11)
        self.assertEqual(len(digest), 64)
        identity = installation_manifest()
        for key in ('worker_sha256', 'backend_sha256', 'catalog_sha256'):
            self.assertEqual(len(identity[key]), 64)

    def test_native_production_request_remains_explicitly_held(self):
        with self.assertRaisesRegex(ValueError, 'E_HIA_NATIVE_FINAL_CONSUMER_HOLD'):
            successor.require_current_native_production()


if __name__ == '__main__':
    unittest.main()
