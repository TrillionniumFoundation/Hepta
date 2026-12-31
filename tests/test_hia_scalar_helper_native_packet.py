"""Explicit HIA module-packet ownership, exact old-reference bytes and refusals.

These definitions add no claimed execution result. Native controls consume a
matching fresh cold compiler, retain actual inputs/outputs, and keep the original
20-second compiler and two-second full-width ELF observer boundaries.
"""
from __future__ import annotations

import copy
import ctypes
from contextlib import ExitStack
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import struct
import unittest
from unittest.mock import patch

from hepta.hia_agent_assembly import assemble_program, render_assembly, _render_assembly_document
from hepta.hia_program import HIAProgramRejected, verify_program, execute_program
from hepta.hia_program_tools import bounded_json_wire
from hepta.hia_core_module_graph_image import NativeCoreModuleGraph
from hepta.hia_core_module_graph_native import WORKSPACE_SCHEMA
from hepta.hia_json_decode_native import arena_sizes
from hepta.hia_scalar_module_object_native import (
    ModuleImageSelection, NativeScalarHelperModuleObject, NativeModuleElfLinker,
    HELPER_PROFILE,
)
from hepta.hia_scalar_helper_module_frontend_native import (
    NativeScalarHelperModuleFrontend, SOURCE, SCHEMA, INPUT_SCHEMA, PROFILE,
    OUTPUT_LIMIT, packet_assembly,
)
from hepta.hia_scalar_helper_native_packet import build_native_packet_scalar_helper_workspace
from hepta.hia_scalar_helper_modules import build_scalar_helper_workspace, _finite_helper_source
from tools.hia_compiler_scalar_helper_workspace import (
    COMPILER_SOURCE, COMPILER_SOURCE_SHA256, compiler_helper_workspace,
)
from tests import test_hia_scalar_modules_native as legacy

ROOT = Path(__file__).resolve().parents[1]
F47_SHA256 = 'ec4912fbc3dd261905df18eb4ac3b38c44c4644e0d649cd288700a7941a3d072'
TYPE_WORDS = {'u64': 1, 'usize': 2, 'u32': 3, 'u8': 4, 'bool': 5, 'u16': 10}


def wire(value):
    return json.dumps(value, separators=(',', ':'), ensure_ascii=False).encode()


def envelope(core, imports=None, exports=None):
    return {'schema': INPUT_SCHEMA, 'core': core,
            'imports': [] if imports is None else imports,
            'exports': [] if exports is None else exports}


def scalar_core():
    return {'schema': 'hepta.hia.program.v8', 'module': 'packet_sample',
            'functions': [{'name': 'body', 'params': [], 'returns': ['u64'],
                'effects': [], 'entry': 'b0', 'blocks': [{'id': 'b0', 'params': [],
                    'ops': [{'op': 'const', 'args': [],
                        'out': [{'name': 'answer', 'type': 'u64'}],
                        'attrs': {'value': (1 << 63) + 37}}],
                    'term': {'op': 'ret', 'values': ['answer']}}]}]}


def independent_packet(value):
    """Separate reference: old renderer plus explicitly written little-endian words."""
    core, imports, exports = value['core'], value['imports'], value['exports']
    text = _render_assembly_document(core).encode()
    module = core['module'].encode('ascii')
    data = bytearray(b'HIAMODC2')
    data += struct.pack('<7Q', 2, len(module), len(imports), len(exports), len(text), 0, 0)
    data += module
    for item in imports:
        alias, target, symbol = (item[key].encode('ascii') for key in ('alias', 'module', 'symbol'))
        types = [TYPE_WORDS[t] for t in item['params']]
        effects = sum({'read': 2, 'write': 4, 'trap': 8}[e] for e in item['effects'])
        data += struct.pack('<22Q', len(alias), len(target), len(symbol), len(types),
                            TYPE_WORDS[item['returns'][0]], *types,
                            *([0] * (16 - len(types))), effects)
        data += alias + target + symbol
    for item in exports:
        local, symbol = (item[key].encode('ascii') for key in ('local', 'symbol'))
        data += struct.pack('<2Q', len(local), len(symbol)) + local + symbol
    return bytes(data) + text


