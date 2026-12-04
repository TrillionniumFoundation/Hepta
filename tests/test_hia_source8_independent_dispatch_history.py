"""Physical independent-dispatch custody and unchanged retained reader controls."""
from hashlib import sha256
import io
import os
from pathlib import Path
import tempfile
import types
import unittest

from tools import hia_current_source_generation as generation
from tools import hia_source8_dispatch_binding_history as binding
from tools import hia_source8_independent_dispatch_history as history

ROOT = Path(__file__).resolve().parents[1]


def close_history(saved):
    inner = getattr(saved, '_legacy', None)
    if inner is not None:
        close_history(inner)
    projection = getattr(saved, '_projection', None)
    if projection is not None:
        projection.cleanup()


class IndependentDispatchHistoryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        _, saved = history.prepare(ROOT, {history.BUILDER: (ROOT / history.BUILDER).read_bytes()})
        try:
            cls.inputs = dict(saved._initial)
            cls.restored = dict(saved._restored)
            cls.prior_builder = saved.prior_sources[history.BUILDER]
        finally:
            close_history(saved)

    def setUp(self):
        directory = tempfile.TemporaryDirectory(prefix='hia-independent-dispatch-controls-')
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name).resolve(strict=True)
        self.install(self.inputs)

    def install(self, sources):
        for name, (raw, mode) in sources.items():
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw)
            path.chmod(mode)

    def prepare(self, *, take=Path.read_bytes):
        result, saved = history.prepare(self.root,
            {history.BUILDER: self.inputs[history.BUILDER][0]}, take=take)
        self.addCleanup(close_history, saved)
        return result, saved

    def test_complete_current_and_u21_sources_remain_separate_through_both_readers(self):
        result, saved = self.prepare()
        self.assertEqual(result, {history.BUILDER: self.prior_builder})
        self.assertEqual(history.pin(self.prior_builder), history.BUILDER_PRIOR)
        for name in history.CURRENT:
            self.assertEqual(history.pin(saved.captures[name]), history.CURRENT[name])
            self.assertEqual((self.root / name).read_bytes(), saved.captures[name])
            self.assertEqual(history.pin(saved._projected[name]), history.PRIOR[name])
            self.assertEqual(saved._legacy.captures[name], self.restored[name])
        self.assertEqual(history.pin(saved._legacy._retained_dispatch), binding.PRIOR_DISPATCH)
        self.assertEqual(history.pin(saved._legacy._retained_test_fixture), binding.PRIOR_DISPATCH_TEST)
        review = saved.review()
        self.assertEqual(review['actual_dispatch_sources'], history.CURRENT)
        self.assertEqual(review['retained_dispatch_sources'], history.PRIOR)
        self.assertTrue(review['full_inverse_and_forward_replay'])
        self.assertTrue(review['retained_reader_and_authorities_unchanged'])
        self.assertFalse(review['physical_capture_rewritten'])
        self.assertFalse(review['prior_projection_is_physical_source'])
        self.assertFalse(review['current_test_execution_qualified'])
        self.assertFalse(review['current_product_execution_qualified'])

    def test_complete_inverse_refuses_mixed_reverted_truncated_and_extra_bytes(self):
        sources = {name: self.inputs[name][0] for name in history.CURRENT}
        frozen = self.inputs[history.FIXTURE][0]
        self.assertEqual(history.restore_sources(sources, frozen), self.restored)
        for name in sources:
            for value in (self.restored[name], sources[name][:-1], sources[name] + b'\n',
                          bytearray(sources[name])):
                with self.subTest(name=name, kind=type(value).__name__), self.assertRaises(ValueError):
                    history.restore_sources({**sources, name: value}, frozen)
        with self.assertRaises(ValueError):
            history.restore_sources({history.DISPATCH: sources[history.DISPATCH]}, frozen)
        with self.assertRaises(ValueError):
            history.restore_sources(sources, frozen + b'\n')

    def test_every_retained_authority_and_new_reader_is_exact_and_required(self):
        for name in (history.SELF, history.FIXTURE, *history.AUTHORITIES):
            path = self.root / name
            for missing in (False, True):
                with self.subTest(name=name, missing=missing):
                    path.unlink() if missing else path.write_bytes(self.inputs[name][0] + b'\n')
                    try:
                        with self.assertRaises((OSError, ValueError)):
                            self.prepare()
                    finally:
                        path.write_bytes(self.inputs[name][0])
                        path.chmod(self.inputs[name][1])

    def test_old_callback_bytes_cannot_replace_current_physical_source(self):
        for selected in history.CURRENT:
            def forged(path):
                return self.restored[selected] if path == self.root / selected else path.read_bytes()
            with self.subTest(name=selected), self.assertRaises(ValueError):
                self.prepare(take=forged)
        with self.assertRaises(ValueError):
            history.prepare(self.root, {history.BUILDER: self.prior_builder})

    def test_symlinks_and_hardlinks_cannot_supply_current_sources(self):
        path = self.root / history.DISPATCH
        retained = self.root / 'actual-dispatch'
        path.rename(retained)
        for link in ('symlink', 'hardlink'):
            with self.subTest(link=link):
                path.symlink_to(retained) if link == 'symlink' else os.link(retained, path)
                try:
                    with self.assertRaises(ValueError):
                        self.prepare()
                finally:
                    path.unlink()
        retained.rename(path)

    def test_every_physical_input_and_mode_are_rechecked_at_terminal(self):
        for name in self.inputs:
            path = self.root / name
            for change in ('bytes', 'mode'):
                with self.subTest(name=name, change=change):
                    _, saved = self.prepare()
                    path.write_bytes(self.inputs[name][0] + b'\n') if change == 'bytes' else path.chmod(0o600)
                    try:
                        with self.assertRaises(ValueError):
                            history.verify_unchanged(saved)
                    finally:
                        path.write_bytes(self.inputs[name][0])
                        path.chmod(self.inputs[name][1])

    def test_both_private_projection_levels_reject_source_replacement(self):
        for level in ('binding', 'builder'):
            with self.subTest(level=level):
                _, saved = self.prepare()
                projection = saved._projection_root if level == 'binding' else saved._legacy._projection_root
                path = projection / history.DISPATCH_TEST
                path.write_bytes(path.read_bytes() + b'\n')
                with self.assertRaises(ValueError):
                    history.verify_unchanged(saved)

    def test_captured_restored_and_builder_state_cannot_be_relabelled(self):
        for field, name in (('captures', history.DISPATCH), ('_restored', history.DISPATCH),
                            ('_projected', history.DISPATCH_TEST), ('prior_sources', history.BUILDER)):
            with self.subTest(field=field):
                _, saved = self.prepare()
                getattr(saved, field)[name] += b'\n'
                with self.assertRaises(ValueError):
                    history.verify_unchanged(saved)

    def test_final_callback_cannot_mutate_an_earlier_physical_input(self):
        target = self.root / history.DISPATCH
        calls, trigger = [], [False, 0]
        def take(path):
            raw = path.read_bytes()
            calls.append(path)
            if trigger[0] and len(calls) == trigger[1]:
                self.assertNotEqual(path, target)
                target.write_bytes(self.inputs[history.DISPATCH][0] + b'\n')
            return raw
        _, saved = self.prepare(take=take)
        calls.clear()
        history.verify_unchanged(saved)
        trigger[:] = [True, len(calls)]
        self.assertGreater(trigger[1], 0)
        calls.clear()
        with self.assertRaises(ValueError):
            history.verify_unchanged(saved)

    def test_original_binding_reader_still_refuses_the_current_physical_dispatch(self):
        with self.assertRaises(ValueError):
            binding.prepare(self.root, {binding.BUILDER: self.inputs[binding.BUILDER][0]})

    def test_nine_unchanged_binding_controls_run_only_in_the_complete_u21_projection(self):
        _, saved = self.prepare()
        path = ROOT / 'tests/test_hia_current_source_generation.py'
        raw = path.read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),
            '5cad1ea7e5f09bc94769fe907e3b1d666e79da27e5000d18aa8fb83aec805743')
        module = types.ModuleType('retained_source8_binding_controls')
        module.__file__ = str(path)
        exec(compile(raw, str(path), 'exec', dont_inherit=True), module.__dict__)
        module.ROOT = saved._projection_root
        suite = unittest.defaultTestLoader.loadTestsFromTestCase(module.DispatchFixtureBindingTests)
        stream = io.StringIO()
        result = unittest.TextTestRunner(stream=stream, verbosity=2).run(suite)
        self.assertEqual(result.testsRun, 9)
        self.assertEqual(result.skipped, [])
        self.assertTrue(result.wasSuccessful(), stream.getvalue())
        history.verify_unchanged(saved)


class IndependentDispatchGenerationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        _, saved = generation.prepare(ROOT)
        try:
            cls.inputs = dict(saved._initial)
            cls.restored = dict(saved.source8_builder_history._restored)
            cls.source8_original = {
                history.DISPATCH: saved.source8_builder_history._legacy._retained_dispatch,
                history.DISPATCH_TEST: saved.source8_builder_history._legacy._retained_test_fixture,
            }
        finally:
            close_history(saved.source8_builder_history)

    def setUp(self):
        directory = tempfile.TemporaryDirectory(prefix='hia-independent-generation-controls-')
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name).resolve(strict=True)
        for name, (raw, mode) in self.inputs.items():
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw)
            path.chmod(mode)

    def prepare(self, *, take=Path.read_bytes):
        result, saved = generation.prepare(self.root, take=take)
        self.addCleanup(close_history, saved.source8_builder_history)
        return result, saved

    def test_current_generation_selects_the_complete_independent_dispatch_history(self):
        _, saved = self.prepare()
        self.assertTrue(saved.source8_independent_dispatch)
        self.assertFalse(saved.source8_dispatch_binding)
        for name, expected in history.CURRENT.items():
            self.assertEqual(history.pin(saved.captures[name]), expected)
            self.assertEqual((self.root / name).read_bytes(), self.inputs[name][0])
        self.assertEqual(history.pin(saved.prior_sources[history.BUILDER]),
                         generation.PRIOR[history.BUILDER])
        generation.verify_unchanged(saved)

    def test_both_older_complete_domains_keep_their_original_readers(self):
        for name in (history.SELF, history.FIXTURE):
            (self.root / name).unlink()
        for expected_binding, sources in ((True, self.restored), (False, self.source8_original)):
            with self.subTest(binding=expected_binding):
                for name, raw in sources.items():
                    (self.root / name).write_bytes(raw)
                _, saved = self.prepare()
                self.assertFalse(saved.source8_independent_dispatch)
                self.assertIs(saved.source8_dispatch_binding, expected_binding)
                self.assertNotIn(history.SELF, saved.captures)
                self.assertNotIn(history.FIXTURE, saved.captures)
                generation.verify_unchanged(saved)

    def test_current_and_u21_dispatch_test_mixtures_are_not_admitted(self):
        for name in history.CURRENT:
            path = self.root / name
            with self.subTest(reverted=name):
                path.write_bytes(self.restored[name])
                try:
                    with self.assertRaises(ValueError):
                        self.prepare()
                finally:
                    path.write_bytes(self.inputs[name][0])

    def test_generation_final_callback_rechecks_new_layer_physical_inputs(self):
        target = self.root / history.DISPATCH_TEST
        calls, trigger = [], [False, 0]
        def take(path):
            raw = path.read_bytes()
            calls.append(path)
            if trigger[0] and len(calls) == trigger[1]:
                self.assertNotEqual(path, target)
                target.write_bytes(self.inputs[history.DISPATCH_TEST][0] + b'\n')
            return raw
        _, saved = self.prepare(take=take)
        calls.clear()
        generation.verify_unchanged(saved)
        trigger[:] = [True, len(calls)]
        self.assertGreater(trigger[1], 0)
        calls.clear()
        with self.assertRaises(ValueError):
            generation.verify_unchanged(saved)


def load_tests(loader, tests, pattern):
    """Preserve the original15 controls in their explicit retained source domain."""
    from tests.test_hia_source8_dispatch_identity_history import retained_independent_suite
    return retained_independent_suite(ROOT, loader=loader, original=tests)


if __name__ == '__main__':
    unittest.main()
