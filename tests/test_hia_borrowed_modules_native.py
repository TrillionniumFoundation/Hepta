"""Actual f15/f37 resource objects and explicit owned-slot observations."""
from __future__ import annotations
import copy
import ctypes
from contextlib import ExitStack
from hashlib import sha256
import importlib
import json
import os
from pathlib import Path
import signal
import struct
import sys
import tempfile
import unittest
from unittest.mock import patch

from hepta.hia_agent_assembly import assemble_program, render_assembly
from hepta.hia_program import verify_program
from hepta.hia_program_runtime import _Machine, _Owner, _View
from hepta.hia_program_tools import bounded_json_wire
from hepta.hia_core_module_graph_native import NativeCoreModuleGraph, WORKSPACE_SCHEMA
from hepta.hia_scalar_module_object_native import ModuleImageSelection
from hepta.hia_borrowed_module_native import (
    SOURCES, PROFILE, BUILD_PROFILE, INPUT_SCHEMA, MAGIC, ELF_FLAGS,
    BorrowedImageSelection, NativeBorrowedModuleObject, NativeBorrowedModuleFrontend,
    NativeBorrowedModuleLinker, public_entry_symbol, packet_assembly, unpack_linked,
)
from hepta.hia_borrowed_modules import build_borrowed_workspace, _finite_borrowed_source
from tools.hia_compiler_borrowed_workspace import (
    COMPILER_SOURCE, COMPILER_SOURCE_SHA256, FUNCTIONS,
    compiler_borrowed_workspace, original_dependency_slice,
)
from tests import test_hia_scalar_modules_native as legacy

ROOT = Path(__file__).resolve().parents[1]
INVALID, NO_SPACE = 0xffffffff, 0xfffffffe
MASK = (1 << 64) - 1
OWNED_ADAPTER = ROOT / 'tests/hia_borrowed_owned_adapter.py'


def independent_packet(module, source, imports=(), exports=()):
    # Independent literal protocol; production has no Python packet writer.
    out = bytearray(struct.pack('<8Q', int.from_bytes(b'HIABORR1', 'little'), 1,
                               len(module), len(imports), len(exports), len(source), 0, 0))
    out.extend(module)
    for alias, target, symbol, codes, result, effects in imports:
        out.extend(struct.pack('<22Q', len(alias), len(target), len(symbol), len(codes),
                               result, *codes, *([0] * (16 - len(codes))), effects))
        out.extend(alias + target + symbol)
    for local, symbol in exports:
        out.extend(struct.pack('<2Q', len(local), len(symbol)))
        out.extend(local + symbol)
    out.extend(source)
    return bytes(out)


def native_packet_reference(wire):
    value = json.loads(wire)
    core = value['core']
    # This independent formatter grants no admission to a partial import body.
    from hepta.hia_agent_assembly import _render_assembly_document
    source = _render_assembly_document(core).encode()
    codes = {'mutbuf': 7, 'u64': 1}
    imports = [(row['alias'].encode(), row['module'].encode(), row['symbol'].encode(),
                [codes[name] for name in row['params']], 1, 14) for row in value['imports']]
    exports = [(row['local'].encode(), row['symbol'].encode()) for row in value['exports']]
    return independent_packet(core['module'].encode(), source, imports, exports)


def read64_input(index_byte, value):
    if type(index_byte) is not int or not 0 <= index_byte <= 255:
        raise ValueError('fixture index byte required')
    offset = 4136 + 320 * index_byte
    raw = bytearray(offset + 8)
    raw[72] = index_byte
    struct.pack_into('<Q', raw, offset, value)
    return bytes(raw)


def scalar_fixture(*, shift=False, sixteen=False):
    from tests.test_hia_program import b, c, f, i, m, ret
    effects = ['read', 'write', 'trap']
    if shift:
        params = [('buf', 'mutbuf'), ('amount', 'u64')]
        fn = f('entry', params, ['u64'], ['trap', 'write', 'read'], [b('b0', params, [
            c('high', 'u64', 0x8100000000000001),
            i('int.shl.checked', ['high', 'amount'], [('answer', 'u64')])], ret('answer'))])
        core = m(fn); core['schema'] = 'hepta.hia.program.v8'; core['module'] = 'shift'
        return {'schema': WORKSPACE_SCHEMA, 'entry': 'shift',
                'modules': [{'core': core, 'exports': ['entry'], 'imports': []}]}
    if not sixteen:
        raise ValueError('explicit fixture required')
    params = [('buf', 'mutbuf')] + [('a' + str(i), 'u64') for i in range(15)]
    ops = [c('acc0', 'u64', 0)]
    for index in range(15):
        ops += [c('weight' + str(index), 'u64', 2 * index + 1),
                i('int.mul.wrap', ['a' + str(index), 'weight' + str(index)],
                  [('term' + str(index), 'u64')]),
                i('int.add.wrap', ['acc' + str(index), 'term' + str(index)],
                  [('acc' + str(index + 1), 'u64')])]
    callee = m(f('sum15', params, ['u64'], effects, [b('b0', params, ops, ret('acc15'))]))
    args = [('buf', 'mutbuf')]
    values = [0x8100000000000001 + n * 0x001020304050607 for n in range(15)]
    caller_ops = [c('value' + str(n), 'u64', value) for n, value in enumerate(values)]
    caller_ops += [i('call', ['buf'] + ['value' + str(n) for n in range(15)],
                     [('answer', 'u64')], function='use')]
    caller = m(f('entry', args, ['u64'], effects, [b('b0', args, caller_ops, ret('answer'))]))
    for core, name in ((caller, 'slot_caller'), (callee, 'slot_callee')):
        core['schema'], core['module'] = 'hepta.hia.program.v8', name
    return {'schema': WORKSPACE_SCHEMA, 'entry': 'slot_caller', 'modules': [
        {'core': caller, 'exports': ['entry'],
         'imports': [{'alias': 'use', 'module': 'slot_callee', 'symbol': 'sum15'}]},
        {'core': callee, 'exports': ['sum15'], 'imports': []}]}, values


