"""Exercise real builder admission with separate native and authoring domains.

The complete cold qualification is substituted with explicitly synthetic,
nonexecutable compiler/source bytes. Every physical generation/index read,
Git object check, source-domain decision, and publication recheck is real.
Successful boundary controls deliberately stop before compilation. They are
neither native-build qualifications nor permission to reuse another campaign.
"""
from contextlib import ExitStack
from dataclasses import dataclass
from hashlib import sha256
from importlib import import_module
import json
from pathlib import Path
import subprocess
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from tools.hia_cold_compiler import NATIVE_CUSTODY_INPUTS
from tools.hia_native_cold_admission import SCHEMA
from tools.hia_sqlite_build_inputs import SELF, capture_builder_inputs


@dataclass(frozen=True)
class Case:
    label: str
    module: object
    names: tuple
    options: dict


def cases():
    result = []
    def add(name, names, options=None, label=None):
        module = import_module('tools.build_hia_' + name)
        result.append(Case(label or name, module, tuple(dict.fromkeys(names)), options or {}))
    module = import_module('tools.build_hia_agent_native_metadata')
    add('agent_native_metadata', module.SOURCES)
    module = import_module('tools.build_hia_direct_call')
    for role, (source, packer, adapter, _, _) in module.ROLES.items():
        add('direct_call', (source, packer, adapter, module.DRIVER,
                           'tools/generate_hia_native_filter.py'), {'role': role}, role)
    module = import_module('tools.build_hia_installed_worker_entry')
    add('installed_worker_entry', (module.SOURCE, module.PACKER, module.ADAPTER,
        'tools/generate_hia_installed_worker_entry.py', 'tools/build_hia_installed_worker_entry.py'))
    module = import_module('tools.build_hia_nominal_constructor')
    add('nominal_constructor', (*module.COMPONENTS.values(), module.EMBED_SOURCE,
        *module.TRANSPORT_TEMPLATES.values(), *module.TRANSPORT_ROLES, module.DRIVER))
    module = import_module('tools.build_hia_owned_reference_cli')
    add('owned_reference_cli', (module.SOURCE_PATH, module.ADAPTER_PATH, module.PACKER_PATH,
        module.DRIVER, 'tools/generate_hia_native_filter.py'))
    module = import_module('tools.build_hia_scalar_reference_cli')
    add('scalar_reference_cli', (module.REFERENCE_SOURCE, module.REFERENCE_CLI_ADAPTER,
        module.REFERENCE_CLI_PACKER, module.DRIVER, 'tools/generate_hia_native_filter.py'))
    module = import_module('tools.build_hia_source_capture')
    add('source_capture', module.SOURCES)
    module = import_module('tools.build_hia_supplied_safe_core_proof')
    add('supplied_safe_core_proof', (module.SOURCE_PATH, module.HASH_SOURCE, module.ADAPTER,
        module.PACKER, 'tools/build_hia_supplied_safe_core_proof.py',
        'tools/generate_hia_supplied_safe_core_proof.py',
        'tools/generate_hia_supplied_safe_core_proof_packer.py'))
    module = import_module('tools.build_hia_worker_flow')
    for kind, (policy, packer) in module.PROGRAMS.items():
        names = [module.FLOW, module.PORTS, packer, policy, module.DRIVER, module.AUTHOR]
        if kind == 'evaluate-run':
            from tools.generate_hia_worker_flow_packer import RUN_STREAM
            names.append(RUN_STREAM)
        if kind in module.PEER_KINDS:
            names.append(module.PEERS)
        if kind in module.LAUNCHER_KINDS:
            authority = {module.LAUNCHER_KIND: module.NATIVE_SOURCE,
                         module.REPLAY_LAUNCHER_KIND: module.REPLAY_SOURCE,
                         module.INTAKE_LAUNCHER_KIND: module.INTAKE_SOURCE,
                         module.FULL_LAUNCHER_KIND: module.FULL_SOURCE}[kind]
            names.extend((module.LAUNCHER, authority))
        names.extend(module.SECTIONS.get(kind, ()))
        add('worker_flow', names, {'kind': kind}, 'worker-' + kind)
    module = import_module('tools.build_hia_worker_read_release')
    add('worker_read_release', (module.DRIVER, module.AUTHOR, module.ADAPTER, module.SOURCE))
    from hepta.hia_native_continuation_selection import resource_names
    variants = [(family, True, False) for family in (
        'execution-observation', 'core-lowering', 'core-emitter', 'byte-wrapper', 'machine-object')]
    variants.extend((('execution-observation', False, False), ('core-lowering', True, True)))
    for kind, in_process, core_v2 in variants:
        family = kind.replace('-', '_')
        selection = import_module('hepta.hia_' + family + '_selection')
        abi = selection.ABI_SOURCE_V2 if core_v2 else selection.ABI_SOURCE
        pool = family + ('_v2_pool' if core_v2 else '_pool')
        names = (*resource_names(kind, core_v2=core_v2), abi,
            'examples/hia_bootstrap/' + pool + '.hepta',
            'tools/build_hia_native_continuation.py', 'tools/hia_continuation_guard_syscalls.S',
            'examples/hia_bootstrap/continuation_guarded_packer.hepta',
            'examples/hia_bootstrap/continuation_guard_check.hepta',
            'hepta/hia_native_continuation.py', 'hepta/hia_native_continuation_selection.py',
            'hepta/hia_native_continuation_inprocess.py', 'hepta/hia_native_helpers.py',
            'hepta/hia_core_lowering_native.py')
        add('native_continuation', names,
            {'kind': kind, 'in_process': in_process, 'core_profile': 'v2' if core_v2 else 'v1'},
            'continuation-' + kind + '-' + str(in_process) + '-' + str(core_v2))
    return tuple(result)


