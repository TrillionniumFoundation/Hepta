"""Separate data and freshly bound whole-source controls for the 1918 domain.

Five data methods require actual source buffers. The eight whole-source methods
require the normal three-output package binding; seven original methods are
inherited unchanged. Neither older test class is modified or relabelled.
"""
from copy import deepcopy
import json
from pathlib import Path
import unittest

from tools import hia_current_core_pipeline_package_domain as selected
from tests import test_hia_build_profile_current_package as original

ROOT = Path(__file__).resolve().parents[1]


class CurrentCorePipelinePackageDomainDataTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.authority = (ROOT / selected.pipeline.AUTHORITY).read_bytes()
        cls.cold = (ROOT / selected.pipeline.COLD_FILES).read_bytes()
        cls.sources = {name: (ROOT / name).read_bytes() for name in selected.CATALOG_INPUTS}

    def test_actual_catalogs_and_packer_extend_the_complete_component_relation(self):
        value = selected.catalog_relation(self.authority, self.cold, self.sources)
        self.assertEqual((value['native_source_count'], value['cold_source_count']), (1918, 1917))
        before = selected.pipeline.predecessor_catalog(self.authority)
        before_cold = selected.pipeline.predecessor_catalog(self.cold, cold=True)
        original_relation = selected.previous.catalog_relation(before, before_cold,
            {name: self.sources[name] for name in selected.previous.CATALOG_INPUTS})
        self.assertEqual(value['component_relation'], original_relation)
        self.assertEqual(value['named_component_predecessor'], {
            'authority': selected.pin(before), 'cold_files': selected.pin(before_cold),
            'native_source_count': 1917, 'cold_source_count': 1916})
        self.assertEqual(value['named_vm_predecessor'], original_relation['named_vm_predecessor'])
        self.assertEqual(value['named_original'], original_relation['named_original'])
        self.assertEqual(value['actual_native_sources'][selected.pipeline.PACKER],
                         selected.pin(self.sources[selected.pipeline.PACKER]))
        self.assertEqual(value['actual_authority'], selected.pin(self.authority))
        self.assertEqual(value['actual_cold_files'], selected.pin(self.cold))
        self.assertTrue(value['complete_inverse_and_forward_checked'])
        for name in ('historical_bytes_supplied_as_physical_reads',
                     'historical_qualification_transferred', 'executed_python_code_attested',
                     'native_or_installed_qualification'):
            self.assertIs(value[name], False)

    def test_complete_predecessor_or_mixed_catalogs_do_not_select_the_pipeline(self):
        before = selected.pipeline.predecessor_catalog(self.authority)
        before_cold = selected.pipeline.predecessor_catalog(self.cold, cold=True)
        for authority, cold in ((before, before_cold), (before, self.cold),
                                (self.authority, before_cold)):
            with self.subTest(authority=len(authority), cold=len(cold)), self.assertRaises(ValueError):
                selected.catalog_relation(authority, cold, self.sources)

    def test_other_rows_ordering_and_duplicate_fields_remain_rejected(self):
        value = json.loads(self.authority)
        changed = deepcopy(value)
        changed['paths'][changed['paths'].index(selected.pipeline.PACKER)] = 'examples/unrelated.hepta'
        changed['paths'].sort()
        reordered = deepcopy(value)
        reordered['paths'][0], reordered['paths'][1] = reordered['paths'][1], reordered['paths'][0]
        for raw in (selected.pipeline.document(changed), selected.pipeline.document(reordered),
                    self.authority.replace(b'{\n', b'{\n  "schema": "duplicate",\n', 1)):
            with self.subTest(bytes=len(raw)), self.assertRaises(ValueError):
                selected.catalog_relation(raw, self.cold, self.sources)

    def test_all_six_buffers_are_required_complete_and_immutable(self):
        self.assertEqual(len(selected.CATALOG_INPUTS), 6)
        for name in selected.CATALOG_INPUTS:
            missing = dict(self.sources)
            missing.pop(name)
            with self.subTest(path=name, case='missing'), self.assertRaises(ValueError):
                selected.catalog_relation(self.authority, self.cold, missing)
            changed = dict(self.sources)
            changed[name] = changed[name][:-1] + bytes((changed[name][-1] ^ 1,))
            with self.subTest(path=name, case='changed'), self.assertRaises(ValueError):
                selected.catalog_relation(self.authority, self.cold, changed)
        extra = dict(self.sources, unrelated=b'not an admitted source')
        with self.assertRaises(ValueError):
            selected.catalog_relation(self.authority, self.cold, extra)
        mutable = dict(self.sources)
        mutable[selected.pipeline.PACKER] = bytearray(mutable[selected.pipeline.PACKER])
        with self.assertRaises(ValueError):
            selected.catalog_relation(self.authority, self.cold, mutable)

    def test_unknown_profile_and_replacement_owner_cannot_use_the_new_entry(self):
        with self.assertRaisesRegex(ValueError, 'unknown explicit'):
            selected.checked_catalogs(None, self.authority, self.cold, source_profile='other')
        with self.assertRaisesRegex(ValueError, 'complete original physical selection owner'):
            selected.checked_catalogs(None, self.authority, self.cold, source_profile=selected.PROFILE)


class CurrentCorePipelinePackageSourceTests(original.CurrentPackageSourceTests):
    """Eight distinct whole-source methods after normal three-output binding."""
    def test_native_membership_is_independent_of_python_package_support(self):
        result = self.selected.checked_current_sources(source_profile=selected.PROFILE)
        self.assertEqual((result['native_source_count'], result['cold_source_count']), (1918, 1917))
        relation = result['explicit_native_source_profile']
        self.assertEqual(relation['profile'], selected.PROFILE)
        self.assertTrue(relation['complete_inverse_and_forward_checked'])
        self.assertEqual(relation['actual_authority'], selected.pin(
            self.selected.base_read(selected.pipeline.AUTHORITY)))
        self.assertEqual(relation['actual_cold_files'], selected.pin(
            self.selected.base_read(selected.pipeline.COLD_FILES)))
        self.assertEqual(relation['actual_native_sources'][selected.pipeline.PACKER], selected.pin(
            self.selected.base_read(selected.pipeline.PACKER)))
        self.assertEqual((relation['component_relation']['native_source_count'],
                          relation['component_relation']['cold_source_count']), (1917, 1916))
        self.assertEqual(result['five_sidecar_comparison_scope'],
                         'FIXED_ORIGINAL_SOURCE_HISTORY_BYTES_ONLY')
        self.assertEqual(len(result['five_sidecar_predecessors']), 5)
        self.assertTrue(all(value is False for value in result['qualification'].values()))
        with self.assertRaisesRegex(ValueError, 'explicit 1913 native authority domain'):
            self.selected.checked_current_sources()
        with self.assertRaises(ValueError):
            self.selected.checked_current_sources(source_profile=selected.previous.PROFILE)


if __name__ == '__main__':
    unittest.main()
