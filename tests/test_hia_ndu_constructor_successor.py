"""Current constructor closure is separate from retained historical controls."""
import ast
from hashlib import sha256
import json
from pathlib import Path
import struct
import unittest

from tools import hia_ndu_constructor_successor as successor

ROOT = Path(__file__).resolve().parents[1]


class NduConstructorSuccessorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.read = staticmethod(lambda name: (ROOT / name).read_bytes())
        cls.previous, cls.selected = successor.predecessors(cls.read)
        cls.current_raw = cls.read(successor.RANK)
        cls.current = json.loads(cls.current_raw)
        cls.old = json.loads(cls.previous[successor.RANK])

    def test_current_complete_contract_retains_all_independent_domains(self):
        self.assertEqual(successor.pin(self.current_raw), successor.CURRENT_RANK)
        self.assertEqual(successor.pin(self.previous[successor.RANK]), successor.PREVIOUS_RANK)
        self.assertEqual(self.current["source_files"], self.old["source_files"])
        self.assertEqual(self.current["rank_roles"], self.old["rank_roles"])
        self.assertEqual(self.current["native_protocols"], self.old["native_protocols"])
        self.assertEqual(self.current["source_kit_transport"], self.old["source_kit_transport"])
        self.assertEqual({role for role in self.current["products"]
                          if self.current["products"][role] != self.old["products"][role]},
                         {"context", "normalizer", "proof"})

    def test_all_current_sources_are_actual_complete_bytes(self):
        self.assertEqual(len(self.current["source_files"]), 89)
        self.assertEqual(len(self.current["rank_roles"]), 21)
        for name, digest in self.current["source_files"].items():
            self.assertEqual(sha256(self.read(name)).hexdigest(), digest, name)
        self.assertEqual(len(self.previous), 7)
        for name, row in self.selected["source_relations"].items():
            self.assertEqual(successor.pin(self.read(name)), row["after"])
            self.assertEqual(successor.predecessor(self.read(name), row), self.previous[name])

    def test_full_graph_regenerates_with_only_eight_typed_identity_changes(self):
        from tools.generate_hia_ndu_evaluator_recipe import current_recipe
        from tools.hia_native_toolchain_binding import parse_graph
        actual = self.read(successor.GRAPH)
        recipe = current_recipe()
        self.assertEqual(recipe.binary(), actual)
        self.assertEqual((len(recipe.nodes), len(recipe.published)), (1211, 8))
        previous = successor.retained_graph(actual, "ndu_evaluator", profile=self.selected)
        self.assertEqual(previous, self.previous[successor.GRAPH])
        self.assertEqual(successor.bind_graph(previous, "ndu_evaluator", profile=self.selected), actual)
        _, old = parse_graph(previous)
        differences = [i for i, (a, b) in enumerate(zip(old, recipe.nodes, strict=True)) if a != b]
        self.assertEqual(differences, [108, 688, 689, 690, 1201, 1203, 1205, 1209])
        self.assertEqual(recipe.nodes[524], (11, 401, (), b"hia-nominal-constructor"))
        self.assertEqual(recipe.nodes[689], (9, 0, (401,), bytes.fromhex(self.current["products"]["normalizer"]["sha256"])))
        self.assertEqual(recipe.nodes[1204], (7, 0, (401, 881), b"hia-ndu-normalizer.elf"))

    def test_composed_full_graph_reaches_all_older_retained_relations(self):
        from tools.generate_hia_ndu_evaluator_recipe import current_recipe
        from tests.test_hia_ndu_release_members import compiler_predecessor, PREDECESSOR_DAG_SHA256
        recipe = current_recipe()
        current = recipe.binary()
        old = compiler_predecessor(recipe)
        self.assertEqual(sha256(old.binary()).hexdigest(), PREDECESSOR_DAG_SHA256)
        self.assertEqual((len(old.nodes), len(old.published)), (1211, 8))
        self.assertEqual(recipe.binary(), current)

    def test_all_current_consumers_and_full_package_inventory_agree(self):
        from hepta import hia_ndu_rank_native as installed
        from tools import hia_ndu_package as package
        from tools import hia_ndu_release_members as members
        from tools import generate_hia_ndu_package_members as author
        from hepta.hia_agent_assembly import render_assembly
        self.assertEqual(author.CURRENT_PROFILE, "constructor-identity-v98")
        self.assertEqual(package.CONTRACTS, author.contracts(author.CURRENT_PROFILE))
        self.assertEqual(installed.CONTRACT_SHA256, successor.CURRENT_RANK["sha256"])
        self.assertEqual(members.RANK_CONTRACT_SHA256, successor.CURRENT_RANK["sha256"])
        self.assertEqual(author.contracts("strict-response-v97")[1][1], successor.PREVIOUS_RANK["sha256"])
        self.assertEqual(set(author.RANK_PROFILE_PINS), {
            "borrowed-u32-v95", "borrowed-u64-v96", "strict-response-v97", "constructor-identity-v98"})
        rows = author.inventory(ROOT)
        self.assertEqual((len(rows), len({row["name"] for row in rows}), sum(bool(row["destination"]) for row in rows)), (99, 99, 8))
        self.assertEqual(render_assembly(author.document(ROOT)).encode("ascii"), self.read(successor.PACKAGE_POLICY))

    def test_current_inventory_advances_one_contract_and_retains_old_chain(self):
        from tests import hia_installed_resource_history as history
        value = history.current_records(ROOT)
        domain = value["inventory"]
        self.assertEqual((len(domain["ndu_fixed_sources"]), len(domain["ndu_native_members"])), (91, 8))
        self.assertEqual(domain["ndu_contracts"][1], {"path": successor.RANK, "sha256": successor.CURRENT_RANK["sha256"]})
        self.assertEqual(domain["ndu_fixed_sources"][successor.RANK], successor.CURRENT_RANK["sha256"])
        self.assertEqual(value["ndu_strict_binding_successor"]["current_contract"], successor.PREVIOUS_RANK)
        self.assertIn("ndu_borrowed_u64_successor", value)
        self.assertIn("ndu_compiler_successor", value)
        self.assertEqual(value["ndu_constructor_successor"]["changed_sources"], [])
        self.assertEqual(value["ndu_constructor_successor"]["changed_roles"], [])
        self.assertIs(value["ndu_constructor_successor"]["whole_native_delivery_qualified"], False)

    def test_two_complete_actual_native_constructions_bind_all_products(self):
        from tools import hia_ndu_release_members as members
        report = json.loads(self.read(successor.CONSTRUCTION))
        expected = members.expected_members(self.read(members.LEAF_CONTRACT), self.current_raw)
        identities = {name: {k: row[k] for k in ("bytes", "sha256")} for name, row in expected.items()}
        self.assertEqual(report["products"], [identities, identities])
        self.assertEqual(report["discovered_roles"], self.current["rank_roles"])
        self.assertEqual(report["independent_normalizer_constructions"], 2)
        self.assertEqual(report["independent_constructions"], 2)
        self.assertEqual(report["native_calls"], 165)
        self.assertTrue(report["original_stage_ndu_rank_assertions_retained"])
        for key in ("historical_qualification_reused", "whole_cold_qualified", "whole_release_qualified",
                    "native_dag_qualified", "wheel_qualified", "worker_qualified"):
            self.assertIs(report[key], False)

    def test_actual_context_records_bind_normalizer_proof_and_threshold(self):
        row = self.selected["context_records"]
        actual = self.read(row["path"])
        expected = b"".join(struct.pack("<8sQQ32sQ", b"HIANKI01", kind,
            self.current["products"][role]["bytes"], bytes.fromhex(self.current["products"][role]["sha256"]), 0)
            for kind, role in ((0, "normalizer"), (1, "proof"), (3, "threshold")))
        self.assertEqual(actual, expected)
        self.assertEqual(len(actual), 192)
        self.assertEqual(successor.pin(actual), self.current["context_construction"]["immutable_records"])
        self.assertNotEqual(successor.pin(actual), self.old["context_construction"]["immutable_records"])

    def test_original_complete_control_classes_and_denominators_are_retained(self):
        from tools.author_hia_ndu_constructor_successor import classes
        total = 0
        for name, row in self.selected["retained_test_modules"].items():
            actual = self.read(name)
            original = successor.predecessor(actual, row["source_relation"])
            self.assertEqual(classes(original), classes(actual))
            self.assertEqual({key: successor.pin(raw) for key, raw in classes(actual).items()}, row["complete_classes"])
            ids = [node.name + "." + method.name for node in ast.parse(actual).body if isinstance(node, ast.ClassDef)
                   for method in node.body if isinstance(method, ast.FunctionDef) and method.name.startswith("test_")]
            self.assertEqual(ids, row["original_ids"])
            self.assertEqual(len(ids), row["test_count"])
            total += len(ids)
        self.assertEqual(total, 33)
        from tests import hia_ndu_package_historical_controls as package_data
        domain = self.selected["historical_package_data"]
        self.assertEqual((domain["commit"], domain["tree"]), (package_data.COMMIT, package_data.TREE))
        self.assertEqual((domain["complete_file_count"], domain["complete_file_bytes"]), (9524, 607836622))
        self.assertEqual(set(domain["original_methods"]), set(package_data.TARGETS))
        for target, expected in package_data.TARGETS.items():
            name = target.rsplit(".", 2)[0].replace(".", "/") + ".py"
            raw = package_data.method(self.read(name), target)
            self.assertEqual(package_data.pin(raw), expected)
            self.assertEqual(successor.pin(raw), domain["original_methods"][target])

    def test_complete_old_or_mixed_inputs_cannot_be_admitted_as_current(self):
        for name, old in self.previous.items():
            with self.subTest(name=name), self.assertRaises(ValueError):
                successor.predecessors(lambda path: old if path == name else self.read(path))
        with self.assertRaises(ValueError):
            successor.predecessors(lambda name: self.previous.get(name, self.read(name)))

    def test_author_reproduces_complete_profile_and_current_data(self):
        from tools.author_hia_ndu_constructor_successor import render_profile
        self.assertEqual(render_profile(ROOT), self.read(successor.PROFILE))
        self.assertEqual(successor.pin(self.read(successor.PROFILE)), successor.PROFILE_PIN)


if __name__ == "__main__":
    unittest.main()
