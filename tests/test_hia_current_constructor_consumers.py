"""Source admission controls for the separately named current consumer domain."""
from copy import deepcopy
import json
import unittest

from tools import hia_current_constructor_consumers as current
from tools import generate_hia_ndu_evaluator_recipe as ndu_author


class CurrentConstructorConsumersTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.previous, cls.profile = current.predecessors()
        cls.record, cls.rank = current.checked_observation()

    def test_exact_source_inverse_and_original_ndu_author_reproduce(self):
        self.assertEqual(len(self.previous), 11)
        generated = current.generate(self.previous)
        self.assertEqual(generated, {name: current.default_read(name)
                                    for name in (*current.PATHS, current.METADATA)})
        self.assertEqual(ndu_author.current_recipe().binary(), generated[current.ndu.GRAPH])

    def test_old_proof_consumer_and_ndu_profiles_stay_strict(self):
        for action in (
                lambda: current.proof.predecessor(current.default_read(current.proof.RECIPE)),
                lambda: current.consumer.predecessor(current.default_read(current.consumer.GRAPH)),
                lambda: current.ndu.predecessors(current.default_read),
                lambda: current.package_author.inventory(current.ROOT, profile="constructor-identity-v98"),
                lambda: current.depots.predecessor(current.depots.PROOF, current.default_read(current.depots.PROOF)),
                lambda: current.depots.predecessor(current.depots.CONSTRUCTOR, current.default_read(current.depots.CONSTRUCTOR))):
            with self.subTest(action=action), self.assertRaises(ValueError):
                action()
        self.assertNotIn(current.PROFILE, current.package_author.RANK_PROFILE_PINS)

    def test_all_native_operations_comparisons_and_publications_remain(self):
        expected = {current.proof.RECIPE: (943, 346, 4),
                    current.consumer.GRAPH: (954, 346, 2),
                    current.ndu.GRAPH: (1211, 319, 8)}
        for path, counts in expected.items():
            count, old = current.parse_graph(self.previous[path])
            publications, new = current.parse_graph(current.default_read(path))
            self.assertEqual((len(new), sum(row[0] in (8, 9) for row in new), publications), counts)
            self.assertEqual(publications, count)
            self.assertEqual([row[:3] for row in old], [row[:3] for row in new])
            self.assertEqual([(row[0], row[3]) for row in old if row[0] == 7],
                             [(row[0], row[3]) for row in new if row[0] == 7])

    def test_complete_predecessor_host_code_cannot_change_under_same_pin(self):
        previous = dict(self.previous)
        path = current.HOST_SOURCES[0]
        previous[path] += b"\n# undeclared host edit\n"
        with self.assertRaisesRegex(ValueError, "complete earlier NDU consumer source differs"):
            current.generate(previous)

    def test_rank_cannot_change_an_independent_role_or_source(self):
        old = json.loads(self.previous[current.ndu.RANK])
        new = json.loads(self.rank)
        self.assertEqual(old["source_files"], new["source_files"])
        self.assertEqual(old["rank_roles"], new["rank_roles"])
        self.assertEqual({role for role in old["products"] if old["products"][role] != new["products"][role]},
                         {"context", "normalizer", "proof"})
        changed = deepcopy(new)
        changed["rank_roles"][0]["bytes"] += 1
        with self.assertRaisesRegex(ValueError, "complete rank contract endpoints differ"):
            current.rank_boundary(self.previous[current.ndu.RANK], current.canonical(changed), self.record)

    def test_late_physical_consumer_drift_is_rejected(self):
        target = current.proof.RECIPE
        calls = 0

        def read(name):
            nonlocal calls
            raw = current.default_read(name)
            if name == target:
                calls += 1
                if calls > 1:
                    return raw[:-1] + bytes([raw[-1] ^ 1])
            return raw

        with self.assertRaisesRegex(ValueError, "physical consumer input changed"):
            current.predecessors(read)
        self.assertGreater(calls, 1)

    def test_current_metadata_and_source_profile_cannot_inherit_delivery(self):
        metadata = json.loads(current.default_read(current.METADATA))
        self.assertTrue(metadata["native_component_construction_observed"])
        for field in current.FALSE_CLAIMS:
            self.assertIs(metadata[field], False)
            self.assertIs(self.profile[field], False)
        self.assertFalse(metadata["semantic_groups_rerun"])
        self.assertEqual(metadata["observed_source"]["commit"], "0ce63b2289828019a2f79bdc41562a1fde273fa1")

    def test_current_proof_graph_captures_the_exact_new_metadata(self):
        from tools.hia_native_release_dependencies import read_recipe
        graph = read_recipe(current.default_read(current.proof.RECIPE))
        self.assertIn(current.METADATA, graph["sources"])
        self.assertNotIn(current.proof.METADATA, graph["sources"])
        self.assertEqual(current.default_read(current.METADATA), current.metadata())
        table = current.default_read(current.TABLE)
        self.assertEqual(table.count(("resource\t18\t" + current.METADATA + "\n").encode()), 1)


if __name__ == "__main__":
    unittest.main()
