"""Recovery successor controls: real Git custody, stubbed construction only.

The prior unpublished 12-method file is unavailable after the local reset.
These are newly authored controls, never claimed as a recovery of those bytes.
Synthetic cold records below do not pass actual cold admission. Compilation,
policy construction and transport are deliberately stubbed; no HIA or generated
machine code is executed. The existing component custody/Git implementation is
real, and its original 15-method test file remains byte-for-byte unchanged.
"""
from hashlib import sha256
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import types
import unittest
from unittest import mock

import tools
from tools import hia_component_input_custody as ORIGINAL_CUSTODY


BUILDER = Path(os.environ.get('HIA_CONTINUATION_CUSTODY_CONTROL_BUILDER',
                              Path(__file__).resolve().parents[1] /
                              'tools/build_hia_native_continuation.py'))
HELPER_BYTES = Path(ORIGINAL_CUSTODY.__file__).read_bytes()


class NativeContinuationInputCustodyRecoveryTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix='hia-custody-recovery-')
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()
        self.resources = tuple('examples/hia_bootstrap/' + name + '.hepta' for name in
                               ('continuation_policy', 'continuation_packer',
                                'continuation_inprocess_packer'))
        self.abi_name = 'data/control-abi.json'
        self.pool_name = 'examples/hia_bootstrap/execution_observation_pool.hepta'
        self.host_names = ('tools/build_hia_native_continuation.py',
            'hepta/hia_native_continuation.py', 'hepta/hia_native_continuation_selection.py',
            'hepta/hia_native_continuation_inprocess.py', 'hepta/hia_native_helpers.py',
            'hepta/hia_core_lowering_native.py')
        self.native_names = self.resources + (self.abi_name, self.pool_name,
            'tools/hia_continuation_guard_syscalls.S',
            'examples/hia_bootstrap/continuation_guarded_packer.hepta',
            'examples/hia_bootstrap/continuation_guard_check.hepta')
        self.needed = self.native_names + self.host_names
        for name in self.needed:
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(('# synthetic, never compiled: ' + name + '\n').encode())
            path.chmod(0o644)
        (self.root / self.host_names[0]).write_bytes(BUILDER.read_bytes())
        self.helper_path = self.root / 'tools/hia_component_input_custody.py'
        self.helper_path.write_bytes(HELPER_BYTES)
        self.helper_path.chmod(0o644)
        self.git('init', '-q')
        self.git('config', 'user.name', 'Continuation custody recovery controls')
        self.git('config', 'user.email', 'control@example.invalid')
        self.git('config', 'commit.gpgsign', 'false')
        self.git('config', 'core.hooksPath', os.devnull)
        self.commit()
        self.compiler_raw = b'synthetic control compiler, not a native artifact'
        self.compiler = self.root / 'compiler.control'
        self.compiler.write_bytes(self.compiler_raw)
        self.cold = self.root / 'cold.control.json'
        self.sources = {n: sha256((self.root/n).read_bytes()).hexdigest()
                        for n in self.native_names}
        self.report = {'schema': 'hepta.hia.selfhost-cold-replay.v2',
                       'source_manifest': self.sources,
                       'generation_sha256': [sha256(self.compiler_raw).hexdigest()]*3}
        self.save_report()
        self.admission_calls = 0
        self.policy_calls = 0
        self.compile_calls = 0
        self.compile_hook = None
        old_path = list(sys.path)
        self.addCleanup(lambda: sys.path.__setitem__(slice(None), old_path))
        spec = importlib.util.spec_from_file_location('continuation_recovery_builder',
                                                      self.root/self.host_names[0])
        self.builder = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.builder)
        spec = importlib.util.spec_from_file_location('tools.hia_component_input_custody',
                                                      self.helper_path)
        self.custody = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.custody)

        def module(name, **fields):
            result = types.ModuleType(name)
            result.__dict__.update(fields)
            return result

        selection = module('hepta.hia_execution_observation_selection',
                           ABI_SOURCE=self.abi_name, checked_abi=lambda raw: {
                               'units': [], 'modes': {},
                               'protocol_magic': int.from_bytes(b'HIALOW01', 'little'),
                               'workspace_bytes': 8, 'output_bytes': 8,
                               'pool_bytes': 8, 'literal_count': 0})
        imports = {
            'hepta': module('hepta', __path__=[]),
            'hepta.hia_execution_observation_selection': selection,
            'hepta.hia_native_continuation_selection': module(
                'hepta.hia_native_continuation_selection',
                resource_names=lambda kind, core_v2=False: self.resources),
            'tools.hia_component_input_custody': self.custody,
            'tools.build_hia_json_preflight': module('tools.build_hia_json_preflight',
                admit_cold_build=self.synthetic_admission_stub,
                current_sources=lambda: dict(self.sources)),
            'tools.build_hia_execution_observation': module('tools.build_hia_execution_observation',
                                                           build=self.policy_stub),
            'tools.qualify_hia_selfhost': module('tools.qualify_hia_selfhost',
                                                compile_stage=self.compiler_stub),
            'tools.replay_hia_selfhost_cold': module('tools.replay_hia_selfhost_cold',
                                                    cold_compiler_observer=lambda raw: None),
            'tools.generate_hia_native_filter': module('tools.generate_hia_native_filter',
                                                       read_adapter_binding=lambda *args, **kw: {})}
        patched = mock.patch.dict(sys.modules, imports)
        patched.start()
        self.addCleanup(patched.stop)
        patched = mock.patch.object(tools, 'hia_component_input_custody', self.custody)
        patched.start()
        self.addCleanup(patched.stop)
        for name, replacement in (
            ('_link_guarded_packer', lambda *args, **kw: (b'unit transport stub', {})),
            ('_pack_aggregate', lambda *args, **kw: ({}, b'unit padded bytes')),
            ('_checked_pack_result', lambda *args, **kw: b'not executable; unit custody control')):
            patched = mock.patch.object(self.builder, name, replacement)
            patched.start()
            self.addCleanup(patched.stop)

    def git(self, *args):
        return subprocess.check_output(['git', *args], cwd=self.root, stderr=subprocess.PIPE)

    def commit(self):
        self.git('add', '--all')
        self.git('commit', '-qm', 'exact custody fixture')

    def save_report(self):
        self.cold.write_text(json.dumps(self.report, sort_keys=True))

    def synthetic_admission_stub(self, compiler, cold):
        # This observes ordering only. It is not actual admit_cold_build.
        self.admission_calls += 1
        self.assertEqual(compiler, self.compiler_raw)
        self.assertEqual(json.loads(cold), self.report)
        return dict(self.sources)

    def policy_stub(self, output, compiler, cold, **kwargs):
        self.policy_calls += 1
        output.mkdir(mode=0o700)
        image = output/'pool.image'
        image.write_bytes(b'unit pool, never executed')
        (output/'unit.json').write_text(json.dumps({'image_path':image.name,
                                                  'image_sha256':sha256(image.read_bytes()).hexdigest()}))
        path = output/'manifest.json'
        path.write_text(json.dumps({'unit_manifests':{'execution_observation_pool':'unit.json'}}))
        return path

    def compiler_stub(self, output, name, compiler, source, **kwargs):
        self.compile_calls += 1
        if self.compile_hook is not None:
            self.compile_hook(self.compile_calls)
        image = output/(name+'.control')
        image.write_bytes(b'unit source bytes, never machine code: '+source)
        return image, {'control_only':True,'native_executed':False}

    def build(self):
        return self.builder.build(self.root/'output', self.compiler, self.cold, in_process=True)

    def legacy(self):
        self.sources = {n:sha256((self.root/n).read_bytes()).hexdigest() for n in self.needed}
        self.report = {'schema':'hepta.hia.selfhost-cold-replay.v1','source_manifest':self.sources}
        self.save_report()

    def first_compile(self, callback):
        self.compile_hook = lambda n: callback() if n == 1 else None

    def test_native_domain_keeps_host_inputs_separate_and_manifest_unchanged(self):
        path = self.build()
        self.assertTrue(path.is_file())
        self.assertEqual(self.admission_calls, 1)
        self.assertEqual(self.compile_calls, 5)
        report = json.loads((path.parent/'build.json').read_bytes())
        custody = report['component_input_custody']
        self.assertEqual(set(custody['native_inputs']), set(self.native_names))
        self.assertEqual(set(custody['host_authoring_inputs']),
                         set(self.host_names)|{'tools/hia_component_input_custody.py'})
        self.assertIs(custody['host_authoring_is_native_qualified'], False)
        self.assertIs(custody['whole_native_delivery_qualified'], False)
        manifest = json.loads(path.read_bytes())
        self.assertEqual(set(manifest['runtime_sha256']), set(self.host_names[1:]))
        self.assertNotIn('component_input_custody', manifest)

    def test_legacy_domain_does_not_require_the_new_helper(self):
        self.legacy()
        self.helper_path.unlink()
        path = self.build()
        self.assertNotIn('component_input_custody', json.loads((path.parent/'build.json').read_bytes()))
        self.assertNotIn('tools/hia_component_input_custody.py', self.sources)

    def test_legacy_missing_host_input_keeps_the_original_refusal(self):
        self.legacy()
        del self.sources[self.host_names[-1]]
        self.save_report()
        with self.assertRaisesRegex(ValueError, 'continuation source differs from admitted cold: '+self.host_names[-1]):
            self.build()
        self.assertEqual(self.policy_calls, 0)

    def test_native_assembly_cannot_be_relabelled_as_host_authoring(self):
        del self.sources['tools/hia_continuation_guard_syscalls.S']
        self.save_report()
        with self.assertRaisesRegex(ValueError, 'native implementation source is absent from cold authority'):
            self.build()
        self.assertEqual(self.policy_calls, 0)

    def test_native_compiler_generation_must_match_the_custody_report(self):
        self.report['generation_sha256'][1] = '0'*64
        self.save_report()
        with self.assertRaisesRegex(ValueError, 'component compiler differs'):
            self.build()
        self.assertEqual(self.policy_calls, 0)

    def test_current_host_bytes_must_equal_the_actual_clean_git_blob(self):
        (self.root/self.host_names[-1]).write_bytes(b'# uncommitted different host source\n')
        with self.assertRaises(ValueError):
            self.build()
        self.assertEqual(self.policy_calls, 0)

    def test_post_capture_git_commit_drift_is_refused(self):
        def change():
            (self.root/'new-tracked-control.txt').write_text('new source tree\n')
            self.commit()
        self.first_compile(change)
        with self.assertRaisesRegex(ValueError, 'component input custody changed'):
            self.build()

    def test_post_capture_mode_change_is_refused_when_git_ignores_modes(self):
        self.git('config','core.filemode','false')
        self.first_compile(lambda:(self.root/self.host_names[-1]).chmod(0o755))
        with self.assertRaisesRegex(ValueError, 'executable mode differs from Git'):
            self.build()

    def test_helper_bytes_are_bound_across_construction(self):
        self.first_compile(lambda:self.helper_path.write_bytes(HELPER_BYTES+b'\n# changed helper\n'))
        with self.assertRaisesRegex(ValueError, 'continuation custody helper or owner changed'):
            self.build()

    def test_capture_function_rebinding_is_refused(self):
        self.first_compile(lambda:setattr(self.custody,'capture_component_custody',lambda *a,**k:None))
        with self.assertRaisesRegex(ValueError, 'continuation custody helper or owner changed'):
            self.build()

    def test_same_function_code_rebinding_is_refused(self):
        def changed(*args, **kwargs):
            return None
        self.first_compile(lambda:setattr(self.custody.verify_component_custody,'__code__',changed.__code__))
        with self.assertRaisesRegex(ValueError, 'continuation custody helper or owner changed'):
            self.build()

    def test_same_returned_receipt_cannot_be_relabelled_after_capture(self):
        original = self.custody.capture_component_custody
        captured = []
        def capture(*args, **kwargs):
            result = original(*args, **kwargs)
            captured.append(result)
            return result
        self.custody.capture_component_custody = capture
        self.first_compile(lambda:captured[0].__setitem__('whole_native_delivery_qualified',True))
        with self.assertRaisesRegex(ValueError, 'continuation custody helper or owner changed'):
            self.build()

    def test_terminal_verifier_cannot_relabel_its_detached_receipt(self):
        original = self.custody.verify_component_custody
        def verify(*args, **kwargs):
            original(*args, **kwargs)
            if self.compile_calls:
                args[0]['whole_native_delivery_qualified'] = True
        self.custody.verify_component_custody = verify
        with self.assertRaisesRegex(ValueError, 'continuation custody helper or owner changed'):
            self.build()

    def test_terminal_verifier_cannot_replace_its_captured_input_dict(self):
        original = self.custody.verify_component_custody
        def verify(*args, **kwargs):
            original(*args, **kwargs)
            if self.compile_calls:
                args[4][self.host_names[-1]] = b'changed callback input'
        self.custody.verify_component_custody = verify
        with self.assertRaisesRegex(ValueError, 'continuation custody helper or owner changed'):
            self.build()

    def test_terminal_verifier_late_native_change_hits_original_complete_reread(self):
        original = self.custody.verify_component_custody
        def verify(*args, **kwargs):
            original(*args, **kwargs)
            if self.compile_calls:
                (self.root/self.native_names[0]).write_bytes(b'late physical source change')
        self.custody.verify_component_custody = verify
        with self.assertRaisesRegex(ValueError, 'continuation build inputs changed'):
            self.build()

    def test_capture_cannot_mutate_the_supplied_input_domain(self):
        original = self.custody.capture_component_custody
        def capture(*args, **kwargs):
            result = original(*args, **kwargs)
            args[3].pop(self.host_names[-1])
            return result
        self.custody.capture_component_custody = capture
        with self.assertRaisesRegex(ValueError, 'continuation custody capture or authority differs'):
            self.build()
        self.assertEqual(self.policy_calls, 0)

    def test_capture_cannot_claim_host_or_whole_native_qualification(self):
        original = self.custody.capture_component_custody
        def capture(*args, **kwargs):
            result = original(*args, **kwargs)
            result['host_authoring_is_native_qualified'] = True
            return result
        self.custody.capture_component_custody = capture
        with self.assertRaisesRegex(ValueError, 'continuation custody capture or authority differs'):
            self.build()
        self.assertEqual(self.policy_calls, 0)

    def test_helper_loaded_from_another_source_root_is_refused(self):
        self.custody.__file__ = str(self.root/'not-the-current-helper.py')
        with self.assertRaisesRegex(ValueError, 'custody helper is not from the current source'):
            self.build()
        self.assertEqual(self.policy_calls, 0)


if __name__ == '__main__':
    unittest.main()