class BorrowedModuleSourceTests(unittest.TestCase):
    def test_official_documents_keep_original_compiler_and_JSON_limits(self):
        from tools.hia_selfhost_limits import (MODULE_MAX_INSTRUCTIONS, MAX_CORE_NODES,
                                               MODULE_MAX_RELOCATIONS, MODULE_RELOCATION_STRIDE)
        from hepta.hia_json_preflight_native import MAX_BYTES, MAX_NODES, MAX_DEPTH
        self.assertEqual((MODULE_MAX_INSTRUCTIONS, MAX_CORE_NODES, MODULE_MAX_RELOCATIONS),
                         (8192, 262144, 12000))
        self.assertEqual(MODULE_RELOCATION_STRIDE, 24)
        self.assertEqual((MAX_BYTES, MAX_NODES, MAX_DEPTH), (8 << 20, 1048576, 128))
        for role, name in (('borrowed-object', 'object'),
                           ('borrowed-module-frontend', 'frontend'),
                           ('borrowed-linker', 'linker')):
            generator = importlib.import_module('tools.generate_hia_borrowed_module_' + name)
            document = generator.document()
            self.assertEqual(SOURCES[role].read_bytes(), render_assembly(document).encode())
            self.assertLessEqual(len(document['functions']), 128)
            blocks = [block for fn in document['functions'] for block in fn['blocks']]
            self.assertLessEqual(len(blocks), 1536)
            self.assertLessEqual(sum(len(block['ops']) for block in blocks), 8192)
            for fn in document['functions']:
                self.assertLessEqual(len(fn['blocks']), 256)
                self.assertLessEqual(len({p['name'] for block in fn['blocks']
                    for p in [*block['params'], *(out for op in block['ops'] for out in op['out'])]}), 2048)
                self.assertTrue(all(len(block['params']) <= 16 for block in fn['blocks']))

    def test_actual_f15_f37_have_unmodified_bodies_and_real_admitted_shape(self):
        workspace, provenance = compiler_borrowed_workspace()
        checked, closure = original_dependency_slice('f15')
        finite = _finite_borrowed_source(checked)
        self.assertEqual(closure['functions'], ['f15', 'f37'])
        actual = {fn['name']: fn for fn in finite['functions']}
        self.assertEqual(len(actual), 2)
        self.assertEqual(sum(len(fn['blocks']) for fn in actual.values()), 2)
        self.assertEqual(sum(len(b['ops']) for fn in actual.values() for b in fn['blocks']), 76)
        self.assertEqual([(fn['name'], op['attrs']['function']) for fn in actual.values()
                          for block in fn['blocks'] for op in block['ops'] if op['op'] == 'call'],
                         [('f15', 'f37')])
        for row in workspace['modules']:
            fn = row['core']['functions'][0]
            self.assertEqual(fn, actual[fn['name']])
            self.assertEqual(fn['effects'], ['read', 'write', 'trap'])
            self.assertEqual(fn['blocks'][0]['id'], fn['entry'])
            self.assertEqual(fn['blocks'][0]['term']['op'], 'ret')
            self.assertEqual(len(fn['blocks'][0]['term']['values']), 1)
            self.assertFalse(any(op['op'] == 'buffer.store' for op in fn['blocks'][0]['ops']))
            span = provenance['original_functions'][fn['name']]
            self.assertEqual(sha256(span['source_text'].encode()).hexdigest(), FUNCTIONS[fn['name']])
        self.assertEqual(workspace['modules'][0]['imports'],
                         [{'alias': 'f37', 'module': 'compiler_read64', 'symbol': 'f37'}])
        self.assertEqual(provenance['compiler_source_sha256'], COMPILER_SOURCE_SHA256)
        self.assertTrue(provenance['original_HIA_bodies_already_existed'])
        self.assertFalse(provenance['executed'])
        from hepta.hia_program import HIAProgramRejected
        scalar_export_attempt = checked.as_dict()
        scalar_export_attempt['exports'] = ['f15']
        with self.assertRaisesRegex(HIAProgramRejected, 'public exports cannot carry resource descriptors'):
            verify_program(scalar_export_attempt)

    def test_old_scalar_profiles_and_real_f47_remain_outside_borrowed_slice(self):
        from hepta.hia_scalar_modules import _finite_source
        from hepta.hia_scalar_helper_modules import _finite_helper_source
        checked, _ = original_dependency_slice('f15')
        for old in (_finite_source, _finite_helper_source):
            with self.subTest(profile=old.__name__), self.assertRaises(ValueError):
                old(checked)
        resource_cfg, closure = original_dependency_slice('f47')
        self.assertEqual(len(closure['functions']), 14)
        self.assertEqual(sum(len(fn['blocks']) for fn in resource_cfg.as_dict()['functions']), 55)
        self.assertEqual(len(next(fn for fn in resource_cfg.as_dict()['functions']
                                 if fn['name'] == 'f47')['blocks']), 9)
        with self.assertRaises(ValueError):
            _finite_borrowed_source(resource_cfg)
        # Read-only body does not authorize erasing the actual declared write effect.
        direct, _ = original_dependency_slice('f37')
        changed = direct.as_dict(); changed['functions'][0]['effects'] = ['read', 'trap']
        with self.assertRaises(ValueError):
            _finite_borrowed_source(verify_program(changed))
        from hepta.hia_program import HIAProgramRejected
        for effects in (['read', 'write', 'trap', 'read'], ['read', 'write', 'unknown_effect']):
            invalid = direct.as_dict(); invalid['functions'][0]['effects'] = effects
            with self.subTest(effects=effects), self.assertRaises(HIAProgramRejected):
                verify_program(invalid)
        extra = direct.as_dict(); extra['functions'][0]['effects'] = ['read', 'write', 'trap', 'alloc']
        with self.assertRaises(ValueError):
            _finite_borrowed_source(verify_program(extra))
        changed = direct.as_dict()
        fn = changed['functions'][0]
        fn['params'][0]['type'] = 'readbuf'; fn['blocks'][0]['params'][0]['type'] = 'readbuf'
        with self.assertRaises(ValueError):
            _finite_borrowed_source(verify_program(changed))

    def test_ambient_and_manifest_text_refuse_before_loading_any_owner(self):
        from hepta.hia_native_helpers import native_helpers_scope
        options = {role + suffix: None for role in ('graph', 'object', 'linker', 'frontend')
                   for suffix in ('_manifest', '_manifest_sha256')}
        with tempfile.TemporaryDirectory(prefix='hia-borrowed-source-') as folder:
            target = Path(folder).resolve() / 'uncreated'
            for value in ('', '/not-a-selection'):
                with patch.dict(os.environ, {'HEPTA_HIA_JSON_DECODE_MANIFEST': value}), \
                        patch('hepta.hia_borrowed_modules.ModuleImageSelection',
                              side_effect=AssertionError('ambient choice reached image mapping')):
                    with self.assertRaisesRegex(ValueError, 'ambient'):
                        build_borrowed_workspace(None, target, entry='f15', **options)
            with native_helpers_scope(), patch(
                    'hepta.hia_borrowed_modules.ModuleImageSelection',
                    side_effect=AssertionError('empty native scope reached image mapping')):
                with self.assertRaisesRegex(ValueError, 'ambient'):
                    build_borrowed_workspace(None, target, entry='f15', **options)
            self.assertFalse(target.exists())
            manifest = Path(folder).resolve() / 'unselected.json'
            with patch('hepta.hia_borrowed_module_native._read',
                       side_effect=AssertionError('invalid path reached file read')), \
                    patch('hepta.hia_borrowed_module_native._installed_json_image',
                          side_effect=AssertionError('invalid path reached native load')):
                for role in SOURCES:
                    for value in (manifest, manifest.as_posix().encode(), '', 'relative.json',
                                  manifest.as_posix() + '\0', manifest.as_posix() + '\n'):
                        with self.subTest(role=role, value=repr(value)), self.assertRaises(ValueError):
                            BorrowedImageSelection(role, value, '0' * 64)

    def test_independent_packet_extents_explicit_signature_and_installed_resources(self):
        from hepta.hia_agent_contract import NATIVE_SOURCE_FILES, DISCOVERY_FILES
        from tests.test_hia_agent_installed_resources import BUNDLED_SOURCE_BINDINGS
        checked, _ = original_dependency_slice('f37')
        core = checked.as_dict(); source = render_assembly(core).encode()
        good = independent_packet(core['module'].encode(), source)
        self.assertEqual(packet_assembly(good), source)
        cases = [good[:-1], good + b'x', b'HIAMODC2' + good[8:]]
        for offset, value in ((8, 2), (16, 0), (16, 129), (24, 128),
                              (32, 129), (40, 0), (48, 1), (56, 1)):
            bad = bytearray(good); struct.pack_into('<Q', bad, offset, value); cases.append(bytes(bad))
        for payload in cases:
            with self.subTest(sha256=sha256(payload).hexdigest()), self.assertRaises(ValueError):
                packet_assembly(payload)
        self.assertEqual(public_entry_symbol('f15', 1), b'.hia_borrowed_v1_m7_r1_e0e_p01.f15')
        self.assertEqual(public_entry_symbol('sum15', 16), b'.hia_borrowed_v1_m7_r1_e0e_p10.sum15')
        for name, argc in (('bad.name', 1), ('a' * 65, 1), ('f15', 0), ('f15', 17), ('f15', True)):
            with self.assertRaises(ValueError):
                public_entry_symbol(name, argc)
        for role, path in SOURCES.items():
            relative = path.relative_to(ROOT).as_posix()
            self.assertIn(relative, NATIVE_SOURCE_FILES)
            self.assertEqual(BUNDLED_SOURCE_BINDINGS[path.stem],
                             ('hepta.hia_borrowed_module_native', role))
        self.assertIn('HIA_BORROWED_MODULES_V1.md', DISCOVERY_FILES)


