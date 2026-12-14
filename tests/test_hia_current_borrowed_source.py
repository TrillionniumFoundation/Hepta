"""Fourteen current borrowed controls with complete retained-method relations.

Eight original method objects execute unchanged against actual current v9
bodies. Six methods have explicit forward/inverse adaptations for current
source shape, v9 source admission or current fixture provenance. These source
observations grant no native or cold qualification.
"""
from __future__ import annotations
import ast
import copy
from hashlib import sha256
from pathlib import Path
import sys
import textwrap
from types import CodeType
import unittest
from unittest.mock import patch

from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program import HIAProgramRejected, verify_program
from hepta.hia_program_runtime import _Machine, _Owner, _View
from tests import test_hia_mutable_borrowed_semantics as old_write
from tests import test_hia_borrowed_cfg_semantics as old_cfg
from tools import hia_current_borrowed_source as current

ROOT = Path(__file__).resolve().parents[1]
SELF = 'tests/test_hia_current_borrowed_source.py'
MASK = (1 << 64) - 1


def current_write_source(checked):
    return current.admit_source(checked, source_profile=current.PROFILE, kind='write',
                                memory_authority=current.MEMORY_AUTHORITY)


def current_cfg_source(checked):
    return current.admit_source(checked, source_profile=current.PROFILE, kind='cfg',
                                memory_authority=current.MEMORY_AUTHORITY)


def v9_control(checked):
    # Only synthetic reference controls change schema. Compiler bodies are
    # taken unchanged from their complete current v9 physical source.
    document = checked.as_dict()
    document['schema'] = current.CORE_SCHEMA
    return verify_program(document)


def current_write_workspace(*, entry='roundtrip'):
    return current.workspace(source_profile=current.PROFILE, kind='write',
                             memory_authority=current.MEMORY_AUTHORITY, entry=entry)


def current_cfg_workspace(*, entry='f35'):
    return current.workspace(source_profile=current.PROFILE, kind='cfg',
                             memory_authority=current.MEMORY_AUTHORITY, entry=entry)