class CapturedBoundary(Exception):
    """No construction or native execution occurs beyond this test boundary."""


class ComponentBuilderSourceDomainTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory(prefix='hia-component-domains-')
        self.addCleanup(directory.cleanup)
        self.base = Path(directory.name).resolve()
        self.root = self.base / 'source'
        self.root.mkdir()
        self.cases = cases()
        names = {name for case in self.cases for name in case.names}
        names.update((SELF, *NATIVE_CUSTODY_INPUTS))
        self.inputs = {name: ('# synthetic, never executed: ' + name + '\n').encode()
                       for name in names}
        for name, raw in self.inputs.items():
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw)
        self.git('init', '-q')
        self.git('add', '.')
        self.commit()
        self.head = self.git('rev-parse', 'HEAD').strip()
        self.compiler_bytes = b'nonexecutable synthetic compiler control'
        self.generations = [self.base / ('B' + str(n) + '.flat') for n in (1, 2, 3)]
        for path in self.generations:
            path.write_bytes(self.compiler_bytes)
        self.compiler = self.generations[-1]
        self.cold = self.base / 'cold.json'
        self.index = self.cold.with_suffix('.generations.json')
        self.output = self.base / 'must-not-create'
        self.native = True
        self.sources = {name: sha256(raw).hexdigest() for name, raw in self.inputs.items()
                        if not name.endswith('.py')}
        self.write_cold()

    def git(self, *args):
        return subprocess.check_output(['git', *args], cwd=self.root, text=True,
                                       stderr=subprocess.STDOUT)

    def commit(self, *args):
        self.git('-c', 'user.name=Builder custody control',
                 '-c', 'user.email=control@example.invalid', 'commit', '-qm',
                 'synthetic builder input controls, never executed', *args)

    def write_cold(self):
        self.cold.write_text(json.dumps({
            'schema': SCHEMA if self.native else 'hepta.hia.selfhost-cold-replay.v1',
            'source_manifest': self.sources,
            'generation_sha256': [sha256(self.compiler_bytes).hexdigest()] * 3}))
        self.index.write_text(json.dumps({
            'schema': 'hepta.hia.native-cold-generation-index.v1', 'source_head': self.head,
            'location_index_only': True, 'hosted_qualification_claimed': False,
            'native_report': {'path': str(self.cold), 'bytes': self.cold.stat().st_size,
                              'sha256': sha256(self.cold.read_bytes()).hexdigest()},
            'generations': [{'name': 'B' + str(n), 'produced_image': str(path),
                             'produced_bytes': len(self.compiler_bytes),
                             'produced_sha256': sha256(self.compiler_bytes).hexdigest()}
                            for n, path in enumerate(self.generations, 1)]}))

    def invoke(self, case, capture):
        module = case.module
        with ExitStack() as stack:
            stack.enter_context(patch.object(module, 'ROOT', self.root))
            stack.enter_context(patch('tools.build_hia_json_preflight.admit_cold_build',
                                      return_value=self.sources))
            if hasattr(module, 'admit_cold_build'):
                stack.enter_context(patch.object(module, 'admit_cold_build', return_value=self.sources))
            if module.__name__.endswith('native_continuation'):
                family = case.options['kind'].replace('-', '_')
                selection = import_module('hepta.hia_' + family + '_selection')
                checked = 'checked_abi_v2' if case.options['core_profile'] == 'v2' else 'checked_abi'
                stack.enter_context(patch.object(selection, checked, return_value={'units': []}))
                stack.enter_context(patch('tools.replay_hia_selfhost_cold.cold_compiler_observer',
                                          return_value=b'unexecuted observer fixture'))
                stack.enter_context(patch('tools.hia_sqlite_build_inputs.capture_builder_inputs',
                                          side_effect=capture))
            else:
                stack.enter_context(patch.object(module, 'capture_builder_inputs', side_effect=capture))
            if module.__name__.endswith('installed_worker_entry'):
                return module.build(self.base / 'must-not-publish', self.output,
                    self.compiler, self.cold, profile=None, release=None, capsule=None,
                    capsule_pin=None, expected_launcher=None, identities=None, artifact_roots=None)
            return module.build(self.output, self.compiler, self.cold, **case.options)

    def admitted_boundary(self, case):
        def capture(*args, **kwargs):
            self.assertEqual(set(args[5]), set(case.names))
            binding = capture_builder_inputs(*args, **kwargs)
            fields = binding.report_fields()
            self.assertEqual(fields['source_manifest'], self.sources)
            if self.native:
                custody = fields['component_input_custody']
                self.assertEqual(custody['source_head'], self.head)
                self.assertFalse(custody['host_authoring_is_native_qualified'])
                self.assertFalse(custody['whole_native_delivery_qualified'])
                self.assertEqual(set(custody['native_inputs']),
                                 {name for name in case.names if name in self.sources})
                self.assertEqual(set(custody['host_authoring_inputs']),
                    {name for name in case.names if name not in self.sources}
                    | {SELF, *NATIVE_CUSTODY_INPUTS})
            else:
                self.assertNotIn('component_input_custody', fields)
            binding.unchanged()
            raise CapturedBoundary()
        return capture

    def refused(self, case):
        with self.assertRaises(ValueError):
            self.invoke(case, self.admitted_boundary(case))
        self.assertFalse(self.output.exists())
        self.assertFalse((self.base / 'must-not-publish').exists())

    def test_every_builder_and_role_admits_two_domains_before_construction(self):
        self.assertEqual(len({case.module.__name__ for case in self.cases}), 11)
        for case in self.cases:
            with self.subTest(case=case.label), self.assertRaises(CapturedBoundary):
                self.invoke(case, self.admitted_boundary(case))
            self.assertFalse(self.output.exists())
        self.assertEqual(self.git('status', '--porcelain'), '')

    def test_every_builder_refuses_missing_native_implementation(self):
        for case in self.cases:
            name = next(name for name in case.names if name.endswith('.hepta'))
            pin = self.sources.pop(name)
            self.write_cold()
            with self.subTest(case=case.label, source=name):
                self.refused(case)
            self.sources[name] = pin
            self.write_cold()

    def test_every_builder_refuses_dirty_host_source(self):
        for case in self.cases:
            name = next(name for name in case.names if name.endswith('.py'))
            path = self.root / name
            original = path.read_bytes()
            path.write_bytes(original + b'# changed authoring input\n')
            try:
                with self.subTest(case=case.label, source=name):
                    self.refused(case)
            finally:
                path.write_bytes(original)

    def test_continuation_abi_data_stays_in_native_authority(self):
        for case in self.cases:
            for name in case.names:
                if not name.endswith('.json'):
                    continue
                pin = self.sources.pop(name)
                self.write_cold()
                with self.subTest(case=case.label, source=name):
                    self.refused(case)
                self.sources[name] = pin
                self.write_cold()

    def test_every_builder_refuses_another_committed_cold_campaign(self):
        self.commit('--allow-empty')
        for case in self.cases:
            with self.subTest(case=case.label):
                self.refused(case)

    def test_legacy_complete_domain_keeps_every_host_source_obligation(self):
        self.native = False
        self.sources = {name: sha256(raw).hexdigest() for name, raw in self.inputs.items()}
        self.write_cold()
        for case in self.cases:
            with self.subTest(case=case.label, mode='complete'), self.assertRaises(CapturedBoundary):
                self.invoke(case, self.admitted_boundary(case))
            name = next(name for name in case.names if name.endswith('.py'))
            pin = self.sources.pop(name)
            self.write_cold()
            with self.subTest(case=case.label, mode='missing-host'):
                self.refused(case)
            self.sources[name] = pin
            self.write_cold()

    def metadata_build(self, mutation):
        module = import_module('tools.build_hia_agent_native_metadata')
        def compile_fixture(output, label, compiler, raw):
            image = output / 'fixture.image'
            image.write_bytes(b'nonexecutable image for publication control')
            mutation()
            return image, {'synthetic_control_only': True}
        with patch.object(module, 'ROOT', self.root), \
             patch.object(module, 'admit_cold_build', return_value=self.sources), \
             patch.object(module, 'current_sources', return_value=self.sources), \
             patch('tools.build_hia_json_preflight.admit_cold_build', return_value=self.sources), \
             patch('tools.qualify_hia_selfhost.compile_stage', side_effect=compile_fixture):
            return module.build(self.output, self.compiler, self.cold)

    def test_publication_refuses_a_changed_other_physical_generation(self):
        with self.assertRaises(ValueError):
            self.metadata_build(lambda: self.generations[0].write_bytes(b'changed B1'))
        self.assertFalse((self.output / 'manifest.json').exists())
        self.assertFalse((self.output / 'build.json').exists())

    def test_publication_refuses_a_changed_commit_with_unchanged_source_bytes(self):
        with self.assertRaises(ValueError):
            self.metadata_build(lambda: self.commit('--allow-empty'))
        self.assertFalse((self.output / 'manifest.json').exists())
        self.assertFalse((self.output / 'build.json').exists())

    def test_publication_records_host_custody_without_native_authority_claim(self):
        manifest = self.metadata_build(lambda: None)
        self.assertTrue(manifest.is_file())
        result = json.loads((self.output / 'build.json').read_bytes())
        self.assertEqual(result['source_manifest'], self.sources)
        custody = result['component_input_custody']
        self.assertFalse(custody['host_authoring_is_native_qualified'])
        self.assertFalse(custody['whole_native_delivery_qualified'])
        self.assertEqual(custody['source_head'], self.head)
        self.assertNotIn('tools/build_hia_agent_native_metadata.py', result['source_manifest'])
        self.assertIn('tools/build_hia_agent_native_metadata.py', custody['host_authoring_inputs'])

    def test_installed_entry_publication_retains_the_two_source_domains(self):
        module = import_module('tools.build_hia_installed_worker_entry')
        release = self.base / 'release'
        release.mkdir()
        launcher = release / 'hia-agent-evaluate-full-launcher'
        launcher.write_bytes(b'nonexecutable peer fixture')
        executable = b'nonexecutable installed-entry publication fixture'
        target = self.base / 'entry'
        def compile_fixture(folder, name, compiler, source):
            path = folder / (name + '.image')
            raw = ('nonexecutable ' + name).encode()
            path.write_bytes(raw)
            return path, {'produced_sha256': sha256(raw).hexdigest()}
        with patch.object(module, 'ROOT', self.root), \
             patch.object(module, 'admit_cold_build', return_value=self.sources), \
             patch.object(module, 'current_sources', return_value=self.sources), \
             patch('tools.build_hia_json_preflight.admit_cold_build', return_value=self.sources), \
             patch.object(module, '_read', return_value=SimpleNamespace(raw=launcher.read_bytes())), \
             patch.object(module, 'configuration', return_value=b'configuration fixture'), \
             patch.object(module, 'read_adapter_binding', return_value=None), \
             patch.object(module, 'compile_stage', side_effect=compile_fixture), \
             patch.object(module, 'invoke', return_value=({}, b'packing fixture')), \
             patch.object(module, '_check_pack_output', return_value=executable), \
             patch.object(module, 'verify_adapter'):
            returned = module.build(target, self.output, self.compiler, self.cold,
                profile=None, release=release, capsule=None, capsule_pin=None,
                expected_launcher=launcher, identities=None, artifact_roots=None)
        self.assertEqual(returned, target)
        self.assertEqual(target.read_bytes(), executable)
        self.assertEqual(target.stat().st_mode & 0o777, 0o500)
        result = json.loads((self.output / 'build-inputs.json').read_bytes())
        self.assertEqual(result['executable_sha256'], sha256(executable).hexdigest())
        self.assertEqual(result['source_manifest'], self.sources)
        custody = result['component_input_custody']
        self.assertFalse(custody['host_authoring_is_native_qualified'])
        self.assertFalse(custody['whole_native_delivery_qualified'])
        self.assertIn('tools/build_hia_installed_worker_entry.py', custody['host_authoring_inputs'])


if __name__ == '__main__':
    unittest.main()
