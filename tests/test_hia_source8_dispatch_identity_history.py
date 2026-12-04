"""Current dispatch identity custody and all unchanged Source8 predecessor controls."""
import ast
from hashlib import sha256
import io
import os
from pathlib import Path
import tempfile
import types
import unittest

from tools import hia_current_source_generation as generation
from tools import hia_source8_dispatch_identity_history as history
from tools import hia_source8_independent_dispatch_history as retained

ROOT = Path(__file__).resolve().parents[1]
CONTROL_PINS = {
    'tests/test_hia_source8_independent_dispatch_history.py': {
        'bytes': 13667, 'sha256': 'ddfa7bd6b1f9b6f275419eaf799f2243219da178e0fc0537be89c7a7a22facb6'},
    'tests/test_hia_current_source_generation.py': {
        'bytes': 15460, 'sha256': '5cad1ea7e5f09bc94769fe907e3b1d666e79da27e5000d18aa8fb83aec805743'},
}


def close_history(saved):
    inner = getattr(saved, '_legacy', None)
    if inner is not None:
        close_history(inner)
    projection = getattr(saved, '_projection', None)
    if projection is not None:
        projection.cleanup()


def install(root, sources):
    for name, (raw, mode) in sources.items():
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(raw)
        path.chmod(mode)



_LEGACY_CONTROL = 'tests/test_hia_source8_independent_dispatch_history.py'
_LEGACY_MAIN = b"\n\nif __name__ == '__main__':\n    unittest.main()\n"
_CONTROL_GATE_INSERTION = b'\n\ndef load_tests(loader, tests, pattern):\n    """Preserve the original15 controls in their explicit retained source domain."""\n    from tests.test_hia_source8_dispatch_identity_history import retained_independent_suite\n    return retained_independent_suite(ROOT, loader=loader, original=tests)\n'
_CURRENT_CONTROL_GATE_PIN = {'bytes': 13961, 'sha256': 'c49c4835486d6e9480c6f671a615e1d18272cf9a2b0ecb71651250e197372236'}


def retained_control_source(raw):
    """Recover the exact original control module through one fixed insertion."""
    original_pin = CONTROL_PINS[_LEGACY_CONTROL]
    if history.pin(raw) == original_pin:
        return raw
    if history.pin(raw) != _CURRENT_CONTROL_GATE_PIN:
        raise ValueError('independent control module left its complete fixed source domain')
    suffix = _CONTROL_GATE_INSERTION + _LEGACY_MAIN
    if not raw.endswith(suffix):
        raise ValueError('independent control entrypoint insertion differs')
    original = raw[:-len(suffix)] + _LEGACY_MAIN
    if (history.pin(original) != original_pin
            or original[:-len(_LEGACY_MAIN)] + suffix != raw):
        raise ValueError('independent control whole-source inverse or replay differs')
    return original


class _RetainedIndependentSuite(unittest.TestSuite):
    """Run all original controls before releasing their explicit source domain."""

    def __init__(self, tests, saved, directory, controls, projected_controls, root):
        super().__init__(tests)
        self.saved = saved
        self.directory = directory
        self.controls = controls
        self.projected_controls = projected_controls
        self.root = root
        self.executed_original_tests = 0

    def verify_current(self):
        generation.verify_unchanged(self.saved)
        projection = Path(self.directory.name)
        for name, row in self.controls.items():
            if retained._physical(self.root, self.root / name) != row:
                raise ValueError('current control input changed during retained execution: ' + name)
            if retained._physical(projection, projection / name) != self.projected_controls[name]:
                raise ValueError('retained control input changed in its data projection: ' + name)

    def run(self, result, debug=False):
        before = result.testsRun
        try:
            self.verify_current()
            returned = super().run(result, debug)
            self.executed_original_tests = result.testsRun - before
            self.verify_current()
            return returned
        finally:
            close_history(self.saved.source8_builder_history)
            self.directory.cleanup()