class CurrentMutableBorrowedSourceTests(old_write.MutableBorrowedSourceTests):
    @classmethod
    def setUpClass(cls):
        cls.capture = current.custody.Capture(ROOT)
        cls.capture.read(current.SOURCE)
        current.retained_sources(cls.capture)
        cls.original, cls.spans = current.source_program(
            source_profile=current.PROFILE, kind='write', memory_authority=current.MEMORY_AUTHORITY)

    @classmethod
    def tearDownClass(cls):
        cls.capture.verify()

    def test_original_word_bodies_are_private_verified_core_not_new_language(self):
        document = self.original.as_dict()
        self.assertEqual(document['schema'], current.CORE_SCHEMA)
        self.assertNotIn('exports', document)
        self.assertEqual([fn['name'] for fn in document['functions']], ['f36', 'f37'])
        expected = {'f36': (['mutbuf', 'u64', 'u64'], 53, 8, 0),
                    'f37': (['mutbuf', 'u64'], 2, 0, 0)}
        for fn in document['functions']:
            types, operations, stores, loads = expected[fn['name']]
            self.assertEqual([param['type'] for param in fn['params']], types)
            self.assertEqual(fn['returns'], ['u64'])
            self.assertEqual(fn['effects'], ['read', 'write', 'trap'])
            self.assertEqual(len(fn['blocks']), 1)
            block = fn['blocks'][0]
            self.assertEqual(block['id'], fn['entry'])
            self.assertEqual(block['params'], fn['params'])
            self.assertEqual(len(block['ops']), operations)
            self.assertEqual(sum(op['op'] == 'buffer.store' for op in block['ops']), stores)
            self.assertEqual(sum(op['op'] == 'buffer.load' for op in block['ops']), loads)
            self.assertEqual(sum(op['op'] == 'buffer.load.u64.le' for op in block['ops']),
                             int(fn['name'] == 'f37'))
            for op in block['ops']:
                if op['op'] == 'buffer.store':
                    self.assertEqual(op['out'], [])
            self.assertEqual(sha256(self.spans[fn['name']]).hexdigest(),
                             current.FUNCTIONS[fn['name']]['sha256'])
        for name in ('f36', 'f37'):
            bad = copy.deepcopy(document)
            bad['exports'] = [name]
            with self.subTest(public_export=name), self.assertRaisesRegex(
                    HIAProgramRejected, 'public exports cannot carry resource descriptors'):
                verify_program(bad)

    def test_memory_authority_is_explicit_and_rejected_before_graph_or_images(self):
        from hepta.hia_borrowed_write_modules import build_borrowed_write_workspace
        from hepta.hia_core_module_graph_native import NativeCoreModuleGraph
        from hepta.hia_borrowed_write_native import (
            BorrowedWriteImageSelection, PROFILE as current_profile,
            INPUT_SCHEMA, MAGIC, ELF_FLAGS, ABI_BYTES)
        self.assertEqual(current_profile, old_write.PROFILE)
        self.assertEqual(INPUT_SCHEMA, 'hepta.hia.borrow-json.v2')
        self.assertEqual(MAGIC, int.from_bytes(b'HIABORW2', 'little'))
        self.assertEqual(ELF_FLAGS, int.from_bytes(b'HBW2', 'little'))
        self.assertEqual(ABI_BYTES, 256)
        workspace = old_write.single_module_workspace(self.original, 'word_private', 'f36')
        destination = ROOT / 'not-created-mutable-authority-test'
        self.assertFalse(destination.exists())
        options = {role + suffix: None for role in ('graph', 'object', 'linker', 'frontend')
                   for suffix in ('_manifest', '_manifest_sha256')}
        with patch.object(NativeCoreModuleGraph, 'run',
                          side_effect=AssertionError('graph reached before authority rejection')), \
                patch.object(BorrowedWriteImageSelection, '__init__',
                             side_effect=AssertionError('byte owner reached before authority rejection')):
            for authority in (None, '', 'readonly', 'borrowed-readonly-mutbuf.v1',
                              'owned-exclusive-mutbuf.v0', 'unknown', True, 1):
                with self.subTest(authority=authority), self.assertRaisesRegex(
                        ValueError, 'authority'):
                    build_borrowed_write_workspace(workspace, destination, entry='f36',
                        memory_authority=authority, **options)
        self.assertFalse(destination.exists())
        _finite_borrowed_write_source = current_write_source
        self.assertEqual(_finite_borrowed_write_source(self.original), self.original.as_dict())
        reordered = self.original.as_dict()
        reordered['functions'][0]['effects'] = ['trap', 'write', 'read']
        _finite_borrowed_write_source(verify_program(reordered))
        for effects in (['read', 'trap'], ['read', 'write', 'trap', 'alloc']):
            changed = self.original.as_dict()
            # Read-only f37 can verify with fewer effects; v2 still requires mask14.
            changed['functions'] = [changed['functions'][1]]
            changed['functions'][0]['effects'] = effects
            admitted = verify_program(changed)
            with self.subTest(profile_effects=effects), self.assertRaises(ValueError):
                _finite_borrowed_write_source(admitted)
        two_mutable = assemble_program(
            b'hia-asm.v1 hepta.hia.program.v9 forbidden_two_resources\n'
            b'fn two_resources(a:mutbuf,b:mutbuf,x:u64) -> (u64) effects(read,write,trap) entry(b0)\n'
            b'block b0(a:mutbuf,b:mutbuf,x:u64)\n'
            b'  ret(x)\n'
            b'end\n')
        with self.assertRaises(ValueError):
            _finite_borrowed_write_source(two_mutable)
        # Core checks callee interfaces, not global call-graph acyclicity.
        # Do not invoke this target in the VM or via a native adapter.
        for cross_module in (False, True):
            cyclic, _ = old_write.recursion_refusal_workspace(cross_module=cross_module)
            self.assertEqual(len(cyclic.as_dict()['functions']), 2)
            self.assertNotIn('exports', cyclic.as_dict())

    def test_new_fixture_preserves_both_bodies_and_marks_only_the_roundtrip_wrapper_new(self):
        compiler_borrowed_write_workspace = current_write_workspace
        originals = {fn['name']: fn for fn in self.original.as_dict()['functions']}
        for selected in ('f36', 'f37', 'roundtrip'):
            workspace, provenance = compiler_borrowed_write_workspace(entry=selected)
            actual = {fn['name']: fn for row in workspace['modules']
                      for fn in row['core']['functions']}
            for name in ('f36', 'f37'):
                self.assertIn(name, actual)
                self.assertEqual(actual[name], originals[name])
            self.assertEqual(provenance['compiler_source_sha256'], current.CURRENT_SOURCE['sha256'])
            self.assertFalse(provenance['executed'])
            self.assertFalse(provenance['f121_or_general_CFG_closed'])
            for row in workspace['modules']:
                self.assertNotIn('exports', row['core'])
            extra = set(actual) - set(originals)
            self.assertEqual(extra, {'roundtrip'})
            self.assertEqual(provenance['new_HIA_function_bodies'], ['roundtrip'])
            if selected == 'roundtrip':
                wrapper = actual[next(iter(extra))]
                calls = [op for block in wrapper['blocks'] for op in block['ops']
                         if op['op'] == 'call']
                self.assertEqual(len(calls), 2)
                aliases = {item['alias']: item['symbol'] for row in workspace['modules']
                           for item in row['imports']}
                self.assertEqual([aliases[op['attrs']['function']] for op in calls],
                                 ['f36', 'f37'])

