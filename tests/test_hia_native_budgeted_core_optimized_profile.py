"""Separate data and freshly bound whole-source controls for the 1920 domain.

Eight data methods require actual source buffers. The eight whole-source methods
require the normal three-output package binding; eight original methods are
inherited unchanged. None of the older test classes is modified or relabelled.
"""
from copy import deepcopy
import json
from pathlib import Path
import unittest

from tools import hia_native_budgeted_core_optimized_package_domain as selected
from tests import test_hia_build_profile_current_package as original

ROOT = Path(__file__).resolve().parents[1]


class OptimizedCorePipelineDomainDataTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.authority = (ROOT / selected.native.AUTHORITY).read_bytes()
        cls.cold = (ROOT / selected.native.COLD_FILES).read_bytes()
        cls.sources = {name: (ROOT / name).read_bytes() for name in selected.CATALOG_INPUTS}

    def test_actual_catalogs_and_header_extend_the_complete_pipeline_relation(self):
        value = selected.catalog_relation(self.authority, self.cold, self.sources)
        self.assertEqual((value['native_source_count'], value['cold_source_count']), (1920, 1919))
        before = selected.native.predecessor_catalog(self.authority)
        before_cold = selected.native.predecessor_catalog(self.cold, cold=True)
        original_relation = selected.previous.catalog_relation(before, before_cold,
            {name: self.sources[name] for name in selected.previous.CATALOG_INPUTS})
        self.assertEqual(value['private_header_relation'], original_relation)
        self.assertEqual(value['named_private_header_predecessor'], {
            'authority': selected.pin(before), 'cold_files': selected.pin(before_cold),
            'native_source_count': 1919, 'cold_source_count': 1918})
        self.assertEqual(value['named_vm_predecessor'], original_relation['named_vm_predecessor'])
        self.assertEqual(value['named_original'], original_relation['named_original'])
        self.assertEqual(value['actual_native_sources'][selected.native.PROJECTOR],
                         selected.pin(self.sources[selected.native.PROJECTOR]))
        for name in selected.CATALOG_INPUTS[-2:]:
            self.assertEqual(value['actual_native_sources'][name], selected.pin(self.sources[name]))
        self.assertEqual(value['actual_authority'], selected.pin(self.authority))
        self.assertEqual(value['actual_cold_files'], selected.pin(self.cold))
        self.assertTrue(value['complete_inverse_and_forward_checked'])
        for name in ('historical_bytes_supplied_as_physical_reads',
                     'historical_qualification_transferred', 'executed_python_code_attested',
                     'native_or_installed_qualification'):
            self.assertIs(value[name], False)

    def test_complete_predecessor_or_mixed_catalogs_do_not_select_the_native_budgeted(self):
        before = selected.native.predecessor_catalog(self.authority)
        before_cold = selected.native.predecessor_catalog(self.cold, cold=True)
        for authority, cold in ((before, before_cold), (before, self.cold),
                                (self.authority, before_cold)):
            with self.subTest(authority=len(authority), cold=len(cold)), self.assertRaises(ValueError):
                selected.catalog_relation(authority, cold, self.sources)

    def test_other_rows_ordering_and_duplicate_fields_remain_rejected(self):
        value = json.loads(self.authority)
        changed = deepcopy(value)
        changed['paths'][changed['paths'].index(selected.native.PROJECTOR)] = 'examples/unrelated.hepta'
        changed['paths'].sort()
        reordered = deepcopy(value)
        reordered['paths'][0], reordered['paths'][1] = reordered['paths'][1], reordered['paths'][0]
        for raw in (selected.native.document(changed), selected.native.document(reordered),
                    self.authority.replace(b'{\n', b'{\n  "schema": "duplicate",\n', 1)):
            with self.subTest(bytes=len(raw)), self.assertRaises(ValueError):
                selected.catalog_relation(raw, self.cold, self.sources)

    def test_all_ten_buffers_are_required_complete_and_immutable(self):
        self.assertEqual(len(selected.CATALOG_INPUTS), 10)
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
        mutable[selected.native.PROJECTOR] = bytearray(mutable[selected.native.PROJECTOR])
        with self.assertRaises(ValueError):
            selected.catalog_relation(self.authority, self.cold, mutable)

    def test_unknown_profile_and_replacement_owner_cannot_use_the_new_entry(self):
        with self.assertRaisesRegex(ValueError, 'unknown explicit'):
            selected.checked_catalogs(None, self.authority, self.cold, source_profile='other')
        with self.assertRaisesRegex(ValueError, 'complete original physical selection owner'):
            selected.checked_catalogs(None, self.authority, self.cold, source_profile=selected.PROFILE)


    def test_complete_prepare_and_worker_wrappers_inverse_to_unchanged_1920(self):
        for kind, current_path, parent_path in (
                ('prepare', selected.native.PREPARE_PATH, selected.native.retained.PREPARE_PATH),
                ('worker', selected.native.WORKER_PATH, selected.native.retained.WORKER_PATH)):
            current = (ROOT / current_path).read_bytes()
            predecessor = (ROOT / parent_path).read_bytes()
            self.assertEqual(current, selected.native.wrapper_source(kind, predecessor))
            self.assertEqual(predecessor, selected.native.inverse_wrapper(kind, current))
            with self.subTest(kind=kind), self.assertRaises(ValueError):
                selected.native.inverse_wrapper(kind, current + b'\n')

    def test_new_ndu_requires_its_own_complete_actual_observation(self):
        current = (ROOT / selected.native.emit_ndu.SELF).read_bytes()
        prior = (ROOT / selected.native.ndu.SELF).read_bytes()
        self.assertEqual(selected.native.selected_ndu_source(current), current)
        with self.assertRaises(ValueError):
            selected.native.selected_ndu_source(prior)
        with self.assertRaises(ValueError):
            selected.native.selected_ndu_source(current + b'\n')
        # Draft selectors reject before reading any old product. After actual
        # binding, the complete receipt checker remains the mandatory gate.
        if selected.native.emit_ndu.PINS[selected.native.emit_ndu.RANK] is None:
            with self.assertRaisesRegex(ValueError, 'not bound'):
                selected.native.emit_ndu._require_bound()
        else:
            selected.native.emit_ndu._require_bound()

    def test_normal_author_reproduces_the_complete_registered_hia(self):
        from tools import generate_hia_native_budgeted_core_projector as author
        self.assertEqual(author.SOURCE_PATH, selected.native.PROJECTOR)
        self.assertEqual(author.render_assembly(author.document()).encode(),
                         self.sources[selected.native.PROJECTOR])


