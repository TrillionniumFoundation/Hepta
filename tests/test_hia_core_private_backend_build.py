"""Build admission and filesystem controls. These tests never call native code.

HIA_CORE_BUILD_TEST_SEED optionally supplies the exact retained current compiler
for the complete --check-inputs path. No test invents a valid native seed.
"""
from __future__ import annotations

from contextlib import redirect_stderr, redirect_stdout
from hashlib import sha256
import importlib.util
import io
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile
import types
import unittest
from unittest.mock import patch


ROOT = Path(__file__).absolute().parents[1]
SPEC = importlib.util.spec_from_file_location(
    'hia_private_backend_build_under_test', ROOT / 'tools/build_hia_core_private_backend.py')
BUILD = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = BUILD
SPEC.loader.exec_module(BUILD)


class BuildAdmissionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='hia-build-data-only-')
        self.addCleanup(self.temp.cleanup)
        self.directory = Path(self.temp.name)
        self.seed = self.directory / 'wrong-seed.flat'
        self.seed.write_bytes(b'not the retained native compiler\n')

    def copy_source(self):
        target = self.directory / 'source'
        for relative in (*BUILD.INPUT_PATHS, BUILD.PROFILE_PATH, 'tools/build_hia_core_private_backend.py'):
            path = target / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes((ROOT / relative).read_bytes())
        return target

    def test_wrong_seed_is_refused_before_output_creation(self):
        output = self.directory / 'output'
        with self.assertRaisesRegex(ValueError, 'complete build input pin differs'):
            BUILD.prepare(ROOT, self.seed, output)
        self.assertFalse(output.exists())

    def test_altered_source_is_refused_before_seed_or_native_loading(self):
        root = self.copy_source()
        path = root / BUILD.OBJECT_SOURCE
        raw = path.read_bytes()
        path.write_bytes(raw[:-1] + b' ')
        with self.assertRaisesRegex(ValueError, BUILD.OBJECT_SOURCE):
            BUILD.prepare(root, self.seed, self.directory / 'output')
        self.assertFalse((self.directory / 'output').exists())

    def test_changed_profile_cannot_rebind_the_seed(self):
        root = self.copy_source()
        path = root / BUILD.PROFILE_PATH
        profile = json.loads(path.read_bytes())
        profile['seed'] = BUILD.pin(self.seed.read_bytes())
        path.write_text(json.dumps(profile), encoding='utf-8')
        with self.assertRaisesRegex(ValueError, 'build profile identity differs'):
            BUILD.prepare(root, self.seed)

    def test_source_symlink_is_refused(self):
        root = self.copy_source()
        path = root / BUILD.CORE_SOURCE
        path.unlink()
        path.symlink_to(ROOT / BUILD.CORE_SOURCE)
        with self.assertRaisesRegex(ValueError, 'without symbolic links'):
            BUILD.prepare(root, self.seed)

    def test_hardlinked_input_is_refused(self):
        alias = self.directory / 'another-seed.flat'
        os.link(self.seed, alias)
        with self.assertRaisesRegex(ValueError, 'single-link'):
            BUILD.bind(self.seed)

    def test_parent_traversal_is_refused(self):
        with self.assertRaisesRegex(ValueError, 'parent traversal'):
            BUILD.bind(self.directory / 'unused' / '..' / self.seed.name)

    def test_existing_output_directory_is_not_reused(self):
        output = self.directory / 'already-created'
        output.mkdir()
        with self.assertRaisesRegex(ValueError, 'new directory'):
            BUILD.check_output(output)
        self.assertEqual(list(output.iterdir()), [])

    def test_existing_output_file_is_not_replaced(self):
        with self.assertRaisesRegex(ValueError, 'new directory'):
            BUILD.check_output(self.seed)
        self.assertEqual(self.seed.read_bytes(), b'not the retained native compiler\n')

    def test_symbolic_output_parent_is_refused(self):
        alias = self.directory / 'linked-parent'
        alias.symlink_to(self.directory, target_is_directory=True)
        with self.assertRaisesRegex(ValueError, 'without symbolic links'):
            BUILD.check_output(alias / 'output')

    def test_storage_shortfall_does_not_create_output(self):
        output = self.directory / 'output'
        usage = shutil.disk_usage(self.directory)
        shortage = type(usage)(usage.total, usage.total, BUILD.MINIMUM_FREE_BYTES - 1)
        with patch.object(BUILD.shutil, 'disk_usage', return_value=shortage):
            with self.assertRaisesRegex(ValueError, '192 MiB'):
                BUILD.check_output(output)
        self.assertFalse(output.exists())

    def test_unsupported_platform_is_refused_before_source_loading(self):
        with patch.object(BUILD.sys, 'platform', 'darwin'):
            with self.assertRaisesRegex(ValueError, 'Linux x86-64'):
                BUILD.prepare(self.directory / 'missing-source', self.seed)

    def test_full_input_mutation_is_caught_by_postflight(self):
        item = BUILD.bind(self.seed)
        raw = self.seed.read_bytes()
        self.seed.write_bytes(raw[:-1] + b'!')
        with self.assertRaisesRegex(ValueError, 'changed after preflight'):
            item.recheck()

    def test_readers_do_not_replace_the_real_hepta_package(self):
        profile = json.loads((ROOT / BUILD.PROFILE_PATH).read_bytes())
        inputs = {row['path']: BUILD.bind(ROOT / row['path'],
                  {key: row[key] for key in ('bytes', 'sha256')}) for row in profile['inputs']}
        sentinel = types.ModuleType('hepta')
        with patch.dict(sys.modules, {'hepta': sentinel}):
            before = set(sys.modules)
            with BUILD.dependencies(inputs) as dependencies:
                self.assertIs(sys.modules['hepta'], sentinel)
                self.assertFalse(hasattr(dependencies, 'owner'))
                self.assertFalse(hasattr(dependencies, 'calls'))
                self.assertEqual(dependencies.packet.PROFILE, BUILD.PROFILE)
            self.assertIs(sys.modules['hepta'], sentinel)
            self.assertFalse(any(name.startswith('_hia_core_build_') for name in set(sys.modules) - before))

    @unittest.skipUnless(os.environ.get('HIA_CORE_BUILD_TEST_SEED'), 'retained native seed not supplied')
    def test_complete_check_inputs_path_never_enters_build(self):
        seed = Path(os.environ['HIA_CORE_BUILD_TEST_SEED'])
        output = self.directory / 'not-created'
        stdout, stderr = io.StringIO(), io.StringIO()
        with patch.object(BUILD, 'build', side_effect=AssertionError('data-only check entered native build')):
            with redirect_stdout(stdout), redirect_stderr(stderr):
                code = BUILD.main(['--seed', str(seed), '--output', str(output), '--check-inputs'])
        self.assertEqual(code, 0, stderr.getvalue())
        observed = json.loads(stdout.getvalue())
        self.assertEqual(observed['status'], 'INPUTS_CHECKED_DATA_ONLY')
        self.assertEqual(observed['native_calls_started'], 0)
        self.assertEqual(set(observed['packets']), set(BUILD.PACKET_NAMES))
        self.assertEqual(observed['seed']['sha256'], sha256(seed.read_bytes()).hexdigest())
        self.assertFalse(output.exists())


if __name__ == '__main__':
    unittest.main()