class CurrentBorrowedCfgSourceTests(old_cfg.BorrowedCfgSourceTests):
    @classmethod
    def setUpClass(cls):
        cls.capture = current.custody.Capture(ROOT)
        cls.capture.read(current.SOURCE)
        current.retained_sources(cls.capture)
        cls.original, cls.spans = current.source_program(
            source_profile=current.PROFILE, kind='cfg', memory_authority=current.MEMORY_AUTHORITY)

    @classmethod
    def tearDownClass(cls):
        cls.capture.verify()

    def test_exact_original_three_functions_five_blocks_and_private_core(self):
        document = self.original.as_dict()
        self.assertEqual(document['schema'], current.CORE_SCHEMA)
        self.assertNotIn('exports', document)
        self.assertEqual([fn['name'] for fn in document['functions']], ['f35', 'f38', 'f39'])
        expected = {'f35': (3, 11, 0, 0), 'f38': (1, 25, 4, 0), 'f39': (1, 27, 0, 4)}
        self.assertEqual(sum(len(fn['blocks']) for fn in document['functions']), 5)
        self.assertEqual(sum(len(block['ops']) for fn in document['functions']
                             for block in fn['blocks']), 63)
        for fn in document['functions']:
            blocks, operations, stores, loads = expected[fn['name']]
            with self.subTest(function=fn['name']):
                self.assertEqual(len(fn['blocks']), blocks)
                ops = [op for block in fn['blocks'] for op in block['ops']]
                self.assertEqual(len(ops), operations)
                self.assertEqual(sum(op['op'] == 'buffer.store' for op in ops), stores)
                self.assertEqual(sum(op['op'] == 'buffer.load' for op in ops), loads)
                self.assertEqual(fn['params'][0]['type'], 'mutbuf')
                self.assertTrue(all(p['type'] == 'u64' for p in fn['params'][1:]))
                self.assertEqual(fn['returns'], ['u64'])
                self.assertEqual(fn['effects'], ['read', 'write', 'trap'])
                self.assertEqual(sha256(self.spans[fn['name']]).hexdigest(),
                                 current.FUNCTIONS[fn['name']]['sha256'])
                for op in ops:
                    if op['op'] == 'buffer.store':
                        self.assertEqual(op['out'], [])
                public = copy.deepcopy(document)
                public['exports'] = [fn['name']]
                with self.assertRaisesRegex(HIAProgramRejected,
                        'public exports cannot carry resource descriptors'):
                    verify_program(public)

    def test_core_and_native_profile_have_distinct_cfg_resource_and_effect_gates(self):
        _finite_borrowed_cfg_source = current_cfg_source
        _finite_borrowed_write_source = current_write_source
        for checked in (self.original, v9_control(old_cfg.parallel_edge_core())):
            self.assertEqual(_finite_borrowed_cfg_source(checked), checked.as_dict())
            with self.assertRaises(ValueError):
                _finite_borrowed_write_source(checked)
        cases = old_cfg.cfg_refusal_documents()
        self.assertEqual(len({name for name, _, _ in cases}), len(cases))
        for label, core_admitted, document in cases:
            document = copy.deepcopy(document)
            document['schema'] = current.CORE_SCHEMA
            with self.subTest(case=label):
                if core_admitted:
                    checked = verify_program(document)
                    with self.assertRaises(ValueError):
                        _finite_borrowed_cfg_source(checked)
                else:
                    with self.assertRaises(HIAProgramRejected):
                        verify_program(document)
        reordered = self.original.as_dict()
        reordered['functions'][0]['effects'] = ['trap', 'write', 'read']
        _finite_borrowed_cfg_source(verify_program(reordered))
        for effects in (['read', 'write', 'trap', 'read'],
                        ['read', 'write', 'unknown_effect']):
            changed = self.original.as_dict()
            changed['functions'][0]['effects'] = effects
            with self.subTest(effects=effects), self.assertRaises(HIAProgramRejected):
                verify_program(changed)
        owner = _Owner(-1, bytearray(b'\x59' * 4))
        machine = _Machine(self.original, 2000000, 16 << 20, None, 256)
        with self.assertRaisesRegex(HIAProgramRejected, 'write through non-mutable view'):
            machine.invoke(machine.functions['f38'], [_View(owner, False), 0, MASK])
        self.assertEqual(bytes(owner.data), b'\x59' * 4)
        # Well-typed mutual calls are not a whole-Core termination proof.
        for cross_module in (False, True):
            typed, _ = old_cfg.recursion_refusal_workspace(cross_module=cross_module)
            self.assertEqual(len(typed.as_dict()['functions']), 2)

    def test_public_fixture_preserves_all_three_bodies_and_nonentry_imports(self):
        compiler_borrowed_cfg_workspace = current_cfg_workspace
        originals = {fn['name']: fn for fn in self.original.as_dict()['functions']}
        for entry in ('f35', 'f38', 'f39'):
            workspace, provenance = compiler_borrowed_cfg_workspace(entry=entry)
            actual = {fn['name']: fn for row in workspace['modules']
                      for fn in row['core']['functions']}
            self.assertEqual(actual, originals)
            self.assertEqual(provenance['new_HIA_function_bodies'], [])
            self.assertEqual(provenance['cfg_profile'], old_cfg.CFG_PROFILE)
            self.assertEqual(provenance['compiler_source_sha256'], current.CURRENT_SOURCE['sha256'])
            self.assertFalse(provenance['executed'])
            self.assertFalse(provenance['f121_or_general_CFG_closed'])
            self.assertTrue(provenance['original_bodies_and_declarations_preserved'])
            self.assertEqual(provenance['f35_order'],
                             'read40-branch;zero-arm-write40-read24-write104;return0')
            for name, source in provenance['original_functions'].items():
                self.assertEqual(source['source_text'].encode(), self.spans[name])
            for row in workspace['modules']:
                self.assertNotIn('exports', row['core'])
            caller = next(row for row in workspace['modules']
                          if row['core']['functions'][0]['name'] == 'f35')
            self.assertEqual({row['alias']: row['symbol'] for row in caller['imports']},
                             {'f38': 'f38', 'f39': 'f39'})
            calls = [op['attrs']['function'] for block in actual['f35']['blocks']
                     for op in block['ops'] if op['op'] == 'call']
            self.assertEqual(calls, ['f39', 'f38', 'f39', 'f38'])
            self.assertNotIn('f38', [op['attrs']['function']
                             for op in actual['f35']['blocks'][0]['ops'] if op['op'] == 'call'])

