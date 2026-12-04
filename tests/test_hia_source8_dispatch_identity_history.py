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
        _, saved = self.prepare()
        controls = {name: retained._physical(ROOT, ROOT / name) for name in CONTROL_PINS}
        for name, (raw, _) in controls.items():
            self.assertEqual(history.pin(raw), CONTROL_PINS[name])
        directory = tempfile.TemporaryDirectory(prefix='hia-original-independent-controls-')
        self.addCleanup(directory.cleanup)
        projection = Path(directory.name).resolve(strict=True)
        predecessor = dict(saved._initial)
        for name, raw in self.restored.items():
            predecessor[name] = (raw, predecessor[name][1])
        # Every retained reader input was Git100644 at the fixed e7f source.
        # Recreate that historical mode domain explicitly: the unchanged tests
        # use chmod(0600) as their mutation, including under a host umask of077.
        # Current physical source modes remain captured and checked separately.
        for name in (retained.SELF, retained.FIXTURE, *retained.AUTHORITIES, *retained.CURRENT):
            predecessor[name] = (predecessor[name][0], 0o644)
        install(projection, predecessor | controls)
        name = 'tests/test_hia_source8_independent_dispatch_history.py'
        module = types.ModuleType('retained_source8_independent_controls')
        module.__file__ = str(projection / name)
        exec(compile(controls[name][0], str(projection / name), 'exec', dont_inherit=True),
             module.__dict__)
        module.ROOT = projection
        suite = unittest.TestSuite([
            unittest.defaultTestLoader.loadTestsFromTestCase(module.IndependentDispatchHistoryTests),
            unittest.defaultTestLoader.loadTestsFromTestCase(module.IndependentDispatchGenerationTests),
        ])
        self.assertEqual(suite.countTestCases(), 15)
        stream = io.StringIO()
        result = unittest.TextTestRunner(stream=stream, verbosity=2).run(suite)
        self.assertEqual(result.testsRun, 15)
        self.assertEqual(result.skipped, [])
        self.assertTrue(result.wasSuccessful(), stream.getvalue())
        generation.verify_unchanged(saved)
        for name, row in controls.items():
            self.assertEqual(retained._physical(ROOT, ROOT / name), row)
            self.assertEqual(retained._physical(projection, projection / name), row)


class DispatchIdentityPackagingTests(unittest.TestCase):
    """The complete Source8 reader remains executable after source extraction."""

    NEW_MEMBERS = (
        'tools/hia_source8_dispatch_identity_history.py',
        'tests/fixtures/hia_source8_dispatch_identity_history_v1.json',
        'tests/test_hia_source8_dispatch_identity_history.py',
    )

    def captured(self):
        _, saved = history.prepare(ROOT,
            {history.BUILDER: (ROOT / history.BUILDER).read_bytes()})
        try:
            members = dict(saved._initial)
        finally:
            close_history(saved)
        for name in self.NEW_MEMBERS:
            path = ROOT / name
            members[name] = (path.read_bytes(), path.stat().st_mode & 0o777)
        return members

    def selected(self):
        import json
        from tools.hia_native_sdist import REQUIRED
        # ColdSourceDistribution.make_release_tree adds native contract and
        # frontend inputs to the ordinary explicit manifest/package selection.
        declared = {line.removeprefix('include ')
                    for line in (ROOT / 'MANIFEST.in').read_text().splitlines()
                    if line.startswith('include ')}
        native = json.loads((ROOT / 'docs/HIA_SELFHOST_CORE_SUPPORT.json').read_bytes())
        package = {path.relative_to(ROOT).as_posix()
                   for path in (ROOT / 'hepta').rglob('*.py')}
        return declared | set(native['source_identity']['files']) | set(REQUIRED) | package

    def test_complete_source8_history_is_reachable_from_source_archive_selection(self):
        from tests.test_hia_agent_installed_resources import SDIST_SUPPORT_FILES
        members = self.captured()
        self.assertEqual(set(members) - self.selected(), set())
        self.assertLessEqual(set(self.NEW_MEMBERS), set(SDIST_SUPPORT_FILES))

    def test_archive_extraction_replays_history_without_checkout_or_missing_member_fallback(self):
        import json
        import subprocess
        import sys
        import tarfile

        members = self.captured()
        self.assertEqual(set(members) - self.selected(), set())
        with tempfile.TemporaryDirectory(prefix='hia-source8-archive-') as temporary:
            directory = Path(temporary).resolve()
            archive_path = directory / 'source8-history.tar'
            with tarfile.open(archive_path, 'w') as archive:
                for name, (raw, mode) in sorted(members.items()):
                    member = tarfile.TarInfo(name)
                    member.size, member.mode = len(raw), mode
                    archive.addfile(member, io.BytesIO(raw))
            extracted = directory / 'extracted'
            extracted.mkdir()
            with tarfile.open(archive_path, 'r') as archive:
                self.assertEqual(set(archive.getnames()), set(members))
                archive.extractall(extracted, filter='data')
            for name, (raw, mode) in members.items():
                path = extracted / name
                self.assertEqual(path.read_bytes(), raw)
                self.assertEqual(path.stat().st_mode & 0o777, mode)
            unrelated = directory / 'unrelated-working-directory'
            unrelated.mkdir()
            code = (
                "import json,sys\n"
                "from pathlib import Path\n"
                "root=Path(sys.argv[1]).resolve();sys.path.insert(0,str(root))\n"
                "from tools import hia_source8_dispatch_identity_history as h\n"
                "assert Path(h.__file__).resolve().is_relative_to(root)\n"
                "result,saved=h.prepare(root,{h.BUILDER:(root/h.BUILDER).read_bytes()})\n"
                "try:\n"
                " h.verify_unchanged(saved)\n"
                " assert h.pin(result[h.BUILDER])==h.BUILDER_PRIOR\n"
                " review=saved.review()\n"
                " assert review['full_inverse_and_forward_replay'] is True\n"
                " for name,module in tuple(sys.modules.items()):\n"
                "  if name.startswith(('tools.','tests.')) and getattr(module,'__file__',None):\n"
                "   assert Path(module.__file__).resolve().is_relative_to(root),name\n"
                " print(json.dumps({'full_inverse_and_forward_replay':True,\n"
                "  'physical_capture_rewritten':review['physical_capture_rewritten'],\n"
                "  'current_product_execution_qualified':review['current_product_execution_qualified']}))\n"
                "finally:h._close(saved)\n"
            )
            def run():
                return subprocess.run(
                    [sys.executable, '-I', '-S', '-B', '-c', code, str(extracted)],
                    cwd=unrelated, env={'PATH': '', 'LANG': 'C', 'LC_ALL': 'C',
                                       'PYTHONDONTWRITEBYTECODE': '1'},
                    capture_output=True, text=True, timeout=30)
            actual = run()
            self.assertEqual(actual.returncode, 0, actual.stderr)
            self.assertEqual(json.loads(actual.stdout), {
                'full_inverse_and_forward_replay': True,
                'physical_capture_rewritten': False,
                'current_product_execution_qualified': False,
            })
            # A source checkout or site package must not supply a removed input.
            for name in self.NEW_MEMBERS[:2]:
                with self.subTest(missing=name):
                    path = extracted / name
                    raw, mode = members[name]
                    path.unlink()
                    try:
                        rejected = run()
                        self.assertNotEqual(rejected.returncode, 0)
                        self.assertTrue(rejected.stderr)
                    finally:
                        path.write_bytes(raw)
                        path.chmod(mode)



if __name__ == '__main__':
    unittest.main()
