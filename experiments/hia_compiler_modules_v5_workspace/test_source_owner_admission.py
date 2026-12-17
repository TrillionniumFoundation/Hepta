"""Pure compiler-input and selection refusal controls; no image is loaded."""
from pathlib import Path
import json
import os
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from hepta.hia_module_import_scope import select_repository_namespaces, check_repository_imports
select_repository_namespaces()
from experiments.hia_compiler_modules_v5_workspace import owner_build, run_qualification
from hepta.hia_native_helpers import native_helpers_scope_active


class SourceOwnerAdmissionTests(unittest.TestCase):
    def synthetic_input(self, scope):
        compiler = b'explicitly synthetic compiler input, never mapped'
        record = {'schema': owner_build.SEED_SCHEMA, 'scope': scope,
                  'compiler_sha256': owner_build.digest(compiler), 'compiler_bytes': len(compiler),
                  'cold_report_sha256': None, 'cold_qualification_sha256': None,
                  'workspace_cold_qualified': False}
        return {'compiler-selection.json': owner_build.canonical(record), 'compiler.image.bin': compiler,
                'cold-report.json': b'null\n', 'cold-qualification.json': b'null\n'}

    def test_development_selection_refuses_an_unrelated_image(self):
        with self.assertRaisesRegex(ValueError, 'exact separately selected development compiler'):
            owner_build.validate_compiler_input(self.synthetic_input('EXPLICIT_DEVELOPMENT_COMPILER_REUSE'))

    def test_build_refuses_unrelated_compiler_before_output_or_bootstrap(self):
        with tempfile.TemporaryDirectory(prefix='hia-owner-build-refusal-') as temporary:
            folder = Path(temporary).resolve()
            compiler = folder / 'compiler.bin'
            compiler.write_bytes(b'explicitly unrelated bytes; never mapped')
            compiler.chmod(0o600)
            output = folder / 'owners'
            with patch.object(owner_build.observer, 'bootstrap',
                              side_effect=AssertionError('bootstrap must follow input admission')) as bootstrap:
                with self.assertRaisesRegex(ValueError, 'exact separately selected development compiler'):
                    owner_build.build_owners(compiler, output)
                bootstrap.assert_not_called()
            self.assertFalse(output.exists())

    def test_cold_selection_must_call_the_existing_strict_gate(self):
        files = self.synthetic_input('MATCHING_SOURCE_COLD_B3_REUSE_DEVELOPMENT_ONLY')
        with patch('tools.build_hia_json_preflight.admit_cold_build',
                   side_effect=ValueError('strict cold gate refused')) as gate:
            with self.assertRaisesRegex(ValueError, 'strict cold gate refused'):
                owner_build.validate_compiler_input(files)
            gate.assert_called_once_with(files['compiler.image.bin'], files['cold-report.json'])

    def test_incomplete_cold_does_not_follow_paths_or_fall_back_to_development(self):
        with tempfile.TemporaryDirectory(prefix='hia-cold-refusal-') as temporary:
            folder = Path(temporary).resolve()
            cold = folder / 'failed.json'
            cold.write_text(json.dumps({'status': 'FAIL', 'nested_report': '/must-not-be-opened'}))
            cold.chmod(0o600)
            output = folder / 'qualification'
            with patch.object(owner_build, 'compiler_inputs', side_effect=AssertionError('must not be called')):
                with self.assertRaisesRegex(ValueError, 'completed cold report required; no development fallback'):
                    run_qualification.run(output, cold_report=cold)
            self.assertFalse(output.exists())


    def cold_fixture(self, folder, padding=0, *, failed_check=False, wrong_sources=False):
        compiler = folder / 'B3.image.bin'
        compiler.write_bytes(b'synthetic compiler bytes; this test never maps them')
        compiler.chmod(0o600)
        image_sha = owner_build.digest(compiler.read_bytes())
        nested = folder / 'qualification.json'
        document = {
            'schema': 'hepta.hia.selfhost-qualification.v6',
            'status': 'SELF_HOSTED_FIXED_CORE_PASS', 'profile': 'synthetic-source-test',
            'source_manifest': {'fixture': 'mismatch' if wrong_sources else 'only'},
            'checks': {'retained_control': not failed_check},
            'generations': [{'produced_sha256': image_sha, 'produced_image': str(compiler)} for _ in range(3)],
            'retained_observation': 'x' * padding}
        nested.write_bytes(owner_build.canonical(document))
        nested.chmod(0o600)
        cold = folder / 'cold.json'
        cold.write_bytes(owner_build.canonical({
            'status': 'COLD_SELFHOST_REPLAY_PASS', 'profile': 'synthetic-source-test',
            'source_manifest': {'fixture': 'only'}, 'qualification_wall_limit_seconds': 180,
            'cleanup_wall_limit_seconds': 3, 'nested_report': str(nested),
            'nested_report_sha256': owner_build.digest(nested.read_bytes())}))
        cold.chmod(0o600)
        return compiler, cold, nested

    def test_complete_large_cold_report_reaches_original_input_admission(self):
        with tempfile.TemporaryDirectory(prefix='hia-large-cold-report-') as temporary:
            folder = Path(temporary).resolve()
            compiler, cold, nested = self.cold_fixture(folder, 8 << 20)
            with patch('tools.build_hia_json_preflight.admit_cold_build', return_value=None) as gate:
                files, captures = owner_build.compiler_inputs(compiler, cold)
                self.assertEqual(files['cold-qualification.json'], nested.read_bytes())
                self.assertGreater(len(files['cold-qualification.json']), 8 << 20)
                self.assertEqual(gate.call_count, 2)
                for captured in captures:
                    captured.recheck()
                with patch.object(owner_build, 'build_owners',
                                  side_effect=RuntimeError('stop after original cold input admission')) as builder:
                    with self.assertRaisesRegex(RuntimeError, 'stop after original cold input admission'):
                        run_qualification.run(folder / 'output', cold_report=cold)
                    self.assertEqual(builder.call_args.args[0], compiler)
            nested.write_bytes(nested.read_bytes().replace(b'retained_control', b'mutated__control'))
            with self.assertRaises(ValueError):
                captures[2].recheck()

    def test_only_the_complete_qualification_member_has_the_larger_bound(self):
        with tempfile.TemporaryDirectory(prefix='hia-cold-member-bounds-') as temporary:
            folder = Path(temporary).resolve()
            raw = b'x' * ((8 << 20) + 1)
            for name in ('cold-qualification.json', 'native-result.json'):
                path = folder / name
                path.write_bytes(raw)
                path.chmod(0o600)
            self.assertEqual(owner_build.capture_member(folder, 'cold-qualification.json').raw, raw)
            with self.assertRaisesRegex(ValueError, 'bounded regular file custody required'):
                owner_build.capture_member(folder, 'native-result.json')
            image = folder / 'large.image.bin'
            image.write_bytes(b'x' * (owner_build.LIMIT + 1))
            image.chmod(0o600)
            with self.assertRaisesRegex(ValueError, 'bounded regular file custody required'):
                owner_build.compiler_inputs(image, None)

    def test_qualification_bound_is_enforced_before_reading(self):
        with tempfile.TemporaryDirectory(prefix='hia-cold-report-overflow-') as temporary:
            folder = Path(temporary).resolve()
            path = folder / 'cold-qualification.json'
            with path.open('wb') as stream:
                stream.truncate(owner_build.COLD_QUALIFICATION_BYTES + 1)
            path.chmod(0o600)
            with self.assertRaisesRegex(ValueError, 'bounded regular file custody required'):
                owner_build.capture_member(folder, path.name)

    def test_large_bound_keeps_nested_check_and_source_binding(self):
        for control in ('failed_check', 'wrong_sources'):
            with self.subTest(control=control), tempfile.TemporaryDirectory(prefix='hia-nested-binding-') as temporary:
                folder = Path(temporary).resolve()
                compiler, cold, _nested = self.cold_fixture(folder, **{control: True})
                with patch('tools.build_hia_json_preflight.admit_cold_build', return_value=None):
                    with self.assertRaisesRegex(ValueError, 'completed cold B3/report/source binding differs'):
                        owner_build.compiler_inputs(compiler, cold)



    @unittest.skipUnless(hasattr(os, 'mkfifo') and hasattr(os, 'O_NONBLOCK'), 'POSIX FIFO custody control')
    def test_fifo_input_is_rejected_without_waiting_for_a_writer(self):
        with tempfile.TemporaryDirectory(prefix='hia-owner-fifo-refusal-') as temporary:
            fifo = Path(temporary).resolve() / 'input.fifo'
            os.mkfifo(fifo, 0o600)
            code = (
                "import pathlib,sys\n"
                "sys.path.insert(0,sys.argv[1])\n"
                "from experiments.hia_compiler_modules_v5_workspace.owner_selection import capture_file\n"
                "try: capture_file(pathlib.Path(sys.argv[2]),64)\n"
                "except ValueError as error:\n"
                " assert str(error)=='bounded regular file custody required'\n"
                "else: raise AssertionError('FIFO was admitted')\n")
            child = subprocess.run([sys.executable, '-I', '-B', '-c', code, str(ROOT), str(fifo)],
                                   capture_output=True, timeout=5)
            self.assertEqual(child.returncode, 0, child.stderr.decode(errors='replace'))


if __name__ == '__main__':
    if native_helpers_scope_active() or any(key.startswith('HEPTA_HIA_') for key in os.environ):
        raise ValueError('pure controls refuse ambient native scopes')
    check_repository_imports()
    unittest.main(verbosity=2)
