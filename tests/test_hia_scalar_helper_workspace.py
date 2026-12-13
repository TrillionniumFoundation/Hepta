"""Current helper-v2 native source, exact retained controls and full Git custody."""
from __future__ import annotations
import ast
import copy
from hashlib import sha256
import json
from pathlib import Path
import struct
import unittest
from hepta.hia_agent_assembly import render_assembly
from tools import hia_retained_git_sources as retained
from tools import generate_hia_scalar_helper_history as archive
from tools import hia_scalar_helper_cases as cases
from tools import generate_hia_scalar_helper_workspace as workspace
from tools import generate_hia_scalar_helper_release as release
from tools import generate_hia_scalar_workspace_pipeline as carrier
from tools.hia_borrowed_history import original_functions
from tools.qualify_hia_scalar_helper_native import definitions, retained_method

ROOT = Path(__file__).resolve().parents[1]


class ScalarHelperWorkspaceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = (ROOT / archive.FIXTURE).read_bytes()
        cls.history = retained.read(cls.raw, commit=archive.COMMIT, paths=archive.PATHS)

    def test_complete_original_helper_draft_and_controls_are_offline_data(self):
        self.assertEqual(set(self.history), set(archive.PATHS))
        self.assertEqual(len(self.history), 18)
        value = json.loads(self.raw)
        self.assertTrue(all(value[k] is False for k in ('historical_tests_executed',
            'native_qualification_transferred', 'whole_native_delivery_qualified')))
        self.assertEqual(value['commit'], 'dbeb7559c148af938892b84fa227f24ac223ccf2')
        self.assertEqual(value['sources']['examples/hia_bootstrap/scalar_helper_module_frontend.hepta']['git_blob'],
                         'f219a5aa5c606ea32c58b573fc30f55a0f0e79c9')
        self.assertEqual(value['sources']['examples/hia_bootstrap/scalar_helper_module_object.hepta']['git_blob'],
                         'a4ac6aac17f77d154258a77008238de8aa263af1')

    def test_archive_rejects_changed_sources_full_objects_scope_and_qualification(self):
        changes = [lambda v: v.update(native_qualification_transferred=True),
            lambda v: v.update(root_tree='0' * 40),
            lambda v: v['sources'].pop(archive.PATHS[0]),
            lambda v: v['sources'][archive.PATHS[0]].update(retained.packed(self.history[archive.PATHS[0]] + b'\n')),
            lambda v: v['objects'][archive.COMMIT].update(retained.packed(retained.unpack(v['objects'][archive.COMMIT]) + b'\n'))]
        for change in changes:
            value = json.loads(self.raw)
            change(value)
            with self.assertRaises((ValueError, KeyError)):
                retained.read(retained.wire(value), commit=archive.COMMIT, paths=archive.PATHS)
        with self.assertRaises(ValueError):
            retained.read(self.raw[:-2] + b',"native_qualification_transferred":false}\n',
                          commit=archive.COMMIT, paths=archive.PATHS)

    def test_current_hia_projector_matches_its_author_with_all_original_limits(self):
        document = workspace.document()
        self.assertEqual((ROOT / workspace.SOURCE).read_bytes(), render_assembly(document).encode())
        functions = document['functions']
        blocks = [block for fn in functions for block in fn['blocks']]
        self.assertLessEqual(len(functions), 128)
        self.assertLessEqual(len(blocks), 1536)
        self.assertLessEqual(sum(len(block['ops']) for block in blocks), 8192)
        for fn in functions:
            self.assertLessEqual(len(fn['blocks']), 256)
            self.assertLessEqual(len({value['name'] for block in fn['blocks'] for value in (
                *block['params'], *(v for op in block['ops'] for v in op['out']))}), 2048)
        self.assertTrue(all(len(block['params']) <= 16 for block in blocks))

    def test_complete_original_f98_and_f96_bodies_and_high_u64_oracle(self):
        original = original_functions(ROOT)
        value, expected = cases.compiler_workspace(ROOT)
        self.assertEqual(value['modules'][0]['core']['functions'][1], original['f98'])
        self.assertEqual(value['modules'][1]['core']['functions'], [original['f96']])
        self.assertEqual(value['modules'][0]['imports'], [
            {'alias': 'f96', 'module': 'compiler_integer', 'symbol': 'f96'}])
        self.assertEqual(expected, 894761945399590642)
        self.assertNotEqual(expected, expected & 255)
        entry = value['modules'][0]['core']['functions'][0]
        self.assertEqual(sum(op['op'] == 'call' for block in entry['blocks'] for op in block['ops']), 20)

    def test_current_cases_keep_unsigned_predicates_and_sixteen_scalar_slots(self):
        positives, refusals = cases.positives(ROOT), cases.refusals(ROOT)
        self.assertEqual((len(positives), len(refusals)), (4, 8))
        self.assertEqual(len({row[0] for row in positives + refusals}), 12)
        predicate = positives[1][1]['modules'][1]['core']['functions'][0]
        names = {op['op'] for block in predicate['blocks'] for op in block['ops']}
        self.assertTrue({'compare.ge', 'compare.le', 'compare.eq', 'bool.and', 'bool.or', 'select'} <= names)
        slots = positives[3][1]
        self.assertTrue(any(len(fn['params']) == 16 for module in slots['modules'] for fn in module['core']['functions']))
        self.assertEqual({row[0] for row in refusals}, {'unknown-entry-module', 'unexported-import',
            'erase-call-effects', 'missing-trap', 'duplicate-effects', 'undeclared-allocation',
            'resource-parameter', 'explicit-return-loans'})

    def test_retained_22_word_packet_keeps_full_effect_word_and_version(self):
        raw = self.history['tests/test_hia_scalar_helper_modules_native.py']
        namespace = definitions(raw, ('independent_helper_packet', 'caller_source'), {'struct': struct})
        packet = namespace['independent_helper_packet'](b'app', namespace['caller_source'](),
            [(b'use', b'lib', b'f96', [1], 1, 14)], [(b'entry', b'entry')])
        self.assertEqual(packet[:16], b'HIAMODC2' + struct.pack('<Q', 2))
        self.assertEqual(struct.unpack_from('<Q', packet, 64 + 3 + 168)[0], 14)
        self.assertEqual(packet[64 + 3 + 176:64 + 3 + 176 + 9], b'uselibf96')

    def test_complete_original_method_AST_is_selected_without_body_rewriting(self):
        raw = self.history['tests/test_hia_scalar_helper_modules_native.py']
        for class_name, name in (
            ('ScalarHelperModuleSourceTests', 'test_Core_VM_declared_effect_symbol_and_atomic_refusals'),
            ('ScalarHelperModuleNativeTests', 'test_native_VM_correspondence_full_width_effects_and_atomic_refusal'),
            ('ScalarHelperModuleNativeTests', 'test_effect_signature_and_v1_namespace_cannot_resolve_each_other')):
            scope = {}
            call, record = retained_method(raw, class_name, name, scope)
            cls = next(node for node in ast.parse(raw).body if isinstance(node, ast.ClassDef) and node.name == class_name)
            method = next(node for node in cls.body if isinstance(node, ast.FunctionDef) and node.name == name)
            self.assertEqual(record['complete_ast_sha256'], sha256(ast.dump(method, include_attributes=False).encode()).hexdigest())
            self.assertEqual(call.__name__, name)
            self.assertTrue(record['original_body_unchanged'])
            self.assertFalse(record['whole_original_suite_qualified'])

    def test_unchanged_carrier_and_complete_native_release_DAG(self):
        recipe = release.build_recipe(ROOT)
        self.assertEqual((ROOT / release.RECIPE).read_bytes(), recipe.binary())
        self.assertEqual(tuple(recipe.published), ('hia-workspace-scalar-helper-link',))
        self.assertEqual((len(recipe.nodes), recipe.next_handle - 1), (203, 148))
        self.assertEqual(set(recipe.compiled), set(release.COMPILED))
        self.assertEqual(release.PARTS[0], 'examples/hia_bootstrap/borrowed_workspace_internal.hepta')
        self.assertEqual(release.PARTS[-1], 'examples/hia_bootstrap/elf_static_linker.hepta')
        self.assertTrue(set(release.SOURCES) <= set(recipe.source_views))
        for source in release.SOURCES:
            self.assertTrue(any(node[0] == 8 and recipe.source_views[source] in node[2] for node in recipe.nodes))
        prefix, holes = carrier.template(root=ROOT)
        self.assertEqual(set(holes), set(carrier.ROLES))
        for offset in holes.values():
            self.assertEqual(prefix[offset - 1:offset + 4], b'\xe8' + bytes(4))


if __name__ == '__main__':
    unittest.main()
