"""The current seed combines exact, disjoint parent-bound transformations."""
import ast
import copy
from pathlib import Path
import unittest

from hepta.hia_agent_assembly import render_assembly
from tools.generate_hia_worker_config_json import document
from tools import generate_hia_seed_cold_endian_shift_backend as author
from tools.hia_seed_composition import compose_disjoint_functions
from tools.hia_seed_direct_edges import direct_edge_program
from tools.hia_seed_private_literals import private_literal_program

ROOT = Path(__file__).resolve().parents[1]


def functions(source):
    return {node.name: ast.dump(node) for node in ast.parse(source).body}


class SeedCompositionTests(unittest.TestCase):
    def test_exact_independent_transforms_and_all_original_bodies_are_retained(self):
        parent = author.word_read_program()
        original = functions(parent)
        edge = functions(direct_edge_program(parent, profile='endian-shift'))
        literal = functions(private_literal_program(parent))
        actual = functions(author.program())
        edge_changes = {'edge'}
        literal_changes = {'generate', 'instruction'}
        for name, body in original.items():
            expected = edge[name] if name in edge_changes else (
                literal[name] if name in literal_changes else body)
            self.assertEqual(actual[name], expected, name)
        for transformed in (edge, literal):
            for name in set(transformed) - set(original):
                self.assertEqual(actual[name], transformed[name], name)
        self.assertEqual(set(actual), set(edge) | set(literal))
        source = render_assembly(document(author.program(), 'seed_cold_endian_shift_backend')).encode()
        self.assertEqual(source, (ROOT / 'examples/hia_bootstrap/seed_cold_endian_shift_backend.hepta').read_bytes())

    def test_complete_inverse_preserves_original_admission_and_fallbacks(self):
        original = ast.parse(author.word_read_program())
        inverse = ast.parse(author.program())
        expected = {node.name: node for node in original.body}
        inverse.body = [node for node in inverse.body if node.name in expected]
        for index, node in enumerate(inverse.body):
            if node.name in {'edge', 'generate', 'instruction'}:
                inverse.body[index] = copy.deepcopy(expected[node.name])
        self.assertEqual(ast.dump(inverse), ast.dump(original))

    def test_both_original_parent_guards_remain_mandatory(self):
        parent = author.word_read_program()
        for changed in (parent + '\n', author.program(),
                        direct_edge_program(parent, profile='endian-shift'),
                        private_literal_program(parent)):
            with self.subTest(bytes=len(changed)), self.assertRaises(ValueError):
                author.composed_program(changed)

    def test_overlap_undeclared_changes_duplicate_helpers_and_removed_functions_refuse(self):
        parent = 'def a():\n    return 0\n\ndef b():\n    return 1\n'
        first = parent.replace('return 0', 'return 2') + '\ndef helper():\n    return 3\n'
        second = parent.replace('return 1', 'return 4') + '\ndef helper():\n    return 5\n'
        cases = (
            ((first, first), ({'a'}, {'a'})),
            ((first,), ({'b'},)),
            ((first, second), ({'a'}, {'b'})),
            (('def a():\n    return 2\n',), ({'a'},)),
            ((first + '\nvalue = 1\n',), ({'a'},)),
            ((first + '\ndef a():\n    return 4\n',), ({'a'},)),
        )
        for variants, changes in cases:
            with self.subTest(variants=variants), self.assertRaises(ValueError):
                compose_disjoint_functions(parent, *variants, changes=changes)


if __name__ == '__main__':
    unittest.main()
