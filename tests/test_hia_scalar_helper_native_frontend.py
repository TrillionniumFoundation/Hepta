"""Explicit native per-module representation; no extra semantic authority."""
from __future__ import annotations
import copy
import ctypes
from contextlib import ExitStack
from hashlib import sha256
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from hepta.hia_agent_assembly import assemble_program, _render_assembly_document
from hepta.hia_program import HIAProgramRejected, execute_program, verify_program
from hepta.hia_core_json_frontend_native import NativeCoreJsonFrontend
from hepta.hia_core_module_graph_native import NativeCoreModuleGraph
from hepta.hia_scalar_module_object_native import (
    ModuleImageSelection, NativeScalarHelperModuleObject, NativeModuleElfLinker,
    NATIVE_RENDER_PROFILE, HELPER_PROFILE,
)
from hepta.hia_scalar_helper_modules import build_scalar_helper_workspace
from hepta.hia_scalar_helper_native_frontend import build_native_rendered_scalar_helper_workspace
from tools.hia_compiler_scalar_helper_workspace import COMPILER_SOURCE, compiler_helper_workspace
from tests import test_hia_scalar_modules_native as legacy


class ScalarHelperFrontendSourceTests(unittest.TestCase):
    def test_partial_module_representation_does_not_fabricate_or_admit_an_import(self):
        from tests.test_hia_core_json_frontend_native import vm_export_render
        original = assemble_program(COMPILER_SOURCE.read_bytes()).as_dict()
        f98 = copy.deepcopy(next(f for f in original['functions'] if f['name'] == 'f98'))
        partial = {'schema': original['schema'], 'module': 'compiler_scalar', 'functions': [f98]}
        with self.assertRaises(HIAProgramRejected):
            verify_program(partial)
        expected = _render_assembly_document(partial).encode()
        self.assertEqual(vm_export_render(partial, 0), (len(expected), expected))
        self.assertNotIn(b'fn f96(', expected)
        self.assertIn(b'{"function":"f96"}', expected)
        self.assertEqual(partial['functions'], [f98])

    def test_incomplete_fourth_selection_refuses_before_any_image_mapping(self):
        options = {role + suffix: None for role in ('graph', 'object', 'linker')
                   for suffix in ('_manifest', '_manifest_sha256')}
        with tempfile.TemporaryDirectory(prefix='hia-helper-front-source-') as d:
            target = Path(d) / 'uncreated'
            for manifest, digest in ((None, None), (None, '0' * 64),
                                     ('unselected.json', None), ('unselected.json', ''),
                                     ('unselected.json', 'g' * 64)):
                with self.subTest(manifest=manifest, digest=digest), \
                        patch('hepta.hia_scalar_modules.ModuleImageSelection',
                              side_effect=AssertionError('image mapping reached')):
                    with self.assertRaises(ValueError):
                        build_native_rendered_scalar_helper_workspace(
                            None, target, entry='entry', **options,
                            frontend_manifest=manifest, frontend_manifest_sha256=digest)
                self.assertFalse(target.exists())


