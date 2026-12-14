"""Complete current NDU identities retain the original source and native gates."""
from copy import deepcopy
import json
from pathlib import Path
from types import FunctionType
import unittest
from unittest.mock import patch

from tools import hia_current_ndu_compiler_binding as current

ROOT = Path(__file__).resolve().parents[1]


class CurrentNduCompilerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.profile = current.load_profile()
        cls.record = current.checked_observation(current.default_read, cls.profile)
        cls.current = {name: (ROOT / name).read_bytes() for name in cls.profile['relations']}
        cls.previous = {name: current.predecessor(name, raw, profile=cls.profile)
                        for name, raw in cls.current.items()}

    def test_three_complete_source_predecessors_and_forward_replays(self):
        for name, row in self.profile['source_relations'].items():
            raw = (ROOT / name).read_bytes()
            old = current.predecessor(name, raw, profile=self.profile)
            self.assertEqual(current.pin(old), row['before'])
            self.assertEqual(current.project(old, row, reverse=False), raw)
            self.assertNotEqual(old, raw)
            with self.subTest(name=name), self.assertRaises(ValueError):
                current.predecessor(name, raw[:-1] + bytes([raw[-1] ^ 1]), profile=self.profile)

    def test_complete_original_rank_domain_and_only_observed_products_change(self):
        raw = current.rank_forward(self.previous[current.RANK], self.record)
        self.assertEqual(raw, self.current[current.RANK])
        old, new = map(json.loads, (self.previous[current.RANK], raw))
        self.assertEqual(old['rank_roles'], new['rank_roles'])
        self.assertEqual(len(new['source_files']), 89)
        self.assertEqual({name for name in old['source_files'] if old['source_files'][name] != new['source_files'][name]},
                         set(current.SOURCES))
        self.assertEqual({name for name in old['products'] if old['products'][name] != new['products'][name]},
                         {'context', 'normalizer', 'proof'})
        changed = deepcopy(self.record)
        changed['products']['engine']['sha256'] = '0' * 64
        with self.assertRaisesRegex(ValueError, 'independent complete NDU product'):
            current.rank_forward(self.previous[current.RANK], changed)

    def test_exact_eleven_graph_identities_preserve_every_operation_and_operand(self):
        raw, edits = current.graph_forward(self.previous[current.GRAPH], self.previous[current.RANK], self.current[current.RANK])
        self.assertEqual(raw, self.current[current.GRAPH])
        self.assertEqual(edits, self.profile['graph_edits'])
        before_publications, old = current.graphs.parse_graph(self.previous[current.GRAPH])
        publications, new = current.graphs.parse_graph(raw)
        self.assertEqual((before_publications, publications, len(old), len(new)), (8, 8, 1211, 1211))
        self.assertEqual([i for i, pair in enumerate(zip(old, new)) if pair[0] != pair[1]],
                         [108, 150, 162, 354, 688, 689, 690, 1201, 1203, 1205, 1209])
        self.assertTrue(all(left[:3] == right[:3] for left, right in zip(old, new)))
        self.assertEqual(len(raw), len(self.previous[current.GRAPH]))

    def test_unrelated_graph_changes_and_extra_nodes_are_refused(self):
        publications, old = current.graphs.parse_graph(self.previous[current.GRAPH])
        for index in (0, 150, 354, 1201):
            changed = list(old)
            op, handle, args, data = changed[index]
            changed[index] = (op, handle, args, data + b'x')
            with self.subTest(index=index), self.assertRaises(ValueError):
                current.graph_forward(current.graphs.encode_graph(publications, changed),
                    self.previous[current.RANK], self.current[current.RANK])
        with self.assertRaises(ValueError):
            current.graph_forward(current.graphs.encode_graph(publications, [*old, (12, 885, (), b'extra')]),
                self.previous[current.RANK], self.current[current.RANK])

    def test_original_author_function_objects_and_public_profile_pins_stay_unchanged(self):
        original = dict(current.package_author.RANK_PROFILE_PINS)
        scope = current._scope(current.package_author, current.default_read(current.PACKAGE_AUTHOR),
                              {'RANK_PROFILE_PINS': dict(original, **{current.PROFILE_NAME: self.record['current_contract']['sha256']})})
        for name, value in vars(current.package_author).items():
            if type(value) is FunctionType and value.__globals__ is vars(current.package_author):
                self.assertIs(scope[name].__code__, value.__code__)
                self.assertIs(scope[name].__defaults__, value.__defaults__)
                self.assertIs(scope[name].__closure__, value.__closure__)
        self.assertEqual(current.package_author.RANK_PROFILE_PINS, original)
        self.assertNotIn(current.PROFILE_NAME, current.package_author.RANK_PROFILE_PINS)
        rows = scope['inventory'](ROOT, profile=current.PROFILE_NAME)
        self.assertEqual((len(rows), sum(bool(row['destination']) for row in rows)), (99, 8))

    def test_loaded_original_author_mutation_is_refused(self):
        with patch.object(current.graph_author, 'current_recipe', lambda: None):
            with self.assertRaisesRegex(ValueError, 'loaded complete original function'):
                current.author_graph(current.default_read)

    def test_native_observation_does_not_transfer_later_gates(self):
        self.assertEqual(self.record['native_calls'], 170)
        self.assertEqual(len(self.record['executed_sources']), 11)
        self.assertTrue(all(self.record[name] is False for name in current.FALSE_CLAIMS))
        changed = deepcopy(self.record)
        changed['whole_cold_qualified'] = True
        raw = current.canonical(changed)
        profile = deepcopy(self.profile)
        profile['observation'] = current.pin(raw)
        with self.assertRaisesRegex(ValueError, 'qualification differs'):
            current.checked_observation(lambda name: raw if name == current.OBSERVATION else current.default_read(name), profile)

    def test_current_policy_selection_requires_the_complete_old_policy_and_replays_the_original_author(self):
        selected = current.select_policy(self.previous[current.POLICY])
        self.assertEqual(selected, self.current[current.POLICY])
        self.assertEqual(current.predecessor(current.POLICY, selected, profile=self.profile), self.previous[current.POLICY])
        with self.assertRaisesRegex(ValueError, 'complete retained policy comparison'):
            current.select_policy(self.previous[current.POLICY] + b'\n')


if __name__ == '__main__':
    unittest.main()