ADAPTATIONS = {'CurrentBorrowedCfgSourceTests.test_core_and_native_profile_have_distinct_cfg_resource_and_effect_gates': [('from '
                                                                                                             'hepta.hia_borrowed_cfg_modules '
                                                                                                             'import '
                                                                                                             '_finite_borrowed_cfg_source',
                                                                                                             '_finite_borrowed_cfg_source '
                                                                                                             '= '
                                                                                                             'current_cfg_source',
                                                                                                             1),
                                                                                                            ('from '
                                                                                                             'hepta.hia_borrowed_write_modules '
                                                                                                             'import '
                                                                                                             '_finite_borrowed_write_source',
                                                                                                             '_finite_borrowed_write_source '
                                                                                                             '= '
                                                                                                             'current_write_source',
                                                                                                             1),
                                                                                                            ('parallel_edge_core()',
                                                                                                             'v9_control(old_cfg.parallel_edge_core())',
                                                                                                             1),
                                                                                                            ('cfg_refusal_documents()',
                                                                                                             'old_cfg.cfg_refusal_documents()',
                                                                                                             1),
                                                                                                            ('for '
                                                                                                             'label, '
                                                                                                             'core_admitted, '
                                                                                                             'document '
                                                                                                             'in '
                                                                                                             'cases:\n',
                                                                                                             'for '
                                                                                                             'label, '
                                                                                                             'core_admitted, '
                                                                                                             'document '
                                                                                                             'in '
                                                                                                             'cases:\n'
                                                                                                             '        '
                                                                                                             'document '
                                                                                                             '= '
                                                                                                             'copy.deepcopy(document)\n'
                                                                                                             '        '
                                                                                                             "document['schema'] "
                                                                                                             '= '
                                                                                                             'current.CORE_SCHEMA\n',
                                                                                                             1),
                                                                                                            ('recursion_refusal_workspace(',
                                                                                                             'old_cfg.recursion_refusal_workspace(',
                                                                                                             1)],
 'CurrentBorrowedCfgSourceTests.test_exact_original_three_functions_five_blocks_and_private_core': [('document '
                                                                                                     '= '
                                                                                                     'self.original.as_dict()\n',
                                                                                                     'document '
                                                                                                     '= '
                                                                                                     'self.original.as_dict()\n'
                                                                                                     '    '
                                                                                                     "self.assertEqual(document['schema'], "
                                                                                                     'current.CORE_SCHEMA)\n',
                                                                                                     1),
                                                                                                    ("'f38': "
                                                                                                     '(1, '
                                                                                                     '30, 4, '
                                                                                                     '0)',
                                                                                                     "'f38': "
                                                                                                     '(1, '
                                                                                                     '25, 4, '
                                                                                                     '0)',
                                                                                                     1),
                                                                                                    ('for '
                                                                                                     'block '
                                                                                                     'in '
                                                                                                     "fn['blocks']), "
                                                                                                     '68)',
                                                                                                     'for '
                                                                                                     'block '
                                                                                                     'in '
                                                                                                     "fn['blocks']), "
                                                                                                     '63)',
                                                                                                     1),
                                                                                                    ("ORIGINAL_FUNCTION_SHA256[fn['name']]",
                                                                                                     "current.FUNCTIONS[fn['name']]['sha256']",
                                                                                                     1)],
 'CurrentBorrowedCfgSourceTests.test_public_fixture_preserves_all_three_bodies_and_nonentry_imports': [('from '
                                                                                                        'tools.hia_compiler_borrowed_cfg_workspace '
                                                                                                        'import '
                                                                                                        'compiler_borrowed_cfg_workspace',
                                                                                                        'compiler_borrowed_cfg_workspace '
                                                                                                        '= '
                                                                                                        'current_cfg_workspace',
                                                                                                        1),
                                                                                                       ('CFG_PROFILE',
                                                                                                        'old_cfg.CFG_PROFILE',
                                                                                                        1),
                                                                                                       ('COMPILER_SHA256',
                                                                                                        "current.CURRENT_SOURCE['sha256']",
                                                                                                        1)],
 'CurrentMutableBorrowedSourceTests.test_memory_authority_is_explicit_and_rejected_before_graph_or_images': [('self.assertEqual(current_profile, '
                                                                                                              'PROFILE)',
                                                                                                              'self.assertEqual(current_profile, '
                                                                                                              'old_write.PROFILE)',
                                                                                                              1),
                                                                                                             ('single_module_workspace(',
                                                                                                              'old_write.single_module_workspace(',
                                                                                                              1),
                                                                                                             ('from '
                                                                                                              'hepta.hia_borrowed_write_modules '
                                                                                                              'import '
                                                                                                              '_finite_borrowed_write_source',
                                                                                                              '_finite_borrowed_write_source '
                                                                                                              '= '
                                                                                                              'current_write_source',
                                                                                                              1),
                                                                                                             ("b'hia-asm.v1 "
                                                                                                              'hepta.hia.program.v8 '
                                                                                                              "forbidden_two_resources\\n'",
                                                                                                              "b'hia-asm.v1 "
                                                                                                              'hepta.hia.program.v9 '
                                                                                                              "forbidden_two_resources\\n'",
                                                                                                              1),
                                                                                                             ('recursion_refusal_workspace(',
                                                                                                              'old_write.recursion_refusal_workspace(',
                                                                                                              1)],
 'CurrentMutableBorrowedSourceTests.test_new_fixture_preserves_both_bodies_and_marks_only_the_roundtrip_wrapper_new': [('from '
                                                                                                                        'tools.hia_compiler_borrowed_write_workspace '
                                                                                                                        'import '
                                                                                                                        'compiler_borrowed_write_workspace',
                                                                                                                        'compiler_borrowed_write_workspace '
                                                                                                                        '= '
                                                                                                                        'current_write_workspace',
                                                                                                                        1),
                                                                                                                       ('COMPILER_SHA256',
                                                                                                                        "current.CURRENT_SOURCE['sha256']",
                                                                                                                        1)],
 'CurrentMutableBorrowedSourceTests.test_original_word_bodies_are_private_verified_core_not_new_language': [('document '
                                                                                                             '= '
                                                                                                             'self.original.as_dict()\n',
                                                                                                             'document '
                                                                                                             '= '
                                                                                                             'self.original.as_dict()\n'
                                                                                                             '    '
                                                                                                             "self.assertEqual(document['schema'], "
                                                                                                             'current.CORE_SCHEMA)\n',
                                                                                                             1),
                                                                                                            ("(['mutbuf', "
                                                                                                             "'u64', "
                                                                                                             "'u64'], "
                                                                                                             '62, '
                                                                                                             '8, '
                                                                                                             '0)',
                                                                                                             "(['mutbuf', "
                                                                                                             "'u64', "
                                                                                                             "'u64'], "
                                                                                                             '53, '
                                                                                                             '8, '
                                                                                                             '0)',
                                                                                                             1),
                                                                                                            ("(['mutbuf', "
                                                                                                             "'u64'], "
                                                                                                             '59, '
                                                                                                             '0, '
                                                                                                             '8)',
                                                                                                             "(['mutbuf', "
                                                                                                             "'u64'], "
                                                                                                             '2, '
                                                                                                             '0, '
                                                                                                             '0)',
                                                                                                             1),
                                                                                                            ("self.assertEqual(sum(op['op'] "
                                                                                                             '== '
                                                                                                             "'buffer.load' "
                                                                                                             'for '
                                                                                                             'op '
                                                                                                             'in '
                                                                                                             "block['ops']), "
                                                                                                             'loads)\n',
                                                                                                             "self.assertEqual(sum(op['op'] "
                                                                                                             '== '
                                                                                                             "'buffer.load' "
                                                                                                             'for '
                                                                                                             'op '
                                                                                                             'in '
                                                                                                             "block['ops']), "
                                                                                                             'loads)\n'
                                                                                                             '        '
                                                                                                             "self.assertEqual(sum(op['op'] "
                                                                                                             '== '
                                                                                                             "'buffer.load.u64.le' "
                                                                                                             'for '
                                                                                                             'op '
                                                                                                             'in '
                                                                                                             "block['ops']),\n"
                                                                                                             '                         '
                                                                                                             "int(fn['name'] "
                                                                                                             '== '
                                                                                                             "'f37'))\n",
                                                                                                             1),
                                                                                                            ("ORIGINAL_FUNCTION_SHA256[fn['name']]",
                                                                                                             "current.FUNCTIONS[fn['name']]['sha256']",
                                                                                                             1)]}