def vm_packet(value):
    """Run the new HIA document in the existing independent Core VM."""
    from hepta.hia_program_runtime import _Machine, _Owner, _View
    raw = wire(value)
    arena, keys = arena_sizes(len(raw), 4096, 64)
    state = bytearray(arena)
    profile = 1 if 'exports' in value['core'] else 0
    struct.pack_into('<QQQ', state, 40, profile, 4096, 64)
    checked = assemble_program(SOURCE.read_bytes())
    machine = _Machine(checked, 2000000, 16 << 20, None, 256)
    owners = [_Owner(-1, bytearray(raw)),
              _Owner(-2, bytearray(max(OUTPUT_LIMIT, keys))),
              _Owner(-3, state)]
    entry = next(fn for fn in checked.as_dict()['functions'] if fn['name'] == 'f0')
    result = machine.invoke(entry, [_View(owners[0], False),
                                   _View(owners[1], True), _View(owners[2], True)])[0]
    return result, bytes(owners[1].data[:result]) if result < 0xfffffffa else None


def real_f47_dependency_document():
    raw = COMPILER_SOURCE.read_bytes()
    if len(raw) != 466227 or sha256(raw).hexdigest() != COMPILER_SOURCE_SHA256:
        raise AssertionError('the original compiler source changed')
    checked = assemble_program(raw)
    document = checked.as_dict()
    functions = {fn['name']: fn for fn in document['functions']}
    names, pending = set(), ['f47']
    while pending:
        name = pending.pop()
        if name in names:
            continue
        names.add(name)
        for block in functions[name]['blocks']:
            for op in block['ops']:
                if op['op'] == 'call':
                    pending.append(op['attrs']['function'])
    expected = {'f47', 'f98', 'f96', 'f37', 'f9', 'f35', 'f39', 'f38',
                'f110', 'f17', 'f20', 'f25', 'f24', 'f45'}
    if names != expected:
        raise AssertionError('actual f47 call closure changed')
    matches = list(re.finditer(rb'(?ms)^fn f47\([^\n]*\n.*?^end\n', raw))
    if len(matches) != 1 or sha256(matches[0].group()).hexdigest() != F47_SHA256:
        raise AssertionError('actual f47 source span changed')
    partial = {'schema': document['schema'], 'module': 'compiler_f47',
               'functions': [copy.deepcopy(fn) for fn in document['functions']
                             if fn['name'] in names]}
    return partial, {
        'original_compiler_sha256': sha256(raw).hexdigest(),
        'original_f47_source_sha256': F47_SHA256,
        'original_f47_source': matches[0].group().decode(),
        'actual_function_names': [fn['name'] for fn in partial['functions']],
        'f47_blocks': len(functions['f47']['blocks']),
        'f47_params': functions['f47']['params'],
        'f47_effects': functions['f47']['effects'],
        'general_resource_module_ABI_closed': False,
    }


