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


class Original393CoreCallerPredecessorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        Original393CurrentTestPredecessorTests.setUpClass.__func__(cls)
        for name in generation.ORIGINAL393_CORE_CALLER_PREDECESSORS:
            cls.sources[name] = (ROOT / name).read_bytes()

    setUp = Original393CurrentTestPredecessorTests.setUp

    def prepare(self, names=None):
        history = generation.PhysicalHistory(self.root, Path.read_bytes)
        restored, review = generation._original393_core_caller_predecessors(
            history, self.sources if names is None else names)
        return restored, review, history

    def test_all_four_complete_predecessors_and_git_blobs_are_restored(self):
        restored, review, history = self.prepare()
        expected_blobs = {
            'tools/qualify_hia_byte_wrapper_callers.py': '351467c019a49b89d7c637878f7c0cd7b5b0d65e',
            'tools/qualify_hia_core_emitter_callers.py': '8f2b64b532c50278d6a22de3f0a8dee3db685db0',
            'tools/qualify_hia_core_lowering_callers.py': 'd76a300d6c4fde990f1f8eb47d598741e98ff2e2',
            'tools/qualify_hia_machine_object_callers.py': '90551cba10c42e000583b01e38d22665d7f6fe85',
        }
        self.assertEqual(set(restored), set(expected_blobs))
        self.assertEqual(review['historical_source_commit'],
                         '4681a60bba48409749160e49cd7d3a5a6018460d')
        for name, raw in restored.items():
            self.assertEqual(generation.pin(raw), cold.KNOWN_CURRENT[name])
            self.assertEqual(sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest(),
                             expected_blobs[name])
            self.assertEqual((self.root / name).read_bytes(), self.sources[name])
            self.assertEqual(history.captures[name], self.sources[name])
            self.assertEqual(review['complete_physical_sources'][name],
                             generation.pin(self.sources[name]))
            self.assertEqual(review['complete_original_sources'][name], generation.pin(raw))
            self.assertEqual(len(self.sources[name]) - len(raw), 615)
            steps = review['source_relations'][name]['inverse_steps']
            self.assertEqual(len(steps), 7)
            forward = raw
            for row in reversed(steps):
                offset = row['offset']
                before, after = row['original'].encode(), row['current'].encode()
                self.assertEqual(row['count'], 1)
                self.assertEqual(forward[offset:offset + len(before)], before)
                forward = forward[:offset] + after + forward[offset + len(before):]
            self.assertEqual(forward, self.sources[name])
        self.assertTrue(review['complete_inverse_and_forward_replay_verified'])
        for field in ('original_fixed_131_authority_modified', 'physical_capture_rewritten',
                      'current_caller_files_rewritten',
                      'current_caller_controls_executed_by_historical_view',
                      'native_product_execution_claimed'):
            self.assertIs(review[field], False)
        generation._terminal_physical(history)

    def test_current_fifty_five_ids_keep_every_original_and_all_five_regressions(self):
        import ast
        expected = {
            'tests.test_hia_program_native.DirectObjectTests.test_object_build_within_caller_deadline_preserves_exact_bytes',
            'tests.test_hia_program_native.DirectObjectTests.test_object_deadline_expiry_after_publication_withdraws_own_output',
            'tests.test_hia_program_native.DirectObjectTests.test_object_deadline_expiry_during_inspection_prevents_publication',
            'tests.test_hia_program_native.DirectObjectTests.test_object_deadline_expiry_during_real_reemission_prevents_publication',
            'tests.test_hia_native_byte_abi.ByteABINativeTests.test_byte_runner_executes_checked_bytes_after_same_inode_replacement',
        }
        def ids(raw):
            node = next(item for item in ast.parse(raw).body
                        if isinstance(item, ast.Assign)
                        and any(isinstance(target, ast.Name) and target.id == 'CORE_IDS'
                                for target in item.targets))
            return tuple(ast.literal_eval(node.value))
        restored, review, _ = self.prepare()
        self.assertEqual(set(review['retained_additional_current_method_ids']), expected)
        self.assertEqual(len(review['retained_additional_current_method_ids']), 5)
        for name, raw in restored.items():
            with self.subTest(path=name):
                current, original = ids(self.sources[name]), ids(raw)
                self.assertEqual((len(current), len(set(current))), (55, 55))
                self.assertEqual((len(original), len(set(original))), (50, 50))
                self.assertEqual(set(current) - set(original), expected)
                self.assertEqual(tuple(item for item in current if item not in expected), original)
                self.assertEqual(review['physical_current_core_denominator'], 55)
                self.assertEqual(review['historical_original_core_denominator'], 50)

    def test_each_caller_refuses_missing_unknown_prior_and_partly_reverted_bytes(self):
        restored, _, _ = self.prepare()
        for name, original in restored.items():
            path = self.root / name
            addition = generation.ORIGINAL393_CORE_CALLER_ADDITIONAL_IDS[0]
            line = ('    "' + addition + '",\n').encode()
            self.assertEqual(self.sources[name].count(line), 1)
            for kind in ('missing', 'unknown', 'prior', 'partial'):
                with self.subTest(path=name, kind=kind):
                    if kind == 'missing':
                        path.unlink()
                    elif kind == 'prior':
                        path.write_bytes(original)
                    elif kind == 'partial':
                        path.write_bytes(self.sources[name].replace(line, b'', 1))
                    else:
                        path.write_bytes(self.sources[name] + b'\n')
                    try:
                        with self.assertRaises((ValueError, OSError)):
                            self.prepare()
                    finally:
                        path.write_bytes(self.sources[name])
                        path.chmod(0o644)

    def test_selected_core_caller_group_cannot_omit_any_declared_input(self):
        for name in (generation.SELF, *generation.ORIGINAL393_CORE_CALLER_PREDECESSORS):
            with self.subTest(path=name):
                with self.assertRaisesRegex(ValueError, 'omitted its complete declared group'):
                    self.prepare(set(self.sources) - {name})
        names = set(self.sources) - set(generation.ORIGINAL393_CORE_CALLER_PREDECESSORS)
        restored, review, history = self.prepare(names)
        self.assertEqual(restored, {})
        self.assertIsNone(review)
        self.assertEqual(history.captures, {})
        self.assertFalse((self.base / 'view').exists())

    def test_embedded_relation_requires_its_complete_physical_executing_reader(self):
        path = self.root / generation.SELF
        for missing in (False, True):
            with self.subTest(missing=missing):
                if missing:
                    path.unlink()
                else:
                    path.write_bytes(self.sources[generation.SELF] + b'\n')
                try:
                    with self.assertRaises((ValueError, OSError)):
                        self.prepare()
                finally:
                    path.write_bytes(self.sources[generation.SELF])
                    path.chmod(0o644)

    def test_late_caller_bytes_modes_identity_and_capture_rewrites_are_refused(self):
        for name in (generation.SELF, *generation.ORIGINAL393_CORE_CALLER_PREDECESSORS):
            path = self.root / name
            for kind in ('bytes', 'mode', 'identity', 'capture'):
                _, _, history = self.prepare()
                with self.subTest(path=name, kind=kind):
                    if kind == 'bytes':
                        path.write_bytes(self.sources[name] + b'\n')
                    elif kind == 'mode':
                        path.chmod(0o600)
                    elif kind == 'identity':
                        replacement = path.with_name(path.name + '.replacement')
                        replacement.write_bytes(self.sources[name])
                        replacement.chmod(0o644)
                        replacement.replace(path)
                    else:
                        history.captures[name] = b'forged current caller capture'
                    try:
                        with self.assertRaises(ValueError):
                            generation._terminal_physical(history)
                    finally:
                        path.write_bytes(self.sources[name])
                        path.chmod(0o644)

    def test_only_the_explicit_original393_view_projects_the_four_core_callers(self):
        for enabled in (False, True):
            stage = self.base / ('historical' if enabled else 'ordinary')
            with generation.original_source_view(
                    self.root, stage, sorted(self.sources),
                    project_native_cold_ci=enabled) as (view, report, history):
                for name, expected in generation.ORIGINAL393_CORE_CALLER_PREDECESSORS.items():
                    self.assertEqual(generation.pin((view / name).read_bytes()),
                                     expected['original' if enabled else 'current'])
                    self.assertEqual((self.root / name).read_bytes(), self.sources[name])
                    self.assertEqual(history.captures[name], self.sources[name])
                self.assertEqual(report['original393_core_caller_predecessors'] is not None, enabled)
                self.assertFalse(report['terminal_reread_identical'])
            self.assertTrue(report['terminal_reread_identical'])

    def test_actual_view_rechecks_each_current_caller_at_terminal(self):
        for index, name in enumerate(generation.ORIGINAL393_CORE_CALLER_PREDECESSORS):
            with self.subTest(path=name):
                try:
                    with self.assertRaisesRegex(ValueError, 'physical input changed|input changed after'):
                        with generation.original_source_view(
                                self.root, self.base / ('view-' + str(index)), sorted(self.sources),
                                project_native_cold_ci=True) as (view, report, _):
                            self.assertEqual(generation.pin((view / name).read_bytes()),
                                             cold.KNOWN_CURRENT[name])
                            (self.root / name).write_bytes(self.sources[name] + b'\n')
                    self.assertFalse(report['terminal_reread_identical'])
                finally:
                    (self.root / name).write_bytes(self.sources[name])

    def test_actual_view_refuses_relabelled_or_incomplete_caller_review(self):
        for kind in ('relabelled', 'missing-method', 'missing-relation'):
            with self.subTest(kind=kind):
                with self.assertRaisesRegex(ValueError, 'core-caller source relation changed'):
                    with generation.original_source_view(
                            self.root, self.base / kind, sorted(self.sources),
                            project_native_cold_ci=True) as (_, report, _):
                        review = report['original393_core_caller_predecessors']
                        if kind == 'relabelled':
                            review['complete_physical_sources'] = deepcopy(review['complete_original_sources'])
                        elif kind == 'missing-method':
                            review['retained_additional_current_method_ids'].pop()
                        else:
                            review['source_relations'].pop(next(iter(review['source_relations'])))
                self.assertFalse(report['terminal_reread_identical'])

    def test_actual_view_refuses_changed_historical_caller_bytes(self):
        name = next(iter(generation.ORIGINAL393_CORE_CALLER_PREDECESSORS))
        with self.assertRaisesRegex(ValueError, 'original source view changed'):
            with generation.original_source_view(
                    self.root, self.base / 'view', sorted(self.sources),
                    project_native_cold_ci=True) as (view, report, _):
                historical = view / name
                historical.write_bytes(historical.read_bytes() + b'\n')
        self.assertFalse(report['terminal_reread_identical'])
        self.assertEqual((self.root / name).read_bytes(), self.sources[name])


if __name__ == '__main__':
    unittest.main()