class OptimizedCorePipelinePackageSourceTests(original.CurrentPackageSourceTests):
    """Eight distinct whole-source methods after normal three-output binding."""
    def test_native_membership_is_independent_of_python_package_support(self):
        result = self.selected.checked_current_sources(source_profile=selected.PROFILE)
        self.assertEqual((result['native_source_count'], result['cold_source_count']), (1920, 1919))
        relation = result['explicit_native_source_profile']
        self.assertEqual(relation['profile'], selected.PROFILE)
        self.assertTrue(relation['complete_inverse_and_forward_checked'])
        self.assertEqual(relation['actual_authority'], selected.pin(
            self.selected.base_read(selected.native.AUTHORITY)))
        self.assertEqual(relation['actual_cold_files'], selected.pin(
            self.selected.base_read(selected.native.COLD_FILES)))
        self.assertEqual(relation['actual_native_sources'][selected.native.PROJECTOR], selected.pin(
            self.selected.base_read(selected.native.PROJECTOR)))
        self.assertEqual((relation['private_header_relation']['native_source_count'],
                          relation['private_header_relation']['cold_source_count']), (1919, 1918))
        self.assertEqual(result['five_sidecar_comparison_scope'],
                         'FIXED_ORIGINAL_SOURCE_HISTORY_BYTES_ONLY')
        self.assertEqual(len(result['five_sidecar_predecessors']), 5)
        self.assertTrue(all(value is False for value in result['qualification'].values()))
        with self.assertRaisesRegex(ValueError, 'explicit 1913 native authority domain'):
            self.selected.checked_current_sources()
        for profile in (selected.previous.PROFILE, selected.previous.previous.PROFILE,
                        selected.previous.previous.previous.PROFILE):
            with self.subTest(profile=profile), self.assertRaises(ValueError):
                self.selected.checked_current_sources(source_profile=profile)


if __name__ == '__main__':
    unittest.main()