ROUTES = (
    ('tests/test_hia_mutable_borrowed_semantics.py', old_write, 'MutableBorrowedSourceTests',
     'CurrentMutableBorrowedSourceTests'),
    ('tests/test_hia_borrowed_cfg_semantics.py', old_cfg, 'BorrowedCfgSourceTests',
     'CurrentBorrowedCfgSourceTests'),
)
EXECUTED_SOURCE = Path(__file__).read_bytes()


def method_source(raw, owner, name):
    nodes = [node for node in ast.parse(raw).body if isinstance(node, ast.ClassDef) and node.name == owner]
    current.require(len(nodes) == 1, 'one complete control class required')
    methods = [node for node in nodes[0].body if isinstance(node, ast.FunctionDef) and node.name == name]
    current.require(len(methods) == 1, 'one complete control method required')
    node = methods[0]
    return textwrap.dedent('\n'.join(raw.decode().splitlines()[node.lineno - 1:node.end_lineno])) + '\n'


def method_code(raw, filename, owner, name):
    module = compile(raw, filename, 'exec', dont_inherit=True)
    classes = [value for value in module.co_consts if isinstance(value, CodeType) and value.co_name == owner]
    current.require(len(classes) == 1, 'one loaded complete control class required')
    methods = [value for value in classes[0].co_consts if isinstance(value, CodeType) and value.co_name == name]
    current.require(len(methods) == 1, 'one loaded complete control method required')
    return methods[0]


