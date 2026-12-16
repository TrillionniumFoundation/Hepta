"""Separate controls for source-domain data and a freshly bound whole package.

CurrentCorePackageDomainDataTests reads actual catalogs and source bytes only.
CurrentCorePackageSourceTests requires the normal package author's three fresh
outputs. It retains seven original methods and independently selects the new
native-domain assertion; it does not relabel the old 1913-domain test run.
"""
from copy import deepcopy
import json
from pathlib import Path
import unittest

from tools import hia_current_core_package_domain as selected
from tests import test_hia_build_profile_current_package as original

ROOT = Path(__file__).resolve().parents[1]


class CurrentCorePackageDomainDataTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.authority = (ROOT / selected.core.AUTHORITY).read_bytes()
        cls.cold = (ROOT / selected.core.COLD_FILES).read_bytes()
        cls.sources = {name: (ROOT / name).read_bytes() for name in selected.CATALOG_INPUTS}

    def test_actual_complete_catalogs_and_bundles_have_both_exact_predecessors(self):
        value = selected.catalog_relation(self.authority, self.cold, self.sources)
        self.assertEqual((value['native_source_count'], value['cold_source_count']), (1917, 1916))
        self.assertEqual((value['named_vm_predecessor']['native_source_count'],
                          value['named_vm_predecessor']['cold_source_count']), (1914, 1913))
        self.assertEqual((value['named_original']['native_source_count'],
                          value['named_original']['cold_source_count']), (1913, 1912))
        self.assertEqual(value['actual_authority'], selected.pin(self.authority))
        self.assertEqual(value['actual_cold_files'], selected.pin(self.cold))
        self.assertTrue(value['complete_inverse_and_forward_checked'])
        for field in ('historical_bytes_supplied_as_physical_reads',
                      'historical_qualification_transferred', 'executed_python_code_attested',
                      'native_or_installed_qualification'):
            self.assertIs(value[field], False)

    def test_old_complete_catalogs_cannot_satisfy_the_explicit_new_selection(self):
        before = selected.core.predecessor_catalog(self.authority)
        old_cold = selected.core.predecessor_catalog(self.cold, cold=True)
        with self.assertRaisesRegex(ValueError, 'selected catalogs'):
            selected.catalog_relation(before, old_cold, self.sources)
        with self.assertRaises(ValueError):
            selected.catalog_relation(self.authority, old_cold, self.sources)
        with self.assertRaises(ValueError):
            selected.catalog_relation(before, self.cold, self.sources)

    def test_other_rows_reordering_and_duplicate_fields_remain_rejected(self):
        value = json.loads(self.authority)
        changed = deepcopy(value)
        changed['paths'][changed['paths'].index(selected.core.EXTRA_SOURCES[0])] = 'examples/unrelated.hepta'
        changed['paths'].sort()
        reordered = deepcopy(value)
        reordered['paths'][0], reordered['paths'][1] = reordered['paths'][1], reordered['paths'][0]
        for raw in (selected.core.document(changed), selected.core.document(reordered),
                    self.authority.replace(b'{\n', b'{\n  "schema": "duplicate",\n', 1)):
            with self.subTest(bytes=len(raw)), self.assertRaises(ValueError):
                selected.catalog_relation(raw, self.cold, self.sources)

    def test_every_new_source_and_both_bundles_are_complete_byte_inputs(self):
        for name in selected.CATALOG_INPUTS:
            missing = dict(self.sources)
            missing.pop(name)
            with self.subTest(path=name, case='missing'), self.assertRaises(ValueError):
                selected.catalog_relation(self.authority, self.cold, missing)
            changed = dict(self.sources)
            changed[name] = changed[name][:-1] + bytes((changed[name][-1] ^ 1,))
            with self.subTest(path=name, case='complete-byte-change'), self.assertRaises(ValueError):
                selected.catalog_relation(self.authority, self.cold, changed)

    def test_new_selection_never_accepts_an_unknown_profile_or_replacement_owner(self):
        with self.assertRaisesRegex(ValueError, 'unknown explicit'):
            selected.checked_catalogs(None, self.authority, self.cold, source_profile='other')
        with self.assertRaisesRegex(ValueError, 'complete original physical selection owner'):
            selected.checked_catalogs(None, self.authority, self.cold, source_profile=selected.PROFILE)


class CurrentCorePackageSourceTests(original.CurrentPackageSourceTests):
    """Eight whole-package controls after the normal three-output generation.

    All seven other test methods are the original inherited callables. The
    original class and its 1913/1912 assertion remain present and unchanged.
    """
    def test_native_membership_is_independent_of_python_package_support(self):
        result = self.selected.checked_current_sources(source_profile=selected.PROFILE)
        self.assertEqual((result['native_source_count'], result['cold_source_count']), (1917, 1916))
        relation = result['explicit_native_source_profile']
        self.assertEqual(relation['profile'], selected.PROFILE)
        self.assertTrue(relation['complete_inverse_and_forward_checked'])
        self.assertEqual(relation['actual_authority'], selected.pin(
            self.selected.base_read(selected.core.AUTHORITY)))
        self.assertEqual(relation['actual_cold_files'], selected.pin(
            self.selected.base_read(selected.core.COLD_FILES)))
        self.assertEqual(result['five_sidecar_comparison_scope'],
                         'FIXED_ORIGINAL_SOURCE_HISTORY_BYTES_ONLY')
        self.assertEqual(len(result['five_sidecar_predecessors']), 5)
        self.assertTrue(all(value is False for value in result['qualification'].values()))
        with self.assertRaisesRegex(ValueError, 'explicit 1913 native authority domain'):
            self.selected.checked_current_sources()


if __name__ == '__main__':
    unittest.main()
