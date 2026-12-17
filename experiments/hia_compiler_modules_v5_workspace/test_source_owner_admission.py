"""Pure compiler-input and selection refusal controls; no image is loaded."""
from pathlib import Path
import json
import os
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


if __name__ == '__main__':
    if native_helpers_scope_active() or any(key.startswith('HEPTA_HIA_') for key in os.environ):
        raise ValueError('pure controls refuse ambient native scopes')
    check_repository_imports()
    unittest.main(verbosity=2)