def retained_independent_suite(root, *, loader=None, original=None):
    """Select the complete original15 domain without changing any original assertion."""
    root = Path(root).resolve(strict=True)
    if history.pin((root / history.DISPATCH).read_bytes()) != history.CURRENT[history.DISPATCH]:
        if original is not None:
            return original
        raise ValueError('current independent control adapter requires its exact current dispatch')
    loader = unittest.defaultTestLoader if loader is None else loader
    _, saved = generation.prepare(root)
    directory = tempfile.TemporaryDirectory(prefix='hia-original-independent-controls-')
    projection = Path(directory.name).resolve(strict=True)
    try:
        if type(saved.source8_builder_history) is not history.DispatchIdentityHistory:
            raise ValueError('current independent controls selected another source history')
        controls = {name: retained._physical(root, root / name) for name in CONTROL_PINS}
        projected_controls = dict(controls)
        raw, mode = controls[_LEGACY_CONTROL]
        projected_controls[_LEGACY_CONTROL] = retained_control_source(raw), mode
        for name, (raw, _) in projected_controls.items():
            if history.pin(raw) != CONTROL_PINS[name]:
                raise ValueError('retained independent control authority differs: ' + name)
        predecessor = dict(saved._initial)
        for name, raw in saved.source8_builder_history._restored.items():
            predecessor[name] = raw, predecessor[name][1]
        # The unchanged mode controls replay the fixed Git mode 100644 domain.
        # They use chmod(0600) as a mutation; current physical modes stay intact.
        for name in (retained.SELF, retained.FIXTURE, *retained.AUTHORITIES, *retained.CURRENT):
            predecessor[name] = predecessor[name][0], 0o644
        install(projection, predecessor | projected_controls)
        module = types.ModuleType('retained_source8_independent_controls')
        module.__file__ = str(projection / _LEGACY_CONTROL)
        exec(compile(projected_controls[_LEGACY_CONTROL][0], module.__file__, 'exec',
                     dont_inherit=True), module.__dict__)
        module.ROOT = projection
        tests = [
            loader.loadTestsFromTestCase(module.IndependentDispatchHistoryTests),
            loader.loadTestsFromTestCase(module.IndependentDispatchGenerationTests),
        ]
        suite = _RetainedIndependentSuite(tests, saved, directory, controls,
                                         projected_controls, root)
        if suite.countTestCases() != 15:
            raise ValueError('complete original independent control selection differs')
        suite.verify_current()
        return suite
    except BaseException:
        close_history(saved.source8_builder_history)
        directory.cleanup()
        raise


