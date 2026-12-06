"""Keep current workspace custody controls and fixed historical test bytes distinct."""
import ast
from hashlib import sha1
import json
from pathlib import Path
import unittest

from tools import hia_current_source_generation as generation
from tools import hia_frozen_component_sources as engine


ROOT = Path(__file__).resolve().parents[1]


class CommonWorkspace393CompositionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.path = ROOT / generation.WORKSPACE_TEST_SOURCE
        cls.physical = cls.path.read_bytes()
        cls.prior, cls.review = generation._original393_workspace_test_predecessor(cls.physical)

    def test_complete_physical_relation_and_original_git_blobs_remain_distinct(self):
        raw = (ROOT / generation.ORIGINAL393_TEST_FIXTURE).read_bytes()
        self.assertEqual(generation.pin(raw), generation.ORIGINAL393_TEST_FIXTURE_PIN)
        fixture = json.loads(raw)
        name = generation.WORKSPACE_TEST_SOURCE
        relation = fixture['files'][name]
        original = engine.history_inverse(self.prior, relation,
            generation.ORIGINAL393_TEST_PREDECESSORS[name]['original'])
        self.assertEqual(generation._forward_source_relation(original, relation, engine), self.prior)
        def blob(value):
            return sha1(b'blob ' + str(len(value)).encode() + b'\0' + value).hexdigest()
        self.assertEqual(blob(self.physical), '92287dbe8b8daa74b649211141198c3e256f48b0')
        self.assertEqual(blob(self.prior), '93a0439633e0e034fe8fdb41efb4086a75ec0510')
        self.assertEqual(blob(original), '1c7fc5cf5b5e64e304f2aba691337985c6774da8')
        self.assertEqual(fixture['git_blobs'][name],
                         {'current': blob(self.prior), 'original': blob(original)})
        self.assertEqual(self.path.read_bytes(), self.physical)

    def test_all_prior_definitions_and_eight_new_input_controls_remain_in_current_source(self):
        def definitions(raw):
            return {node.name: node for node in ast.parse(raw).body
                    if isinstance(node, (ast.FunctionDef, ast.ClassDef))}
        before, current = definitions(self.prior), definitions(self.physical)
        self.assertEqual(set(current) - set(before), {'CoreWorkspacePipelineInputTests'})
        for name, node in before.items():
            self.assertEqual(ast.dump(node, include_attributes=False),
                             ast.dump(current[name], include_attributes=False), name)
        added = current['CoreWorkspacePipelineInputTests']
        methods = [node.name for node in added.body if isinstance(node, ast.FunctionDef)
                   and node.name.startswith('test_')]
        self.assertEqual(len(methods), 8)
        self.assertFalse(self.review['current_test_controls_executed_by_historical_view'])
        self.assertFalse(self.review['native_product_execution_claimed'])
        self.assertFalse(self.review['physical_capture_rewritten'])

    def test_intermediate_or_partially_removed_addition_cannot_impersonate_current_source(self):
        row = generation.WORKSPACE_INPUT_CONTROL_ADDITION
        start, size = row['offset'], row['bytes']
        variants = {
            'intermediate': self.prior,
            'only_one_control_byte_removed': self.physical[:start] + self.physical[start + 1:],
            'one_control_byte_changed': self.physical[:start + size - 1] + b'X'
                                        + self.physical[start + size:],
            'unreviewed_trailing_byte': self.physical + b'\n',
        }
        for name, raw in variants.items():
            with self.subTest(variant=name), self.assertRaisesRegex(ValueError, 'physical successor'):
                generation._original393_workspace_test_predecessor(raw)


if __name__ == '__main__':
    unittest.main()
