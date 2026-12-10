"""Compiler and publication-name successors retain the complete NDU DAG."""
from copy import deepcopy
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
CURRENT_DAG_SHA256 = "4721557b573025991db6cbc7b730a1412d1fc2e8c9c6231e6530e9cbff722998"
PREDECESSOR_DAG_SHA256 = "7e357ec3879db90a911685367db44996a1400b5bc0e6b01e1a942571eab9c0c5"
COMPILER_DAG_CHANGES = (
    (108, 9, 0, (75,),
     "d0a4b5d83dd0f6802728adf19cd4b2e2349af72416c894420e612cb1fdd232fd",
     "d8197dbc670c6d316e49025070d0584aab5895c8d063e7467253476d1228ee76"),
    (354, 9, 0, (239,),
     "4280fe2c1b14ee1345e92dd55927b5f4dc2cca35f34da02cca85832151a61359",
     "658c26bc76979999701c7f94d52bf65bf27d94bbb50c70c3a915c69b32b0d48e"),
    (1209, 12, 884, (),
     "d0a4b5d83dd0f6802728adf19cd4b2e2349af72416c894420e612cb1fdd232fd",
     "d8197dbc670c6d316e49025070d0584aab5895c8d063e7467253476d1228ee76"),
)


def compiler_predecessor(recipe):
    """Invert exactly three typed identities, then bind the whole old DAG."""
    from tools.hia_ndu_response_binding_successor import graph_predecessor
    recipe = graph_predecessor(recipe)
    raw = recipe.binary()
    if (len(raw) != 101684 or sha256(raw).hexdigest() != CURRENT_DAG_SHA256
            or len(recipe.nodes) != 1211 or len(recipe.published) != 8):
        raise ValueError("complete current compiler-successor DAG differs")
    result = deepcopy(recipe)
    for index, operation, identity, args, before, after in COMPILER_DAG_CHANGES:
        if result.nodes[index] != (operation, identity, args, bytes.fromhex(after)):
            raise ValueError("typed compiler-successor DAG identity differs")
        result.nodes[index] = operation, identity, args, bytes.fromhex(before)
    old = result.binary()
    if len(old) != 101684 or sha256(old).hexdigest() != PREDECESSOR_DAG_SHA256:
        raise ValueError("complete compiler predecessor DAG differs")
    # The forward relation binds every other node, argument, payload and name.
    forward = deepcopy(result)
    for index, operation, identity, args, before, after in COMPILER_DAG_CHANGES:
        forward.nodes[index] = operation, identity, args, bytes.fromhex(after)
    if forward.binary() != raw or recipe.binary() != raw:
        raise ValueError("complete compiler DAG inverse/forward differs")
    return result


def declared(path, symbol):
    tree = ast.parse((ROOT / path).read_bytes())
    matches = [node.value for node in tree.body if isinstance(node, ast.Assign)
               and any(isinstance(target, ast.Name) and target.id == symbol for target in node.targets)]
    if len(matches) != 1:
        raise AssertionError(symbol)
    return ast.literal_eval(matches[0])


class NduReleaseMemberNameTests(unittest.TestCase):
    def test_complete_dag_is_in_the_normal_author_and_check_chain(self):
        from tools.generate_hia_native_worker_sources import MODULES, AUTHORITY_MODULES
        author = "tools.generate_hia_ndu_evaluator_recipe"
        self.assertEqual(MODULES.count(author), 1)
        for dependent in ("tools.generate_hia_release_extension_catalog",
                          "tools.generate_hia_ndu_package_members", *AUTHORITY_MODULES):
            self.assertLess(MODULES.index(author), MODULES.index(dependent))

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
        # First recover the exact compiler predecessor.  The original complete
        # publication-name inverse and its historical endpoint remain below.
        recipe = compiler_predecessor(recipe)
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

    def test_compiler_dag_relation_refuses_changed_identity_or_unrelated_node(self):
        for index in (0, 108, 354, 1209):
            with self.subTest(node=index):
                recipe = current_recipe()
                operation, identity, args, payload = recipe.nodes[index]
                recipe.nodes[index] = operation, identity, args, payload + b"\0"
                with self.assertRaisesRegex(ValueError, "complete current"):
                    compiler_predecessor(recipe)

    def test_compiler_dag_relation_refuses_a_mixed_predecessor(self):
        recipe = current_recipe()
        index, operation, identity, args, before, _ = COMPILER_DAG_CHANGES[0]
        recipe.nodes[index] = operation, identity, args, bytes.fromhex(before)
        with self.assertRaisesRegex(ValueError, "complete current"):
            compiler_predecessor(recipe)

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