class DispatchIdentityHistoryTests(unittest.TestCase):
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
        directory = tempfile.TemporaryDirectory(prefix='hia-dispatch-identity-controls-')
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name).resolve(strict=True)
        install(self.root, self.inputs)

    def prepare(self, *, take=Path.read_bytes):
        result, saved = history.prepare(self.root,
            {history.BUILDER: self.inputs[history.BUILDER][0]}, take=take)
        self.addCleanup(close_history, saved)
        return result, saved

    def test_complete_current_and_predecessor_buffers_remain_separate(self):
        result, saved = self.prepare()
        self.assertEqual(result, {history.BUILDER: self.prior_builder})
        self.assertEqual(history.pin(self.prior_builder), history.BUILDER_PRIOR)
        self.assertEqual(history.PRIOR, retained.CURRENT)
        for name in history.CURRENT:
            self.assertEqual(history.pin(saved.captures[name]), history.CURRENT[name])
            self.assertEqual((self.root / name).read_bytes(), saved.captures[name])
            self.assertEqual(history.pin(saved._projected[name]), history.PRIOR[name])
            self.assertEqual(saved._legacy.captures[name], self.restored[name])
            self.assertEqual(history.pin(saved._legacy._restored[name]), retained.PRIOR[name])
        review = saved.review()
        self.assertEqual(review['actual_dispatch_sources'], history.CURRENT)
        self.assertEqual(review['retained_dispatch_sources'], history.PRIOR)
        self.assertEqual(review['retained_independent_history']['actual_dispatch_sources'], history.PRIOR)
        self.assertTrue(review['full_inverse_and_forward_replay'])
        self.assertTrue(review['retained_reader_and_authorities_unchanged'])
        for claim in ('physical_capture_rewritten', 'prior_projection_is_physical_source',
                      'current_test_execution_qualified', 'current_product_execution_qualified'):
            self.assertIs(review[claim], False)

    def test_complete_inverse_rejects_mixed_reverted_truncated_and_extra_bytes(self):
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
        with self.assertRaises(ValueError):
            history.restore_sources(sources, frozen.replace(b'"retained_test_methods_changed": false',
                                                             b'"retained_test_methods_changed": true'))

    def test_every_retained_authority_reader_and_fixture_is_exact_and_required(self):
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

    def test_old_callback_bytes_cannot_replace_current_physical_sources(self):
        for selected in history.CURRENT:
            def forged(path):
                return self.restored[selected] if path == self.root / selected else path.read_bytes()
            with self.subTest(name=selected), self.assertRaises(ValueError):
                self.prepare(take=forged)
        with self.assertRaises(ValueError):
            history.prepare(self.root, {history.BUILDER: self.prior_builder})

    def test_symlinks_and_hardlinks_cannot_supply_current_sources(self):
        path = self.root / history.DISPATCH
        actual = self.root / 'actual-dispatch'
        path.rename(actual)
        for link in ('symlink', 'hardlink'):
            with self.subTest(link=link):
                path.symlink_to(actual) if link == 'symlink' else os.link(actual, path)
                try:
                    with self.assertRaises(ValueError):
                        self.prepare()
                finally:
                    path.unlink()
        actual.rename(path)

    def test_every_physical_input_and_mode_is_rechecked_after_callbacks(self):
        for name in self.inputs:
            path = self.root / name
            for change in ('bytes', 'mode'):
                with self.subTest(name=name, change=change):
                    _, saved = self.prepare()
                    if change == 'bytes':
                        path.write_bytes(self.inputs[name][0] + b'\n')
                    else:
                        path.chmod(self.inputs[name][1] ^ 0o040)
                    try:
                        with self.assertRaises(ValueError):
                            history.verify_unchanged(saved)
                    finally:
                        path.write_bytes(self.inputs[name][0])
                        path.chmod(self.inputs[name][1])

    def test_all_three_private_projection_levels_reject_source_replacement(self):
        for level in range(3):
            with self.subTest(level=level):
                _, saved = self.prepare()
                selected = saved
                for _ in range(level):
                    selected = selected._legacy
                path = selected._projection_root / history.DISPATCH_TEST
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

    def test_retained_reader_still_rejects_the_new_physical_dispatch(self):
        with self.assertRaises(ValueError):
            retained.prepare(self.root, {history.BUILDER: self.inputs[history.BUILDER][0]})

    def test_original_runtime_dispatch_test_methods_are_byte_identical(self):
        old = self.restored[history.DISPATCH_TEST]
        new = self.inputs[history.DISPATCH_TEST][0]
        def methods(raw):
            lines = raw.splitlines(keepends=True)
            return {(node.name, method.name): b''.join(lines[method.lineno - 1:method.end_lineno])
                    for node in ast.parse(raw).body if isinstance(node, ast.ClassDef)
                    for method in node.body if isinstance(method, (ast.FunctionDef, ast.AsyncFunctionDef))}
        before, after = methods(old), methods(new)
        self.assertGreater(len(before), 0)
        self.assertEqual({key: after[key] for key in before}, before)
        self.assertEqual(set(after) - set(before), {
            ('RuntimeDispatchAdmissionTests',
             'test_foreign_function_lookup_cannot_precede_original_limits_or_metadata')})


class DispatchIdentityGenerationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        _, saved = generation.prepare(ROOT)
        try:
            current = saved.source8_builder_history
            cls.inputs = dict(saved._initial)
            cls.restored = dict(current._restored)
            cls.u21_sources = dict(current._legacy._restored)
            cls.original_sources = {
                history.DISPATCH: current._legacy._legacy._retained_dispatch,
                history.DISPATCH_TEST: current._legacy._legacy._retained_test_fixture,
            }
        finally:
            close_history(saved.source8_builder_history)

    def setUp(self):
        directory = tempfile.TemporaryDirectory(prefix='hia-dispatch-identity-generation-')
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name).resolve(strict=True)
        install(self.root, self.inputs)

    def prepare(self, *, take=Path.read_bytes):
        result, saved = generation.prepare(self.root, take=take)
        self.addCleanup(close_history, saved.source8_builder_history)
        return result, saved

    def test_current_generation_selects_the_complete_identity_history(self):
        _, saved = self.prepare()
        self.assertTrue(saved.source8_identity_dispatch)
        self.assertFalse(saved.source8_independent_dispatch)
        self.assertFalse(saved.source8_dispatch_binding)
        self.assertIs(type(saved.source8_builder_history), history.DispatchIdentityHistory)
        for name, expected in history.CURRENT.items():
            self.assertEqual(history.pin(saved.captures[name]), expected)
            self.assertEqual((self.root / name).read_bytes(), self.inputs[name][0])
        self.assertEqual(history.pin(saved.prior_sources[history.BUILDER]),
                         generation.PRIOR[history.BUILDER])
        generation.verify_unchanged(saved)

    def test_all_three_older_complete_domains_keep_their_original_readers(self):
        for name in (history.SELF, history.FIXTURE):
            (self.root / name).unlink()
        for independent, binding, sources in (
                (True, False, self.restored),
                (False, True, self.u21_sources),
                (False, False, self.original_sources)):
            with self.subTest(independent=independent, binding=binding):
                if not independent:
                    for name in (retained.SELF, retained.FIXTURE):
                        path = self.root / name
                        if path.exists():
                            path.unlink()
                for name, raw in sources.items():
                    (self.root / name).write_bytes(raw)
                _, saved = self.prepare()
                self.assertFalse(saved.source8_identity_dispatch)
                self.assertIs(saved.source8_independent_dispatch, independent)
                self.assertIs(saved.source8_dispatch_binding, binding)
                self.assertNotIn(history.SELF, saved.captures)
                self.assertNotIn(history.FIXTURE, saved.captures)
                generation.verify_unchanged(saved)

    def test_current_and_predecessor_dispatch_test_mixtures_are_rejected(self):
        for sources in (self.restored, self.u21_sources, self.original_sources):
            for name in history.CURRENT:
                path = self.root / name
                with self.subTest(reverted=name, source=history.pin(sources[name])):
                    path.write_bytes(sources[name])
                    try:
                        with self.assertRaises(ValueError):
                            self.prepare()
                    finally:
                        path.write_bytes(self.inputs[name][0])

    def test_generation_final_callback_rechecks_new_layer_physical_inputs(self):
        target = self.root / history.FIXTURE
        calls, trigger = [], [False, 0]
        def take(path):
            raw = path.read_bytes()
            calls.append(path)
            if trigger[0] and len(calls) == trigger[1]:
                self.assertNotEqual(path, target)
                target.write_bytes(self.inputs[history.FIXTURE][0] + b'\n')
            return raw
        _, saved = self.prepare(take=take)
        calls.clear()
        generation.verify_unchanged(saved)
        trigger[:] = [True, len(calls)]
        self.assertGreater(trigger[1], 0)
        calls.clear()
        with self.assertRaises(ValueError):
            generation.verify_unchanged(saved)

    def test_all_fifteen_unchanged_independent_controls_run_in_complete_predecessor_projection(self):
        current = (ROOT / _LEGACY_CONTROL).read_bytes()
        original = retained_control_source(current)
        self.assertEqual(history.pin(original), CONTROL_PINS[_LEGACY_CONTROL])
        self.assertEqual(retained_control_source(original), original)
        for changed in (current[:-1], current + b'\n',
                        current.replace(b'def load_tests(', b'def lost_tests(', 1)):
            with self.subTest(pin=history.pin(changed)), self.assertRaises(ValueError):
                retained_control_source(changed)
        suite = retained_independent_suite(ROOT)
        self.assertEqual(suite.countTestCases(), 15)
        stream = io.StringIO()
        result = unittest.TextTestRunner(stream=stream, verbosity=2).run(suite)
        self.assertEqual(result.testsRun, 15)
        self.assertEqual(suite.executed_original_tests, 15)
        self.assertEqual(result.skipped, [])
        self.assertTrue(result.wasSuccessful(), stream.getvalue())


if __name__ == '__main__':
    unittest.main()