def verify_sources():
    raw = (ROOT / SELF).read_bytes()
    current.require(raw == EXECUTED_SOURCE, 'current control source changed after loading')
    declared = [node.value for node in ast.parse(raw).body if isinstance(node, ast.Assign)
                and any(isinstance(target, ast.Name) and target.id == 'ADAPTATIONS' for target in node.targets)]
    current.require(len(declared) == 1 and ast.literal_eval(declared[0]) == ADAPTATIONS,
                    'complete explicit method adaptation declarations differ')
    unchanged, adapted, planned = [], [], []
    for path, module, old_name, new_name in ROUTES:
        original = (ROOT / path).read_bytes()
        current.require(current.pin(original) == current.RETAINED_FILES[path]
                        and Path(module.__file__).resolve() == ROOT / path,
                        'complete original control owner differs')
        old_class, new_class = getattr(module, old_name), globals()[new_name]
        nodes = [node for node in ast.parse(original).body if isinstance(node, ast.ClassDef) and node.name == old_name]
        current.require(len(nodes) == 1, 'complete original class missing')
        methods = sorted(node.name for node in nodes[0].body
                         if isinstance(node, ast.FunctionDef) and node.name.startswith('test_'))
        current.require(len(methods) == 7 and unittest.defaultTestLoader.getTestCaseNames(new_class) == methods,
                        'all seven original methods require a current counterpart')
        for name in methods:
            old_method = getattr(old_class, name)
            current.require(old_method.__code__ == method_code(original, str(ROOT / path), old_name, name),
                            'loaded original control body differs')
            identity = SELF[:-3].replace('/', '.') + '.' + new_name + '.' + name
            planned.append(identity)
            key = new_name + '.' + name
            actual = getattr(new_class, name)
            if key not in ADAPTATIONS:
                current.require(actual is old_method, 'unchanged original method object replaced')
                unchanged.append(identity)
                continue
            before = method_source(original, old_name, name)
            expected = before
            for old, new, count in ADAPTATIONS[key]:
                current.require(expected.count(old) == count, 'explicit forward method fragment differs')
                expected = expected.replace(old, new)
            after = method_source(raw, new_name, name)
            shape = lambda value: ast.dump(ast.parse(value), include_attributes=False)
            current.require(shape(after) == shape(expected), 'current method differs outside its declared relation')
            restored = after
            for old, new, count in reversed(ADAPTATIONS[key]):
                current.require(restored.count(new) == count, 'explicit inverse method fragment differs')
                restored = restored.replace(new, old)
            current.require(shape(restored) == shape(before), 'whole original method inverse differs')
            current.require(actual.__code__ == method_code(raw, str(ROOT / SELF), new_name, name),
                            'loaded current adapted control body differs')
            adapted.append(identity)
    current.require(len(planned) == len(set(planned)) == 14 and len(unchanged) == 8
                    and len(adapted) == len(ADAPTATIONS) == 6, 'complete current fourteen-method plan differs')
    return {'source_profile': current.PROFILE, 'planned_ids': planned,
            'unchanged_original_method_ids': unchanged, 'explicitly_adapted_method_ids': adapted,
            'complete_ast_forward_and_inverse_verified': True,
            'original_files_rewritten': False, 'historical_qualification_transferred': False,
            'native_execution_qualified': False, 'whole_native_delivery_qualified': False}


