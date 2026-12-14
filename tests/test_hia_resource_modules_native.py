"""Original f121 typed-resource closure through HIA module owners.

Source controls use the unchanged Core interpreter and explicit byte-level
expectations. Native controls build actual selected owners and supervise each
owned target with the existing two-second process owner. No recursive target,
foreign pointer, shell entry or live service is executed.
"""
from __future__ import annotations

import copy
import ctypes
from contextlib import ExitStack
from hashlib import sha256
import json
import os
from pathlib import Path
import signal
import struct
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from hepta.hia_agent_assembly import assemble_program
from hepta.hia_core_module_graph_native import WORKSPACE_SCHEMA
from hepta.hia_program import HIAProgramRejected, verify_program
from hepta.hia_program_runtime import HIAProgramTrap, _Machine, _Owner, _View
from hepta.hia_program_tools import bounded_json_wire
from hepta.hia_resource_module_native import (
    PROFILE, BUILD_PROFILE, MEMORY_AUTHORITY, INPUT_SCHEMA,
    public_entry_symbol, packet_assembly, unpack_linked,
)
from hepta.hia_resource_modules import _resource_profile_source, KERNEL_POLICY
from tools.hia_compiler_resource_workspace import (
    FUNCTIONS, COMPILER_SOURCE_SHA256, compiler_resource_workspace,
)
from tests import test_hia_borrowed_cfg_semantics as _previous

ROOT = Path(__file__).resolve().parents[1]
MASK = (1 << 64) - 1
ADAPTER = ROOT / 'tests/hia_resource_owned_adapter.py'
ADAPTER_SOURCES = (
    'hepta/hia_json_preflight_native.py', 'hepta/hia_borrowed_modules.py',
    'hepta/hia_resource_module_native.py', 'hepta/hia_resource_modules.py',
    'tests/hia_borrowed_cfg_owned_adapter.py', 'tests/hia_resource_owned_adapter.py',
)
CANARY_BEFORE, CANARY_AFTER = b'\xa7' * 16, b'\x7a' * 16
RECORD_BASE = 1010448


def original_closure(entry='f121'):
    workspace, provenance = compiler_resource_workspace(entry=entry)
    core = verify_program({
        'schema': 'hepta.hia.program.v8', 'module': 'original_resource_reference',
        'functions': [copy.deepcopy(fn) for row in workspace['modules']
                      for fn in row['core']['functions']],
    })
    return core, workspace, provenance


def reference(checked, entry, arguments):
    """Observe original Core semantics; a budget or invariant failure is not a trap."""
    machine = _Machine(checked, 2000000, 16 << 20, None, 256)
    function = next(fn for fn in checked.as_dict()['functions'] if fn['name'] == entry)
    if [kind for kind, _ in arguments] != [p['type'] for p in function['params']]:
        raise ValueError('reference arguments must preserve the original complete type vector')
    values, owners = [], {}
    for index, (kind, value) in enumerate(arguments):
        if kind == 'u64':
            values.append(value)
        else:
            owner = _Owner(-index - 1, bytearray(value))
            owners[index] = owner
            values.append(_View(owner, kind == 'mutbuf'))
    try:
        result = machine.invoke(function, values)
        trap = None
    except HIAProgramTrap as exc:
        result, trap = None, exc.code
    return {'values': result, 'trap': trap, 'steps': machine.steps,
            'regions': {index: bytes(owner.data) for index, owner in owners.items()}}


def _word(buffer, offset, value, width=8):
    if not 0 <= value < 1 << (width * 8) or not 0 <= offset <= len(buffer) - width:
        raise ValueError('explicit fixture word does not fit')
    buffer[offset:offset + width] = value.to_bytes(width, 'little')


def f121_vector(label):
    """Two real fixups and two function signatures, with exact independent outputs.

    These values select both outer iterations, the f113 search backedge, the
    f112 byte-comparison backedge and both f121 parameter-loop iterations.
    The error variant enters original f35, not a replacement error path.
    """
    raw = bytearray(RECORD_BASE + 96)
    _word(raw, 24, 0x11223344, 4)
    _word(raw, 640, 1)
    _word(raw, 648, 2)
    raw[64] = 2
    for index in range(2):
        record = RECORD_BASE + 48 * index
        _word(raw, record, 3 * index)
        _word(raw, record + 8, 3)
        _word(raw, record + 16, 7 + index)
        _word(raw, record + 24, MASK)
        function = 4096 + 320 * index
        _word(raw, function + 24, 2)
        _word(raw, function + 32, 1)
        _word(raw, function + 48, 1)
        _word(raw, function + 56, 5)
        _word(raw, function + 184, 1)
        _word(raw, function + 240, 3 * index, 4)
        raw[function + 248] = 3
        _word(raw, function + 256, 7 + index, 4)
    source = b'catdog'
    if label == 'early-zero':
        raw = raw[:648]
        _word(raw, 640, 0)
        return [('readbuf', b''), ('mutbuf', bytes(raw))], None, 0, bytes(raw)
    if label == 'first-word-trap':
        raw = raw[:644]
        return [('readbuf', b''), ('mutbuf', bytes(raw))], 'bounds', None, bytes(raw)
    if label == 'record-read-trap':
        raw = raw[:RECORD_BASE + 20]
        after = bytearray(raw)
        _word(after, 456, 0)
        _word(after, 464, 3)
        return [('readbuf', source), ('mutbuf', bytes(raw))], 'bounds', None, bytes(after)
    if label == 'bad-parameter':
        _word(raw, 4096 + 320 + 56, 17)
    elif label not in ('two-loops', 'readonly-read-trap'):
        raise ValueError('unknown exact f121 vector')
    after = bytearray(raw)
    _word(after, 456, 3)
    _word(after, 464, 3)
    _word(after, 472, 8)
    _word(after, RECORD_BASE + 24, 0)
    if label == 'readonly-read-trap':
        return [('readbuf', source[:-1]), ('mutbuf', bytes(raw))], 'bounds', None, bytes(after)
    _word(after, RECORD_BASE + 48 + 24, 1)
    if label == 'bad-parameter':
        _word(after, 40, 68, 4)
        _word(after, 104, 0x11223344, 4)
    return [('readbuf', source), ('mutbuf', bytes(raw))], None, 0, bytes(after)