class ScalarHelperPacketSourceTests(unittest.TestCase):
    def test_official_source_and_original_compiler_limits(self):
        from tools.generate_hia_scalar_helper_module_frontend import document, _renderer_nodes
        from hepta.hia_core_json_frontend_native import SOURCE as ORIGINAL_SOURCE
        from tools.generate_hia_core_json_frontend import document as original_document
        from tools.hia_selfhost_limits import (MODULE_MAX_INSTRUCTIONS, MAX_CORE_NODES,
                                               MODULE_MAX_RELOCATIONS, MODULE_RELOCATION_STRIDE)
        generated = document()
        self.assertEqual(SOURCE.read_bytes(), render_assembly(generated).encode())
        self.assertEqual(ORIGINAL_SOURCE.read_bytes(), render_assembly(original_document()).encode())
        self.assertEqual((MODULE_MAX_INSTRUCTIONS, MAX_CORE_NODES, MODULE_MAX_RELOCATIONS), (8192, 262144, 12000))
        self.assertEqual(MODULE_RELOCATION_STRIDE, 24)
        self.assertLessEqual(len(generated['functions']), 128)
        self.assertLessEqual(sum(len(fn['blocks']) for fn in generated['functions']), 1536)
        self.assertLessEqual(sum(len(b['ops']) for fn in generated['functions']
                                 for b in fn['blocks']), 8192)
        for fn in generated['functions']:
            self.assertLessEqual(len(fn['blocks']), 256)
            self.assertLessEqual(len({p['name'] for b in fn['blocks']
                for p in [*b['params'], *(v for op in b['ops'] for v in op['out'])]}), 2048)
            self.assertTrue(all(len(b['params']) <= 16 for b in fn['blocks']))
        self.assertEqual(_renderer_nodes()[0].name, 'render_module_core')
        self.assertEqual(OUTPUT_LIMIT, 1 << 20)

    def test_independent_VM_full_frame_and_real_partial_import_not_admitted(self):
        original = assemble_program(COMPILER_SOURCE.read_bytes()).as_dict()
        f98 = copy.deepcopy(next(fn for fn in original['functions'] if fn['name'] == 'f98'))
        partial = {'schema': original['schema'], 'module': 'compiler_scalar', 'functions': [f98]}
        with self.assertRaises(HIAProgramRejected):
            verify_program(partial)
        request = envelope(partial, [{'alias': 'f96', 'module': 'compiler_integer', 'symbol': 'f96',
            'params': ['u64'], 'returns': ['u64'], 'effects': ['read', 'write', 'trap']}])
        expected = independent_packet(request)
        self.assertEqual(vm_packet(request), (len(expected), expected))
        self.assertNotIn(b'fn f96(', packet_assembly(expected))
        self.assertIn(b'{"function":"f96"}', packet_assembly(expected))
        wrong = copy.deepcopy(request); wrong['imports'][0]['effects'].append('read')
        self.assertEqual(vm_packet(wrong)[0], 0xfffffffb)

    def test_explicit_selection_and_empty_ambient_refuse_before_mapping(self):
        import tempfile
        options = {role + suffix: None for role in ('graph', 'object', 'linker')
                   for suffix in ('_manifest', '_manifest_sha256')}
        with tempfile.TemporaryDirectory(prefix='hia-packet-source-') as folder:
            target = Path(folder) / 'uncreated'
            for manifest, digest in ((None, None), (None, '0' * 64), ('x', None),
                                     ('x', ''), ('x', 'g' * 64)):
                with self.subTest(manifest=manifest, digest=digest), patch(
                        'hepta.hia_scalar_modules.ModuleImageSelection',
                        side_effect=AssertionError('image mapping reached')):
                    with self.assertRaises(ValueError):
                        build_native_packet_scalar_helper_workspace(
                            None, target, entry='entry', **options,
                            frontend_manifest=manifest, frontend_manifest_sha256=digest)
            with patch.dict(os.environ, {'HEPTA_HIA_JSON_DECODE_MANIFEST': ''}), patch(
                    'hepta.hia_scalar_modules.ModuleImageSelection',
                    side_effect=AssertionError('ambient selection reached mapping')):
                with self.assertRaisesRegex(ValueError, 'ambient'):
                    build_native_packet_scalar_helper_workspace(
                        None, target, entry='entry', **options,
                        frontend_manifest='unselected.json', frontend_manifest_sha256='0' * 64)
            self.assertFalse(target.exists())

    def test_real_f47_resources_CFG_and_recursive_dependency_stay_outside_profile(self):
        document, evidence = real_f47_dependency_document()
        checked = verify_program(document)
        self.assertEqual(evidence['f47_blocks'], 9)
        self.assertEqual([p['type'] for p in evidence['f47_params']].count('mutbuf'), 2)
        self.assertEqual(len(document['functions']), 14)
        self.assertEqual(evidence['f47_effects'], ['read', 'write', 'trap'])
        with self.assertRaisesRegex(ValueError, 'one-block scalar'):
            _finite_helper_source(checked)
        self.assertFalse(evidence['general_resource_module_ABI_closed'])

    def test_packet_extents_and_installed_resource_registration(self):
        from hepta.hia_agent_contract import DISCOVERY_FILES, NATIVE_SOURCE_FILES
        from hepta.hia_scalar_module_object_native import SOURCES
        from tests.test_hia_agent_installed_resources import BUNDLED_SOURCE_BINDINGS
        good = independent_packet(envelope(scalar_core()))
        self.assertEqual(packet_assembly(good), _render_assembly_document(scalar_core()).encode())
        malformed = [good[:-1], good + b'x', b'HIAMODC1' + good[8:]]
        for offset, value in ((16, 0), (16, 129), (24, 128), (32, 129), (40, 0), (48, 1), (56, 1)):
            bad = bytearray(good); struct.pack_into('<Q', bad, offset, value); malformed.append(bytes(bad))
        for bad in malformed:
            with self.subTest(size=len(bad)), self.assertRaises(ValueError):
                packet_assembly(bad)
        self.assertIn('examples/hia_bootstrap/scalar_helper_module_frontend.hepta', NATIVE_SOURCE_FILES)
        self.assertIn('HIA_SCALAR_HELPER_NATIVE_PACKET_V4.md', DISCOVERY_FILES)
        self.assertEqual(BUNDLED_SOURCE_BINDINGS['scalar_helper_module_object'],
                         ('hepta.hia_scalar_module_object_native', 'helper-object'))
        self.assertEqual(BUNDLED_SOURCE_BINDINGS['elf_static_linker'],
                         ('hepta.hia_scalar_module_object_native', 'linker'))
        self.assertEqual(SOURCES['helper-object'].name, 'scalar_helper_module_object.hepta')
        self.assertEqual(SOURCE.name, 'scalar_helper_module_frontend.hepta')


