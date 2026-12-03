"""Current physical source custody and retained original-domain controls."""
from copy import deepcopy
from pathlib import Path
import tempfile
import unittest

from tools import hia_current_source_generation as generation
from tools import hia_current_store_source_history as current
from tools import hia_frozen_component_sources as frozen

ROOT = Path(__file__).resolve().parents[1]


class CurrentSourceGenerationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        supplied = {n: (ROOT / n).read_bytes() for n in frozen.CURRENT}
        _, history = current.restore(supplied, root=ROOT)
        current.verify_unchanged(history)
        cls.sources = dict(history['captures'])
        cls.prior = dict(history['generation_history'].prior_sources)
        def capture_registry(path):
            name = path.relative_to(ROOT).as_posix()
            raw = path.read_bytes()
            if name in cls.sources and cls.sources[name] != raw:
                raise ValueError('actual registry fixture capture changed')
            cls.sources[name] = raw
            return raw
        current.reviewed_source(ROOT, generation.REGISTRY,
            (ROOT / generation.REGISTRY).read_bytes(), take=capture_registry)

    def setUp(self):
        self.directory = tempfile.TemporaryDirectory(prefix='hia-current-generation-control-')
        self.addCleanup(self.directory.cleanup)
        self.root = Path(self.directory.name).resolve(strict=True)
        for name, raw in self.sources.items():
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw)
            path.chmod(0o644)

    def captured(self):
        return {n: (self.root / n).read_bytes() for n in frozen.CURRENT}

    def test_actual_store_group_keeps_new_physical_and_retained_views_separate(self):
        restored, history = current.restore(self.captured(), root=self.root)
        self.assertEqual({n: current.pin(restored[n]) for n in frozen.CURRENT},
                         frozen.PREDECESSORS)
        self.assertEqual(history['review']['complete_current'][generation.SERVICE],
                         generation.CURRENT[generation.SERVICE])
        self.assertEqual(history['captures'][generation.SERVICE],
                         self.sources[generation.SERVICE])
        prior = history['retained_history']
        self.assertEqual(current.pin(prior['captures'][generation.SERVICE]),
                         generation.PRIOR[generation.SERVICE])
        self.assertFalse(history['review']['physical_capture_rewritten'])
        self.assertFalse(history['review']['prior_projection_is_physical_source'])
        self.assertFalse(history['review']['current_source_generation']
                         ['current_product_execution_qualified'])
        current.verify_unchanged(history)

    def test_actual_registry_reaches_the_unchanged_complete_caller_predecessor(self):
        name = generation.REGISTRY
        original = current.reviewed_source(self.root, name, self.sources[name])
        self.assertEqual(generation.pin(original), {
            'bytes': 23966,
            'sha256': 'ee84fb3f778adcab884906cc7c41c52adecdd1f5ed794da9f4d49a2a1cda5b90'})
        self.assertEqual((self.root / name).read_bytes(), self.sources[name])

    def test_each_current_member_cannot_be_missing_changed_or_partly_reverted(self):
        for name in generation.CHANGED_INPUTS:
            path = self.root / name
            for mode in ('missing', 'changed', 'prior'):
                with self.subTest(path=name, mode=mode):
                    if mode == 'missing':
                        path.unlink()
                    else:
                        path.write_bytes(self.sources[name] + b'\n' if mode == 'changed'
                                         else self.prior[name])
                    try:
                        with self.assertRaises((ValueError, OSError)):
                            generation.prepare(self.root)
                    finally:
                        path.write_bytes(self.sources[name])

    def test_each_new_authority_and_reader_is_an_actual_selected_root_input(self):
        for name in (generation.SELF, generation.FIXTURE, generation.ENGINE,
                     generation.BOOTSTRAP, generation.STORE_READER):
            path = self.root / name
            for missing in (False, True):
                with self.subTest(path=name, missing=missing):
                    if missing:
                        path.unlink()
                    else:
                        path.write_bytes(self.sources[name] + b'\n')
                    try:
                        with self.assertRaises((ValueError, OSError)):
                            generation.prepare(self.root)
                    finally:
                        path.write_bytes(self.sources[name])

    def test_a_projected_service_cannot_be_supplied_as_its_physical_capture(self):
        with self.assertRaises(ValueError):
            generation.prepare(self.root, {generation.SERVICE: self.prior[generation.SERVICE]})
        def forged(path):
            return self.prior[generation.SERVICE] if path == self.root / generation.SERVICE else path.read_bytes()
        with self.assertRaises(ValueError):
            generation.prepare(self.root, take=forged)

    def test_changed_actual_files_and_modes_are_refused_at_terminal(self):
        for name in (*generation.CHANGED_INPUTS, generation.FIXTURE):
            _, history = generation.prepare(self.root)
            path = self.root / name
            with self.subTest(path=name, change='bytes'):
                path.write_bytes(self.sources[name] + b'\n')
                try:
                    with self.assertRaises(ValueError):
                        generation.verify_unchanged(history)
                finally:
                    path.write_bytes(self.sources[name])
            _, history = generation.prepare(self.root)
            with self.subTest(path=name, change='mode'):
                path.chmod(0o600)
                try:
                    with self.assertRaises(ValueError):
                        generation.verify_unchanged(history)
                finally:
                    path.chmod(0o644)

    def test_changed_prior_data_or_report_cannot_relabel_current_sources(self):
        _, history = current.restore(self.captured(), root=self.root)
        saved = deepcopy(history['review'])
        history['review']['complete_current'][generation.SERVICE] = generation.PRIOR[generation.SERVICE]
        with self.assertRaises(ValueError):
            current.verify_unchanged(history)
        history['review'] = saved
        current.verify_unchanged(history)
        inner = history['generation_history']
        inner.prior_sources[generation.SERVICE] += b'\n'
        with self.assertRaises(ValueError):
            generation.verify_unchanged(inner)

    def test_unknown_service_argument_borrows_no_current_authority(self):
        def forbidden(path):
            self.fail('unknown source borrowed physical authority: ' + str(path))
        value, history = current.restore({generation.SERVICE: b'unknown source'},
                                         root=self.root, take=forbidden)
        self.assertEqual(value, {generation.SERVICE: b'unknown source'})
        self.assertIsNone(history)

    def test_the_old_complete_domain_needs_no_new_selected_root_authorities(self):
        for name, raw in self.prior.items():
            (self.root / name).write_bytes(raw)
        for name in (generation.SELF, generation.FIXTURE):
            (self.root / name).unlink()
        restored, history = current.restore(self.captured(), root=self.root)
        self.assertEqual({n: current.pin(restored[n]) for n in frozen.CURRENT},
                         frozen.PREDECESSORS)
        self.assertNotIn('generation_history', history)
        current.verify_unchanged(history)

    def test_explicit_original_test_view_changes_only_the_five_reviewed_files(self):
        stage = self.root.parent / (self.root.name + '-prior')
        self.addCleanup(lambda: __import__('shutil').rmtree(stage, ignore_errors=True))
        with generation.original_source_view(self.root, stage, sorted(self.sources)) as (view, report, history):
            changed = []
            for name, raw in self.sources.items():
                projected = (view / name).read_bytes()
                if projected != raw:
                    changed.append(name)
            self.assertEqual(set(changed), set(generation.PRIOR))
            self.assertEqual(generation.pin((view / generation.STORE_READER).read_bytes()),
                             generation.PRIOR[generation.STORE_READER])
            self.assertFalse(report['physical_capture_rewritten'])
            self.assertFalse(report['prior_projection_is_physical_source'])
            self.assertTrue(report['reader_projected_for_original_source_controls'])
            self.assertEqual((self.root / generation.SERVICE).read_bytes(),
                             self.sources[generation.SERVICE])
        self.assertTrue(report['terminal_reread_identical'])


class DispatchFixtureBindingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from tools import hia_source8_dispatch_binding_history as binding
        cls.binding = binding
        _, saved = binding.prepare(ROOT, {binding.BUILDER: (ROOT / binding.BUILDER).read_bytes()})
        try:
            cls.inputs = dict(saved._initial)
            cls.current_test = saved.captures[binding.DISPATCH_TEST]
            cls.prior_test = saved._retained_test_fixture
            cls.prior_builder = saved.prior_sources[binding.BUILDER]
            binding.verify_unchanged(saved)
        finally:
            saved._projection.cleanup()

    def setUp(self):
        directory = tempfile.TemporaryDirectory(prefix='hia-dispatch-fixture-binding-')
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name).resolve(strict=True)
        for name, (raw, mode) in self.inputs.items():
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw)
            path.chmod(mode)

    def prepare(self, *, take=Path.read_bytes):
        b = self.binding
        projected, saved = b.prepare(self.root, {b.BUILDER: self.inputs[b.BUILDER][0]}, take=take)
        self.addCleanup(saved._projection.cleanup)
        return projected, saved

    def test_complete_current_and_retained_fixtures_preserve_every_original_assertion(self):
        import ast
        b = self.binding
        self.assertEqual(b.pin(self.current_test), b.CURRENT_DISPATCH_TEST)
        self.assertEqual(b.pin(self.prior_test), b.PRIOR_DISPATCH_TEST)
        self.assertEqual(b.restore_dispatch_test_fixture(self.current_test), self.prior_test)
        self.assertEqual(b.restore_dispatch_test_fixture(self.prior_test), self.prior_test)
        def assertions(raw):
            return [ast.dump(node, include_attributes=False) for node in ast.walk(ast.parse(raw))
                    if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
                    and (node.func.attr.startswith('assert') or node.func.attr == 'fail')]
        self.assertTrue(assertions(self.prior_test))
        self.assertEqual(assertions(self.current_test), assertions(self.prior_test))

    def test_private_history_keeps_complete_physical_current_fixture(self):
        b = self.binding
        projected, saved = self.prepare()
        self.assertEqual(projected, {b.BUILDER: self.prior_builder})
        self.assertEqual(saved.captures[b.DISPATCH_TEST], self.current_test)
        self.assertEqual((self.root / b.DISPATCH_TEST).read_bytes(), self.current_test)
        self.assertEqual(saved._projected[b.DISPATCH_TEST], self.prior_test)
        self.assertEqual(saved._legacy.captures[b.DISPATCH_TEST], self.prior_test)
        review = saved.review()
        self.assertEqual(review['dispatch_test_fixture']['physical'], b.CURRENT_DISPATCH_TEST)
        self.assertEqual(review['dispatch_test_fixture']['retained'], b.PRIOR_DISPATCH_TEST)
        self.assertFalse(review['dispatch_test_fixture']['current_test_execution_qualified'])
        self.assertFalse(review['physical_capture_rewritten'])
        self.assertFalse(review['current_product_execution_qualified'])
        b.verify_unchanged(saved)

    def test_complete_retained_fixture_remains_supported_as_physical_input(self):
        b = self.binding
        (self.root / b.DISPATCH_TEST).write_bytes(self.prior_test)
        _, saved = self.prepare()
        self.assertEqual(saved.captures[b.DISPATCH_TEST], self.prior_test)
        self.assertEqual(saved._projected[b.DISPATCH_TEST], self.prior_test)
        b.verify_unchanged(saved)

    def test_partial_repairs_truncation_extra_bytes_and_changed_assertions_refuse(self):
        b = self.binding
        variants = [self.current_test[:-1], self.current_test + b'\n',
                    self.current_test.replace(b'self.assertEqual', b'self.assertNotEqual', 1)]
        for before, after, _ in b.TEST_FIXTURE_EDITS:
            variants.append(self.current_test.replace(after, before))
        for raw in variants:
            with self.subTest(bytes=len(raw)):
                with self.assertRaises(ValueError):
                    b.restore_dispatch_test_fixture(raw)
        with self.assertRaises(ValueError):
            b.restore_dispatch_test_fixture(bytearray(self.current_test))

    def test_physical_fixture_cannot_be_replaced_by_old_callback_bytes(self):
        b = self.binding
        def forged(path):
            return self.prior_test if path == self.root / b.DISPATCH_TEST else path.read_bytes()
        with self.assertRaises(ValueError):
            self.prepare(take=forged)

    def test_missing_physical_fixture_refuses_before_projection(self):
        b = self.binding
        (self.root / b.DISPATCH_TEST).unlink()
        with self.assertRaises(FileNotFoundError):
            self.prepare()

    def test_late_physical_fixture_bytes_and_mode_are_rechecked(self):
        b = self.binding
        path = self.root / b.DISPATCH_TEST
        for change in ('bytes', 'mode'):
            with self.subTest(change=change):
                _, saved = self.prepare()
                try:
                    if change == 'bytes':
                        path.write_bytes(self.current_test + b'\n')
                    else:
                        path.chmod(0o600)
                    with self.assertRaises(ValueError):
                        b.verify_unchanged(saved)
                finally:
                    path.write_bytes(self.inputs[b.DISPATCH_TEST][0])
                    path.chmod(self.inputs[b.DISPATCH_TEST][1])

    def test_private_predecessor_mutation_is_not_relabelled_current(self):
        b = self.binding
        _, saved = self.prepare()
        path = saved._projection_root / b.DISPATCH_TEST
        path.write_bytes(self.prior_test + b'\n')
        with self.assertRaises(ValueError):
            b.verify_unchanged(saved)

    def test_retained_fixture_state_cannot_be_replaced_after_capture(self):
        b = self.binding
        _, saved = self.prepare()
        saved._retained_test_fixture = self.current_test
        with self.assertRaises(ValueError):
            b.verify_unchanged(saved)


if __name__ == '__main__':
    unittest.main()