def f112_vector(label):
    raw = bytearray(512)
    _word(raw, 0, 3, 4)
    raw[8] = 3
    _word(raw, 456, 0, 4)
    raw[464] = 3
    source, value, trap = b'catcat', 1, None
    if label == 'mismatch':
        source, value = b'catcar', 0
    elif label == 'length-mismatch':
        raw[8], source, value = 2, b'', 0
    elif label == 'read-trap':
        source, value, trap = b'catca', None, 'bounds'
    elif label != 'equal':
        raise ValueError('unknown exact f112 vector')
    return [('readbuf', source), ('mutbuf', bytes(raw)), ('u64', 0)], trap, value, bytes(raw)


def f113_vector(label):
    raw = bytearray(512)
    _word(raw, 456, 0, 4)
    raw[464] = 3
    _word(raw, 472, 7, 4)
    for index, offset in enumerate((3, 6)):
        record = index * 24
        _word(raw, record, offset, 4)
        raw[record + 8] = 3
        _word(raw, record + 16, 7, 4)
    if label == 'search-backedge':
        arguments = [('readbuf', b'catdogcat'), ('mutbuf', bytes(raw)),
                     ('u64', 0), ('u64', 24), ('u64', 2)]
        return arguments, None, 1, bytes(raw)
    if label == 'wrapped-field':
        _word(raw, 0, 5, 4)
        arguments = [('readbuf', b''), ('mutbuf', bytes(raw)),
                     ('u64', MASK - 15), ('u64', 24), ('u64', 1)]
        return arguments, None, 1, bytes(raw)
    if label == 'zero-count':
        arguments = [('readbuf', b''), ('mutbuf', b''),
                     ('u64', MASK), ('u64', MASK), ('u64', 0)]
        return arguments, None, 0, b''
    raise ValueError('unknown exact f113 vector')


def _private_workspace(checked, entry):
    core = checked.as_dict()
    return {'schema': WORKSPACE_SCHEMA, 'entry': core['module'],
            'modules': [{'core': core, 'exports': [entry], 'imports': []}]}


def _simple(types=('readbuf', 'mutbuf'), name='typed'):
    names = ['arg' + str(index) for index in range(len(types))]
    signature = ','.join(name + ':' + typ for name, typ in zip(names, types, strict=True))
    return assemble_program((
        'hia-asm.v1 hepta.hia.program.v8 vector_fixture\n'
        'fn ' + name + '(' + signature + ') -> (u64) effects(read,write,trap) entry(b0)\n'
        'block b0(' + signature + ')\n'
        '  result:u64 = const() {"value":0}\n'
        '  ret(result)\nend\n').encode())


class ResourceModuleSourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.original, cls.workspace, cls.provenance = original_closure()

    def assert_reference_vector(self, entry, vector):
        arguments, trap, result, after = vector
        actual = reference(self.original, entry, arguments)
        self.assertEqual(actual['trap'], trap)
        self.assertEqual(actual['values'], None if trap else [result])
        mutable = next(index for index, (kind, _) in enumerate(arguments) if kind == 'mutbuf')
        self.assertEqual(actual['regions'][mutable], after)
        for index, (kind, value) in enumerate(arguments):
            if kind == 'readbuf':
                self.assertEqual(actual['regions'][index], value)
        self.assertLess(actual['steps'], 2000000)

    def test_exact_ten_original_bodies_effects_and_all_call_edges_are_preserved(self):
        p = self.provenance
        self.assertEqual(p['compiler_source_sha256'], COMPILER_SOURCE_SHA256)
        self.assertEqual((p['functions'], p['blocks'], p['operations']), (10, 47, 360))
        self.assertEqual(len(p['cross_module_call_sites']), 32)
        self.assertEqual(set(p['function_dependency_order']), set(FUNCTIONS))
        self.assertEqual(p['new_HIA_function_bodies'], [])
        self.assertFalse(p['whole_f0_or_general_Core_closed'])
        self.assertFalse(p['executed'])
        self.assertNotIn('exports', self.original.as_dict())
        for name, span in p['original_functions'].items():
            raw = span['source_text'].encode()
            self.assertEqual(len(raw), FUNCTIONS[name]['bytes'])
            self.assertEqual(sha256(raw).hexdigest(), FUNCTIONS[name]['sha256'])
        original = {fn['name']: fn for fn in self.original.as_dict()['functions']}
        for module in self.workspace['modules']:
            self.assertNotIn('exports', module['core'])
            self.assertEqual(len(module['core']['functions']), 1)
            fn = module['core']['functions'][0]
            self.assertEqual(fn, original[fn['name']])
            self.assertEqual(fn['effects'], ['read', 'write', 'trap'])
            self.assertEqual([p['type'] for p in fn['params']], FUNCTIONS[fn['name']]['parameters'])
            self.assertEqual({row['alias'] for row in module['imports']},
                             {op['attrs']['function'] for b in fn['blocks']
                              for op in b['ops'] if op['op'] == 'call'})
        self.assertEqual(_resource_profile_source(self.original), self.original.as_dict())

    def test_original_f121_nested_loops_error_branch_and_first_fault_exact_bytes(self):
        for label in ('two-loops', 'bad-parameter', 'early-zero', 'first-word-trap',
                      'record-read-trap', 'readonly-read-trap'):
            with self.subTest(vector=label):
                self.assert_reference_vector('f121', f121_vector(label))
        arguments, _, _, after = f121_vector('two-loops')
        self.assertEqual(int.from_bytes(after[RECORD_BASE + 72:RECORD_BASE + 80], 'little'), 1)
        self.assertNotEqual(arguments[1][1], after)
        _, _, _, failed = f121_vector('bad-parameter')
        self.assertEqual(failed[40:44], b'\x44\0\0\0')
        self.assertEqual(failed[104:108], b'\x44\x33\x22\x11')

    def test_original_dual_resource_search_loops_and_wrapped_field_order(self):
        for label in ('equal', 'mismatch', 'length-mismatch', 'read-trap'):
            with self.subTest(function='f112', vector=label):
                self.assert_reference_vector('f112', f112_vector(label))
        for label in ('search-backedge', 'wrapped-field', 'zero-count'):
            with self.subTest(function='f113', vector=label):
                self.assert_reference_vector('f113', f113_vector(label))

    def test_zero_resource_callers_keep_mask14_and_full_unsigned_predicates(self):
        values = (0, 1, 4, 5, 6, 9, 10, 15, 16, 17, 1 << 63, MASK)
        for entry in ('f96', 'f98'):
            fn = next(fn for fn in self.original.as_dict()['functions'] if fn['name'] == entry)
            self.assertEqual(fn['effects'], ['read', 'write', 'trap'])
            self.assertEqual([p['type'] for p in fn['params']], ['u64'])
            for value in values:
                allowed = 1 <= value <= 4 or 10 <= value <= 15
                if entry == 'f98':
                    allowed = allowed or value in (5, 16)
                with self.subTest(entry=entry, value=value):
                    actual = reference(self.original, entry, [('u64', value)])
                    self.assertIsNone(actual['trap'])
                    self.assertEqual(actual['values'], [int(allowed)])
                    self.assertEqual(actual['regions'], {})

    def test_full_type_vector_symbols_bounds_and_old_profiles_remain_separate(self):
        for types in ((), ('u64',), ('readbuf', 'mutbuf'), ('mutbuf', 'readbuf'),
                      ('u64', 'readbuf', 'u64', 'mutbuf'), ('u64',) * 16):
            symbol = public_entry_symbol('entry', types, 14)
            self.assertIn(b''.join({ 'u64': b'01', 'readbuf': b'06', 'mutbuf': b'07'}[t]
                                   for t in types), symbol)
            self.assertTrue(symbol.endswith(b'r01e0e.entry'))
        self.assertNotEqual(public_entry_symbol('e', ('readbuf', 'mutbuf'), 14),
                            public_entry_symbol('e', ('mutbuf', 'readbuf'), 14))
        self.assertEqual(len(public_entry_symbol('x' * 63, ('u64',) * 16, 14)), 128)
        for entry, types, effects in (('x' * 64, ('u64',) * 16, 14),
                                     ('entry', ('u64',) * 17, 14),
                                     ('entry', ('u32',), 14),
                                     ('entry', ('mutbuf',), 15),
                                     ('entry', ('mutbuf',), True)):
            with self.subTest(entry=entry, types=types, effects=effects), self.assertRaises(ValueError):
                public_entry_symbol(entry, types, effects)
        from hepta.hia_borrowed_cfg_modules import _finite_borrowed_cfg_source
        with self.assertRaises(ValueError):
            _finite_borrowed_cfg_source(self.original)
        self.assertLessEqual(len(INPUT_SCHEMA.encode()), 24)
        self.assertEqual(INPUT_SCHEMA, 'hepta.hia.rsrc-json.v1')
        self.assertEqual(PROFILE, 'hia.resource-module-kernel.v1-linux-x86_64')
        bad = self.original.as_dict()
        bad['exports'] = ['f121']
        with self.assertRaisesRegex(HIAProgramRejected, 'public exports cannot carry resource'):
            verify_program(bad)

    def test_explicit_authority_precedes_selection_and_real_isolated_cli_help(self):
        from hepta.hia_resource_modules import build_resource_workspace
        from hepta.hia_resource_module_native import ResourceModuleImageSelection
        target = ROOT / 'not-created-resource-module-authority-test'
        self.assertFalse(target.exists())
        options = {role + suffix: None for role in ('graph', 'object', 'linker', 'frontend')
                   for suffix in ('_manifest', '_manifest_sha256')}
        with patch.object(ResourceModuleImageSelection, '__init__',
                          side_effect=AssertionError('selection reached before authority check')):
            for authority in (None, '', 'owned-readonly.v1', 'owned-exclusive-mutbuf.v1',
                              'unknown', True, 1):
                with self.subTest(authority=authority), self.assertRaises(ValueError):
                    build_resource_workspace(self.workspace, target, entry='f121',
                                             memory_authority=authority, **options)
        self.assertFalse(target.exists())
        with tempfile.TemporaryDirectory(prefix='hia-resource-cli-source-') as outside:
            for name in ('build_hia_resource_module_object', 'build_hia_resource_module_frontend',
                         'build_hia_resource_module_linker', 'compile_hia_resource_modules'):
                with self.subTest(cli=name):
                    result = subprocess.run([sys.executable, '-I', '-B',
                        (ROOT / ('tools/' + name + '.py')).as_posix(), '--help'],
                        cwd=outside, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                        timeout=10, check=False)
                    self.assertEqual(result.returncode, 0, result.stderr.decode(errors='replace'))
                    self.assertEqual(result.stderr, b'')
                    self.assertIn(b'usage:', result.stdout)
            self.assertEqual(list(Path(outside).iterdir()), [])

    def test_both_resource_kinds_remain_original_origin_and_effect_obligations(self):
        for entry in ('f112', 'f113', 'f121'):
            fn = next(fn for fn in self.original.as_dict()['functions'] if fn['name'] == entry)
            self.assertEqual([p['type'] for p in fn['params'][:2]], ['readbuf', 'mutbuf'])
        # Read-only storage is an actual runtime authority, not a changed type
        # declaration or a public pointer/length assertion.
        fn = next(fn for fn in self.original.as_dict()['functions'] if fn['name'] == 'f36')
        owner = _Owner(-1, bytearray(8))
        machine = _Machine(self.original, 2000000, 16 << 20, None, 256)
        with self.assertRaisesRegex(HIAProgramRejected, 'write through non-mutable view'):
            machine.invoke(fn, [_View(owner, False), 0, MASK])
        self.assertEqual(bytes(owner.data), bytes(8))
        for effects in (['read', 'write', 'trap', 'trap'], ['read', 'write', 'trap', 'unknown']):
            changed = _simple().as_dict()
            changed['functions'][0]['effects'] = effects
            with self.subTest(effects=effects), self.assertRaises(HIAProgramRejected):
                verify_program(changed)
        _, workspace, provenance = original_closure('f98')
        self.assertEqual(set(provenance['function_dependency_order']), {'f96', 'f98'})
        self.assertEqual(sum(len(m['core']['functions']) for m in workspace['modules']), 2)


