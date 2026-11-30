"""Physical custody and restoration controls for the single hosted source case."""
from pathlib import Path
import os
import stat
import subprocess
import unittest
from unittest.mock import patch

from tests import hia_loaded_source_ordinary_fixture as fixture
from tests import test_hia_verified_source as retained
from tools import hia_selfhost_program_reference as reference


class OrdinarySourceFixtureTests(unittest.TestCase):
    def setUp(self):
        self.root = retained.ROOT
        self.environment = {key: value for key, value in os.environ.items()
                            if key.startswith('HEPTA_HIA_')}
        self.run = subprocess.run
        retained.VerifiedSourceBindingTests.setUpClass()
        self.addCleanup(retained.VerifiedSourceBindingTests.doClassCleanups)
        self.case = retained.VerifiedSourceBindingTests(fixture.METHOD)
        self.private = []
        self.addCleanup(self._restored)

    def _restored(self):
        self.assertEqual(retained.ROOT, self.root)
        self.assertIs(subprocess.run, self.run)
        self.assertIsNone(reference._ACTIVE.get())
        self.assertEqual({key: value for key, value in os.environ.items()
                          if key.startswith('HEPTA_HIA_')}, self.environment)
        self.assertTrue(all(not path.exists() for path in self.private))

    def _invoke(self):
        return getattr(self.case, fixture.METHOD)()

    def _child_double(self, action=None):
        # These doubles test fixture boundaries; the original 28-method gate
        # separately executes the unchanged real Python child.
        def child(command, **options):
            owner = reference._ACTIVE.get()
            self.assertEqual(owner.purpose, 'ordinary-source')
            self.private.append(owner.private)
            self.assertEqual(command[:4], [os.sys.executable, '-I', '-B', '-c'])
            self.assertEqual(options, {'capture_output': True, 'text': True, 'timeout': 60})
            self.assertIn(repr(str(owner.private)), command[4])
            self.assertFalse(any(key.startswith('HEPTA_HIA_') for key in os.environ))
            self.assertEqual((owner.private / 'hepta/hia_program_native.py').read_bytes(),
                             (fixture.ROOT / reference.REFERENCE).read_bytes())
            if action is not None:
                action(owner)
            return subprocess.CompletedProcess(command, 0, '', '')
        return child

    def _physical(self, name):
        path = fixture.ROOT / name
        raw = path.read_bytes()
        mode = stat.S_IMODE(path.stat().st_mode)
        self.addCleanup(path.chmod, mode)
        self.addCleanup(path.write_bytes, raw)
        return path, raw, mode

    def test_real_unchanged_child_uses_complete_private_coordinator(self):
        self._invoke()
        evidence = self.case._hia_ordinary_source_reference
        self.assertEqual(evidence['scope'], 'EXPLICIT_HOSTED_ORDINARY_SOURCE_TEST')
        self.assertEqual(evidence['original_test']['sha256'], fixture.ORIGINAL_SHA256)
        self.assertEqual(evidence['source_fixture']['sha256'], reference.REFERENCE_SHA256)
        self.assertEqual(evidence['child']['returncode'], 0)
        self.assertEqual(evidence['child']['timeout'], 60)
        self.assertEqual(set(evidence['extra_private_resources']), set(fixture.RESOURCE_INPUTS))
        self.assertFalse(evidence['current_public_native_route_replaced'])
        self.assertFalse(evidence['whole_native_stack_qualified'])

    def test_original_environment_and_globals_survive_child_exception(self):
        def fail(owner):
            raise RuntimeError('original child failed')
        with patch.object(subprocess, 'run', self._child_double(fail)):
            with self.assertRaisesRegex(RuntimeError, 'original child failed'):
                self._invoke()

    def test_selected_manifests_are_isolated_and_restored(self):
        with patch.dict(os.environ, {'HEPTA_HIA_NATIVE_BUILD_MANIFEST': '/held-native-build',
                                     'HEPTA_HIA_HEAP_BOUND_MANIFEST': '/held-heap'}):
            before = dict(os.environ)
            with patch.object(subprocess, 'run', self._child_double()):
                self._invoke()
            self.assertEqual(dict(os.environ), before)

    def test_unknown_whole_coordinator_refuses_before_child(self):
        path, raw, _ = self._physical(reference.REFERENCE)
        path.write_bytes(raw + b'\n# unknown coordinator\n')
        with patch.object(subprocess, 'run', side_effect=AssertionError('child entered')):
            with self.assertRaisesRegex(ValueError, 'complete fixed coordinator'):
                self._invoke()

    def test_executed_reader_change_before_first_use_refuses(self):
        path, raw, _ = self._physical('tests/hia_loaded_source_ordinary_fixture.py')
        path.write_bytes(raw + b'\n# changed loaded reader\n')
        with patch.object(subprocess, 'run', side_effect=AssertionError('child entered')):
            with self.assertRaisesRegex(ValueError, 'executing fixture source'):
                self._invoke()

    def test_private_coordinator_late_bytes_refuse(self):
        def mutate(owner):
            path = owner.private / 'hepta/hia_program_native.py'
            path.chmod(0o600)
            path.write_bytes(path.read_bytes() + b'\n# private drift\n')
        with patch.object(subprocess, 'run', self._child_double(mutate)):
            with self.assertRaises((ValueError, RuntimeError)):
                self._invoke()

    def test_current_abi_late_mode_refuses(self):
        path, _, mode = self._physical('docs/HIA_CORE_LOWERING_ABI.json')
        with patch.object(subprocess, 'run', self._child_double(lambda owner: path.chmod(mode ^ 0o040))):
            with self.assertRaisesRegex(ValueError, r'^E_HIA_CURRENT_CHECKER_SOURCE: checker source changed: docs/HIA_CORE_LOWERING_ABI\.json$'):
                self._invoke()

    def test_last_cleanup_callback_cannot_change_an_early_current_resource(self):
        path, raw, _ = self._physical('docs/HIA_CORE_EMITTER_ABI.json')
        def mutate(owner):
            original = owner.close
            def late():
                original()
                path.write_bytes(raw + b'\n')
            owner.close = late
        with patch.object(subprocess, 'run', self._child_double(mutate)):
            with self.assertRaisesRegex(ValueError, 'during final cleanup'):
                self._invoke()

    def test_original_child_code_replacement_is_rejected(self):
        child = retained.VerifiedSourceBindingTests.child
        old = child.__code__
        def altered(self, source, *, probe=False):
            raise AssertionError('unreviewed child entered')
        try:
            child.__code__ = altered.__code__
            with self.assertRaisesRegex(ValueError, 'executed retained method'):
                self._invoke()
        finally:
            child.__code__ = old

    def test_late_root_and_environment_changes_restore_original_values(self):
        def mutate(owner):
            retained.ROOT = Path('/unknown-source-root')
            os.environ['HEPTA_HIA_UNKNOWN_MANIFEST'] = '/unexpected'
        with patch.object(subprocess, 'run', self._child_double(mutate)):
            with self.assertRaisesRegex(ValueError, 'environment changed'):
                self._invoke()


    def test_last_cleanup_callback_cannot_change_complete_hepta_capture(self):
        path, raw, _ = self._physical('hepta/hia_opcodes.py')
        def mutate(owner):
            self.assertIn('hepta/hia_opcodes.py', owner.sources.raw)
            original = owner.close
            def late():
                original()
                path.write_bytes(raw + b'\n# late hepta source drift\n')
            owner.close = late
        with patch.object(subprocess, 'run', self._child_double(mutate)):
            with self.assertRaisesRegex(
                    ValueError, r'ordinary fixture input changed during final cleanup: .*/hepta/hia_opcodes\.py$'):
                self._invoke()

    def test_last_cleanup_callback_cannot_change_reference_reader(self):
        path, raw, _ = self._physical('tools/hia_selfhost_program_reference.py')
        def mutate(owner):
            original = owner.close
            def late():
                original()
                path.write_bytes(raw + b'\n# late hosted reader drift\n')
            owner.close = late
        with patch.object(subprocess, 'run', self._child_double(mutate)):
            with self.assertRaisesRegex(
                    ValueError, r'ordinary fixture input changed during final cleanup: .*/tools/hia_selfhost_program_reference\.py$'):
                self._invoke()


if __name__ == '__main__':
    unittest.main()