class CurrentBorrowedSourceAdmissionTests(unittest.TestCase):
    def test_selection_and_authority_reject_before_any_source_or_native_work(self):
        good = {'source_profile': current.PROFILE, 'kind': 'write',
                'memory_authority': current.MEMORY_AUTHORITY}
        with patch.object(current.custody, 'Capture', side_effect=AssertionError('source opened before selection')):
            for field, values in (
                ('source_profile', (None, '', old_write.PROFILE, old_cfg.PROFILE, bytearray(current.PROFILE.encode()))),
                ('kind', (None, '', 'native', 'all', 1)),
                ('memory_authority', (None, '', 'readonly', True, 1, 'owned-exclusive-mutbuf.v0')),
            ):
                for value in values:
                    with self.subTest(field=field, value=repr(value)), self.assertRaises(ValueError):
                        current.source_program(**{**good, field: value})
            with self.assertRaises(ValueError):
                current.workspace(**good, entry='not-a-current-function')

    def test_complete_source_and_loaded_declarations_cannot_be_relabelled(self):
        raw = (ROOT / current.SOURCE).read_bytes()
        changed = raw[:100] + bytes([raw[100] ^ 1]) + raw[101:]
        for value in (raw[:-1], raw + b'\n', changed, bytearray(raw), raw.decode()):
            with self.subTest(kind=type(value).__name__), self.assertRaises(ValueError):
                current.checked_spans(value)
        for field, value in (('PROFILE', old_write.PROFILE), ('CURRENT_SOURCE', current.RETAINED_COMPILER),
                             ('QUALIFICATION', {**current.QUALIFICATION, 'native_execution_qualified': True})):
            with self.subTest(field=field), patch.object(current, field, value), self.assertRaises(ValueError):
                current.checked_spans(raw)
        self.assertFalse(any(current.QUALIFICATION.values()))
        relation = verify_sources()
        self.assertEqual(len(relation['unchanged_original_method_ids']), 8)
        self.assertEqual(len(relation['explicitly_adapted_method_ids']), 6)

    def test_current_core_keeps_fixed_word_load_and_legacy_native_profiles_refuse_it(self):
        from hepta.hia_borrowed_write_modules import _finite_borrowed_write_source
        from hepta.hia_borrowed_cfg_modules import _finite_borrowed_cfg_source
        for kind, old_admit in (('write', _finite_borrowed_write_source), ('cfg', _finite_borrowed_cfg_source)):
            checked, _ = current.source_program(source_profile=current.PROFILE, kind=kind,
                                                 memory_authority=current.MEMORY_AUTHORITY)
            with self.subTest(kind=kind), self.assertRaisesRegex(ValueError, 'Core v8'):
                old_admit(checked)
        document = current.source_program(source_profile=current.PROFILE, kind='write',
                            memory_authority=current.MEMORY_AUTHORITY)[0].as_dict()
        reader = next(fn for fn in document['functions'] if fn['name'] == 'f37')
        self.assertEqual([op['op'] for op in reader['blocks'][0]['ops']], ['int.cast', 'buffer.load.u64.le'])
        reader['blocks'][0]['ops'][1]['op'] = 'buffer.load.u64.be'
        with self.assertRaisesRegex(ValueError, 'unsupported instructions'):
            current_write_source(verify_program(document))

    def test_fixture_roundtrip_executes_current_core_and_never_grants_native_authority(self):
        workspace, provenance = current_write_workspace()
        functions = [fn for row in workspace['modules'] for fn in row['core']['functions']]
        checked = verify_program({'schema': current.CORE_SCHEMA, 'module': 'current_fixture_roundtrip',
                                  'functions': functions})
        for offset in (0, 1, 7):
            for value in (0, 1 << 63, MASK, 0xfedcba9876543210):
                initial = bytes([0x59]) * (offset + 11)
                trap, after = old_write.word_store_oracle(initial, offset, value)
                observed = old_write.reference_call(checked, 'roundtrip', initial, [offset, value])
                self.assertEqual((observed['trap'], observed['values'], observed['after']), (trap, [value], after))
        for prefix in range(8):
            initial = bytes([0x59]) * prefix
            trap, after = old_write.word_store_oracle(initial, 0, MASK)
            observed = old_write.reference_call(checked, 'roundtrip', initial, [0, MASK])
            self.assertEqual((observed['trap'], observed['after']), (trap, after))
        self.assertEqual(provenance['source_domain'], 'current-0970-v9')
        self.assertEqual(provenance['source_profile'], current.PROFILE)
        self.assertFalse(provenance['storage_authority_granted_by_fixture'])
        self.assertFalse(provenance['native_abi_selected'])
        self.assertFalse(provenance['executed'])
        self.assertFalse(any(provenance['qualification'].values()))


def setUpModule():
    verify_sources()


def tearDownModule():
    verify_sources()


def load_tests(loader, tests, pattern):
    current.require(pattern is None, 'explicit complete current borrowed tests require no pattern')
    verify_sources()
    suite = unittest.TestSuite(loader.loadTestsFromTestCase(owner) for owner in (
        CurrentMutableBorrowedSourceTests, CurrentBorrowedCfgSourceTests, CurrentBorrowedSourceAdmissionTests))
    current.require(suite.countTestCases() == 18, 'fourteen current and four admission controls required')
    return suite


if __name__ == '__main__':
    unittest.main()