class ResourceModuleNativeTests(unittest.TestCase):
    """Five explicit native groups; original 20-second compile and 2-second target limits."""
    write_json = staticmethod(_previous.BorrowedCfgNativeTests.write_json)
    exclusive_bytes = staticmethod(_previous.BorrowedCfgNativeTests.exclusive_bytes)
    read_owned_file = staticmethod(_previous.BorrowedCfgNativeTests.read_owned_file)

    @classmethod
    def setUpClass(cls):
        from tools.build_hia_json_preflight import build, admit_cold_build
        from hepta.hia_scalar_module_object_native import ModuleImageSelection
        from hepta.hia_resource_module_native import ResourceModuleImageSelection

        cold_name = os.environ.get('HEPTA_HIA_RESOURCE_MODULE_COLD_REPORT')
        evidence_name = os.environ.get('HEPTA_HIA_RESOURCE_MODULE_FIXTURE_EVIDENCE')
        if not cold_name or not evidence_name:
            raise RuntimeError('matching complete-source cold and fresh resource module evidence required')
        cls.folder = Path(evidence_name).absolute()
        if (cls.folder.exists() or cls.folder.is_symlink()
                or cls.folder.parent.resolve() != cls.folder.parent):
            raise RuntimeError('new ordinary resource module fixture directory required')
        cls.folder.mkdir(mode=0o700)
        cls.cold = Path(cold_name).absolute()
        cls.cold_raw = cls.cold.read_bytes()
        outer = json.loads(cls.cold_raw)
        nested = json.loads(Path(outer['nested_report']).read_bytes())
        cls.compiler = Path(nested['generations'][-1]['produced_image'])
        cls.source_map = admit_cold_build(cls.compiler.read_bytes(), cls.cold_raw)
        cls.options, cls.selected, cls.manifests = {}, {}, {}
        cls.extra_selected = []
        roles = {'object': 'resource-object', 'frontend': 'resource-module-frontend',
                 'linker': 'resource-linker'}
        for role, candidate in (('graph', 'core-module-graph'),
                                ('object', 'resource-module-object'),
                                ('frontend', 'resource-module-frontend'),
                                ('linker', 'resource-module-linker')):
            manifest = build(cls.folder / ('build-' + role), cls.compiler, cls.cold,
                             candidate=candidate)
            digest = sha256(manifest.read_bytes()).hexdigest()
            cls.manifests[role] = (manifest.as_posix(), digest)
            cls.options[role + '_manifest'] = manifest.as_posix()
            cls.options[role + '_manifest_sha256'] = digest
            cls.selected[role] = (ModuleImageSelection('graph', manifest.as_posix(), digest)
                if role == 'graph' else ResourceModuleImageSelection(
                    roles[role], manifest.as_posix(), digest))
        identities = {role: dict(selected.identity) for role, selected in cls.selected.items()}
        if len({item['compiler_sha256'] for item in identities.values()}) != 1:
            raise AssertionError('four resource owners do not share one actual compiler')
        for selected in cls.selected.values():
            if not isinstance(selected.native._entry, ctypes._CFuncPtr):
                raise AssertionError('actual mapped native producer is required')
        for path in ADAPTER_SOURCES:
            if sha256((ROOT / path).read_bytes()).hexdigest() != cls.source_map[path]:
                raise AssertionError('adapter source is outside the admitted complete source')
        cls.write_json(cls.folder / 'selection.json', {
            'schema': 'hepta.audit.resource-module-native-selection.v1',
            'cold_report_sha256': sha256(cls.cold_raw).hexdigest(),
            'compiler_sha256': sha256(cls.compiler.read_bytes()).hexdigest(),
            'four_actual_native_owners': identities, 'source_manifest': cls.source_map,
            'memory_authority_intent': MEMORY_AUTHORITY,
            'storage_authority_granted_by_manifest': False,
            'whole_f0_or_general_Core_closed': False,
        })

    @classmethod
    def tearDownClass(cls):
        from tools.build_hia_json_preflight import current_sources
        if cls.cold.read_bytes() != cls.cold_raw or current_sources() != cls.source_map:
            raise AssertionError('cold or complete resource source authority changed')
        for selected in (*cls.selected.values(), *cls.extra_selected):
            selected.check()

    def observed_entries(self):
        from hepta.hia_core_module_graph_native import NativeCoreModuleGraph
        from hepta.hia_scalar_module_object_native import ModuleImageSelection
        from hepta.hia_resource_module_native import (
            ResourceModuleImageSelection, NativeResourceModuleObject,
            NativeResourceModuleFrontend, NativeResourceModuleLinker)
        counts = {'graph': 0, 'module_frontend': 0, 'module_object': 0, 'resource_linker': 0}
        roles = {'graph': ('graph', NativeCoreModuleGraph),
                 'resource-object': ('module_object', NativeResourceModuleObject),
                 'resource-module-frontend': ('module_frontend', NativeResourceModuleFrontend),
                 'resource-linker': ('resource_linker', NativeResourceModuleLinker)}
        stack = ExitStack()
        def observe(original):
            def initialize(instance, role, *args, **kwargs):
                original(instance, role, *args, **kwargs)
                name, factory = roles[role]
                target = instance.native._entry
                if type(instance.native) is not factory or not isinstance(target, ctypes._CFuncPtr):
                    raise AssertionError('actual native owner and selected role differ')
                def counted(*values):
                    counts[name] += 1
                    return target(*values)
                stack.callback(setattr, instance.native, '_entry', target)
                instance.native._entry = counted
            return initialize
        stack.enter_context(patch.object(ModuleImageSelection, '__init__',
                                         observe(ModuleImageSelection.__init__)))
        stack.enter_context(patch.object(ResourceModuleImageSelection, '__init__',
                                         observe(ResourceModuleImageSelection.__init__)))
        return stack, counts

    def build_case(self, label, entry, workspace=None):
        from hepta.hia_resource_modules import build_resource_workspace
        if workspace is None:
            workspace, provenance = compiler_resource_workspace(entry=entry)
        else:
            provenance = None
        folder = self.folder / label
        observer, counts = self.observed_entries()
        with observer, patch('hepta.hia_scalar_modules._module_packet',
                side_effect=AssertionError('host packet fallback reached')), \
                patch('hepta.hia_scalar_modules._render_assembly_document',
                side_effect=AssertionError('host assembly fallback reached')):
            image = build_resource_workspace(workspace, folder, entry=entry,
                memory_authority=MEMORY_AUTHORITY, **self.options)
        record = json.loads((folder / 'build.json').read_bytes())
        wanted = {'graph': 1, 'module_frontend': len(workspace['modules']),
                  'module_object': len(workspace['modules']), 'resource_linker': 1}
        self.assertEqual(counts, wanted)
        self.assertEqual(record['native_entries'], wanted)
        self.assertEqual(record['schema'], 'hepta.hia.resource-module-build.v1')
        self.assertEqual(record['status'], 'NATIVE_RESOURCE_MODULES_LINKED_UNEXECUTED')
        self.assertEqual(record['profile'], BUILD_PROFILE)
        self.assertEqual(record['module_object_profile'], PROFILE)
        self.assertEqual(record['kernel_policy'], KERNEL_POLICY)
        self.assertEqual(record['logical_entry_source_name'], entry)
        self.assertEqual(record['source_manifest'], self.source_map)
        self.assertEqual(record['entry_abi']['logical_slot_bytes'], 16)
        self.assertEqual(record['entry_abi']['memory_authority_required'], MEMORY_AUTHORITY)
        self.assertEqual(record['native_graph_receipt']['core_scalar_exports'], [])
        self.assertIn(record['entry'], record['logical_entry_export_names'])
        for field in ('host_assembly_or_packet_rendering', 'host_instruction_or_relocation_emission',
                      'frontend_grants_semantic_admission', 'resource_pointer_ownership_established',
                      'memory_authority_established_by_build', 'os_entry_is_borrowed_C_ABI',
                      'target_executed', 'all_input_refinement_proved',
                      'general_Core_or_selfhost_compiler_closed', 'ordinary_SysV_ELF_object_compatibility',
                      'default_MCP_or_compiler_activated'):
            self.assertIs(record[field], False, field)
        self.assertEqual(sha256(image.read_bytes()).hexdigest(), record['executable_sha256'])
        core = verify_program(json.loads((folder / 'linked-core.json').read_bytes()))
        self.assertEqual(core.sha256, record['core_sha256'])
        self.assertNotIn('exports', core.as_dict())
        fn = next(fn for fn in core.as_dict()['functions'] if fn['name'] == record['entry'])
        self.assertEqual(record['entry_abi']['parameters'], [p['type'] for p in fn['params']])
        self.assertEqual(set(record['entry_abi']['effects']), {'read', 'write', 'trap'})
        for index, row in enumerate(record['modules']):
            prefix = 'module-' + str(index)
            wire = (folder / (prefix + '.packet.json')).read_bytes()
            packet = (folder / (prefix + '.packet.bin')).read_bytes()
            body = (folder / (prefix + '.hepta')).read_bytes()
            obj = (folder / (prefix + '.o')).read_bytes()
            self.assertEqual(packet_assembly(packet), body)
            self.assertEqual(sha256(wire).hexdigest(), row['native_module_frontend_input']['sha256'])
            self.assertEqual(sha256(packet).hexdigest(), row['packet_sha256'])
            self.assertEqual(sha256(obj).hexdigest(), row['object_sha256'])
        self.write_json(folder / 'actual-native-entries.json', counts)
        if provenance is not None:
            self.write_json(folder / 'original-compiler-provenance.json', provenance)
        return folder, record

    def prepare_request(self, folder, label, arguments, expectation):
        actual = []
        for index, (kind, value) in enumerate(arguments):
            if kind == 'u64':
                actual.append({'type': kind, 'value': value})
                continue
            name = 'owned-input-' + label + '-' + str(index) + '.bin'
            storage = 'owned-cfg-resource-' + label + '-' + str(index) + '.bin'
            self.assertFalse(os.path.lexists(folder / storage))
            self.exclusive_bytes(folder / name, value)
            actual.append({'type': kind, 'input_name': name,
                'input_sha256': sha256(value).hexdigest(), 'storage_name': storage,
                'authority': 'owned-readonly.v1' if kind == 'readbuf' else 'owned-exclusive-mutbuf.v1'})
        return {'schema': 'hepta.audit.owned-resource-module-request.v1',
            'source_root': ROOT.as_posix(),
            'source_sha256': {path: self.source_map[path] for path in ADAPTER_SOURCES},
            'build_root': folder.as_posix(),
            'build_sha256': sha256((folder / 'build.json').read_bytes()).hexdigest(),
            'arguments': actual, 'expectation': expectation, 'memory_authority': MEMORY_AUTHORITY}

    def run_child(self, folder, label, request):
        from tools.hia_selfhost_process_owner import run_owned
        request_path = folder / ('owned-request-' + label + '.json')
        request_sha = self.write_json(request_path, request)
        stdout, stderr = folder / ('owned-' + label + '.stdout.raw'), folder / ('owned-' + label + '.stderr.raw')
        owned = run_owned([sys.executable, '-I', '-B', ADAPTER.as_posix(),
            request_path.as_posix(), request_sha], cwd=folder,
            env=dict(os.environ, PYTHONDONTWRITEBYTECODE='1'),
            stdout_path=stdout, stderr_path=stderr,
            receipt_path=folder / ('owned-' + label + '.owner.json'), qualification_seconds=2)
        self.assertTrue(owned['exit_observed_before_deadline'])
        self.assertFalse(owned['timed_out'])
        self.assertTrue(owned['cleanup']['complete'])
        self.assertTrue(owned['cleanup']['observed_echild'])
        return owned, stdout, stderr, request_sha

    def owned_observe(self, folder, label, arguments, *, trap, result, expected_regions):
        record = json.loads((folder / 'build.json').read_bytes())
        checked = verify_program(json.loads((folder / 'linked-core.json').read_bytes()))
        oracle = reference(checked, record['entry'], arguments)
        self.assertEqual(oracle['trap'], trap)
        self.assertEqual(oracle['values'], None if trap else [result])
        self.assertEqual(oracle['regions'], expected_regions)
        expectation = {'mode': 'SIGILL'} if trap else {'mode': 'value', 'u64': result}
        request = self.prepare_request(folder, label, arguments, expectation)
        self.write_json(folder / ('reference-' + label + '.json'), {
            'schema': 'hepta.audit.resource-module-reference.v1',
            'core_sha256': checked.sha256, 'logical_source_entry': record['logical_entry_source_name'],
            'entry': record['entry'], 'expected': expectation, 'trap_code': trap,
            'reference_steps': oracle['steps'],
            'ordered_types': [kind for kind, _ in arguments],
            'regions': {str(index): {'bytes': len(value), 'sha256': sha256(value).hexdigest()}
                        for index, value in expected_regions.items()},
            'partial_store_is_atomic': False,
        })
        owned, stdout, stderr, request_sha = self.run_child(folder, label, request)
        self.assertEqual((owned['status'], owned['supervisor_returncode'], owned['returncode']),
            ('QUALIFICATION_FAILED', 1, -signal.SIGILL) if trap
            else ('OWNED_PROCESS_COMPLETED', 0, 0))
        observations = []
        for index, argument in enumerate(request['arguments']):
            if argument['type'] == 'u64':
                continue
            initial = arguments[index][1]
            guarded, identity = self.read_owned_file(folder / argument['storage_name'],
                                                      (1 << 20) + 32, exact_mode=0o600)
            before_raw, _ = self.read_owned_file(
                folder / (argument['storage_name'] + '.before.json'), 65536)
            before = json.loads(before_raw)
            self.assertEqual(before['schema'], 'hepta.audit.owned-resource-region-created.v1')
            self.assertEqual(before['identity'], identity)
            self.assertEqual(before['logical_slot'], index)
            self.assertEqual(before['parameter_type'], argument['type'])
            self.assertEqual(before['region_authority'], argument['authority'])
            self.assertEqual(before['memory_authority'], MEMORY_AUTHORITY)
            self.assertEqual(before['storage_name'], argument['storage_name'])
            self.assertEqual(before['guarded_bytes'], len(initial) + 32)
            self.assertEqual(before['guarded_sha256'],
                             sha256(CANARY_BEFORE + initial + CANARY_AFTER).hexdigest())
            self.assertEqual(before['payload_bytes'], len(initial))
            self.assertEqual(before['input_sha256'], sha256(initial).hexdigest())
            self.assertIs(before['new_exclusive_file'], True)
            self.assertIs(before['parent_observation_after_owned_cleanup_only'], True)
            self.assertIs(before['all_actual_regions_disjoint'], True)
            self.assertIs(before['actual_mapping_read_only'], argument['type'] == 'readbuf')
            self.assertEqual(guarded[:16], CANARY_BEFORE)
            self.assertEqual(guarded[-16:], CANARY_AFTER)
            self.assertEqual(guarded[16:-16], expected_regions[index])
            immutable, _ = self.read_owned_file(folder / argument['input_name'], 1 << 20, exact_mode=0o600)
            self.assertEqual(immutable, initial)
            observations.append({'logical_slot': index, 'parameter_type': argument['type'],
                'storage_name': argument['storage_name'], 'identity': identity,
                'payload_after_sha256': sha256(guarded[16:-16]).hexdigest(),
                'guarded_after_sha256': sha256(guarded).hexdigest(),
                'canaries_equal': True, 'initial_input_unchanged': True})
        self.assertEqual(len({(r['identity']['dev'], r['identity']['ino']) for r in observations}),
                         len(observations))
        parent = {'schema': 'hepta.audit.parent-resource-module-observation.v1',
            'request_sha256': request_sha, 'owned_returncode': owned['returncode'],
            'cleanup_observed_echild': True, 'parent_read_only_after_cleanup': True,
            'regions': observations, 'prefix_observed_after_SIGILL': bool(trap),
            'atomic_write_claimed': False}
        self.write_json(folder / ('parent-observation-' + label + '.json'), parent)
        if trap:
            self.assertEqual(stdout.read_bytes(), b'')
        else:
            self.assertEqual(stderr.read_bytes(), b'')
            observed = json.loads(stdout.read_bytes())
            self.assertEqual(observed['schema'], 'hepta.audit.owned-resource-full-u64.v1')
            self.assertEqual(observed['actual_result_u64'], result)
            self.assertEqual(observed['status_u32'], 0)
            self.assertEqual(observed['native_calls'], 1)
            self.assertEqual(observed['request_sha256'], request_sha)
            self.assertEqual(observed['entry_abi'], record['entry_abi'])
            self.assertEqual(observed['source_sha256'], request['source_sha256'])
            self.assertEqual(observed['ordered_parameter_types'], [kind for kind, _ in arguments])
            self.assertEqual(observed['logical_entry_source_name'], record['logical_entry_source_name'])
            self.assertEqual(len(observed['regions']), len(observations))
            for actual, wanted in zip(observed['regions'], observations, strict=True):
                for name in ('logical_slot', 'parameter_type', 'storage_name', 'identity',
                             'guarded_after_sha256', 'payload_after_sha256', 'canaries_equal'):
                    self.assertEqual(actual[name], wanted[name])
                if actual['parameter_type'] == 'readbuf':
                    self.assertIs(actual['read_only_bytes_equal'], True)
            for field in ('result_canaries_equal', 'all_actual_regions_disjoint',
                          'mapping_before_after_identical', 'retained_files_before_after_equal'):
                self.assertIs(observed[field], True, field)
            self.assertIs(observed['os_entry_called'], False)
            self.assertIs(observed['partial_store_is_atomic'], False)
        return parent

    def observe_vector(self, folder, label, vector):
        arguments, trap, result, after = vector
        expected = {index: after if kind == 'mutbuf' else value
                    for index, (kind, value) in enumerate(arguments) if kind != 'u64'}
        return self.owned_observe(folder, label, arguments, trap=trap,
                                  result=result, expected_regions=expected)

    def test_original_f121_all_ten_module_bodies_nested_loops_and_first_faults(self):
        folder, record = self.build_case('original-f121', 'f121')
        self.assertEqual(len(record['modules']), 10)
        self.assertEqual(record['entry_abi']['parameters'], ['readbuf', 'mutbuf'])
        for label in ('two-loops', 'bad-parameter', 'early-zero', 'first-word-trap',
                      'record-read-trap', 'readonly-read-trap'):
            with self.subTest(vector=label):
                self.observe_vector(folder, label, f121_vector(label))

    def test_original_readonly_and_mutable_search_backedges_and_wrapped_offsets(self):
        folder, _ = self.build_case('original-f112', 'f112')
        for label in ('equal', 'mismatch', 'length-mismatch', 'read-trap'):
            with self.subTest(function='f112', vector=label):
                self.observe_vector(folder, label, f112_vector(label))
        folder, _ = self.build_case('original-f113', 'f113')
        for label in ('search-backedge', 'wrapped-field', 'zero-count'):
            with self.subTest(function='f113', vector=label):
                self.observe_vector(folder, label, f113_vector(label))

    def test_zero_resource_original_calls_preserve_full_unsigned_values_and_mask14(self):
        folder, record = self.build_case('original-f98', 'f98')
        self.assertEqual(len(record['modules']), 2)
        self.assertEqual(record['entry_abi']['parameters'], ['u64'])
        self.assertEqual(record['entry_abi']['effects'], ['read', 'write', 'trap'])
        for index, value in enumerate((0, 4, 5, 6, 10, 15, 16, 17, 1 << 63, MASK)):
            with self.subTest(value=value):
                expected = int(1 <= value <= 5 or 10 <= value <= 16)
                self.owned_observe(folder, 'predicate-' + str(index), [('u64', value)],
                    trap=None, result=expected, expected_regions={})

    def test_actual_native_parser_descriptor_and_old_cfg_profile_reject_mismatches(self):
        from hepta.hia_resource_module_native import MAGIC, ELF_FLAGS
        frontend, emitter = self.selected['frontend'].native, self.selected['object'].native
        valid = _simple().as_dict()
        def packet(document, label):
            wire = bounded_json_wire({'schema': INPUT_SCHEMA, 'imports': [],
                'exports': [{'local': 'typed', 'symbol': 'typed'}], 'core': document}, 8 << 20)
            made = frontend.pack_module(wire)
            self.exclusive_bytes(self.folder / ('direct-' + label + '.packet.bin'), made)
            return made
        good = packet(valid, 'valid')
        obj = emitter.emit_module(good)
        self.assertEqual(struct.unpack_from('<2Q', good), (MAGIC, 1))
        self.assertEqual(struct.unpack_from('<I', obj, 48)[0], ELF_FLAGS)
        self.exclusive_bytes(self.folder / 'direct-valid.o', obj)
        for label in ('entry-fewer', 'entry-more', 'entry-type'):
            bad = copy.deepcopy(valid)
            fn, block = bad['functions'][0], bad['functions'][0]['blocks'][0]
            if label == 'entry-fewer':
                block['params'].pop()
            elif label == 'entry-more':
                block['params'].append({'name': 'extra', 'type': 'u64'})
            elif label == 'entry-type':
                block['params'][0]['type'] = 'mutbuf'
            with self.subTest(raw=label), self.assertRaises(ValueError):
                emitter.emit_module(packet(bad, label))
        duplicate = copy.deepcopy(valid)
        duplicate['functions'][0]['effects'].append('read')
        # The representation frontend preserves function effects verbatim.
        # Both semantic owners reject this same invalid declaration.
        duplicate_packet = packet(duplicate, 'duplicate-effect-admission-refusal')
        effect_text = b'effects(read,write,trap)'
        self.assertEqual(packet_assembly(good).count(effect_text), 1)
        self.assertEqual(packet_assembly(duplicate_packet),
                         packet_assembly(good).replace(
                             effect_text, b'effects(read,write,trap,read)', 1))
        with self.assertRaises(HIAProgramRejected) as rejected:
            verify_program(duplicate)
        self.assertEqual(rejected.exception.code, 'E_HIA_EFFECT')
        # emit_module checks unchanged sentinel output before ValueError;
        # no object is returned, linked or adopted, and no target is invoked.
        with self.assertRaises(ValueError):
            emitter.emit_module(duplicate_packet)
        # Test the descriptor consumer with real generated objects and image;
        # no native target is invoked on any malformed representation.
        folder, record = self.build_case('descriptor', 'typed', _private_workspace(_simple(), 'typed'))
        payload = (folder / 'linked.resource.bin').read_bytes()
        objects = tuple((folder / ('module-' + str(index) + '.o')).read_bytes()
                        for index in range(len(record['modules'])))
        symbol = record['entry_symbol'].encode()
        for word, value in ((8, 1), (11, 2), (12, 7), (13, 6), (14, 1), (29, 64), (31, 0)):
            altered = bytearray(payload)
            struct.pack_into('<Q', altered, len(payload) - 256 + 8 * word, value)
            with self.subTest(descriptor_word=word), self.assertRaises(ValueError):
                unpack_linked(bytes(altered), objects, symbol, ('readbuf', 'mutbuf'), 14)
        # An actual old profile frame, not just a foreign-magic check, must
        # retain the one-mutbuf/forward-CFG refusal.
        from tools.build_hia_json_preflight import build
        from hepta.hia_borrowed_cfg_native import (
            BorrowedCfgImageSelection, INPUT_SCHEMA as OLD_SCHEMA)
        old = {}
        for role, candidate in (('object', 'borrowed-cfg-module-object'),
                                ('frontend', 'borrowed-cfg-module-frontend')):
            manifest = build(self.folder / ('old-v3-' + role), self.compiler, self.cold, candidate=candidate)
            selected = BorrowedCfgImageSelection('borrowed-cfg-object' if role == 'object'
                else 'borrowed-cfg-module-frontend', manifest.as_posix(),
                sha256(manifest.read_bytes()).hexdigest())
            self.extra_selected.append(selected)
            old[role] = selected.native
        original, _, _ = original_closure()
        old_wire = bounded_json_wire({'schema': OLD_SCHEMA, 'imports': [],
            'exports': [{'local': 'f121', 'symbol': 'f121'}], 'core': original.as_dict()}, 8 << 20)
        # The old representation frontend also preserves legal Core outside
        # its object's narrower profile; the old object owns that refusal.
        old_full_packet = old['frontend'].pack_module(old_wire)
        self.assertEqual(old_full_packet[:16], b'HIABORC3' + struct.pack('<Q', 3))
        self.exclusive_bytes(self.folder / 'old-v3-original-closure.packet.bin', old_full_packet)
        from hepta.hia_borrowed_cfg_native import packet_assembly as old_packet_assembly
        self.assertEqual(assemble_program(old_packet_assembly(old_full_packet)).as_dict(),
                         original.as_dict())
        with self.assertRaises(ValueError):
            old['object'].emit_module(old_full_packet)
        # A separate legal one-mutbuf Core frame reaches the old object, whose
        # own strictly-forward CFG guard still rejects the non-entry self edge.
        cyclic = next(document for label, admitted, document in _previous.cfg_refusal_documents()
                      if label == 'nonentry-self-edge' and admitted)
        verify_program(cyclic)
        old_loop_wire = bounded_json_wire({'schema': OLD_SCHEMA, 'imports': [],
            'exports': [{'local': 'target', 'symbol': 'target'}], 'core': cyclic}, 8 << 20)
        old_packet = old['frontend'].pack_module(old_loop_wire)
        self.exclusive_bytes(self.folder / 'old-v3-nonentry-self-edge.packet.bin', old_packet)
        with self.assertRaises(ValueError):
            old['object'].emit_module(old_packet)

    def test_owned_authority_disjoint_storage_and_call_cycles_refuse_before_entry(self):
        from hepta.hia_resource_modules import build_resource_workspace
        folder, _ = self.build_case('authority', 'typed', _private_workspace(_simple(), 'typed'))
        values = [('readbuf', b'abc'), ('mutbuf', b'\x59' * 8)]
        for label in ('unknown', 'readonly-write', 'duplicate-storage', 'raw-pointer'):
            request = self.prepare_request(folder, label, values, {'mode': 'value', 'u64': 0})
            if label == 'unknown':
                request['arguments'][0]['authority'] = 'unknown'
            elif label == 'readonly-write':
                request['arguments'][1]['authority'] = 'owned-readonly.v1'
            elif label == 'duplicate-storage':
                request['arguments'][1]['storage_name'] = request['arguments'][0]['storage_name']
            else:
                request['pointer'] = 0
            owned, stdout, stderr, _ = self.run_child(folder, label, request)
            self.assertEqual((owned['status'], owned['supervisor_returncode'], owned['returncode']),
                             ('QUALIFICATION_FAILED', 1, 1))
            self.assertEqual(stdout.read_bytes(), b'')
            self.assertTrue(stderr.read_bytes())
            for argument in request['arguments']:
                self.assertFalse(os.path.lexists(folder / argument['storage_name']))
                self.assertFalse(os.path.lexists(folder / (argument['storage_name'] + '.before.json')))
        label = 'preexisting'
        request = self.prepare_request(folder, label, values, {'mode': 'value', 'u64': 0})
        storage = folder / request['arguments'][0]['storage_name']
        self.exclusive_bytes(storage, b'untouched preexisting storage')
        before, identity = self.read_owned_file(storage, 65536, exact_mode=0o600)
        owned, stdout, stderr, _ = self.run_child(folder, label, request)
        self.assertEqual((owned['status'], owned['supervisor_returncode'], owned['returncode']),
                         ('QUALIFICATION_FAILED', 1, 1))
        self.assertEqual(stdout.read_bytes(), b'')
        self.assertTrue(stderr.read_bytes())
        self.assertEqual(self.read_owned_file(storage, 65536, exact_mode=0o600), (before, identity))
        self.assertFalse((folder / request['arguments'][1]['storage_name']).exists())
        for cross_module in (False, True):
            checked, cyclic = _previous.recursion_refusal_workspace(cross_module=cross_module)
            self.assertEqual(len(checked.as_dict()['functions']), 2)
            destination = self.folder / ('refuse-cross-cycle' if cross_module else 'refuse-local-cycle')
            stack, counts = self.observed_entries()
            with stack, self.assertRaises(ValueError) as rejected:
                build_resource_workspace(cyclic, destination, entry='cycle_a',
                    memory_authority=MEMORY_AUTHORITY, **self.options)
            self.assertEqual(counts, {'graph': 1, 'module_frontend': 0 if cross_module else 1,
                                     'module_object': 0 if cross_module else 1, 'resource_linker': 0})
            self.assertFalse(destination.exists())
            self.write_json(self.folder / ('cross-cycle.json' if cross_module else 'local-cycle.json'), {
                'schema': 'hepta.audit.resource-module-cycle-refusal.v1',
                'Core_type_admitted': True, 'native_entries': counts,
                'error': str(rejected.exception), 'cyclic_target_executed': False,
                'two_second_owner_used_as_recursion_proof': False,
            })


if __name__ == '__main__':
    unittest.main()
