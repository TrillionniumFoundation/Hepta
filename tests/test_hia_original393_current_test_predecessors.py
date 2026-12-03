"""Current test custody for the explicitly historical original393 source view."""
from copy import deepcopy
from hashlib import sha1
import json
from pathlib import Path
import tempfile
import unittest

from tools import hia_current_source_generation as generation
from tools import hia_native_cold_caller_history as cold

ROOT = Path(__file__).resolve().parents[1]


class Original393CurrentTestPredecessorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        _, history = generation.prepare(ROOT, project_reader=True)
        generation.verify_unchanged(history)
        cls.sources = dict(history.captures)
        for name in (*generation.NATIVE_COLD_CI_PREDECESSORS,
                     generation.ORIGINAL393_TEST_FIXTURE,
                     *generation.ORIGINAL393_TEST_PREDECESSORS):
            cls.sources[name] = (ROOT / name).read_bytes()

    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix='hia-original393-test-custody-')
        self.addCleanup(temporary.cleanup)
        self.base = Path(temporary.name).resolve()
        self.root = self.base / 'physical'
        self.root.mkdir()
        for name, raw in self.sources.items():
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw)
            path.chmod(0o644)

    def prepare(self, names=None):
        history = generation.PhysicalHistory(self.root, Path.read_bytes)
        restored, review = generation._original393_current_test_predecessors(
            history, self.sources if names is None else names)
        return restored, review, history

    def test_both_complete_fixed_predecessors_and_git_blobs_are_restored(self):
        restored, review, history = self.prepare()
        expected_blobs = {
            'tests/test_hia_core_workspace_pipeline.py': '1c7fc5cf5b5e64e304f2aba691337985c6774da8',
            'tests/test_hia_release_install.py': '1ba454a87088f9272021d36d9f2c5bd312d60776',
        }
        self.assertEqual(set(restored), set(expected_blobs))
        self.assertEqual(review['historical_source_commit'],
                         '4681a60bba48409749160e49cd7d3a5a6018460d')
        for name, raw in restored.items():
            self.assertEqual(generation.pin(raw), cold.KNOWN_CURRENT[name])
            self.assertEqual(sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest(),
                             expected_blobs[name])
            self.assertEqual((self.root / name).read_bytes(), self.sources[name])
            self.assertEqual(review['complete_physical_sources'][name],
                             generation.pin(self.sources[name]))
        self.assertTrue(review['complete_inverse_and_forward_replay_verified'])
        self.assertFalse(review['original_fixed_131_authority_modified'])
        self.assertFalse(review['current_test_modules_rewritten'])
        self.assertFalse(review['current_test_controls_executed_by_historical_view'])
        self.assertFalse(review['native_product_execution_claimed'])
        generation._terminal_physical(history)

    def test_each_current_test_refuses_missing_unknown_or_partly_reverted_bytes(self):
        restored, _, _ = self.prepare()
        for name in restored:
            path = self.root / name
            for kind in ('missing', 'unknown', 'prior'):
                with self.subTest(path=name, kind=kind):
                    if kind == 'missing':
                        path.unlink()
                    else:
                        path.write_bytes(restored[name] if kind == 'prior'
                                         else self.sources[name] + b'\n')
                    try:
                        with self.assertRaises((ValueError, OSError)):
                            self.prepare()
                    finally:
                        path.write_bytes(self.sources[name])
                        path.chmod(0o644)

    def test_relation_reader_and_inverse_engine_are_physical_inputs(self):
        for name in (generation.SELF, generation.ENGINE, generation.ORIGINAL393_TEST_FIXTURE):
            path = self.root / name
            for missing in (False, True):
                with self.subTest(path=name, missing=missing):
                    if missing:
                        path.unlink()
                    else:
                        path.write_bytes(self.sources[name] + b'\n')
                    try:
                        with self.assertRaises((ValueError, OSError)):
                            self.prepare()
                    finally:
                        path.write_bytes(self.sources[name])
                        path.chmod(0o644)

    def test_no_declared_input_can_disappear_from_the_selected_view(self):
        for name in (generation.SELF, generation.ENGINE, generation.ORIGINAL393_TEST_FIXTURE,
                     *generation.ORIGINAL393_TEST_PREDECESSORS):
            with self.subTest(path=name):
                with self.assertRaisesRegex(ValueError, 'omitted a complete declared input'):
                    self.prepare(set(self.sources) - {name})
        self.assertFalse((self.base / 'view').exists())

    def test_late_bytes_modes_and_capture_rewrites_are_refused(self):
        for name in (generation.ORIGINAL393_TEST_FIXTURE,
                     *generation.ORIGINAL393_TEST_PREDECESSORS):
            path = self.root / name
            for kind in ('bytes', 'mode', 'capture'):
                _, _, history = self.prepare()
                with self.subTest(path=name, kind=kind):
                    if kind == 'bytes':
                        path.write_bytes(self.sources[name] + b'\n')
                    elif kind == 'mode':
                        path.chmod(0o600)
                    else:
                        history.captures[name] = b'forged capture'
                    try:
                        with self.assertRaises(ValueError):
                            generation._terminal_physical(history)
                    finally:
                        path.write_bytes(self.sources[name])
                        path.chmod(0o644)

    def test_only_the_explicit_original393_view_projects_the_new_current_tests(self):
        for enabled in (False, True):
            stage = self.base / ('historical' if enabled else 'ordinary')
            with generation.original_source_view(
                    self.root, stage, sorted(self.sources),
                    project_native_cold_ci=enabled) as (view, report, _):
                for name, expected in generation.ORIGINAL393_TEST_PREDECESSORS.items():
                    self.assertEqual(generation.pin((view / name).read_bytes()),
                                     expected['original'] if enabled else generation.pin(self.sources[name]))
                    self.assertEqual((self.root / name).read_bytes(), self.sources[name])
                self.assertEqual(report['original393_current_test_predecessors'] is not None, enabled)
                self.assertFalse(report['terminal_reread_identical'])
            self.assertTrue(report['terminal_reread_identical'])

    def test_actual_view_rechecks_new_physical_test_at_terminal(self):
        name = next(iter(generation.ORIGINAL393_TEST_PREDECESSORS))
        with self.assertRaisesRegex(ValueError, 'physical input changed|input changed after'):
            with generation.original_source_view(
                    self.root, self.base / 'view', sorted(self.sources),
                    project_native_cold_ci=True) as (view, report, _):
                self.assertEqual(generation.pin((view / name).read_bytes()), cold.KNOWN_CURRENT[name])
                (self.root / name).write_bytes(self.sources[name] + b'\n')
        self.assertFalse(report['terminal_reread_identical'])

    def test_actual_view_cannot_relabel_the_two_originals_as_physical_current_tests(self):
        with self.assertRaisesRegex(ValueError, 'current-test source relation changed'):
            with generation.original_source_view(
                    self.root, self.base / 'view', sorted(self.sources),
                    project_native_cold_ci=True) as (_, report, _):
                review = report['original393_current_test_predecessors']
                review['complete_physical_sources'] = deepcopy(review['complete_original_sources'])
        self.assertFalse(report['terminal_reread_identical'])


    def test_reviewed_installer_successor_composes_both_complete_fixed_relations(self):
        name = generation.RELEASE_INSTALL_SOURCE
        restored, review, history = self.prepare()
        relation = review['physical_successor_relations'][name]
        expected = generation.ORIGINAL393_TEST_PREDECESSORS[name]
        self.assertEqual(relation['physical_current'], generation.pin(self.sources[name]))
        self.assertEqual(relation['complete_predecessor'], expected['original'])
        self.assertEqual(review['fixed_fixture_current_sources'][name], expected['current'])
        self.assertNotEqual(review['fixed_fixture_current_sources'][name],
                            review['complete_physical_sources'][name])
        prior, retained = generation._retained_release_install_source(history, self.sources)
        self.assertEqual(prior[name], restored[name])
        self.assertEqual(retained, relation)
        self.assertTrue(relation['complete_inverse_and_forward_replay_verified'])
        self.assertFalse(relation['physical_capture_rewritten'])
        self.assertFalse(relation['current_product_execution_qualified'])
        self.assertEqual(history.captures[name], self.sources[name])
        generation._terminal_physical(history)

    def test_original_fixed_current_endpoint_remains_an_exact_separate_admission(self):
        name = generation.RELEASE_INSTALL_SOURCE
        restored, _, _ = self.prepare()
        relation = json.loads(self.sources[generation.ORIGINAL393_TEST_FIXTURE])['files'][name]
        from tools import hia_frozen_component_sources as engine
        original_current = generation._forward_source_relation(restored[name], relation, engine)
        self.assertEqual(generation.pin(original_current),
                         generation.ORIGINAL393_TEST_PREDECESSORS[name]['current'])
        path = self.root / name
        path.write_bytes(original_current)
        recovered, review, history = self.prepare()
        self.assertEqual(recovered, restored)
        self.assertEqual(review['physical_successor_relations'], {})
        self.assertEqual(review['fixed_fixture_current_sources'],
                         review['complete_physical_sources'])
        self.assertEqual(history.captures[name], original_current)
        generation._terminal_physical(history)

    def test_each_partial_installer_successor_splice_is_still_unreviewed(self):
        name = generation.RELEASE_INSTALL_SOURCE
        original = self.sources[name]
        path = self.root / name
        for index, hunk in enumerate(generation.RELEASE_INSTALL_SOURCE_RELATION['hunks']):
            old, new = bytes.fromhex(hunk['old_hex']), bytes.fromhex(hunk['new_hex'])
            offset = hunk['new_offset']
            self.assertEqual(original[offset:offset + len(new)], new)
            changed = original[:offset] + old + original[offset + len(new):]
            self.assertNotEqual(changed, original)
            with self.subTest(hunk=index):
                path.write_bytes(changed)
                try:
                    with self.assertRaisesRegex(ValueError, 'physical source is unreviewed'):
                        self.prepare()
                finally:
                    path.write_bytes(original)
                    path.chmod(0o644)

    def test_late_composition_review_changes_do_not_pass_terminal_custody(self):
        for field in ('fixed_fixture_current_sources', 'physical_successor_relations'):
            with self.subTest(field=field):
                destination = self.base / field
                with self.assertRaisesRegex(ValueError, 'current-test source relation changed'):
                    with generation.original_source_view(
                            self.root, destination, sorted(self.sources),
                            project_native_cold_ci=True) as (_, report, _):
                        review = report['original393_current_test_predecessors']
                        self.assertTrue(review['physical_successor_relations'])
                        review[field] = {}
                self.assertFalse(report['terminal_reread_identical'])


if __name__ == '__main__':
    unittest.main()
