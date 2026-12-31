"""Source-only controls for the explicit current Core request generation domain."""
import copy
import json
import os
from pathlib import Path
import unittest

from experiments.hia_native_worker_read_recovery_v1 import current_profile as profile
from experiments.hia_native_worker_read_recovery_v1 import current_request_author as author


class CurrentReadProfileSourceControls(unittest.TestCase):
    def setUp(self):
        self.manifest, self.raw = profile.load_manifest()

    def test_complete_current_source_domain_reconstructs_the_declared_tree(self):
        self.assertEqual(len(self.manifest['core_files']), 4388)
        self.assertEqual(profile.git_tree(self.manifest['core_files']), profile.CORE['tree'])
        self.assertEqual(profile.canonical(self.manifest), self.raw)
        self.assertFalse(self.manifest['historical_full_worker_authority_selected'])

    def test_a_subset_or_changed_mode_or_bytes_cannot_borrow_the_current_tree(self):
        name = next(iter(self.manifest['core_files']))
        for change in ('omit', 'blob', 'mode', 'replace-path'):
            candidate = copy.deepcopy(self.manifest)
            if change == 'omit':
                del candidate['core_files'][name]
            elif change == 'blob':
                candidate['core_files'][name]['git_blob'] = '0' * 40
            elif change == 'mode':
                candidate['core_files'][name]['mode'] = '100755'
            else:
                candidate['core_files']['.other-file'] = candidate['core_files'].pop(name)
                candidate['core_files'] = dict(sorted(candidate['core_files'].items()))
            with self.subTest(change=change), self.assertRaises(profile.admission.SourceRefused):
                profile.admit_manifest(candidate)

    def test_legacy_core_and_catalog_have_separate_identity(self):
        for field, value in (
            ('core', {'commit': profile.admission.CORE_COMMIT, 'tree': profile.admission.CORE_TREE}),
            ('catalog', {'bytes': 451075, 'sha256': '28673df88e8a1af7403b68c200f6c39df3f63bc9b3b491e349db07326395be2f'}),
            ('source_files', 4298), ('source_files', True), ('profile', 'legacy-core7f-request-byte-helpers-development-v1'),
        ):
            candidate = copy.deepcopy(self.manifest)
            candidate[field] = value
            with self.subTest(field=field), self.assertRaises(profile.admission.SourceRefused):
                profile.admit_manifest(candidate)

    def test_component_source_never_authorizes_whole_worker_or_release_pair(self):
        for field in (*profile.FALSE_BOUNDARIES, 'historical_full_worker_authority_selected'):
            candidate = copy.deepcopy(self.manifest)
            candidate[field] = True
            with self.subTest(field=field), self.assertRaises(profile.admission.SourceRefused):
                profile.admit_manifest(candidate)

    def test_noncanonical_paths_collisions_and_boolean_extents_are_refused(self):
        pin = {'bytes': 0, 'git_blob': '0' * 40, 'mode': '100644'}
        cases = ({'../outside': pin}, {'a': pin, 'a/b': pin}, {'b': pin, 'a': pin},
                 {'a': {**pin, 'bytes': False}}, {'a': {**pin, 'mode': '100600'}})
        for rows in cases:
            with self.subTest(rows=rows), self.assertRaises(profile.admission.SourceRefused):
                profile.git_tree(rows)

    def test_request_author_uses_all_current_inputs_and_current_module_format(self):
        root = Path(os.environ.get('HIA_READ_CURRENT_CORE_ROOT', profile.HERE.parents[1]))
        manifest, _, baseline, current, retained = author.load_inputs(root)
        self.assertEqual(baseline, self.manifest)
        self.assertEqual(len(current), 225)
        self.assertEqual(set(retained), set(author.HISTORICAL))
        self.assertEqual(manifest['core'], profile.CORE)
        raw = current[author.current_author.CATALOG]
        self.assertEqual(profile.admission.pin(raw), profile.CATALOG)
        catalog = json.loads(raw)
        self.assertEqual(len(catalog['tools']), 12)
        candidate = next(row for row in catalog['tools'] if row['name'] == 'hia_candidate')
        formats = candidate['inputSchema']['properties']['change']['oneOf'][0]['properties']['format']['enum']
        self.assertIn('module-workspace-json.v1', formats)
        self.assertIn('hia-asm.v2', formats)
        self.assertEqual(len(formats), 5)
        self.assertEqual(manifest['role_programs'], author.ROLE_PROGRAMS)


if __name__ == '__main__':
    unittest.main()
