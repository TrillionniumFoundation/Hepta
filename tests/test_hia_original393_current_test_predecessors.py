"""Current test custody for the explicitly historical original393 source view."""
from copy import deepcopy
from hashlib import sha1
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
                                     expected['original' if enabled else 'current'])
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


if __name__ == '__main__':
    unittest.main()
