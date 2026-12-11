"""Current strict identities and complete historical NDU data stay distinct."""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import unittest
from unittest.mock import patch

from tests import hia_installed_resource_history as history
from tools import hia_ndu_binding_successor as successor
from tools.generate_hia_ndu_evaluator_recipe import current_recipe

ROOT = Path(__file__).resolve().parents[1]


class StrictBindingSuccessorTests(unittest.TestCase):
    def test_current_inventory_changes_only_binding_and_contract_from_borrowed_endpoint(self):
        previous = successor.borrowed_records(ROOT)
        current = history.current_records(ROOT)
        old, new = previous["inventory"], current["inventory"]
        self.assertEqual(set(old), set(new))
        self.assertEqual({key for key in old if old[key] != new[key]},
                         {"ndu_contracts", "ndu_fixed_sources"})
        self.assertEqual({name for name in old["ndu_fixed_sources"]
                          if old["ndu_fixed_sources"][name] != new["ndu_fixed_sources"][name]},
                         {successor.RANK, successor.BINDING})
        self.assertEqual(set(old["ndu_fixed_sources"]), set(new["ndu_fixed_sources"]))
        self.assertEqual(len(new["ndu_fixed_sources"]), 91)
        self.assertEqual(old["ndu_native_members"], new["ndu_native_members"])
        self.assertEqual(current["ndu_borrowed_u64_successor"], previous["ndu_borrowed_u64_successor"])
        self.assertEqual(current["ndu_compiler_successor"], previous["ndu_compiler_successor"])
        relation = current["ndu_strict_binding_successor"]
        self.assertEqual(relation["changed_roles"], ["r12"])
        self.assertEqual(relation["changed_products"], ["engine"])
        self.assertIs(relation["historical_acceptance_relabelled"], False)
        self.assertIs(relation["whole_native_delivery_qualified"], False)

    def test_complete_source_contract_and_host_predecessors_replay(self):
        previous, selected = successor.predecessors(lambda name: (ROOT / name).read_bytes())
        self.assertEqual(set(previous), {successor.RANK, successor.BINDING,
                                        successor.PACKAGE_POLICY, *successor.HOST_SOURCES})
        self.assertEqual(successor.pin(previous[successor.RANK]), successor.PREVIOUS_RANK)
        self.assertEqual(successor.pin((ROOT / successor.RANK).read_bytes()), successor.CURRENT_RANK)
        old, new = json.loads(previous[successor.RANK]), json.loads((ROOT / successor.RANK).read_bytes())
        self.assertEqual([a["role"] for a, b in zip(old["rank_roles"], new["rank_roles"], strict=True)
                          if a != b], ["r12"])
        self.assertEqual({role for role in old["products"] if old["products"][role] != new["products"][role]},
                         {"engine"})
        for name, relation in {**selected["source_relations"], **selected["host_source_relations"]}.items():
            self.assertEqual(successor.pin(previous[name]), relation["before"])
            self.assertEqual(successor.predecessor((ROOT / name).read_bytes(), relation), previous[name])

    def test_native_record_reconstructs_the_original_and_current_engines_without_new_cold_claim(self):
        selected = successor.profile(lambda name: (ROOT / name).read_bytes())
        evidence = json.loads((ROOT / selected["construction"]["path"]).read_bytes())
        contract = json.loads((ROOT / successor.RANK).read_bytes())
        self.assertEqual(evidence["roles"], contract["rank_roles"])
        self.assertEqual(evidence["current_engine"], {key: contract["products"]["engine"][key]
                                                     for key in ("bytes", "sha256")})
        packs = {row["label"]: row for row in evidence["packs"]}
        for name in ("previous-engine", "strict-engine"):
            self.assertEqual(packs[name]["native_invocations"], 2)
            self.assertEqual(packs[name]["workspace_fills"], [0, 0x5a])
        self.assertEqual(packs["previous-engine"]["output"], evidence["previous_engine"])
        self.assertIs(evidence["whole_release_qualified"], False)
        self.assertIs(evidence["whole_cold_qualified"], False)
        self.assertEqual(evidence["unchanged_complete_roles"], 20)

    def test_all_original_binding_acceptance_evidence_is_unchanged(self):
        selected = successor.profile(lambda name: (ROOT / name).read_bytes())
        self.assertEqual(set(selected["unchanged_historical_oracles"]), {
            "tools/qualify_hia_ndu_rank_binding.py",
            "docs/HIA_NDU_RANK_BINDING_NATIVE_QUALIFICATION.json",
            "docs/HIA_NDU_RANK_BINDING_NATIVE.md"})
        original = (ROOT / "tools/qualify_hia_ndu_rank_binding.py").read_bytes()
        self.assertIn(b"python_numeric_equality", original)
        self.assertIn(b"d8b8b223bbace19a922d15eb6b150c1e27a0f6453161e8e2de7ee90a33702cbd", original)
        for name, expected in selected["unchanged_historical_oracles"].items():
            self.assertEqual(successor.pin((ROOT / name).read_bytes()), expected)

    def test_static_ndu_recipe_changes_only_six_identity_payloads(self):
        recipe = current_recipe()
        physical = (ROOT / successor.GRAPH).read_bytes()
        self.assertEqual(recipe.binary(), physical)
        old = successor.graph_predecessor(recipe, read=lambda name: (ROOT / name).read_bytes())
        self.assertEqual(len(recipe.nodes), len(old.nodes))
        self.assertEqual(len(recipe.nodes), 1211)
        self.assertEqual(recipe.published, old.published)
        self.assertEqual(len(recipe.published), 8)
        differences = [(a, b) for a, b in zip(old.nodes, recipe.nodes, strict=True) if a != b]
        self.assertEqual(len(differences), 6)
        self.assertTrue(all(a[:3] == b[:3] for a, b in differences))
        self.assertEqual(recipe.binary(), physical)
        for index in (0, 231, 705, 1209):
            changed = deepcopy(recipe)
            op, handle, args, payload = changed.nodes[index]
            changed.nodes[index] = op, handle, args, payload + b"\0"
            with self.subTest(node=index), self.assertRaisesRegex(ValueError, "complete current"):
                successor.graph_predecessor(changed, read=lambda name: (ROOT / name).read_bytes())

    def test_initial_or_late_changes_to_every_strict_input_are_rejected(self):
        selected = successor.profile(lambda name: (ROOT / name).read_bytes())
        names = {successor.SELF, successor.PROFILE, successor.RANK, selected["construction"]["path"],
                 *selected["source_relations"], *selected["host_source_relations"],
                 *selected["unchanged_historical_oracles"]}
        for name in sorted(names):
            with self.subTest(path=name, when="initial"):
                def changed(path):
                    raw = path.read_bytes()
                    return raw + b" " if path == ROOT / name else raw
                with self.assertRaises(ValueError):
                    history.current_records(ROOT, take=changed)
            with self.subTest(path=name, when="terminal"):
                completed = False
                original = history._ndu_selected
                def select(capture, value):
                    nonlocal completed
                    result = original(capture, value)
                    completed = True
                    return result
                def late(path):
                    raw = path.read_bytes()
                    return raw + b" " if completed and path == ROOT / name else raw
                with patch.object(history, "_ndu_selected", select), self.assertRaises(ValueError):
                    history.current_records(ROOT, take=late)

    def test_one_old_source_or_contract_cannot_be_admitted_as_current(self):
        previous, _ = successor.predecessors(lambda name: (ROOT / name).read_bytes())
        for name, old in previous.items():
            with self.subTest(path=name), self.assertRaises(ValueError):
                history.current_records(ROOT, take=lambda path:
                    old if path == ROOT / name else path.read_bytes())

    def test_mutated_returned_metadata_cannot_rebind_a_later_read(self):
        first = history.current_records(ROOT)
        first["ndu_strict_binding_successor"]["current_contract"]["sha256"] = "0" * 64
        first["inventory"]["ndu_fixed_sources"].clear()
        second = history.current_records(ROOT)
        self.assertEqual(second["ndu_strict_binding_successor"]["current_contract"], successor.CURRENT_RANK)
        self.assertEqual(len(second["inventory"]["ndu_fixed_sources"]), 91)


def load_tests(loader, suite, pattern):
    """Retain all eight original strict-binding controls in their named domain."""
    from tests.hia_ndu_constructor_retained_controls import retained_suite
    return retained_suite(suite, globals())


if __name__ == "__main__":
    unittest.main()
