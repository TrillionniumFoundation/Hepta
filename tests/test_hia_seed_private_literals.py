"""Independent graph oracle, guard mutations and exact retained source bodies."""
from pathlib import Path
import ast
import copy
import itertools
import unittest

from hepta.hia_agent_assembly import render_assembly
from tools.generate_hia_worker_config_json import document
from tools import generate_hia_seed_cold_endian_shift_backend as author
from tools.hia_seed_private_literals import HELPERS, private_literal_program
from tools.hia_seed_private_literal_controls import analyze, cases, graph_case, oracle_dead, scope

ROOT = Path(__file__).resolve().parents[1]


class PrivateLiteralTests(unittest.TestCase):
    def test_all_small_control_graphs_against_independent_reachability(self):
        observed = scope()
        count = 0
        for size in (1, 2, 3):
            nodes = [('read',), ('kill',), ('stop',)]
            nodes += [('jump', i) for i in range(size)]
            nodes += [('branch', i, j) for i in range(size) for j in range(size)]
            for graph in itertools.product(nodes, repeat=size):
                wire, literal = graph_case(graph)
                self.assertEqual(analyze(wire, literal, observed), int(oracle_dead(graph)), graph)
                count += 1
        self.assertEqual(count, 3461)

    def test_reads_precede_writes_entries_and_bounded_fallbacks(self):
        observed = scope()
        controls = cases()
        self.assertEqual(len(controls), 93)
        for case in controls:
            with self.subTest(name=case['name']):
                self.assertEqual(analyze(case['wire'], case['literal'], observed), case['elide'])

    def test_unsafe_read_or_entry_or_width_mutations_are_detected(self):
        mutants = {
            'return-read': ('if private_literal_list_has(s,word(s,at+8),word(s,at+16),slot) != 0:', 'if 0 != 0:'),
            'resource-read': ('if private_literal_list_has(s,word(s,at+16),word(s,at+24),slot) != 0:', 'if 0 != 0:'),
            'edge-read': ('if private_literal_list_has(s,word(s,record+8),count,slot) != 0:', 'if 0 != 0:'),
            'branch-read': ('if word(s,at+8) == slot:\n                    return 0', 'if 0 != 0:\n                    return 0'),
            'entry-guard': ('if get(w,700000+((following-get(w,40))>>6)*8) != 0:', 'if 0 != 0:'),
            'width-guard': ('if word(s,at+16) >= word(s,following+40):', 'if 0 != 0:'),
        }
        for name, (before, after) in mutants.items():
            self.assertEqual(HELPERS.count(before), 1)
            mutant = scope(HELPERS.replace(before, after))
            self.assertTrue(any(analyze(c['wire'], c['literal'], mutant) != c['elide'] for c in cases()), name)

    def test_complete_original_inverse_and_checked_in_author_output(self):
        old = ast.parse(author.word_read_program())
        current = ast.parse(author.program())
        inverse = copy.deepcopy(current)
        self.assertEqual([node.name for node in inverse.body[-4:]],
                         ['private_literal_list_has', 'private_literal_edge', 'private_literal_dead', 'private_shift_literal'])
        del inverse.body[-4:]
        functions = {node.name: node for node in inverse.body}
        loop = next(node for node in functions['generate'].body if isinstance(node, ast.While))
        enter = next(node for node in loop.body if isinstance(node, ast.If) and ast.unparse(node.test) == 'at == get(w, 272 + owner * 32)')
        inserted = enter.body[:3]
        expected = ast.parse('stop = get(w,48)\nif owner + 1 < get(w,72):\n    stop = get(w,304+owner*32)\nput(w,850000,stop)').body
        self.assertEqual([ast.dump(n) for n in inserted], [ast.dump(n) for n in expected])
        del enter.body[:3]
        arm = next(node for node in ast.walk(functions['instruction']) if isinstance(node, ast.If) and ast.unparse(node.test) == 'op == 32')
        expected = ast.parse('if private_shift_literal(s,w,at) == 1:\n    return 0').body[0]
        self.assertEqual(ast.dump(arm.body.pop(0)), ast.dump(expected))
        self.assertEqual(ast.dump(inverse), ast.dump(old))
        source = render_assembly(document(author.program(), 'seed_cold_endian_shift_backend')).encode()
        self.assertEqual(source, (ROOT/'examples/hia_bootstrap/seed_cold_endian_shift_backend.hepta').read_bytes())

    def test_changed_parent_and_reapplication_are_rejected(self):
        parent = author.word_read_program()
        for changed in (parent + '\n', parent.replace('def generate(', 'def unknown_generate('), author.program()):
            with self.assertRaises(ValueError):
                private_literal_program(changed)


# Authenticate the actual composition before this historical inverse.
from tools.hia_seed_endian_test_bridge import bind_original_inverse
bind_original_inverse(PrivateLiteralTests, 'private-literal')


if __name__ == '__main__':
    unittest.main()