class ScalarHelperFrontendNativeTests(unittest.TestCase):
    run_full_u64 = legacy.ScalarModuleNativeTests.run_full_u64
    clone_selection = legacy.ScalarModuleNativeTests.clone_selection

    @classmethod
    def setUpClass(cls):
        cold_name = os.environ.get('HEPTA_HIA_SCALAR_HELPER_FRONTEND_COLD_REPORT')
        evidence_name = os.environ.get('HEPTA_HIA_SCALAR_HELPER_FRONTEND_FIXTURE_EVIDENCE')
        if not cold_name or not evidence_name:
            raise RuntimeError('fresh evidence and matching four-owner source cold are required')
        cls.folder = Path(evidence_name).absolute()
        if cls.folder.exists() or cls.folder.is_symlink() or cls.folder.parent.resolve() != cls.folder.parent:
            raise RuntimeError('a fresh ordinary native frontend fixture directory is required')
        cls.folder.mkdir(mode=0o700)
        cls.cold = Path(cold_name).absolute()
        cls.cold_raw = cls.cold.read_bytes()
        outer = json.loads(cls.cold_raw)
        nested = json.loads(Path(outer['nested_report']).read_bytes())
        cls.compiler = Path(nested['generations'][-1]['produced_image'])
        from tools.build_hia_json_preflight import build, admit_cold_build
        cls.source_map = admit_cold_build(cls.compiler.read_bytes(), cls.cold_raw)
        cls.manifests = {}
        for role, candidate in (('graph', 'core-module-graph'),
                                ('object', 'scalar-helper-module-object'),
                                ('linker', 'elf-linker'), ('frontend', 'core-frontend')):
            path = build(cls.folder / ('build-' + role), cls.compiler, cls.cold, candidate=candidate)
            cls.manifests[role] = (path, sha256(path.read_bytes()).hexdigest())
        cls.options = {role + suffix: value
                       for role, (path, digest) in cls.manifests.items()
                       for suffix, value in (('_manifest', path.as_posix()),
                                             ('_manifest_sha256', digest))}
        roles = {'graph': 'graph', 'object': 'helper-object',
                 'linker': 'linker', 'frontend': 'core-frontend'}
        cls.selected = {key: ModuleImageSelection(roles[key], path.as_posix(), digest)
                        for key, (path, digest) in cls.manifests.items()}
        for selected in cls.selected.values():
            assert isinstance(selected.native._entry, ctypes._CFuncPtr)
        identities = {key: dict(value.identity) for key, value in cls.selected.items()}
        assert len({value['compiler_sha256'] for value in identities.values()}) == 1
        legacy.write_json(cls.folder / 'selection.json', {
            'schema': 'hepta.audit.helper-native-render-selection.v1',
            'mode': 'MATCHING_SOURCE_COLD', 'cold_report_sha256': sha256(cls.cold_raw).hexdigest(),
            'compiler_sha256': sha256(cls.compiler.read_bytes()).hexdigest(),
            'four_producer_images': identities, 'source_manifest': cls.source_map,
            'general_selfhost_closed': False})

    @classmethod
    def tearDownClass(cls):
        from tools.build_hia_json_preflight import current_sources
        assert cls.cold.read_bytes() == cls.cold_raw
        assert current_sources() == cls.source_map
        for selected in cls.selected.values():
            selected.check()

    def observed_entries(self):
        counts = {'graph': 0, 'module_object': 0, 'linker': 0, 'core_frontend': 0}
        roles = {
            'graph': ('graph', NativeCoreModuleGraph),
            'helper-object': ('module_object', NativeScalarHelperModuleObject),
            'linker': ('linker', NativeModuleElfLinker),
            'core-frontend': ('core_frontend', NativeCoreJsonFrontend),
        }
        stack = ExitStack()
        original = ModuleImageSelection.__init__
        def initialize(instance, role, *args, **kwargs):
            original(instance, role, *args, **kwargs)
            key, factory = roles[role]
            entry = instance.native._entry
            if type(instance.native) is not factory or not isinstance(entry, ctypes._CFuncPtr):
                raise AssertionError('selected native image has no exact actual ctypes entry')
            def counted(*values):
                counts[key] += 1
                return entry(*values)
            # Instrument the actual selected mapping, including a legitimate
            # warm loader-cache hit, and restore its entry on every exit.
            stack.callback(setattr, instance.native, '_entry', entry)
            instance.native._entry = counted
        stack.enter_context(patch.object(ModuleImageSelection, '__init__', initialize))
        return stack, counts

    def test_real_helpers_native_representation_preserves_objects_and_full_u64(self):
        workspace, origin = compiler_helper_workspace()
        baseline = self.folder / 'v2-host-representation-oracle'
        old_options = {key: value for key, value in self.options.items()
                       if not key.startswith('frontend_')}
        build_scalar_helper_workspace(workspace, baseline, entry='entry', **old_options)
        destination = self.folder / 'four-owner-real-helpers'
        stack, counts = self.observed_entries()
        with stack, patch('hepta.hia_scalar_modules._render_assembly_document',
                          side_effect=AssertionError('host assembly renderer reached')):
            executable = build_native_rendered_scalar_helper_workspace(
                workspace, destination, entry='entry', **self.options)
        self.assertEqual(counts, {'graph': 1, 'module_object': 2, 'linker': 1, 'core_frontend': 2})
        record = json.loads((destination / 'build.json').read_bytes())
        self.assertEqual(record['native_entries'], counts)
        self.assertEqual(record['schema'], 'hepta.hia.typed-scalar-helper-native-render-build.v3')
        self.assertEqual(record['profile'], NATIVE_RENDER_PROFILE)
        self.assertEqual(record['module_object_profile'], HELPER_PROFILE)
        self.assertEqual(record['source_manifest'], self.source_map)
        self.assertEqual(len(record['native_images']), 4)
        self.assertEqual(record['native_frontend_identity'], dict(self.selected['frontend'].identity))
        self.assertTrue(record['partial_module_imports_rechecked_by_HIA_object_owner'])
        for key in ('host_assembly_text_rendering', 'frontend_grants_semantic_admission',
                    'fake_import_bodies', 'host_instruction_or_relocation_emission',
                    'body_memory_resource_CFG_operations_supported', 'declared_effects_erased',
                    'target_executed', 'general_module_ABI', 'default_MCP_or_compiler_activated'):
            self.assertFalse(record[key], key)
        for index, row in enumerate(record['modules']):
            for suffix in ('.hepta', '.packet.bin', '.o'):
                name = 'module-' + str(index) + suffix
                self.assertEqual((destination / name).read_bytes(), (baseline / name).read_bytes())
            source_json = (destination / ('module-' + str(index) + '.source.json')).read_bytes()
            supplied = row['native_frontend_input']
            self.assertEqual(supplied['bytes'], len(source_json))
            self.assertEqual(supplied['sha256'], sha256(source_json).hexdigest())
            self.assertEqual(supplied['output_profile'], 'elf' if index == 0 else 'flat')
            assembly = (destination / ('module-' + str(index) + '.hepta')).read_bytes()
            self.assertEqual(supplied['output_assembly_sha256'], sha256(assembly).hexdigest())
        self.assertEqual(executable.read_bytes(), (baseline / 'linked.elf').read_bytes())
        caller = (destination / 'module-0.o').read_bytes()
        callee = (destination / 'module-1.o').read_bytes()
        sections, symbols, relocations = legacy.object_tables(caller)
        _, callee_symbols, _ = legacy.object_tables(callee)
        expected_name = b'.hia_slots_v2_declared.m0010compiler_integerf0003f96p0101r01e0e'
        self.assertEqual([s['name'] for s in symbols if s['section'] == 0 and s['binding'] == 1],
                         [expected_name])
        self.assertIn(expected_name, [s['name'] for s in callee_symbols if s['section'] == 1])
        self.assertTrue(relocations)
        for relative_at, info, addend in relocations:
            self.assertEqual((info & 0xffffffff, addend), (4, -4))
            self.assertTrue(1 <= relative_at and relative_at + 4 <= sections[1][5])
            self.assertEqual(caller[sections[1][4] + relative_at - 1], 0xe8)
        checked = verify_program(json.loads((destination / 'linked-core.json').read_bytes()))
        reference = execute_program(checked, 'entry', [])
        self.assertEqual(reference['status'], 'returned')
        self.assertEqual(reference['values'], [origin['expected_full_u64']])
        legacy.write_json(destination / 'independent-Core-result.json', reference)
        legacy.write_json(destination / 'actual-entry-counts.json', counts)
        legacy.write_json(destination / 'original-compiler-functions.json', origin)
        self.run_full_u64(destination)
        self.assertEqual(sha256(executable.read_bytes()).hexdigest(), record['executable_sha256'])

    def test_native_frontend_refusal_never_falls_back_or_publishes(self):
        workspace, _ = compiler_helper_workspace()
        workspace = copy.deepcopy(workspace)
        workspace['entry'] = 'selfhost_exec'
        workspace['modules'][0]['core']['module'] = 'selfhost_exec'
        destination = self.folder / 'refused-reserved-exec-representation'
        stack, counts = self.observed_entries()
        with stack, patch('hepta.hia_scalar_modules._render_assembly_document',
                          side_effect=AssertionError('host fallback reached')):
            with self.assertRaises(ValueError):
                build_native_rendered_scalar_helper_workspace(
                    workspace, destination, entry='entry', **self.options)
        self.assertEqual(counts, {'graph': 1, 'module_object': 0, 'linker': 0, 'core_frontend': 1})
        self.assertFalse(destination.exists())
        legacy.write_json(self.folder / 'native-representation-refusal.json', counts)

    def test_frontend_compiler_schema_and_warm_custody_before_entries(self):
        workspace, _ = compiler_helper_workspace()
        for label, mutate in (
                ('wrong-frontend-compiler', lambda value: value.update(compiler_sha256='0' * 64)),
                ('wrong-frontend-schema', lambda value: value.update(schema='hepta.hia.scalar-helper-module-object-native.v2'))):
            manifest, digest = self.clone_selection('frontend', label, mutate)
            options = dict(self.options, frontend_manifest=manifest.as_posix(), frontend_manifest_sha256=digest)
            destination = self.folder / (label + '-unpublished')
            stack, counts = self.observed_entries()
            with stack, self.assertRaises(ValueError):
                build_native_rendered_scalar_helper_workspace(
                    workspace, destination, entry='entry', **options)
            self.assertEqual(counts, {'graph': 0, 'module_object': 0, 'linker': 0, 'core_frontend': 0})
            self.assertFalse(destination.exists())
            legacy.write_json(self.folder / (label + '-actual-counts.json'), counts)
        manifest, digest = self.clone_selection('frontend', 'warm-frontend-custody')
        selected = ModuleImageSelection('core-frontend', manifest.as_posix(), digest)
        image = manifest.parent / 'image.bin'
        raw = image.read_bytes()
        image.write_bytes(raw[:-1] + bytes([raw[-1] ^ 1]))
        with self.assertRaises(ValueError):
            selected.check()
        legacy.write_json(self.folder / 'warm-frontend-custody.json', {
            'before_sha256': sha256(raw).hexdigest(),
            'after_sha256': sha256(image.read_bytes()).hexdigest(),
            'rejected_before_entry': True, 'native_entry_called': False})