class BorrowedModuleNativeTests(unittest.TestCase):
    clone_selection = legacy.ScalarModuleNativeTests.clone_selection

    @classmethod
    def setUpClass(cls):
        cold_name = os.environ.get('HEPTA_HIA_BORROWED_MODULES_COLD_REPORT')
        evidence_name = os.environ.get('HEPTA_HIA_BORROWED_MODULES_FIXTURE_EVIDENCE')
        if not cold_name or not evidence_name:
            raise RuntimeError('matching complete-source cold and fresh borrowed evidence required')
        cls.folder = Path(evidence_name).absolute()
        if cls.folder.exists() or cls.folder.is_symlink() or cls.folder.parent.resolve() != cls.folder.parent:
            raise RuntimeError('fresh ordinary borrowed fixture directory required')
        cls.folder.mkdir(mode=0o700)
        cls.cold = Path(cold_name).absolute(); cls.cold_raw = cls.cold.read_bytes()
        outer = json.loads(cls.cold_raw)
        nested = json.loads(Path(outer['nested_report']).read_bytes())
        cls.compiler = Path(nested['generations'][-1]['produced_image'])
        from tools.build_hia_json_preflight import build, admit_cold_build
        cls.source_map = admit_cold_build(cls.compiler.read_bytes(), cls.cold_raw)
        cls.manifests = {}
        # Each build retains the original 20-second compiler child. The final
        # owner is the original scalar linker, used only to check profile refusal.
        for role, candidate in (('graph', 'core-module-graph'), ('object', 'borrowed-module-object'),
                                ('frontend', 'borrowed-module-frontend'),
                                ('linker', 'borrowed-module-linker'), ('legacy_linker', 'elf-linker')):
            path = build(cls.folder / ('build-' + role), cls.compiler, cls.cold, candidate=candidate)
            cls.manifests[role] = (path, sha256(path.read_bytes()).hexdigest())
        cls.options = {}
        roles = {'object': 'borrowed-object', 'frontend': 'borrowed-module-frontend',
                 'linker': 'borrowed-linker'}
        cls.selected = {}
        for role, (path, digest) in cls.manifests.items():
            if role != 'legacy_linker':
                cls.options[role + '_manifest'] = path.as_posix()
                cls.options[role + '_manifest_sha256'] = digest
            if role in ('graph', 'legacy_linker'):
                cls.selected[role] = ModuleImageSelection(
                    'graph' if role == 'graph' else 'linker', path.as_posix(), digest)
            else:
                cls.selected[role] = BorrowedImageSelection(roles[role], path.as_posix(), digest)
        identities = {key: dict(selected.identity) for key, selected in cls.selected.items()}
        assert len({value['compiler_sha256'] for value in identities.values()}) == 1
        for selected in cls.selected.values():
            assert isinstance(selected.native._entry, ctypes._CFuncPtr)
        cls.real_workspace, cls.real_provenance = compiler_borrowed_workspace()
        legacy.write_json(cls.folder / 'selection.json', {
            'schema': 'hepta.audit.borrowed-module-native-selection.v1',
            'cold_report_sha256': sha256(cls.cold_raw).hexdigest(),
            'compiler_sha256': sha256(cls.compiler.read_bytes()).hexdigest(),
            'four_producers_and_original_linker_control': identities,
            'source_manifest': cls.source_map, 'source_scope': 'matching-complete-source-cold',
            'new_general_resource_CFG_selfhost_closure': False,
        })

    @classmethod
    def tearDownClass(cls):
        from tools.build_hia_json_preflight import current_sources
        assert cls.cold.read_bytes() == cls.cold_raw
        assert current_sources() == cls.source_map
        for selected in cls.selected.values():
            selected.check()

    def observed_entries(self):
        counts = {'graph': 0, 'module_frontend': 0, 'module_object': 0, 'borrowed_linker': 0}
        roles = {'graph': ('graph', NativeCoreModuleGraph),
                 'borrowed-object': ('module_object', NativeBorrowedModuleObject),
                 'borrowed-module-frontend': ('module_frontend', NativeBorrowedModuleFrontend),
                 'borrowed-linker': ('borrowed_linker', NativeBorrowedModuleLinker)}
        stack = ExitStack()
        def observer(original):
            def initialize(instance, role, *args, **kwargs):
                original(instance, role, *args, **kwargs)
                key, factory = roles[role]
                entry = instance.native._entry
                if type(instance.native) is not factory or not isinstance(entry, ctypes._CFuncPtr):
                    raise AssertionError('an actual retained native producer entry is required')
                def counted(*values):
                    counts[key] += 1
                    return entry(*values)
                stack.callback(setattr, instance.native, '_entry', entry)
                instance.native._entry = counted
            return initialize
        stack.enter_context(patch.object(ModuleImageSelection, '__init__',
                                        observer(ModuleImageSelection.__init__)))
        stack.enter_context(patch.object(BorrowedImageSelection, '__init__',
                                        observer(BorrowedImageSelection.__init__)))
        return stack, counts


    def build_case(self, label, workspace, entry):
        folder = self.folder / label
        stack, counts = self.observed_entries()
        with stack, patch('hepta.hia_scalar_modules._module_packet',
                          side_effect=AssertionError('hosted module packet fallback reached')), \
                patch('hepta.hia_scalar_modules._render_assembly_document',
                      side_effect=AssertionError('hosted scalar assembly fallback reached')):
            image = build_borrowed_workspace(workspace, folder, entry=entry, **self.options)
        record = json.loads((folder / 'build.json').read_bytes())
        expected_counts = {'graph': 1, 'module_frontend': len(workspace['modules']),
                           'module_object': len(workspace['modules']), 'borrowed_linker': 1}
        self.assertEqual(counts, expected_counts)
        self.assertEqual(record['native_entries'], counts)
        self.assertEqual(record['source_manifest'], self.source_map)
        self.assertEqual(record['module_object_profile'], PROFILE)
        self.assertEqual(record['profile'], BUILD_PROFILE)
        self.assertEqual(record['core_scope'], 'complete-internal-resource-core-without-scalar-exports')
        self.assertIn(entry, record['logical_entry_export_names'])
        self.assertEqual(record['native_graph_receipt']['core_scalar_exports'], [])
        for name in ('host_assembly_or_packet_rendering', 'host_instruction_or_relocation_emission',
                     'frontend_grants_semantic_admission', 'borrowed_pointer_ownership_established',
                     'os_entry_is_borrowed_C_ABI', 'target_executed',
                     'general_resource_or_CFG_ABI', 'ordinary_SysV_ELF_object_compatibility',
                     'default_MCP_or_compiler_activated'):
            self.assertFalse(record[name], name)
        for index, row in enumerate(record['modules']):
            request = (folder / ('module-' + str(index) + '.packet.json')).read_bytes()
            packet = (folder / ('module-' + str(index) + '.packet.bin')).read_bytes()
            self.assertEqual(packet, native_packet_reference(request))
            self.assertEqual((folder / ('module-' + str(index) + '.hepta')).read_bytes(),
                             packet_assembly(packet))
            self.assertEqual(row['native_module_frontend_input']['sha256'], sha256(request).hexdigest())
            self.assertEqual(row['packet_sha256'], sha256(packet).hexdigest())
        self.assertEqual(sha256(image.read_bytes()).hexdigest(), record['executable_sha256'])
        checked = verify_program(json.loads((folder / 'linked-core.json').read_bytes()))
        self.assertNotIn('exports', checked.as_dict())
        fn = next(fn for fn in checked.as_dict()['functions'] if fn['name'] == entry)
        self.assertEqual(record['entry_abi']['parameters'], [p['type'] for p in fn['params']])
        self.assertEqual(record['entry_abi']['returns'], ['u64'])
        self.assertEqual(record['entry_abi']['effects'], ['read', 'write', 'trap'])
        legacy.write_json(folder / 'actual-native-entries.json', counts)
        return folder, record

    def owned_observe(self, directory, label, buffer, scalars, *, trap=False, expected=None):
        from tools.hia_selfhost_process_owner import run_owned
        from hepta.hia_program_runtime import HIAProgramTrap
        record = json.loads((directory / 'build.json').read_bytes())
        checked = verify_program(json.loads((directory / 'linked-core.json').read_bytes()))
        fn = next(fn for fn in checked.as_dict()['functions'] if fn['name'] == record['entry'])
        owner = _Owner(-1, bytearray(buffer))
        machine = _Machine(checked, 2000000, 16 << 20, None, 256)
        if trap:
            with self.assertRaises(HIAProgramTrap):
                machine.invoke(fn, [_View(owner, True), *scalars])
            expectation = {'mode': 'SIGILL'}
        else:
            actual_reference = machine.invoke(fn, [_View(owner, True), *scalars])[0]
            if expected is not None:
                self.assertEqual(actual_reference, expected)
            expectation = {'mode': 'value', 'u64': actual_reference}
        self.assertEqual(bytes(owner.data), buffer)
        buffer_name = 'owned-buffer-' + label + '.bin'
        (directory / buffer_name).write_bytes(buffer)
        request = {
            'schema': 'hepta.audit.owned-borrowed-fixture-request.v1',
            'source_root': str(ROOT),
            'source_sha256': {path: self.source_map[path] for path in (
                'hepta/hia_json_preflight_native.py', 'hepta/hia_borrowed_module_native.py',
                'hepta/hia_borrowed_modules.py', 'tests/hia_borrowed_owned_adapter.py')},
            'build_root': str(directory), 'build_sha256': sha256((directory / 'build.json').read_bytes()).hexdigest(),
            'buffer_name': buffer_name, 'buffer_sha256': sha256(buffer).hexdigest(),
            'scalars_u64': scalars, 'expectation': expectation,
        }
        request_path = directory / ('owned-request-' + label + '.json')
        legacy.write_json(request_path, request)
        legacy.write_json(directory / ('reference-' + label + '.json'), {
            'core_sha256': checked.sha256, 'entry': record['entry'],
            'buffer_sha256': sha256(buffer).hexdigest(), 'scalars_u64': scalars,
            'independent_Core_expected': expectation, 'buffer_unchanged': True})
        request_sha = sha256(request_path.read_bytes()).hexdigest()
        command = [sys.executable, '-I', '-B', str(OWNED_ADAPTER), str(request_path), request_sha]
        stdout, stderr = (directory / ('owned-' + label + suffix) for suffix in ('.stdout.raw', '.stderr.raw'))
        owned = run_owned(command, cwd=directory, env=dict(os.environ, PYTHONDONTWRITEBYTECODE='1'),
            stdout_path=stdout, stderr_path=stderr,
            receipt_path=directory / ('owned-' + label + '.owner.json'), qualification_seconds=2)
        self.assertEqual(owned['status'], 'QUALIFICATION_FAILED' if trap else 'OWNED_PROCESS_COMPLETED')
        self.assertEqual(owned['supervisor_returncode'], 1 if trap else 0)
        self.assertEqual(owned['returncode'], -signal.SIGILL if trap else 0)
        self.assertTrue(owned['exit_observed_before_deadline'])
        self.assertFalse(owned['timed_out'])
        self.assertTrue(owned['cleanup']['complete'])
        self.assertTrue(owned['cleanup']['observed_echild'])
        if not trap:
            self.assertEqual(stderr.read_bytes(), b'')
            observed = json.loads(stdout.read_bytes())
            self.assertEqual(observed['actual_result_u64'], expectation['u64'])
            self.assertEqual(observed['native_calls'], 1)
            self.assertEqual(observed['request_sha256'], request_sha)
            self.assertEqual(observed['entry_abi'], record['entry_abi'])
            self.assertTrue(observed['mapping_before_after_identical'])
            self.assertTrue(observed['owned_storage_before_after_equal'])
            self.assertFalse(observed['os_entry_called'])
        return owned


    def test_actual_f15_to_f37_native_relocation_packet_and_full_u64(self):
        directory, record = self.build_case('actual-f15-f37', self.real_workspace, 'f15')
        legacy.write_json(directory / 'original-compiler-functions.json', self.real_provenance)
        caller, callee = ((directory / ('module-' + str(i) + '.o')).read_bytes() for i in range(2))
        sections, symbols, relocations = legacy.object_tables(caller)
        _, callee_symbols, _ = legacy.object_tables(callee)
        imported = [s for s in symbols if s['section'] == 0 and s['binding'] == 1]
        expected_symbol = b'.hia_borrowed_slots_v1.m000fcompiler_read64f0003f37p020701r01e0e'
        self.assertEqual([s['name'] for s in imported], [expected_symbol])
        self.assertIn(expected_symbol, [s['name'] for s in callee_symbols if s['section'] == 1])
        self.assertEqual(len(relocations), 1)
        offset, info, addend = relocations[0]
        self.assertEqual((info & 0xffffffff, addend), (4, -4))
        self.assertEqual(symbols[info >> 32]['name'], expected_symbol)
        self.assertEqual(caller[sections[1][4] + offset - 1], 0xe8)
        self.assertEqual(struct.unpack_from('<I', caller, 48)[0], ELF_FLAGS)
        self.assertEqual(struct.unpack_from('<I', callee, 48)[0], ELF_FLAGS)
        abi = record['entry_abi']
        self.assertEqual(abi['parameters'], ['mutbuf'])
        self.assertEqual(abi['object_index'], 0)
        self.assertEqual(abi['logical_slot_bytes'], 16)
        self.assertEqual(abi['callable_bytes'], 13)
        self.assertEqual(abi['os_entry_offset'], 232)
        self.assertNotEqual(abi['callable_offset'], 234)
        for label, index_byte, value in (('zero', 0, 0),
                                        ('high-index-and-result', 255, 0x0123456789abcdef),
                                        ('wrap-all-ones', 17, MASK)):
            self.owned_observe(directory, label, read64_input(index_byte, value), [],
                               expected=(((value + 2) & MASK) * 16 + 576) & MASK)

    def test_owned_lengths_full_u64_checked_shift_and_sixteen_slot_call(self):
        workspace, provenance = compiler_borrowed_workspace(entry='f37')
        directory, record = self.build_case('direct-f37', workspace, 'f37')
        legacy.write_json(directory / 'original-compiler-functions.json', provenance)
        self.assertEqual(record['entry_abi']['object_index'], 1)
        self.assertEqual(record['entry_abi']['parameters'], ['mutbuf', 'u64'])
        for label, value in (('max-u64', MASK), ('high-u64', 0x80000000deadbeef)):
            raw = b'prefix!' + struct.pack('<Q', value)
            self.owned_observe(directory, label, raw, [7], expected=value)
        self.owned_observe(directory, 'last-byte-beyond-length', b'1234567', [0], trap=True)
        self.owned_observe(directory, 'empty-buffer', b'', [0], trap=True)
        self.owned_observe(directory, 'unsigned-large-index', b'12345678', [MASK], trap=True)
        shift_dir, _ = self.build_case('checked-shift', scalar_fixture(shift=True), 'entry')
        self.owned_observe(shift_dir, 'shift-zero', b'', [0], expected=0x8100000000000001)
        self.owned_observe(shift_dir, 'shift-63-wraps', b'', [63], expected=1 << 63)
        self.owned_observe(shift_dir, 'shift-64-traps', b'', [64], trap=True)
        workspace, values = scalar_fixture(sixteen=True)
        slots_dir, _ = self.build_case('sixteen-logical-slot-call', workspace, 'entry')
        expected = sum(value * (2 * index + 1) for index, value in enumerate(values)) & MASK
        reversed_expected = sum(value * (2 * index + 1)
                                for index, value in enumerate(reversed(values))) & MASK
        self.assertNotEqual(expected, reversed_expected)
        self.owned_observe(slots_dir, 'ordered-fifteen-scalars-plus-mutbuf', b'own', [], expected=expected)
        caller = (slots_dir / 'module-0.o').read_bytes()
        _, symbols, relocations = legacy.object_tables(caller)
        imports = [s['name'] for s in symbols if s['section'] == 0 and s['binding'] == 1]
        self.assertEqual(len(imports), 1)
        self.assertIn(b'p1007' + b'01' * 15 + b'r01e0e', imports[0])
        self.assertEqual(len(relocations), 1)
        legacy.write_json(slots_dir / 'slot-order-values.json', {
            'logical_argument_count': 16, 'first_argument': 'actual owned mutbuf descriptor',
            'fifteen_u64_values': values, 'expected_full_u64': expected,
            'reverse_order_full_u64': reversed_expected})


    def test_native_resource_origin_signature_profile_and_descriptor_refusals(self):
        directory, record = self.build_case('refusal-basis', self.real_workspace, 'f15')
        from hepta.hia_program import HIAProgramRejected
        from hepta.hia_core_module_graph_native import link_workspace
        selected = self.selected['graph']; selected.check()
        old_entry, old_calls = selected.native._entry, [0]
        def old_counted(*values):
            old_calls[0] += 1
            return old_entry(*values)
        with patch.object(selected.native, '_entry', old_counted), self.assertRaisesRegex(
                HIAProgramRejected, 'public exports cannot carry resource descriptors') as rejection:
            link_workspace(self.real_workspace, native=selected.native)
        selected.check()
        self.assertEqual(old_calls[0], 1)
        legacy.write_json(directory / 'original-scalar-export-refusal.json', {
            'error': str(rejection.exception), 'actual_native_graph_entries': old_calls[0],
            'unchanged_original_link_workspace': True,
            'workspace_sha256': record['workspace_sha256'],
            'new_complete_internal_core_sha256': record['core_sha256'],
            'new_Core_has_scalar_exports': False})
        packets = [(directory / ('module-' + str(i) + '.packet.bin')).read_bytes() for i in range(2)]
        source_request = json.loads((directory / 'module-1.packet.json').read_bytes())
        caller_request = json.loads((directory / 'module-0.packet.json').read_bytes())
        for label, effects in (('duplicate', ['read', 'write', 'trap', 'read']),
                               ('unknown', ['read', 'write', 'unknown_effect'])):
            bad = copy.deepcopy(caller_request)
            bad['imports'][0]['effects'] = effects
            raw = bounded_json_wire(bad, 8 << 20)
            folder = self.folder / ('frontend-effects-' + label); folder.mkdir()
            (folder / 'input.json').write_bytes(raw)
            selected = self.selected['frontend']; selected.check()
            entry, calls = selected.native._entry, [0]
            self.assertIsInstance(entry, ctypes._CFuncPtr)
            def counted(*values):
                calls[0] += 1
                return entry(*values)
            with patch.object(selected.native, '_entry', counted), \
                    patch('json.loads', side_effect=AssertionError('host JSON decoder reached')), \
                    patch('json.dumps', side_effect=AssertionError('host JSON encoder reached')), \
                    self.assertRaises(ValueError) as refusal:
                selected.native.pack_module(raw, max_nodes=4096, max_depth=64)
            selected.check()
            self.assertEqual(calls[0], 1)
            legacy.write_json(folder / 'result.json', {
                'actual_native_entries': calls[0], 'error': str(refusal.exception),
                'input_sha256': sha256(raw).hexdigest(),
                'selected_identity': dict(selected.identity)})

        rejected = []
        for label, change in (
                ('erase-declared-write', lambda fn: fn.update(effects=['read', 'trap'])),
                ('readbuf-instead-of-mutbuf', lambda fn: (
                    fn['params'][0].update(type='readbuf'),
                    fn['blocks'][0]['params'][0].update(type='readbuf'))),
                ('wrong-result', lambda fn: fn.update(returns=['u8'])),
                ('resource-alias', lambda fn: fn['blocks'][0]['ops'].insert(0, {
                    'op': 'borrow.mut', 'args': [fn['params'][0]['name']],
                    'out': [{'name': 'alias', 'type': 'mutbuf'}], 'attrs': {}})),
                ('write-instruction', lambda fn: fn['blocks'][0]['ops'].append({
                    'op': 'buffer.store', 'args': [fn['params'][0]['name'], 'v4', 'v5'],
                    'out': [], 'attrs': {}})),
                ('second-block', lambda fn: fn['blocks'].append({
                    **copy.deepcopy(fn['blocks'][0]), 'id': 'outside'})),
        ):
            bad = copy.deepcopy(source_request)
            change(bad['core']['functions'][0])
            rejected.append((label, native_packet_reference(bounded_json_wire(bad, 8 << 20))))
        for label, prefix in (('scalar-v1', b'HIAMODC1'), ('helper-v2', b'HIAMODC2')):
            rejected.append((label, prefix + packets[1][8:]))
        caller_header = struct.unpack_from('<8Q', packets[0])
        first_import = 64 + caller_header[2]
        self.assertEqual(caller_header[3], 1)
        for label, word, value in (('import-first-type', 5, 1), ('import-result', 4, 4),
                                   ('import-effects', 21, 10), ('import-seventeen', 3, 17),
                                   ('high-type-bits', 5, 1 << 32 | 7),
                                   ('extra-slot', 7, 1)):
            bad = bytearray(packets[0])
            struct.pack_into('<Q', bad, first_import + 8 * word, value)
            rejected.append((label, bytes(bad)))
        for label, packet in rejected:
            folder = self.folder / ('object-refusal-' + label); folder.mkdir()
            (folder / 'input.bin').write_bytes(packet)
            source = ctypes.create_string_buffer(packet, len(packet))
            output = ctypes.create_string_buffer(b'\xa5' * 257, 257)
            scratch = ctypes.create_string_buffer(1 << 20)
            selected = self.selected['object']; selected.check()
            self.assertIsInstance(selected.native._entry, ctypes._CFuncPtr)
            result = selected.native._entry(source, len(packet), output, 257, scratch, 1 << 20)
            (folder / 'output.bin').write_bytes(output.raw)
            legacy.write_json(folder / 'result.json', {
                'status_u64': result, 'native_entries': 1, 'capacity': 257,
                'input_sha256': sha256(packet).hexdigest(),
                'output_sha256': sha256(output.raw).hexdigest(),
                'source_unchanged': source.raw == packet,
                'selected_identity': dict(selected.identity)})
            selected.check()
            self.assertEqual((result, output.raw, source.raw), (INVALID, b'\xa5' * 257, packet))

        objects = tuple((directory / ('module-' + str(i) + '.o')).read_bytes() for i in range(2))
        entry = record['entry_symbol'].encode()
        old_linker = self.selected['legacy_linker']; old_linker.check()
        with self.assertRaises(ValueError):
            old_linker.native.link(objects, entry)
        old_linker.check()
        new_linker = self.selected['linker']; new_linker.check()
        zero_flags = bytearray(objects[0]); struct.pack_into('<I', zero_flags, 48, 0)
        (self.folder / 'link-refusal-zero-flags.o').write_bytes(zero_flags)
        with self.assertRaises(ValueError):
            new_linker.native.link((bytes(zero_flags), objects[1]), entry, argument_count=1)
        new_linker.check()
        original = (directory / 'linked.borrowed.bin').read_bytes()
        offset = len(original) - 256
        for label, word, value in (('OS-not-callable', 4, 232), ('implicit-guard-skip', 4, 234),
                                   ('entry-size', 5, 12), ('RX-limit', 7, len(original)),
                                   ('scalar-signature', 12, 1), ('object-index', 29, 2),
                                   ('symbol-index', 31, 1), ('argc', 8, 2), ('reserved-type', 13, 1)):
            bad = bytearray(original); struct.pack_into('<Q', bad, offset + 8 * word, value)
            (self.folder / ('descriptor-refusal-' + label + '.bin')).write_bytes(bad)
            with self.subTest(label=label), self.assertRaises(ValueError):
                unpack_linked(bytes(bad), objects, entry, 1)
        bad = bytearray(original); bad[record['entry_abi']['callable_offset']] ^= 1
        (self.folder / 'descriptor-refusal-wrapper.bin').write_bytes(bad)
        with self.assertRaises(ValueError):
            unpack_linked(bytes(bad), objects, entry, 1)
        legacy.write_json(self.folder / 'profile-refusals.json', {
            'old_linker_rejected_HBR1': True, 'new_linker_rejected_zero_flags': True,
            'descriptor_cases': 10, 'raw_object_cases': len(rejected),
            'no_rejected_object_or_descriptor_executed': True})

    def test_exact_selection_warm_custody_and_separate_OS_trap_entry(self):
        wrong = dict(self.options)
        wrong['object_manifest_sha256'] = '0' * 64
        stack, counts = self.observed_entries()
        with stack, self.assertRaisesRegex(ValueError, 'manifest identity'):
            build_borrowed_workspace(self.real_workspace, self.folder / 'bad-manifest',
                                     entry='f15', **wrong)
        self.assertEqual(set(counts.values()), {0})
        path, digest = self.clone_selection('object', 'different-compiler',
                                           lambda value: value.update(compiler_sha256='0' * 64))
        wrong = dict(self.options)
        wrong.update(object_manifest=path.as_posix(), object_manifest_sha256=digest)
        stack, counts = self.observed_entries()
        with stack, self.assertRaisesRegex(ValueError, 'same exact compiler'):
            build_borrowed_workspace(self.real_workspace, self.folder / 'bad-compiler',
                                     entry='f15', **wrong)
        self.assertEqual(set(counts.values()), {0})
        for role, exact_role in (('object', 'borrowed-object'),
                                 ('frontend', 'borrowed-module-frontend'), ('linker', 'borrowed-linker')):
            path, digest = self.clone_selection(role, 'warm-drift-' + role)
            selected = BorrowedImageSelection(exact_role, path.as_posix(), digest)
            self.assertIsInstance(selected.native._entry, ctypes._CFuncPtr)
            image = path.parent / 'image.bin'; raw = image.read_bytes()
            image.write_bytes(raw[:-1] + bytes([raw[-1] ^ 1]))
            with self.assertRaisesRegex(ValueError, 'changed'):
                selected.check()
        self.assertFalse((self.folder / 'bad-manifest').exists())
        self.assertFalse((self.folder / 'bad-compiler').exists())
        directory, record = self.build_case('OS-entry-is-only-refusal', self.real_workspace, 'f15')
        executable = directory / 'linked.elf'; raw = executable.read_bytes()
        self.assertEqual(raw[232:256], b'\x0f\x0b' + b'\0' * 22)
        self.assertEqual(struct.unpack_from('<Q', raw, 24)[0], 4194304 + 232)
        executable.chmod(0o700)
        from tools.hia_selfhost_process_owner import run_owned
        command = [sys.executable, '-I', '-B', '-c',
            'import os,resource,sys;resource.setrlimit(resource.RLIMIT_CORE,(0,0));'
            'os.execve(sys.argv[1],[sys.argv[1]],{"PATH":"/usr/bin:/bin","LANG":"C.UTF-8"})',
            executable.as_posix()]
        owned = run_owned(command, cwd=directory, env={'PATH': '/usr/bin:/bin', 'LANG': 'C.UTF-8'},
            stdout_path=directory / 'OS-entry.stdout.raw', stderr_path=directory / 'OS-entry.stderr.raw',
            receipt_path=directory / 'OS-entry.owner.json', qualification_seconds=2)
        self.assertEqual(owned['status'], 'QUALIFICATION_FAILED')
        self.assertEqual(owned['supervisor_returncode'], 1)
        self.assertEqual(owned['returncode'], -signal.SIGILL)
        self.assertFalse(owned['timed_out'])
        self.assertTrue(owned['exit_observed_before_deadline'])
        self.assertTrue(owned['cleanup']['complete'])
        self.assertTrue(owned['cleanup']['observed_echild'])
        self.assertEqual(executable.read_bytes(), raw)
        self.assertEqual((directory / 'OS-entry.stdout.raw').read_bytes(), b'')
        # A separate owned buffer/slot adapter uses only the explicit descriptor.
        self.owned_observe(directory, 'explicit-slots-after-OS-refusal', read64_input(0, 1), [],
                           expected=624)
        self.assertFalse(record['os_entry_is_borrowed_C_ABI'])


if __name__ == '__main__':
    unittest.main()
