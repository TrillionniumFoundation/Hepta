"""Current package support, complete prior relations, and physical source data."""
import ast
from hashlib import sha256
import inspect
import json
from pathlib import Path
import tempfile
import unittest

from tools import hia_release_package_support as support

ROOT = Path(__file__).absolute().parents[1]


class ReleasePackageSupportTests(unittest.TestCase):
    def selected(self):
        capture = support.Inputs(ROOT)
        value = support.profile(capture.read)
        self.addCleanup(capture.verify)
        return capture, value

    def baseline(self):
        from tests import hia_installed_resource_history as history
        value = history._current((ROOT / history.CURRENT_FIXTURE).read_bytes())
        return set(value['inventory']['baseline']['names']) | {
            'examples/hia_bootstrap/selfhost_aarch64.hepta'}

    def test_exact_manifest_successor_preserves_every_original_name_once(self):
        capture, selected = self.selected()
        current = capture.read(support.MANIFEST)
        previous = support.source_predecessor(current, selected['source_relations'][support.MANIFEST])
        names = [line.removeprefix('include ') for line in current.decode().splitlines()
                 if line.startswith('include ')]
        old = [line.removeprefix('include ') for line in previous.decode().splitlines()
               if line.startswith('include ')]
        added = selected['additional_sdist_support']
        self.assertEqual(len(old), 3735)
        self.assertEqual(len(names), len(set(names)))
        self.assertEqual(names, old + added)
        self.assertEqual(len(added), 12)
        self.assertTrue(set(selected['original_missing_support']) < set(added))
        self.assertIn('tests/test_hia_program_selfhost_target_contract.py', added)
        for name in added:
            capture.read(name)

    def test_current_caller_profile_binds_actual_sources_and_new_support(self):
        from tests import hia_current_caller_input_profile as caller
        from tests import test_hia_agent_installed_resources as controls
        capture, selected = self.selected()
        actual = caller.Capture(ROOT)
        value = caller.profile(actual, current_package=True)
        self.assertEqual(value['current_manifest'], support.pin(capture.read(support.MANIFEST)))
        self.assertEqual(value['current_resource_caller'], support.pin(capture.read(support.CALLER)))
        self.assertEqual(value['current_trace_sources'], selected['current_trace_sources'])
        self.assertEqual(value['release_package_support_successor']['additional_sdist_support'],
                         selected['additional_sdist_support'])
        self.assertEqual(len(value['package_input_successor']['additional_sdist_support']), 19)
        self.assertEqual(controls.SDIST_SUPPORT_FILES,
                         tuple(value['original_sdist_support']) + tuple(value['additional_sdist_support']))
        lines = capture.read(support.MANIFEST).decode().splitlines()
        self.assertEqual({line.removeprefix('include ') for line in lines if line.startswith('include ')},
                         set(controls.RESOURCES) | set(controls.SDIST_SUPPORT_FILES))
        for name, expected in value['current_trace_sources'].items():
            self.assertEqual(support.pin(actual.read(name)), expected)
        actual.verify()

    def test_actual_wheel_resource_domain_remains_408_and_495(self):
        from tests import hia_installed_resource_history as history
        baseline = self.baseline()
        sources, images, complete = support.current_package_inventory(ROOT, baseline)
        self.assertEqual((len(baseline), len(sources), len(images), len(complete)), (408, 104, 5, 495))
        previous = history._current((ROOT / history.CURRENT_FIXTURE).read_bytes())['inventory']
        self.assertEqual(complete, set(previous['complete']['names']) | {
            'examples/hia_bootstrap/selfhost_aarch64.hepta'})
        _, selected = self.selected()
        self.assertFalse(set(selected['additional_sdist_support']).intersection(complete))
        for names in (baseline - {'examples/hia_bootstrap/selfhost_aarch64.hepta'},
                      baseline | {'unregistered-resource'}):
            with self.assertRaises(ValueError):
                support.current_package_inventory(ROOT, names)

    def test_installed_source_prefix_preserves_current_capture_and_complete_old_chain(self):
        from tools import hia_current_source_generation as generation
        history = generation.PhysicalHistory(ROOT, Path.read_bytes)
        physical = (ROOT / support.CALLER).read_bytes()
        previous, review = generation.retained_installed_proof_source_predecessor(history, physical)
        self.assertEqual(generation.pin(previous), generation.UNIFIED393_CURRENT[support.CALLER])
        self.assertEqual(history.captures[support.CALLER], physical)
        self.assertTrue(review['complete_inverse_and_forward_replay_verified'])
        self.assertTrue(review['current_package_support_relation']['complete_inverse_and_forward_replay_verified'])
        self.assertFalse(review['physical_capture_rewritten'])
        self.assertFalse(review['current_product_execution_qualified'])
        self.assertEqual(history.captures[support.SELF], (ROOT / support.SELF).read_bytes())
        self.assertEqual(history.captures[support.PROFILE], (ROOT / support.PROFILE).read_bytes())

    def test_all_original_resource_methods_remain_exact_after_complete_inverses(self):
        from tests import hia_current_caller_input_profile as caller
        capture, selected = self.selected()
        current = capture.read(support.CALLER)
        previous = support.source_predecessor(current, selected['source_relations'][support.CALLER])
        old, review = support.retained.consumer_predecessor(support.CALLER, previous, capture.read)
        self.assertTrue(review['complete_inverse_and_forward_replay_verified'])
        expected = caller.profile()['original_control_methods'][support.CALLER]
        options = {'include_attributes': False}
        if 'show_empty' in inspect.signature(ast.dump).parameters:
            options['show_empty'] = True
        observed = {group.name + '.' + node.name: sha256(ast.dump(node, **options).encode()).hexdigest()
                    for group in ast.parse(old).body if isinstance(group, ast.ClassDef)
                    for node in group.body if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))}
        self.assertEqual(observed, expected)

    def test_trace_successor_recovers_exact_actual_5f3_source(self):
        capture, selected = self.selected()
        self.assertEqual(selected['trace_predecessor_commit'],
                         '5f3b526cc095e6ca6b31d81b1afeced6d9f06360')
        self.assertEqual(set(selected['trace_source_relations']), {'tools/build_hia_native_distribution.py'})
        for name, expected in selected['current_trace_sources'].items():
            actual = capture.read(name)
            self.assertEqual(support.pin(actual), expected)
            if name in selected['trace_source_relations']:
                original = support.source_predecessor(actual, selected['trace_source_relations'][name])
                self.assertEqual(support.pin(original), selected['previous_trace_sources'][name])
                self.assertEqual(support.pin(original), {'bytes': 48886, 'sha256':
                    '14605d2456af74e4c2b188c4d6ebc4311daa6d141aa7b71f5a38affc34dd8f06'})
        frozen = json.loads(capture.read('tests/fixtures/hia_current_caller_input_profile_v1.json'))
        self.assertEqual(frozen['current_trace_sources'], selected['previous_trace_sources'])

    def test_every_fixed_added_input_is_required_as_actual_complete_bytes(self):
        capture, selected = self.selected()
        for name in selected['fixed_added_inputs']:
            with self.subTest(path=name), self.assertRaises(ValueError):
                support._current_inputs(lambda path:
                    capture.read(path) + b' ' if path == name else capture.read(path), selected)

    def test_initial_and_terminal_callback_changes_are_not_current_capture(self):
        for name in (support.MANIFEST, support.CALLER, support.SELF, support.PROFILE):
            for terminal in (False, True):
                calls = 0
                def take(path):
                    nonlocal calls
                    raw = path.read_bytes()
                    if path == ROOT / name:
                        calls += 1
                        if not terminal or calls > 1:
                            return raw + b' '
                    return raw
                with self.subTest(path=name, terminal=terminal), self.assertRaises(ValueError):
                    support.current_package_inventory(ROOT, self.baseline(), take=take)

    def test_comparison_manifest_cannot_replace_a_real_current_capture(self):
        capture, selected = self.selected()
        current = capture.read(support.MANIFEST)
        original = support.source_predecessor(current, selected['source_relations'][support.MANIFEST])
        with self.assertRaises(ValueError):
            support.current_package_inventory(ROOT, self.baseline(), take=lambda path:
                original if path == ROOT / support.MANIFEST else path.read_bytes())
        self.assertEqual(capture.read(support.MANIFEST), current)

    def test_actual_source_snapshot_contains_the_complete_new_support_domain(self):
        from tools.hia_native_sdist import stage_source_snapshot
        capture, selected = self.selected()
        with tempfile.TemporaryDirectory(prefix='hia-current-package-support-snapshot-') as temporary:
            destination = Path(temporary)
            record = stage_source_snapshot(destination, ROOT)
            for name in selected['additional_sdist_support']:
                self.assertIn(name, record['files'])
                raw = capture.read(name)
                self.assertEqual((destination / name).read_bytes(), raw)
                self.assertEqual({key: record['files'][name][key] for key in ('bytes', 'sha256')},
                                 support.pin(raw))
            self.assertTrue(record['source_archive_contains_development_inputs'])
            self.assertTrue(record['origin_head_is_not_a_reconstructed_build_identity'])

    def test_native_and_construction_domains_and_old_ndu_authorities_are_unchanged(self):
        capture, selected = self.selected()
        self.assertEqual(support.pin(capture.read(support.retained.SELF)), support.RETAINED_SOURCE_PIN)
        self.assertEqual(support.pin(capture.read(support.retained.PROFILE)), support.retained.PROFILE_PIN)
        native = json.loads(capture.read('docs/HIA_SELFHOST_CORE_SUPPORT.json'))['source_identity']['files']
        construction = json.loads(capture.read('docs/HIA_NATIVE_RELEASE_DEPENDENCY_BINDING_V1.json'))
        self.assertEqual(len(native), 1910)
        self.assertEqual(len(construction['source_inputs']), 476)
        self.assertFalse(set(selected['additional_sdist_support']).intersection(native))
        self.assertFalse(set(selected['additional_sdist_support']).intersection(construction['source_inputs']))
        self.assertNotIn('tools/hia_core_unpack_transaction.S', native)
        for field in support.FALSE_CLAIMS:
            self.assertIs(selected[field], False)
        self.assertIs(construction['whole_current_cold_qualified'], False)
        self.assertIs(construction['native_installation_qualified'], False)


if __name__ == '__main__':
    unittest.main()
