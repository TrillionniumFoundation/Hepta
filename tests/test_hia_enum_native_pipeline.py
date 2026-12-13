"""Complete enum source history, unchanged v6 domain and native release checks."""
from __future__ import annotations
import ast
from hashlib import sha256
import importlib
import json
from pathlib import Path
import tempfile
import unittest
from hepta.hia_agent_assembly import render_assembly
from tools import generate_hia_enum_history as archive
from tools import hia_retained_git_sources as retained
from tools import generate_hia_enum_release as release
from tests import hia_enum_workspace_cases as cases
from tests.hia_enum_native_controls import METHODS, CLASSES, FUNCTIONS

ROOT = Path(__file__).resolve().parents[1]


class EnumNativePipelineTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = (ROOT / archive.FIXTURE).read_bytes()
        cls.history = retained.read(cls.raw, commit=archive.COMMIT, paths=archive.PATHS)

    def test_complete_old_source_and_controls_remain_unqualified_offline_data(self):
        self.assertEqual(len(self.history), 16)
        self.assertEqual(set(self.history), set(archive.PATHS))
        value = json.loads(self.raw)
        self.assertEqual(value['commit'], '9edc26e5e1af676d639a956b95bd8268ebc9b9cd')
        self.assertTrue(all(value[name] is False for name in ('historical_tests_executed',
            'native_qualification_transferred', 'whole_native_delivery_qualified')))
        for name in ('core_enum_workspace', 'core_enum_workspace_json', 'core_enum_workspace_materializer'):
            path = 'examples/hia_bootstrap/' + name + '.hepta'
            self.assertEqual((ROOT / path).read_bytes(), self.history[path])
        for path in ('tools/generate_hia_enum_workspace.py', 'tools/generate_hia_enum_workspace_json.py',
                     'tools/generate_hia_enum_workspace_materializer.py', 'tests/hia_enum_workspace_cases.py',
                     'tests/fixtures/hia_enum_workspace_consumer.c'):
            self.assertEqual((ROOT / path).read_bytes(), self.history[path])

    def test_complete_archive_rejects_changed_git_tree_source_and_qualification(self):
        changes = [lambda v: v.update(historical_tests_executed=True),
            lambda v: v.update(root_tree='0' * 40), lambda v: v['sources'].pop(archive.PATHS[0]),
            lambda v: v['sources'][archive.PATHS[1]].update(retained.packed(self.history[archive.PATHS[1]] + b'\n')),
            lambda v: v['objects'][archive.COMMIT].update(retained.packed(retained.unpack(v['objects'][archive.COMMIT]) + b'\n'))]
        for change in changes:
            value = json.loads(self.raw)
            change(value)
            with self.assertRaises((ValueError, KeyError)):
                retained.read(retained.wire(value), commit=archive.COMMIT, paths=archive.PATHS)

    def test_three_current_hia_owners_match_complete_original_authors_and_limits(self):
        for stem in ('enum_workspace', 'enum_workspace_json', 'enum_workspace_materializer'):
            author = importlib.import_module('tools.generate_hia_' + stem)
            doc = author.document()
            self.assertEqual((ROOT / ('examples/hia_bootstrap/core_' + stem + '.hepta')).read_bytes(),
                             render_assembly(doc).encode())
            functions = doc['functions']
            blocks = [block for fn in functions for block in fn['blocks']]
            self.assertLessEqual(len(functions), 128)
            self.assertLessEqual(len(blocks), 1536)
            self.assertLessEqual(sum(len(block['ops']) for block in blocks), 8192)
            self.assertTrue(all(len(block['params']) <= 16 for block in blocks))
            for fn in functions:
                self.assertLessEqual(len(fn['blocks']), 256)
                self.assertLessEqual(len({p['name'] for block in fn['blocks'] for p in (
                    *block['params'], *(v for op in block['ops'] for v in op['out']))}), 2048)

    def test_complete_original_finite_cases_include_nominal_identity_and_resources(self):
        positive, negative = cases.positive_cases(), cases.negative_cases()
        self.assertEqual((len(positive), len(negative)), (5, 13))
        self.assertEqual({row[0] for row in positive}, {'mixed', 'nested', 'payloadless',
            'six_return_slots', 'two_aliases_same_identity'})
        self.assertEqual({row[0] for row in negative}, {'same_layout_distinct_nominal_identity',
            'duplicate_variant', 'duplicate_field_within_variant', 'nonexhaustive_match',
            'unknown_variant', 'wrong_payload_type', 'stored_readbuf_payload', 'stored_mutbuf_payload',
            'exported_payload_exposes_private_type', 'enum_record_cycle', 'unresolved_type_import',
            'generic_enum', 'enum_payload_occurrences_above_16'})
        self.assertEqual({row[2] for row in negative}, {'framing', 'types', 'nominal'})
        for position, bound in (('params', 16), ('returns', 6)):
            for width in (bound, bound + 1):
                value = cases.width_case(position, width)
                declaration = value['modules'][0]['core']['types'][-1]
                self.assertEqual(len(declaration['variants'][1]['fields']) + 1, width)

    def test_complete_original_native_methods_and_opaque_providers_are_retained(self):
        source = self.history['tests/test_hia_enum_workspace_native.py']
        cls = next(node for node in ast.parse(source).body
                   if isinstance(node, ast.ClassDef) and node.name == 'EnumWorkspaceNativeTests')
        methods = {node.name: node for node in cls.body if isinstance(node, ast.FunctionDef)}
        self.assertEqual(len(METHODS), 4)
        self.assertTrue(set(METHODS) <= set(methods))
        self.assertIn('test_all_positive_enums_reach_native_objects_and_independent_C', methods)
        self.assertIn('test_invalid_nominal_and_type_programs_refuse_before_object_publication', methods)
        self.assertIn('test_nominal_refusal_prevents_projection_and_primitive_admission', methods)
        adapter = ast.parse(self.history['hepta/hia_enum_workspace_json_native.py'])
        self.assertTrue(set(CLASSES) <= {n.name for n in adapter.body if isinstance(n, ast.ClassDef)})
        self.assertTrue(set(FUNCTIONS) <= {n.name for n in adapter.body if isinstance(n, ast.FunctionDef)})
        self.assertNotEqual(set(METHODS), {name for name in methods if name.startswith('test_')})

    def test_native_release_keeps_six_distinct_roles_and_full_nominal_import(self):
        self.assertEqual(tuple(role for role, _ in release.ROLES),
                         ('facts', 'types', 'functions', 'materializer', 'exports', 'primitive'))
        self.assertEqual(release.ROLES[-2][1], 'examples/hia_bootstrap/core_chain_workspace_projector.hepta')
        self.assertEqual(release.ROLES[-1][1], 'examples/hia_bootstrap/core_admission.hepta')
        with tempfile.TemporaryDirectory(prefix='hia-enum-recipe-test-') as temporary:
            recipe = release.build_recipe(ROOT, authoring_directory=Path(temporary) / 'adapter')
        self.assertEqual((ROOT / release.RECIPE).read_bytes(), recipe.binary())
        self.assertEqual((len(recipe.nodes), recipe.next_handle - 1), (355, 270))
        self.assertEqual(tuple(recipe.published), ('hia-workspace-enum-link',))
        self.assertEqual(set(recipe.compiled), set(release.COMPILED))
        self.assertTrue(set(release.SOURCES) <= set(recipe.source_views))
        self.assertTrue(all(any(node[0] == 8 and recipe.source_views[name] in node[2]
            for node in recipe.nodes) for name in release.SOURCES))
        imports = [node for node in recipe.nodes if node[0] == 11]
        self.assertTrue(any(b'hia-nominal-constructor' in node[3] for node in imports))


if __name__ == '__main__':
    unittest.main()
