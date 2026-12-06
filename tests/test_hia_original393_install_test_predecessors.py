"""Current wheel fixtures retain their complete fixed source-data predecessors."""
import ast
from hashlib import sha1
from pathlib import Path
import tempfile
import unittest

from tools import hia_current_source_generation as generation
from tools import hia_native_cold_caller_history as cold


ROOT = Path(__file__).resolve().parents[1]


class Original393InstallTestPredecessorTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix='hia-original393-install-tests-')
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.names = {generation.SELF, generation.ENGINE, generation.ORIGINAL393_INSTALL_FIXTURE,
                      *generation.ORIGINAL393_INSTALL_TESTS}
        self.physical = {name: (ROOT / name).read_bytes() for name in self.names}
        for name, raw in self.physical.items():
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw)
            path.chmod(0o644)

    def prepare(self, names=None):
        history = generation.PhysicalHistory(self.root, Path.read_bytes)
        restored, review = generation._original393_install_test_predecessors(
            history, self.names if names is None else names)
        return restored, review, history

    def test_both_current_wheel_fixtures_restore_the_unchanged_131_source_authority(self):
        restored, review, history = self.prepare()
        self.assertEqual(set(restored), set(generation.ORIGINAL393_INSTALL_TESTS))
        for name, raw in restored.items():
            self.assertEqual(generation.pin(raw), cold.KNOWN_CURRENT[name])
            self.assertEqual((self.root / name).read_bytes(), self.physical[name])
            self.assertEqual(review['complete_physical_sources'][name],
                             generation.pin(self.physical[name]))
            self.assertEqual(review['git_blobs'][name]['original'],
                sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest())
        self.assertTrue(review['complete_inverse_and_forward_replay_verified'])
        for key in ('original_fixed_131_authority_modified', 'current_test_modules_rewritten',
                    'current_test_controls_executed_by_historical_view', 'native_product_execution_claimed'):
            self.assertFalse(review[key])
        generation._terminal_physical(history)

    def test_missing_changed_or_intermediate_inputs_are_refused(self):
        restored, _, _ = self.prepare()
        for name, raw in self.physical.items():
            path = self.root / name
            mutations = {'missing': None, 'changed': raw + b'\n'}
            if name in restored:
                mutations['historical_as_current'] = restored[name]
            for kind, changed in mutations.items():
                with self.subTest(path=name, variant=kind):
                    try:
                        if changed is None:
                            path.unlink()
                        else:
                            path.write_bytes(changed)
                        with self.assertRaises((ValueError, OSError)):
                            self.prepare()
                    finally:
                        path.write_bytes(raw)
                        path.chmod(0o644)

    def test_partial_declared_group_cannot_silently_omit_a_wheel_fixture(self):
        for name in self.names:
            with self.subTest(omitted=name), self.assertRaisesRegex(ValueError, 'complete declared group'):
                self.prepare(self.names - {name})
        restored, review, _ = self.prepare(set())
        self.assertEqual(restored, {})
        self.assertIsNone(review)

    def test_terminal_readback_refuses_each_changed_input_and_mode(self):
        for name, raw in self.physical.items():
            for kind in ('bytes', 'mode'):
                _, _, history = self.prepare()
                path = self.root / name
                try:
                    if kind == 'bytes':
                        path.write_bytes(raw + b'\n')
                    else:
                        path.chmod(0o600)
                    with self.subTest(path=name, variant=kind), self.assertRaises(ValueError):
                        generation._terminal_physical(history)
                finally:
                    path.write_bytes(raw)
                    path.chmod(0o644)

    def test_original_compiler_test_bodies_and_current_generation_index_controls_are_preserved(self):
        name = 'tests/test_hia_cold_compiler.py'
        physical = (ROOT / name).read_bytes()
        original = generation.original_native_cold_ci_source(name, physical)
        def methods(raw):
            return {node.name: ast.dump(node, include_attributes=False)
                    for node in ast.walk(ast.parse(raw)) if isinstance(node, ast.FunctionDef)
                    and node.name.startswith('test_')}
        self.assertEqual(methods(original), methods(physical))
        self.assertEqual(len(methods(original)), 10)
        import_line = (b'from tests.test_hia_native_cold_generation_index '
                       b'import NativeColdGenerationIndexTests\n')
        self.assertIn(import_line, physical)
        self.assertNotIn(import_line, original)
        self.assertEqual(len(methods((ROOT / 'tests/test_hia_native_cold_generation_index.py').read_bytes())), 14)
        self.assertEqual((ROOT / name).read_bytes(), physical)
        for changed in (original, physical + b'\n'):
            with self.assertRaises(ValueError):
                generation.original_native_cold_ci_source(name, changed)

    def test_journal_d3_toolchain_words_restore_only_the_complete_reviewed_predecessor(self):
        path = ROOT / generation.JOURNAL_TOOLCHAIN_SOURCE
        physical = path.read_bytes()
        original, review = generation.journal_toolchain_source_predecessor(physical)
        self.assertEqual(generation.pin(physical), generation.JOURNAL_TOOLCHAIN_CURRENT)
        self.assertEqual(generation.pin(original),
                         generation.RETAINED_STORE_CURRENT[generation.JOURNAL_TOOLCHAIN_SOURCE])
        self.assertEqual(review['changed_compiler_identity_words'], 4)
        self.assertFalse(review['physical_capture_rewritten'])
        self.assertFalse(review['current_product_execution_qualified'])
        self.assertEqual(generation.journal_toolchain_source_predecessor(original), (original, None))
        for variable, old, new in generation.JOURNAL_TOOLCHAIN_PIN_WORDS:
            prefix = b'  ' + variable + b':u64 = const() {"value":'
            reverted = physical.replace(prefix + new + b'}\n', prefix + old + b'}\n', 1)
            self.assertNotEqual(reverted, physical)
            with self.subTest(word=variable), self.assertRaisesRegex(ValueError, 'physical source differs'):
                generation.journal_toolchain_source_predecessor(reverted)
        with self.assertRaises(ValueError):
            generation.journal_toolchain_source_predecessor(physical + b'\n')
        self.assertEqual(path.read_bytes(), physical)


if __name__ == '__main__':
    unittest.main()
