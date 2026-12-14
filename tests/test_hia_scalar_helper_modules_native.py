"""Finite real compiler helper objects; actual functions and owned observations."""
from __future__ import annotations
import builtins
import copy
import ctypes
from contextlib import ExitStack
from hashlib import sha256
import json
import os
from pathlib import Path
import struct
import tempfile
import unittest
from unittest.mock import patch

from hepta.hia_agent_assembly import assemble_program, render_assembly
from hepta.hia_program import HIAProgramRejected, execute_program, verify_program
from hepta.hia_scalar_module_object_native import (
    LIMIT, HELPER_MAGIC, HELPER_SOURCE, HELPER_PROFILE,
    ModuleImageSelection, NativeScalarHelperModuleObject,
)
from hepta.hia_scalar_helper_modules import (
    helper_module_packet, build_scalar_helper_workspace,
)
from tools.hia_compiler_scalar_helper_workspace import (
    COMPILER_SOURCE, COMPILER_SOURCE_SHA256, compiler_helper_workspace,
)
from tests import test_hia_scalar_modules_native as legacy

INVALID, NO_SPACE = 0xffffffff, 0xfffffffe


def independent_helper_packet(module, source, imports=(), exports=()):
    out = bytearray(struct.pack('<8Q', int.from_bytes(b'HIAMODC2', 'little'), 2,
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


def actual_integer_source():
    _, provenance = compiler_helper_workspace()
    return ('hia-asm.v1 hepta.hia.program.v8 lib\n'
            + provenance['original_functions']['integer_type']['source_text']).encode()


def caller_source(effects='read,write,trap'):
    return ('hia-asm.v1 hepta.hia.program.v8 app\nexports(entry)\n'
            'fn entry() -> (u64) effects(' + effects + ') entry(b0)\nblock b0()\n'
            '  input:u64 = const() {"value":10}\n'
            '  answer:u64 = call(input) {"function":"use"}\n'
            '  ret(answer)\nend\n').encode()


def unsigned_predicate_workspace():
    from tests.test_hia_program import b, c, f, i, m, ret
    effects = ['read', 'write', 'trap']
    caller = m(f('entry', [], ['u64'], effects, [b('b0', [], [
        c('high', 'u64', 1 << 63), c('low', 'u64', 1),
        i('call', ['high', 'low'], [('answer', 'u64')], function='use')], ret('answer'))]))
    args = [('a', 'u64'), ('b', 'u64')]
    operations = [
        i('compare.ge', ['a', 'b'], [('ge', 'bool')]),
        i('compare.le', ['a', 'b'], [('le', 'bool')]),
        i('compare.ge', ['b', 'a'], [('reverse_ge', 'bool')]),
        i('compare.le', ['b', 'a'], [('reverse_le', 'bool')]),
        i('bool.and', ['ge', 'reverse_le'], [('both', 'bool')]),
        i('bool.or', ['le', 'reverse_ge'], [('either', 'bool')]),
        i('compare.eq', ['ge', 'reverse_le'], [('equal_true', 'bool')]),
        i('compare.eq', ['le', 'reverse_le'], [('equal_false', 'bool')]),
        i('bool.and', ['both', 'equal_true'], [('choose_true', 'bool')]),
        i('bool.or', ['either', 'equal_false'], [('choose_false', 'bool')]),
        c('yes_a', 'u64', 0x8123456789abcdef),
        c('no_a', 'u64', 0x0102030405060708),
        c('yes_b', 'u64', 0xfedcba9876543210),
        c('no_b', 'u64', 0x123456789abcdef0),
        i('select', ['choose_true', 'yes_a', 'no_a'], [('first', 'u64')]),
        i('select', ['choose_false', 'yes_b', 'no_b'], [('second', 'u64')]),
        i('int.add.wrap', ['first', 'second'], [('answer', 'u64')]),
    ]
    callee = m(f('predicate', args, ['u64'], effects,
                 [b('b0', args, operations, ret('answer'))]))
    for core, name in ((caller, 'app'), (callee, 'lib')):
        core['schema'], core['module'] = 'hepta.hia.program.v8', name
    return {'schema': legacy.WORKSPACE_SCHEMA, 'entry': 'app', 'modules': [
        {'core': caller, 'exports': ['entry'],
         'imports': [{'alias': 'use', 'module': 'lib', 'symbol': 'predicate'}]},
        {'core': callee, 'exports': ['predicate'], 'imports': []}]}



class ScalarHelperModuleSourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.checked = assemble_program(HELPER_SOURCE.read_bytes())

    def test_official_generated_helper_and_original_capacities(self):
        from tools.generate_hia_scalar_helper_module_object import document
        from tools.generate_hia_scalar_module_object import document as original_document
        from hepta.hia_scalar_module_object_native import SOURCE as ORIGINAL_SOURCE
        from tools.hia_selfhost_limits import MAX_INSTRUCTIONS, MAX_CORE_NODES, MAX_RELOCATIONS
        doc = document()
        self.assertEqual(HELPER_SOURCE.read_bytes(), render_assembly(doc).encode())
        self.assertEqual(ORIGINAL_SOURCE.read_bytes(), render_assembly(original_document()).encode())
        self.assertEqual((MAX_INSTRUCTIONS, MAX_CORE_NODES, MAX_RELOCATIONS),
                         (8192, 262144, 12000))
        self.assertLessEqual(len(doc['functions']), 128)
        self.assertLessEqual(sum(len(f['blocks']) for f in doc['functions']), 1536)
        self.assertLessEqual(sum(len(b['ops']) for f in doc['functions'] for b in f['blocks']), 8192)
        for fn in doc['functions']:
            self.assertLessEqual(len(fn['blocks']), 256)
            self.assertLessEqual(len({p['name'] for b in fn['blocks']
                for p in [*b['params'], *(v for op in b['ops'] for v in op['out'])]}), 2048)
            self.assertTrue(all(len(b['params']) <= 16 for b in fn['blocks']))

    def test_complete_22_word_frame_and_effect_declaration(self):
        source = caller_source()
        imports = [{'alias': 'use', 'module': 'lib', 'symbol': 'f96',
                    'params': ['u64'], 'returns': ['u64'],
                    'effects': ['read', 'write', 'trap']}]
        actual = helper_module_packet('app', imports, [{'local': 'entry', 'symbol': 'entry'}], source)
        expected = independent_helper_packet(b'app', source,
            [(b'use', b'lib', b'f96', [1], 1, 14)], [(b'entry', b'entry')])
        self.assertEqual(actual, expected)
        self.assertEqual(struct.unpack_from('<Q', actual, 64 + 3 + 168)[0], 14)
        for effects in (['alloc'], ['read', 'read'], [True], None, ['unknown']):
            bad = copy.deepcopy(imports); bad[0]['effects'] = effects
            with self.subTest(effects=effects), self.assertRaises(ValueError):
                helper_module_packet('app', bad, [], source)
        with self.assertRaises(ValueError):
            helper_module_packet('app', [{k:v for k,v in imports[0].items() if k != 'effects'}], [], source)

    def test_real_original_compiler_functions_are_not_rewritten(self):
        workspace, origin = compiler_helper_workspace()
        original = assemble_program(COMPILER_SOURCE.read_bytes()).as_dict()
        by_name = {f['name']: f for f in original['functions']}
        self.assertEqual(sha256(COMPILER_SOURCE.read_bytes()).hexdigest(), COMPILER_SOURCE_SHA256)
        self.assertEqual(workspace['modules'][0]['core']['functions'][1], by_name['f98'])
        self.assertEqual(workspace['modules'][1]['core']['functions'], [by_name['f96']])
        self.assertEqual(workspace['modules'][0]['imports'],
                         [{'alias': 'f96', 'module': 'compiler_integer', 'symbol': 'f96'}])
        self.assertEqual(by_name['f98']['effects'], ['read', 'write', 'trap'])
        self.assertEqual(by_name['f96']['effects'], ['read', 'write', 'trap'])
        self.assertFalse(origin['executed'])
        self.assertFalse(origin['host_call_substitute'])
        self.assertEqual(origin['expected_full_u64'], 894761945399590642)

        # Admit the complete three-function fixture without substituting for
        # the real HIA graph/object/linker path in the Native test below.
        fixture_core = {
            'schema': workspace['modules'][0]['core']['schema'],
            'module': 'compiler_helper_fixture',
            'functions': [copy.deepcopy(fn) for module in workspace['modules']
                          for fn in module['core']['functions']],
            'exports': ['entry'],
        }
        self.assertEqual(verify_program(fixture_core).as_dict(), fixture_core)
        entry_block = fixture_core['functions'][0]['blocks'][0]
        self.assertEqual(set(entry_block), {'id', 'params', 'ops', 'term'})
        self.assertEqual(entry_block['id'], 'b0')
        self.assertEqual(entry_block['term'],
                         {'op': 'ret', 'values': ['acc' + str(len(origin['values']))]})
        # Both the old wrong key and an extra alias beside the correct key
        # remain format errors. Do not normalize them in the product checker.
        for area, proper, wrong in (('block', 'id', 'name'), ('ret', 'values', 'args')):
            for keep_proper in (False, True):
                invalid = copy.deepcopy(fixture_core)
                block = invalid['functions'][0]['blocks'][0]
                target = block if area == 'block' else block['term']
                target[wrong] = target[proper]
                if not keep_proper:
                    del target[proper]
                with self.subTest(area=area, extra_alias=keep_proper):
                    with self.assertRaises(HIAProgramRejected) as caught:
                        verify_program(invalid)
                    self.assertEqual(caught.exception.code, 'E_HIA_FORMAT')

    def test_Core_VM_declared_effect_symbol_and_atomic_refusals(self):
        source = actual_integer_source()
        good = independent_helper_packet(b'lib', source, (), [(b'f96', b'f96')])
        status, out = legacy.reference(self.checked, good)
        self.assertTrue(64 < status < 4096)
        self.assertEqual(out[status:], b'\xa5' * (4096 - status))
        _, symbols, relocs = legacy.object_tables(out[:status])
        self.assertEqual(relocs, [])
        self.assertEqual([s['name'] for s in symbols[2:]],
                         [b'.hia_slots_v2_declared.m0003libf0003f96p0101r01e0e'])
        caller = independent_helper_packet(b'app', caller_source(),
            [(b'use', b'lib', b'f96', [1], 1, 14)], [(b'entry', b'entry')])
        refusals = []
        for at, value in ((8, 1), (64 + 3 + 168, (1 << 32) | 14),
                          (64 + 3 + 168, 1), (64 + 3 + 168, (1 << 64) - 1)):
            changed = bytearray(caller); struct.pack_into('<Q', changed, at, value)
            refusals.append(bytes(changed))
        for declaration in ('', 'read,write', 'read,read,write,trap', 'alloc,read,write,trap'):
            refusals.append(independent_helper_packet(b'app', caller_source(declaration),
                [(b'use', b'lib', b'f96', [1], 1, 14)], [(b'entry', b'entry')]))
        for payload in refusals:
            with self.subTest(sha256=sha256(payload).hexdigest()):
                self.assertEqual(legacy.reference(self.checked, payload, 257),
                                 (INVALID, b'\xa5' * 257))

    def test_ambient_manifest_key_presence_refuses_before_selection(self):
        for value in ('', '/not-an-admitted-selection'):
            with tempfile.TemporaryDirectory(prefix='hia-helper-source-') as d:
                target = Path(d)/'uncreated'
                with patch.dict(os.environ, {'HEPTA_HIA_JSON_DECODE_MANIFEST': value}), \
                        patch('hepta.hia_scalar_modules.ModuleImageSelection',
                              side_effect=AssertionError('selection reached')):
                    with self.assertRaisesRegex(ValueError, 'ambient native helper'):
                        build_scalar_helper_workspace(None, target, entry='entry',
                            graph_manifest=None, graph_manifest_sha256=None,
                            object_manifest=None, object_manifest_sha256=None,
                            linker_manifest=None, linker_manifest_sha256=None)
                self.assertFalse(target.exists())



    @staticmethod
    def _closed_slot_authors():
        from tools import generate_hia_scalar_helper_module_object as helper
        from tools import generate_hia_borrowed_module_object as borrowed
        from tools import generate_hia_borrowed_write_module_object as writable
        from tools import generate_hia_borrowed_cfg_module_object as cfg
        return (helper, borrowed, writable, cfg)

    def test_retained_slot_support_full_sources_are_exact(self):
        import ast
        from tools import hia_scalar_module_support as support
        self.assertEqual(sha256(support.SUPPORT.encode()).hexdigest(),
            '353d5e0cacacbc93a7d9362dcf65f8568ba794470f7c66e8368605e88a7866f0')
        original = ast.parse(support.SUPPORT).body
        complete = ast.parse(support.EXTENDED_SUPPORT).body
        self.assertEqual(len(original), 47)
        self.assertEqual([node.name for node in complete[:47]],
                         [node.name for node in original])
        self.assertTrue(support.EXTENDED_SUPPORT.startswith(support.SUPPORT))
        # These are complete function bodies from the former ordinary author
        # at 208aaa49, after its original literal-table/state substitutions.
        expected = {
            'parse_effects': '01339b5ac23a81c997aa27bb89114b33ad713c980fbe1428f9085d0610a5c923',
            'require_effects': 'f31d30d0f82d2eea91b59efcec2e878516ef4934d8b3e85c7966fb5268294aa8',
            'select_scalar': '9ad6e842b7b93e81222065e2bf5d6e27510492faefa7e603a5918a4e3400c735',
            'read_block_name': 'e9644d9429d0fb2befbe9412aef08a8f756397e5c202cbaeb5801990f2b28123',
            'discover_blocks': '1a1759586321d3cbcc77a494d12a384fe9b8cc085f8d9a9af815b33460836b21',
            'instruction_ahead': 'f73fec52739657da5008f82bb42eb0470678575dc238aa1e2604b809117da185',
        }
        self.assertEqual([node.name for node in complete[47:]], list(expected))
        for node in complete[47:]:
            raw = (ast.get_source_segment(support.EXTENDED_SUPPORT, node) + '\n').encode()
            with self.subTest(function=node.name):
                self.assertEqual(sha256(raw).hexdigest(), expected[node.name])

    def test_slot_source_programs_ignore_general_parser_and_tables(self):
        from tools import generate_hia_selfhost as current
        from tools import hia_scalar_module_support as support
        authors = self._closed_slot_authors()
        expected = [author.source_program() for author in authors]
        # The current recursive compiler is still the mechanical AST lowerer.
        # Its parser, word codes and ABI storage tables are not slot-profile
        # inputs. Poison only those text-selection inputs, not the lowerer.
        with ExitStack() as stack:
            stack.enter_context(patch.object(current, 'source_program',
                side_effect=AssertionError('general compiler source selected')))
            stack.enter_context(patch.object(current, 'W', {'unknown': 0xffffffff}))
            for key in support.CONSTANTS:
                stack.enter_context(patch.object(current, key, 0xffffffff, create=True))
            for author, before in zip(authors, expected):
                with self.subTest(profile=author.PROFILE):
                    self.assertEqual(author.source_program(), before)

    def test_complete_slot_author_call_signatures_remain_closed(self):
        import ast
        from tools import generate_hia_scalar_module_object as original
        intrinsics = {'byte': 2, 'store': 3, 'length': 1, 'choose': 3,
                      'fill_range': 4}
        for author in (original, *self._closed_slot_authors()):
            source = author.source_program()
            functions = ast.parse(source).body
            self.assertTrue(all(isinstance(node, ast.FunctionDef) for node in functions))
            signatures = {node.name: len(node.args.args) for node in functions}
            self.assertEqual(len(signatures), len(functions))
            self.assertIn('check_calls', signatures)
            self.assertEqual(signatures['function_start'], 2)
            for function in functions:
                for call in (node for node in ast.walk(function) if isinstance(node, ast.Call)):
                    with self.subTest(profile=author.PROFILE, function=function.name,
                                      call=ast.unparse(call.func)):
                        self.assertIsInstance(call.func, ast.Name)
                        self.assertFalse(call.keywords)
                        self.assertIn(call.func.id, signatures.keys() | intrinsics.keys())
                        self.assertEqual(len(call.args),
                            signatures.get(call.func.id, intrinsics.get(call.func.id)))

    def test_missing_or_duplicate_retained_call_checker_refuses(self):
        import ast
        from tools import hia_scalar_module_support as support
        node = next(node for node in ast.parse(support.EXTENDED_SUPPORT).body
                    if node.name == 'check_calls')
        body = ast.get_source_segment(support.EXTENDED_SUPPORT, node) + '\n'
        self.assertEqual(support.EXTENDED_SUPPORT.count(body), 1)
        for author in self._closed_slot_authors():
            with self.subTest(profile=author.PROFILE, fault='missing'):
                with patch.object(author, 'EXTENDED_SUPPORT',
                                  support.EXTENDED_SUPPORT.replace(body, '', 1)):
                    with self.assertRaisesRegex(ValueError,
                            'missing retained native implementation: check_calls'):
                        author.source_program()
            with self.subTest(profile=author.PROFILE, fault='duplicate'):
                with patch.object(author, 'EXTENDED_SUPPORT',
                                  support.EXTENDED_SUPPORT + '\n' + body):
                    with self.assertRaisesRegex(ValueError,
                            'original authoring definitions changed'):
                        author.source_program()


class ScalarHelperModuleNativeTests(unittest.TestCase):
    run_elf = legacy.ScalarModuleNativeTests.run_elf
    run_full_u64 = legacy.ScalarModuleNativeTests.run_full_u64
    raw_call = legacy.ScalarModuleNativeTests.raw_call
    observe_entries = legacy.ScalarModuleNativeTests.observe_entries
    clone_selection = legacy.ScalarModuleNativeTests.clone_selection

    @classmethod
    def setUpClass(cls):
        cold_name = os.environ.get('HEPTA_HIA_SCALAR_HELPER_MODULES_COLD_REPORT')
        evidence_name = os.environ.get('HEPTA_HIA_SCALAR_HELPER_MODULES_FIXTURE_EVIDENCE')
        if not cold_name or not evidence_name:
            raise RuntimeError('fresh evidence and matching helper-source cold are required')
        cls.folder = Path(evidence_name).absolute()
        if cls.folder.exists() or cls.folder.is_symlink() or cls.folder.parent.resolve() != cls.folder.parent:
            raise RuntimeError('a fresh ordinary helper fixture directory is required')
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
                                ('linker', 'elf-linker'), ('v1_object', 'scalar-module-object')):
            path = build(cls.folder/('build-'+role), cls.compiler, cls.cold, candidate=candidate)
            cls.manifests[role] = (path, sha256(path.read_bytes()).hexdigest())
        cls.options = {role + suffix: value
                       for role, (path, digest) in cls.manifests.items() if role != 'v1_object'
                       for suffix, value in (('_manifest', path.as_posix()),
                                             ('_manifest_sha256', digest))}
        roles = {'graph': 'graph', 'object': 'helper-object', 'linker': 'linker', 'v1_object': 'object'}
        cls.selected = {key: ModuleImageSelection(roles[key], path.as_posix(), digest)
                        for key, (path, digest) in cls.manifests.items()}
        cls.checked = assemble_program(HELPER_SOURCE.read_bytes())
        for selected in cls.selected.values():
            assert isinstance(selected.native._entry, ctypes._CFuncPtr)
        assert type(cls.selected['object'].native) is NativeScalarHelperModuleObject
        identities = {role: dict(value.identity) for role, value in cls.selected.items()}
        assert len({value['compiler_sha256'] for value in identities.values()}) == 1
        legacy.write_json(cls.folder/'selection.json', {
            'schema': 'hepta.audit.real-compiler-helper-selection.v1',
            'mode': 'MATCHING_SOURCE_COLD', 'cold_report_sha256': sha256(cls.cold_raw).hexdigest(),
            'compiler_sha256': sha256(cls.compiler.read_bytes()).hexdigest(),
            'three_producer_images': {key: value for key, value in identities.items() if key != 'v1_object'},
            'separate_v1_regression_image': identities['v1_object'],
            'source_manifest': cls.source_map, 'general_selfhost_closed': False})

    @classmethod
    def tearDownClass(cls):
        from tools.build_hia_json_preflight import current_sources
        assert cls.cold.read_bytes() == cls.cold_raw
        assert current_sources() == cls.source_map
        for selected in cls.selected.values():
            selected.check()

    def observe_predicate_case(self):
        destination = self.folder/'unsigned-high-bit-predicates'
        stack, counts = self.observe_entries()
        with stack:
            build_scalar_helper_workspace(unsigned_predicate_workspace(), destination,
                                          entry='entry', **self.options)
        record = json.loads((destination/'build.json').read_bytes())
        self.assertEqual(counts, {'graph': 1, 'module_object': 2, 'linker': 1})
        self.assertEqual(record['native_entries'], counts)
        self.assertEqual(record['profile'], HELPER_PROFILE)
        checked = assemble_program(render_assembly(json.loads((destination/'linked-core.json').read_bytes())))
        reference = execute_program(checked, 'entry', [])
        expected = (0x8123456789abcdef + 0x123456789abcdef0) & ((1 << 64)-1)
        signed_alternative = (0x0102030405060708 + 0xfedcba9876543210) & ((1 << 64)-1)
        self.assertNotEqual(expected, signed_alternative)
        self.assertEqual(reference['status'], 'returned')
        self.assertEqual(reference['values'], [expected])
        legacy.write_json(destination/'independent-Core-result.json', reference)
        legacy.write_json(destination/'actual-entry-counts.json', counts)
        legacy.write_json(destination/'unsigned-predicate-inputs.json', {
            'inputs': [1 << 63, 1], 'expected_full_u64': expected,
            'signed_comparison_alternative_u64': signed_alternative,
            'fixture_contains_both_bool_and_select_branches': True,
            'computation_only_is_not_native_evidence': True})
        self.run_full_u64(destination)


    def test_real_compiler_caller_and_callee_full_u64(self):
        workspace, origin = compiler_helper_workspace()
        destination = self.folder/'real-compiler-helpers'
        old_import = builtins.__import__
        forbidden = {'hepta.modules', 'hepta.packages', 'hepta.pipeline', 'hepta.parser',
                     'hepta.semantics', 'hepta.hia_machine_x64', 'tools.compile_hia_core_json'}
        def guarded(name, *args, **kwargs):
            if name in forbidden:
                raise AssertionError('retained hosted resolver/emitter reached: ' + name)
            return old_import(name, *args, **kwargs)
        stack, counts = self.observe_entries()
        with stack, patch.object(builtins, '__import__', guarded):
            executable = build_scalar_helper_workspace(workspace, destination, entry='entry', **self.options)
        record = json.loads((destination/'build.json').read_bytes())
        self.assertEqual(counts, {'graph': 1, 'module_object': 2, 'linker': 1})
        self.assertEqual(record['native_entries'], counts)
        self.assertEqual(record['schema'], 'hepta.hia.typed-scalar-helper-module-build.v2')
        self.assertEqual(record['profile'], HELPER_PROFILE)
        self.assertTrue(record['declared_effect_mask_part_of_interface'])
        for key in ('fake_import_bodies', 'host_instruction_or_relocation_emission',
                    'body_memory_resource_CFG_operations_supported', 'declared_effects_erased',
                    'target_executed', 'general_module_ABI', 'default_MCP_or_compiler_activated'):
            self.assertFalse(record[key], key)
        self.assertEqual(record['source_manifest'], self.source_map)
        caller, callee = (destination/'module-0.o').read_bytes(), (destination/'module-1.o').read_bytes()
        caller_sections, caller_symbols, relocs = legacy.object_tables(caller)
        _, callee_symbols, _ = legacy.object_tables(callee)
        expected_name = b'.hia_slots_v2_declared.m0010compiler_integerf0003f96p0101r01e0e'
        undefined = [s['name'] for s in caller_symbols if s['section'] == 0 and s['binding'] == 1]
        self.assertEqual(undefined, [expected_name])
        self.assertIn(expected_name, [s['name'] for s in callee_symbols if s['section'] == 1])
        self.assertTrue(relocs)
        self.assertTrue(all((r[1] & 0xffffffff) == 4 and r[2] == -4 for r in relocs))
        for relative_at, _, _ in relocs:
            self.assertTrue(1 <= relative_at and relative_at + 4 <= caller_sections[1][5])
            self.assertEqual(caller[caller_sections[1][4] + relative_at - 1], 0xe8)
        checked = assemble_program(render_assembly(json.loads((destination/'linked-core.json').read_bytes())))
        reference = execute_program(checked, 'entry', [])
        self.assertEqual(reference['status'], 'returned')
        self.assertEqual(reference['values'], [origin['expected_full_u64']])
        self.assertEqual(reference['resources']['live_owners'], 0)
        self.assertEqual(reference['resources']['live_local_loans'], 0)
        legacy.write_json(destination/'original-compiler-functions.json', origin)
        legacy.write_json(destination/'actual-entry-counts.json', counts)
        legacy.write_json(destination/'independent-Core-result.json', reference)
        self.run_full_u64(destination)
        self.assertEqual(sha256(executable.read_bytes()).hexdigest(), record['executable_sha256'])
        self.observe_predicate_case()

    def test_native_VM_correspondence_full_width_effects_and_atomic_refusal(self):
        source = actual_integer_source()
        payload = independent_helper_packet(b'lib', source, (), [(b'f96', b'f96')])
        status, out = self.raw_call(payload, label='actual-integer-valid')
        expected_status, expected_out = legacy.reference(self.checked, payload)
        self.assertEqual((status, out), (expected_status, expected_out))
        self.assertTrue(64 < status < 4096)
        self.assertEqual(out[status:], b'\xa5'*(4096-status))
        source = caller_source()
        good = independent_helper_packet(b'app', source,
            [(b'use', b'lib', b'f96', [1], 1, 14)], [(b'entry', b'entry')])
        cases = []
        for at, value in ((8, (1 << 32) | 2), (64+3+168, (1 << 32) | 14),
                          (64+3+168, 1), (64+3+168, 16), (64+3+168, (1 << 64)-1)):
            raw = bytearray(good); struct.pack_into('<Q', raw, at, value)
            cases.append(bytes(raw))
        for effects in ('', 'read,write', 'read,read,write,trap', 'alloc,read,write,trap'):
            cases.append(independent_helper_packet(b'app', caller_source(effects),
                [(b'use', b'lib', b'f96', [1], 1, 14)], [(b'entry', b'entry')]))
        for index, raw in enumerate(cases):
            with self.subTest(index=index):
                self.assertEqual(self.raw_call(raw, capacity=257, label='refusal-'+str(index)),
                                 (INVALID, b'\xa5'*257))
        self.assertEqual(self.raw_call(payload, capacity=31, label='output-capacity'),
                         (NO_SPACE, b'\xa5'*31))

    def test_effect_signature_and_v1_namespace_cannot_resolve_each_other(self):
        target = self.folder/'interface-matches'; target.mkdir()
        native = self.selected['object'].native
        linker = self.selected['linker'].native
        library_packet = independent_helper_packet(b'lib', actual_integer_source(), (), [(b'f96', b'f96')])
        library = native.emit_module(library_packet)
        correct_packet = independent_helper_packet(b'app', caller_source(),
            [(b'use', b'lib', b'f96', [1], 1, 14)], [(b'entry', b'entry')])
        wrong_packet = independent_helper_packet(b'app', caller_source(),
            [(b'use', b'lib', b'f96', [1], 1, 0)], [(b'entry', b'entry')])
        correct, wrong = native.emit_module(correct_packet), native.emit_module(wrong_packet)
        linked = linker.link((correct, library), b'entry')
        self.assertEqual(struct.unpack_from('<HH', linked, 16), (2, 62))
        with self.assertRaisesRegex(ValueError, 'symbols or relocations'):
            linker.link((wrong, library), b'entry')
        pure = legacy.library_source(typ='u64', value=7)
        old_packet = legacy.independent_packet(b'lib', pure, (), [(b'body', b'plus')])
        new_packet = independent_helper_packet(b'lib', pure, (), [(b'body', b'plus')])
        old_library = self.selected['v1_object'].native.emit_module(old_packet)
        new_library = native.emit_module(new_packet)
        new_caller_packet = independent_helper_packet(b'app', caller_source(),
            [(b'use', b'lib', b'plus', [1], 1, 0)], [(b'entry', b'entry')])
        new_caller = native.emit_module(new_caller_packet)
        self.assertEqual(struct.unpack_from('<HH', linker.link((new_caller, new_library), b'entry'), 16), (2, 62))
        with self.assertRaisesRegex(ValueError, 'symbols or relocations'):
            linker.link((new_caller, old_library), b'entry')
        with self.assertRaises(ValueError):
            native.emit_module(old_packet)
        with self.assertRaises(ValueError):
            self.selected['v1_object'].native.emit_module(new_packet)
        for name, data in (('library.packet', library_packet), ('correct.packet', correct_packet),
                           ('wrong.packet', wrong_packet), ('library.o', library),
                           ('correct.o', correct), ('wrong.o', wrong), ('correct.elf', linked),
                           ('v1-library.o', old_library), ('v2-library.o', new_library),
                           ('v2-caller.o', new_caller)):
            (target/name).write_bytes(data)
        legacy.write_json(target/'interface-observation.json', {
            'matching_declaration_resolved': True, 'different_declaration_refused': True,
            'v1_v2_internal_names_cannot_resolve_each_other': True,
            'both_native_protocols_refuse_the_other_header': True,
            'objects_fresh_from_selected_images': True, 'target_executed_in_this_case': False,
            'general_module_ABI': False})

    def test_helper_fixed_schema_pairing_before_entries_and_warm_custody(self):
        workspace, _ = compiler_helper_workspace()
        wrong = dict(self.options); wrong['object_manifest_sha256'] = '0'*64
        stack, counts = self.observe_entries()
        with stack, self.assertRaisesRegex(ValueError, 'manifest identity'):
            build_scalar_helper_workspace(workspace, self.folder/'bad-pin', entry='entry', **wrong)
        self.assertEqual(counts, {'graph': 0, 'module_object': 0, 'linker': 0})
        wrong = dict(self.options)
        path, digest = self.manifests['v1_object']
        wrong.update(object_manifest=path.as_posix(), object_manifest_sha256=digest)
        stack, counts = self.observe_entries()
        with stack, self.assertRaisesRegex(ValueError, 'invalid typed module image manifest'):
            build_scalar_helper_workspace(workspace, self.folder/'no-v1-fallback', entry='entry', **wrong)
        self.assertEqual(counts, {'graph': 0, 'module_object': 0, 'linker': 0})
        path, digest = self.clone_selection('object', 'wrong-compiler',
            lambda value: value.update(compiler_sha256='0'*64))
        wrong = dict(self.options); wrong.update(object_manifest=path.as_posix(), object_manifest_sha256=digest)
        stack, counts = self.observe_entries()
        with stack, self.assertRaisesRegex(ValueError, 'same compiler'):
            build_scalar_helper_workspace(workspace, self.folder/'compiler-refusal', entry='entry', **wrong)
        self.assertEqual(counts, {'graph': 0, 'module_object': 0, 'linker': 0})
        for role in ('graph', 'object', 'linker'):
            path, digest = self.clone_selection(role, 'warm-'+role)
            selected = ModuleImageSelection('helper-object' if role == 'object' else role,
                                            path.as_posix(), digest)
            self.assertIsInstance(selected.native._entry, ctypes._CFuncPtr)
            image = path.parent/'image.bin'; raw = image.read_bytes()
            image.write_bytes(raw[:-1] + bytes([raw[-1] ^ 1]))
            with self.assertRaisesRegex(ValueError, 'changed'):
                selected.check()
        for name in ('bad-pin', 'no-v1-fallback', 'compiler-refusal'):
            self.assertFalse((self.folder/name).exists())
