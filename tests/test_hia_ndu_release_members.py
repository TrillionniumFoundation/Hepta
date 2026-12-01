"""Publication-name repair preserves the entire current NDU construction."""
from hashlib import sha256
import ast
from pathlib import Path
import re
import struct
import unittest

from tools import hia_ndu_release_members as members
from tools.generate_hia_ndu_evaluator_recipe import current_recipe
from tools.hia_ndu_evaluator_release import CONTRACT as LEAF_CONTRACT
from tools.hia_ndu_rank_release import CONTRACT as RANK_CONTRACT, checked_contract

ROOT = Path(__file__).resolve().parents[1]
OLD_DAG_SHA256 = "023eb5138a07ffcfd712d150649b1f9a560a04f47d53ea38eb2e7221b5a0e0ad"
OLD_INSTALLED_RUNNER_SHA256 = "a94f2749fc64aaf8971309af60f587973d99a5e6da46988a93cdaf9281b496ee"


def declared(path, symbol):
    tree = ast.parse((ROOT / path).read_bytes())
    matches = [node.value for node in tree.body if isinstance(node, ast.Assign)
               and any(isinstance(target, ast.Name) and target.id == symbol for target in node.targets)]
    if len(matches) != 1:
        raise AssertionError(symbol)
    return ast.literal_eval(matches[0])


class NduReleaseMemberNameTests(unittest.TestCase):
    def test_eight_public_members_have_exact_internal_resource_bijection(self):
        expected = members.expected_members((ROOT / LEAF_CONTRACT).read_bytes(),
                                            (ROOT / RANK_CONTRACT).read_bytes())
        self.assertEqual(len(expected), 8)
        internal = {row["resource"] for row in expected.values()}
        consumers = set(declared("hepta/hia_ndu_rank_native.py", "NAMES").values())
        consumers.add(declared("hepta/hia_ndu_rank_native.py", "CONTRACT_RESOURCE"))
        consumers.add(declared("hepta/hia_ndu_evaluator_native.py", "BINARY_RESOURCE"))
        consumers.add(declared("hepta/hia_ndu_evaluator_native.py", "RECEIPT_RESOURCE"))
        self.assertEqual(internal, consumers)
        for public, row in expected.items():
            self.assertRegex(public, r"^[A-Za-z0-9][A-Za-z0-9._-]{0,126}$")
            self.assertEqual(members.public_name(row["resource"]), public)
            self.assertEqual(members.resource_name(public), row["resource"])
            self.assertEqual(row["mode"], 0o500 if row["role"] in
                             ("evaluator", "normalizer", "proof") else 0o400)

    def test_whole_dag_inverse_changes_only_eight_publication_names(self):
        recipe = current_recipe()
        self.assertEqual(len(recipe.published), 8)
        self.assertEqual(set(recipe.published), {row[1] for row in members.MEMBERS})
        self.assertEqual(recipe.binary(),
                         (ROOT / "examples/hia_bootstrap/release_stage_ndu_evaluator.hiastd").read_bytes())
        inverse = bytearray(struct.pack("<8s2Q", b"HIASTD01", len(recipe.nodes), len(recipe.published)))
        changes = []
        for operation, identity, args, payload in recipe.nodes:
            if operation == 7:
                public = payload.decode("ascii")
                payload = members.resource_name(public).encode("ascii")
                changes.append(public)
            inverse += struct.pack("<4Q", operation, identity, len(args), len(payload))
            inverse += struct.pack("<" + "Q" * len(args), *args) + payload
        self.assertEqual(len(changes), 8)
        self.assertEqual(len(inverse), 101685)
        self.assertEqual(sha256(inverse).hexdigest(), OLD_DAG_SHA256)

    def test_two_complete_contracts_remain_fixed(self):
        leaf, rank = (ROOT / LEAF_CONTRACT).read_bytes(), (ROOT / RANK_CONTRACT).read_bytes()
        self.assertEqual(sha256(leaf).hexdigest(), members.LEAF_CONTRACT_SHA256)
        self.assertEqual(sha256(rank).hexdigest(), members.RANK_CONTRACT_SHA256)
        self.assertEqual(set(checked_contract(rank)["products"]),
                         {"engine", "context", "normalizer", "proof", "threshold"})
        for first, second in ((leaf + b"\n", rank), (leaf, rank + b"\n"),
                              (bytearray(leaf), rank), (leaf, bytearray(rank))):
            with self.assertRaises(ValueError):
                members.expected_members(first, second)

    def test_unknown_names_have_no_implicit_alias(self):
        for name in ("", "../hia-ndu-evaluator.elf", "_hia_unknown", "hia-ndu-unknown",
                     "HIA-NDU-EVALUATOR.ELF", None):
            with self.assertRaises(ValueError):
                members.public_name(name)
            with self.assertRaises(ValueError):
                members.resource_name(name)
        for _, public, internal, _ in members.MEMBERS:
            with self.assertRaises(ValueError):
                members.public_name(public)
            with self.assertRaises(ValueError):
                members.resource_name(internal)

    def test_installed_behaviour_program_is_whole_unchanged(self):
        runner = declared("tools/qualify_hia_ndu_rank_installed.py", "RUNNER")
        self.assertEqual(sha256(runner.encode()).hexdigest(), OLD_INSTALLED_RUNNER_SHA256)
        self.assertIn("timeout=180", (ROOT / "tools/qualify_hia_ndu_rank_installed.py").read_text())

    def test_catalog_preserves_all_eight_publications(self):
        from tools.hia_native_release_dependencies import TABLE, read_source_table
        catalog = read_source_table((ROOT / TABLE).read_bytes())
        names = catalog["publications"]
        for _, public, internal, _ in members.MEMBERS:
            self.assertEqual(names.count(public), 1)
            self.assertNotIn(internal, names)


if __name__ == "__main__":
    unittest.main()