class ScalarHelperPacketNativeTests(unittest.TestCase):
    run_full_u64 = legacy.ScalarModuleNativeTests.run_full_u64
    clone_selection = legacy.ScalarModuleNativeTests.clone_selection

    @classmethod
    def setUpClass(cls):
        cold_name = os.environ.get('HEPTA_HIA_SCALAR_HELPER_PACKET_COLD_REPORT')
        evidence_name = os.environ.get('HEPTA_HIA_SCALAR_HELPER_PACKET_FIXTURE_EVIDENCE')
        if not cold_name or not evidence_name:
            raise RuntimeError('matching current-source cold and fresh packet fixture evidence required')
        cls.folder = Path(evidence_name).absolute()
        if cls.folder.exists() or cls.folder.is_symlink() or cls.folder.parent.resolve() != cls.folder.parent:
            raise RuntimeError('fresh ordinary packet fixture directory required')
        cls.folder.mkdir(mode=0o700)
        cls.cold = Path(cold_name).absolute(); cls.cold_raw = cls.cold.read_bytes()
        outer = json.loads(cls.cold_raw)
        nested = json.loads(Path(outer['nested_report']).read_bytes())
        cls.compiler = Path(nested['generations'][-1]['produced_image'])
        from tools.build_hia_json_preflight import build, admit_cold_build
        cls.source_map = admit_cold_build(cls.compiler.read_bytes(), cls.cold_raw)
        cls.manifests = {}
        for role, candidate in (('graph', 'core-module-graph'),
                                ('object', 'scalar-helper-module-object'),
                                ('linker', 'elf-linker'),
                                ('frontend', 'scalar-helper-module-frontend')):
            path = build(cls.folder / ('build-' + role), cls.compiler, cls.cold, candidate=candidate)
            cls.manifests[role] = (path, sha256(path.read_bytes()).hexdigest())
        cls.options = {role + '_manifest': str(values[0]) for role, values in cls.manifests.items()}
        cls.options.update({role + '_manifest_sha256': values[1] for role, values in cls.manifests.items()})
        roles = {'graph': 'graph', 'object': 'helper-object', 'linker': 'linker',
                 'frontend': 'helper-module-frontend'}
        cls.selected = {key: ModuleImageSelection(roles[key], str(values[0]), values[1])
                        for key, values in cls.manifests.items()}
        identities = {key: dict(value.identity) for key, value in cls.selected.items()}
        for selected in cls.selected.values():
            assert isinstance(selected.native._entry, ctypes._CFuncPtr)
        assert len({value['compiler_sha256'] for value in identities.values()}) == 1
        legacy.write_json(cls.folder / 'selection.json', {
            'schema': 'hepta.audit.helper-native-packet-selection.v1',
            'cold_report_sha256': sha256(cls.cold_raw).hexdigest(),
            'compiler_sha256': sha256(cls.compiler.read_bytes()).hexdigest(),
            'four_producer_images': identities, 'source_manifest': cls.source_map,
            'source_scope': 'matching-complete-source-cold',
            'general_resource_module_ABI_closed': False,
        })

    @classmethod
    def tearDownClass(cls):
        from tools.build_hia_json_preflight import current_sources
        assert cls.cold.read_bytes() == cls.cold_raw
        assert current_sources() == cls.source_map
        for selected in cls.selected.values():
            selected.check()

    def observed_entries(self):
        counts = {'graph': 0, 'module_object': 0, 'linker': 0, 'module_frontend': 0}
        roles = {'graph': ('graph', NativeCoreModuleGraph),
                 'helper-object': ('module_object', NativeScalarHelperModuleObject),
                 'linker': ('linker', NativeModuleElfLinker),
                 'helper-module-frontend': ('module_frontend', NativeScalarHelperModuleFrontend)}
        stack = ExitStack(); original = ModuleImageSelection.__init__
        def initialize(instance, role, *args, **kwargs):
            original(instance, role, *args, **kwargs)
            key, factory = roles[role]; entry = instance.native._entry
            if type(instance.native) is not factory or not isinstance(entry, ctypes._CFuncPtr):
                raise AssertionError('exact retained ctypes producer required')
            def counted(*values):
                counts[key] += 1
                return entry(*values)
            stack.callback(setattr, instance.native, '_entry', entry)
            instance.native._entry = counted
        stack.enter_context(patch.object(ModuleImageSelection, '__init__', initialize))
        return stack, counts

    def packet_case(self, label, raw, *, expected=None, exception=None, **options):
        root = self.folder / ('packet-' + label); root.mkdir()
        (root / 'input.json').write_bytes(raw)
        selected = self.selected['frontend']; selected.check()
        entry = selected.native._entry
        if not isinstance(entry, ctypes._CFuncPtr):
            raise AssertionError('actual packet entry required')
        calls = [0]
        def counted(*args):
            calls[0] += 1
            return entry(*args)
        result, refused = None, None
        try:
            with patch.object(selected.native, '_entry', counted), \
                    patch('json.loads', side_effect=AssertionError('host JSON decoder reached')), \
                    patch('json.dumps', side_effect=AssertionError('host JSON encoder reached')), \
                    patch('hepta.hia_scalar_modules._render_assembly_document',
                          side_effect=AssertionError('host assembly renderer reached')), \
                    patch('hepta.hia_scalar_modules._module_packet',
                          side_effect=AssertionError('host packet packer reached')):
                if exception is None:
                    result = selected.native.pack_module(raw, **options)
                else:
                    try:
                        selected.native.pack_module(raw, **options)
                    except exception as error:
                        refused = {'type': type(error).__name__, 'message': str(error)}
                    else:
                        self.fail('original native refusal did not occur')
        finally:
            selected.check()
            if result is not None:
                (root / 'packet.bin').write_bytes(result)
            legacy.write_json(root / 'result.json', {
                'native_entry_count': calls[0], 'refusal': refused,
                'input_sha256': sha256(raw).hexdigest(),
                'output_sha256': sha256(result).hexdigest() if result is not None else None,
                'output_bytes': len(result) if result is not None else None,
                'selected_identity': dict(selected.identity),
            })
        self.assertEqual(calls[0], 1)
        if exception is None:
            self.assertEqual(result, expected)
        else:
            self.assertIsNotNone(refused)
        return result

    def test_real_f98_f96_new_HIA_packet_matches_original_objects_and_full_result(self):
        workspace, origin = compiler_helper_workspace()
        old_options = {key: value for key, value in self.options.items() if not key.startswith('frontend_')}
        baseline = self.folder / 'old-v2-independent-reference'
        build_scalar_helper_workspace(workspace, baseline, entry='entry', **old_options)
        destination = self.folder / 'new-packet-real-helpers'
        stack, counts = self.observed_entries()
        with stack, patch('hepta.hia_scalar_modules._render_assembly_document',
                          side_effect=AssertionError('host assembly reached')), \
                patch('hepta.hia_scalar_modules._module_packet',
                      side_effect=AssertionError('host packet fallback reached')):
            executable = build_native_packet_scalar_helper_workspace(
                workspace, destination, entry='entry', **self.options)
        self.assertEqual(counts, {'graph': 1, 'module_object': 2, 'linker': 1, 'module_frontend': 2})
        record = json.loads((destination / 'build.json').read_bytes())
        self.assertEqual(record['schema'], 'hepta.hia.typed-scalar-helper-native-packet-build.v4')
        self.assertEqual(record['profile'], PROFILE); self.assertEqual(record['module_object_profile'], HELPER_PROFILE)
        self.assertEqual(record['native_entries'], counts)
        self.assertEqual(record['source_manifest'], self.source_map)
        self.assertEqual(record['native_module_frontend_identity'], dict(self.selected['frontend'].identity))
        self.assertTrue(record['host_JSON_Core_admission_module_slicing_and_filesystem_custody'])
        for key in ('host_assembly_text_rendering', 'host_HIAMODC2_packet_framing',
                    'frontend_grants_semantic_admission', 'fake_import_bodies',
                    'host_instruction_or_relocation_emission', 'target_executed',
                    'general_module_ABI', 'default_MCP_or_compiler_activated',
                    'body_memory_resource_CFG_operations_supported', 'declared_effects_erased'):
            self.assertFalse(record[key], key)
        for index, row in enumerate(record['modules']):
            raw = (destination / ('module-' + str(index) + '.packet.json')).read_bytes()
            value = json.loads(raw)
            actual_packet = (destination / ('module-' + str(index) + '.packet.bin')).read_bytes()
            self.assertEqual(actual_packet, independent_packet(value))
            supplied = row['native_module_frontend_input']
            self.assertEqual((supplied['bytes'], supplied['sha256']), (len(raw), sha256(raw).hexdigest()))
            self.assertEqual(supplied['output_packet_sha256'], sha256(actual_packet).hexdigest())
            self.assertEqual(supplied['output_profile'], 'elf' if index == 0 else 'flat')
            for suffix in ('.hepta', '.packet.bin', '.o'):
                name = 'module-' + str(index) + suffix
                self.assertEqual((destination / name).read_bytes(), (baseline / name).read_bytes())
        self.assertEqual(executable.read_bytes(), (baseline / 'linked.elf').read_bytes())
        caller = (destination / 'module-0.o').read_bytes(); callee = (destination / 'module-1.o').read_bytes()
        sections, symbols, relocs = legacy.object_tables(caller)
        _, callee_symbols, _ = legacy.object_tables(callee)
        symbol = b'.hia_slots_v2_declared.m0010compiler_integerf0003f96p0101r01e0e'
        self.assertEqual([s['name'] for s in symbols if s['section'] == 0 and s['binding'] == 1], [symbol])
        self.assertIn(symbol, [s['name'] for s in callee_symbols if s['section'] == 1])
        self.assertTrue(relocs)
        for relative_at, info, addend in relocs:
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

    def test_native_original_type_effect_words_names_and_limits(self):
        value = envelope(scalar_core())
        for index, effects in enumerate(([], ['read'], ['write'], ['trap'],
                                        ['read', 'write'], ['read', 'trap'],
                                        ['write', 'trap'], ['read', 'write', 'trap'])):
            imports = [{'alias': 'decl' + str(i), 'module': 'other', 'symbol': 'fn' + str(i),
                        'params': list(TYPE_WORDS) + ['u64'] * 10, 'returns': [ty],
                        'effects': list(effects)} for i, ty in enumerate(TYPE_WORDS)]
            request = dict(value, imports=imports)
            raw = wire(request)
            self.packet_case('types-mask-' + str(index), raw, expected=independent_packet(request))
        boundary = copy.deepcopy(value)
        boundary['core']['module'] = 'm' * 128
        boundary['imports'] = [{'alias': 'a' + str(i), 'module': 'm' * 128,
            'symbol': 's' * 128, 'params': ['u64'] * 16,
            'returns': ['u64'], 'effects': ['read', 'write', 'trap']} for i in range(127)]
        boundary['exports'] = [{'local': 'body', 'symbol': 'x' + str(i)} for i in range(128)]
        self.packet_case('exact-counts', wire(boundary), expected=independent_packet(boundary))
        escaped = wire(value).replace(b'packet_sample', b'packet_\\u0073ample')
        self.packet_case('escaped-ASCII', escaped, expected=independent_packet(value))
        bad_cases = []
        bad = copy.deepcopy(value); bad['extra'] = 1; bad_cases.append(('extra', wire(bad), ValueError, {}))
        bad = copy.deepcopy(boundary); bad['imports'][0]['params'].append('u64')
        bad_cases.append(('seventeen-arguments', wire(bad), ValueError, {}))
        bad = copy.deepcopy(boundary); bad['imports'][0]['params'][0] = 'readbuf'
        bad_cases.append(('resource-signature', wire(bad), ValueError, {}))
        bad = copy.deepcopy(boundary); bad['imports'][0]['effects'].append('read')
        bad_cases.append(('duplicate-effect', wire(bad), ValueError, {}))
        bad = copy.deepcopy(boundary); bad['core']['module'] += 'x'
        bad_cases.append(('name129', wire(bad), ValueError, {}))
        bad = copy.deepcopy(boundary); bad['imports'].append(copy.deepcopy(bad['imports'][0]))
        bad_cases.append(('imports128', wire(bad), ValueError, {}))
        bad = copy.deepcopy(boundary); bad['exports'].append(copy.deepcopy(bad['exports'][0]))
        bad_cases.append(('exports129', wire(bad), ValueError, {}))
        bad_cases.append(('duplicate-key', wire(value).replace(b'{"schema":', b'{"schema":"duplicate","schema":', 1),
                          ValueError, {}))
        bad_cases.append(('node-budget', wire(value), OverflowError, {'max_nodes': 1}))
        bad_cases.append(('depth-budget', wire(value), OverflowError, {'max_depth': 1}))
        for label, raw, error, options in bad_cases:
            with self.subTest(label=label):
                self.packet_case(label, raw, exception=error, **options)
        # Valid representation shape within existing node/instruction bounds,
        # but its actual text exceeds the original one-MiB packet capacity.
        large = scalar_core(); template = large['functions'][0]
        template['blocks'][0]['ops'] = [
            {'op': 'const', 'args': [], 'out': [{'name': 'v' + str(i) + 'a' * 120, 'type': 'u64'}],
             'attrs': {'value': (1 << 64) - 1}} for i in range(64)]
        template['blocks'][0]['term'] = {'op': 'ret', 'values': ['v63' + 'a' * 120]}
        large['functions'] = [dict(copy.deepcopy(template), name='fn' + str(i)) for i in range(128)]
        large_request = envelope(large)
        self.assertGreater(len(independent_packet(large_request)), OUTPUT_LIMIT)
        self.assertLessEqual(len(wire(large_request)), 8 << 20)
        self.packet_case('one-MiB-output', wire(large_request), exception=OverflowError)

    def test_reserved_profile_and_actual_identity_refusals_never_publish(self):
        workspace, _ = compiler_helper_workspace()
        for label, mutate in (
                ('wrong-compiler', lambda value: value.update(compiler_sha256='0' * 64)),
                ('wrong-schema', lambda value: value.update(schema='hepta.hia.core-json-frontend-native.v1'))):
            manifest, digest = self.clone_selection('frontend', label, mutate)
            options = dict(self.options, frontend_manifest=str(manifest), frontend_manifest_sha256=digest)
            destination = self.folder / (label + '-unpublished')
            stack, counts = self.observed_entries()
            with stack, self.assertRaises(ValueError):
                build_native_packet_scalar_helper_workspace(workspace, destination, entry='entry', **options)
            self.assertEqual(counts, {'graph': 0, 'module_object': 0, 'linker': 0, 'module_frontend': 0})
            self.assertFalse(destination.exists())
            legacy.write_json(self.folder / (label + '-counts.json'), counts)
        reserved = copy.deepcopy(workspace)
        reserved['entry'] = 'selfhost_exec'; reserved['modules'][0]['core']['module'] = 'selfhost_exec'
        destination = self.folder / 'reserved-unpublished'
        stack, counts = self.observed_entries()
        with stack, patch('hepta.hia_scalar_modules._module_packet', side_effect=AssertionError('fallback')), \
                self.assertRaises(ValueError):
            build_native_packet_scalar_helper_workspace(reserved, destination, entry='entry', **self.options)
        self.assertEqual(counts, {'graph': 1, 'module_object': 0, 'linker': 0, 'module_frontend': 1})
        self.assertFalse(destination.exists())
        legacy.write_json(self.folder / 'reserved-counts.json', counts)
        manifest, digest = self.clone_selection('frontend', 'warm-drift')
        selected = ModuleImageSelection('helper-module-frontend', str(manifest), digest)
        image = manifest.parent / 'image.bin'; raw = image.read_bytes()
        image.write_bytes(raw[:-1] + bytes([raw[-1] ^ 1]))
        with self.assertRaises(ValueError):
            selected.check()
        legacy.write_json(self.folder / 'warm-drift.json', {
            'before_sha256': sha256(raw).hexdigest(), 'after_sha256': sha256(image.read_bytes()).hexdigest(),
            'native_entry_called': False, 'rejected_before_entry': True,
        })

    def test_actual_f47_dependency_assembly_remains_rejected_by_helper_object(self):
        document, evidence = real_f47_dependency_document()
        workspace = {'schema': WORKSPACE_SCHEMA, 'entry': document['module'], 'modules': [
            {'core': document, 'exports': ['f47'], 'imports': []}]}
        destination = self.folder / 'f47-unpublished'
        stack, counts = self.observed_entries()
        with stack, self.assertRaises(ValueError):
            build_native_packet_scalar_helper_workspace(workspace, destination, entry='f47', **self.options)
        self.assertEqual(counts, {'graph': 1, 'module_object': 0, 'linker': 0, 'module_frontend': 0})
        self.assertFalse(destination.exists())
        value = envelope(document, exports=[{'local': 'f47', 'symbol': 'f47'}])
        packet = self.packet_case('real-f47-representation', wire(value), expected=independent_packet(value))
        code = self.selected['object'].native
        self.assertIsInstance(code._entry, ctypes._CFuncPtr)
        output = ctypes.create_string_buffer(b'\xa5' * OUTPUT_LIMIT, OUTPUT_LIMIT)
        source = ctypes.create_string_buffer(packet, len(packet))
        scratch = ctypes.create_string_buffer(OUTPUT_LIMIT)
        result = code._entry(source, len(packet), output, OUTPUT_LIMIT, scratch, OUTPUT_LIMIT)
        self.assertEqual(source.raw, packet)
        (self.folder / 'f47-object-output.raw').write_bytes(output.raw)
        legacy.write_json(self.folder / 'f47-resource-refusal.json', {
            **evidence, 'public_actual_counts': counts,
            'direct_object_entry_calls': 1, 'direct_object_status_u32': result,
            'output_sha256': sha256(output.raw).hexdigest(),
            'packet_sha256': sha256(packet).hexdigest(), 'target_executed': False,
        })
        self.assertEqual(result, 0xffffffff)
        self.assertEqual(output.raw, b'\xa5' * OUTPUT_LIMIT)


if __name__ == '__main__':
    unittest.main()
