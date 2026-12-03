"""Scope and refusal controls for the separate cold seed code generation."""
from pathlib import Path
import ast
import unittest

from hepta.hia_agent_assembly import render_assembly
from tools.generate_hia_worker_config_json import document
from tools.generate_hia_seed_cold_backend import PARENTS, program, specialize

ROOT = Path(__file__).resolve().parents[1]


class ColdSeedScopeTests(unittest.TestCase):
    def test_exact_new_sources_and_unchanged_parents(self):
        for profile, author in PARENTS.items():
            with self.subTest(profile=profile):
                old_name = 'seed_' + profile + '_backend'
                new_name = 'seed_cold_' + profile + '_backend'
                self.assertEqual(render_assembly(document(author(), old_name)).encode(),
                                 (ROOT / 'examples/hia_bootstrap' / (old_name + '.hepta')).read_bytes())
                self.assertEqual(render_assembly(document(program(profile), new_name)).encode(),
                                 (ROOT / 'examples/hia_bootstrap' / (new_name + '.hepta')).read_bytes())

    def test_only_edge_and_entry_name_change(self):
        for profile, author in PARENTS.items():
            before = {node.name: node for node in ast.parse(author()).body}
            after = {node.name: node for node in ast.parse(program(profile)).body}
            old_name = 'seed_' + profile + '_backend'
            new_name = 'seed_cold_' + profile + '_backend'
            entry = after.pop(new_name)
            entry.name = old_name
            after[old_name] = entry
            self.assertEqual(set(before), set(after))
            # Keep the historical selector while checking the compact-constant
            # specialization that already exists in the production author.
            old_immediate = ast.parse(
                'def immediate(o:mutbuf,w:mutbuf,reg:u64,value:u64)->u64:\n'
                '    return enc(o,w,3,reg,0,value,0,0)\n').body[0]
            new_immediate = ast.parse(
                'def immediate(o:mutbuf,w:mutbuf,reg:u64,value:u64)->u64:\n'
                '    return enc(o,w,3,reg,0,value,0,choose(value<4294967296,1,0))\n').body[0]
            self.assertEqual(ast.dump(before['immediate']), ast.dump(old_immediate))
            self.assertEqual(ast.dump(after['immediate']), ast.dump(new_immediate))
            after['immediate'] = before['immediate']
            for name in before.keys() - {'edge'}:
                self.assertEqual(ast.dump(before[name]), ast.dump(after[name]), (profile, name))

    def test_missing_duplicate_and_changed_edge_refuse(self):
        for profile, author in PARENTS.items():
            source = author()
            nodes = ast.parse(source)
            edge = next(n for n in nodes.body if n.name == 'edge')
            cases = [source + '\n' + ast.unparse(edge),
                     source.replace('def edge(', 'def missing_edge('),
                     source.replace('stage(s, o, w, word(s, record + 8), count)',
                                    'stage(s, o, w, word(s, record + 16), count)'),
                     source.replace('def seed_' + profile + '_backend(', 'def missing_entry(')]
            for changed in cases:
                with self.subTest(profile=profile, changed=changed[-120:]):
                    with self.assertRaises(ValueError):
                        specialize(changed, profile)
        with self.assertRaises(ValueError):
            specialize(PARENTS['bulk'](), 'v1')


    def test_missing_duplicate_and_changed_immediate_refuse(self):
        for profile, author in PARENTS.items():
            source = author()
            immediate = next(n for n in ast.parse(source).body
                             if n.name == 'immediate')
            cases = (
                source + '\n' + ast.unparse(immediate),
                source.replace('def immediate(', 'def missing_immediate('),
                source.replace('return enc(o, w, 3, reg, 0, value, 0, 0)',
                               'return enc(o, w, 3, reg, 0, value, 0, 1)'),
            )
            for changed in cases:
                with self.subTest(profile=profile):
                    self.assertNotEqual(changed, source)
                    with self.assertRaises(ValueError):
                        specialize(changed, profile)


if __name__ == '__main__':
    unittest.main()
