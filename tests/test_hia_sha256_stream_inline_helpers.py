"""Independent VM/component controls; no cold or performance qualification."""
from copy import deepcopy
import ast
from hashlib import sha256
from pathlib import Path
import struct
import unittest

from hepta.hia_agent_assembly import assemble_program, render_assembly
from tests.test_hia_sha256_stream_transition_equivalence import public_witnesses, alias_witnesses, vm_helper
from tools import generate_hia_sha256_stream as original
from tools import hia_sha256_stream_inline_helpers as candidate


class SourceAndVMControls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.before = {name: (candidate.ROOT / name).read_bytes() for name in candidate.PINS}
        cls.old_source = candidate.original_source()
        cls.new_source = candidate.source_program(profile=candidate.PROFILE)
        cls.old_document = original.document()
        cls.new_document = candidate.document(profile=candidate.PROFILE)
        cls.old_program = assemble_program(render_assembly(cls.old_document))
        cls.new_program = assemble_program(render_assembly(cls.new_document))

    @classmethod
    def tearDownClass(cls):
        if any((candidate.ROOT / name).read_bytes() != raw for name, raw in cls.before.items()):
            raise AssertionError("complete original source changed during component controls")

    def test_default_generated_source_and_all_helper_functions_remain_exact(self):
        self.assertEqual(render_assembly(self.old_document).encode(),
                         self.before["examples/hia_bootstrap/sha256_stream.hepta"])
        self.assertEqual(self.old_document["functions"][2:], self.new_document["functions"][2:])
        self.assertEqual(len(self.old_document["functions"]), 5)
        for left, right in zip(self.old_document["functions"], self.new_document["functions"]):
            self.assertEqual({key: value for key, value in left.items() if key != "blocks"},
                             {key: value for key, value in right.items() if key != "blocks"})
        self.assertNotIn("word_store(", self.new_source)

    def test_complete_forward_inverse_and_exact_call_inventory(self):
        self.assertEqual(candidate.inverse(self.new_source, profile=candidate.PROFILE), self.old_source)
        relation = candidate.relationship(profile=candidate.PROFILE)
        self.assertEqual(len(relation["splices"]), 37)
        self.assertEqual(sum(row["kind"] == "get" for row in relation["splices"]), 27)
        self.assertEqual(sum(row["kind"] == "rotate" for row in relation["splices"]), 10)
        self.assertIs(relation["cold_qualification_granted"], False)

    def test_independent_ast_substitution_preserves_every_other_node(self):
        tree = ast.parse(self.old_source)
        helpers = {node.name: node for node in tree.body[2:]}

        class Substitute(ast.NodeTransformer):
            def __init__(self, arguments):
                self.arguments = arguments

            def visit_Name(self, node):
                return deepcopy(self.arguments.get(node.id, node))

        class Expand(ast.NodeTransformer):
            def visit_Call(self, node):
                node = self.generic_visit(node)
                if isinstance(node.func, ast.Name) and node.func.id in {"get", "rotate"}:
                    helper = helpers[node.func.id]
                    assert len(helper.body) == 1 and isinstance(helper.body[0], ast.Return)
                    expression = deepcopy(helper.body[0].value)
                    arguments = dict(zip((arg.arg for arg in helper.args.args), node.args))
                    return Substitute(arguments).visit(expression)
                return node

        tree.body[:2] = [Expand().visit(node) for node in tree.body[:2]]
        self.assertEqual(ast.dump(tree, include_attributes=False),
                         ast.dump(ast.parse(self.new_source), include_attributes=False))

    def test_profile_and_complete_source_cannot_silently_fall_back_or_accept_drift(self):
        for profile in (None, False, "", "default", candidate.PROFILE + "-changed"):
            with self.subTest(profile=profile), self.assertRaises(ValueError):
                candidate.expand(self.old_source, profile=profile)
        for changed in (self.old_source + "\n", self.old_source.replace("length(w) < 1184", "length(w) < 1183"),
                        self.old_source.replace("rotate(x, 7)", "rotate(get(w, 1024), 7)")):
            with self.assertRaises(ValueError):
                candidate.expand(changed, profile=candidate.PROFILE)
        for changed in (self.new_source + "\n", self.new_source.replace("store(w, index + 0", "store(w, index + 1", 1)):
            with self.assertRaises(ValueError):
                candidate.inverse(changed, profile=candidate.PROFILE)

    def test_original_complete_public_transition_witnesses(self):
        rows = public_witnesses(self.old_program, self.new_program)
        self.assertEqual(len(rows), 54)
        self.assertTrue(any(row["name"] == "full-word-maximum-length" for row in rows))
        self.assertTrue(any(row["name"] == "phase-upper-word" for row in rows))

    def test_original_foreign_alias_witnesses(self):
        # These are foreign-pointer stress, not newly admitted affine callers.
        self.assertEqual(len(alias_witnesses(self.old_program, self.new_program)), 6)

    def test_full_u64_helpers_and_original_partial_write_traps(self):
        values = (0, 255, 1 << 32, 1 << 63, (1 << 64) - 1, 0xfedcba9876543210)
        for value in values:
            data = b"prefix" + struct.pack("<Q", value) + b"tail"
            expected = (("returned", (value,)), data)
            for program in (self.old_program, self.new_program):
                self.assertEqual(vm_helper(program, "f3", data, 6), expected)
                before = b"\xa5" * len(data)
                after = before[:6] + struct.pack("<Q", value) + before[14:]
                self.assertEqual(vm_helper(program, "f4", before, 6, value), (("returned", (0,)), after))
        for available in range(8):
            before = b"\xa5" * (3 + available)
            for program in (self.old_program, self.new_program):
                self.assertEqual(vm_helper(program, "f3", before, 3), (("trapped", "bounds"), before))
                self.assertEqual(vm_helper(program, "f4", before, 3, 0xfedcba9876543210),
                    (("trapped", "bounds"), before[:3] + struct.pack("<Q", 0xfedcba9876543210)[:available]))


if __name__ == "__main__":
    unittest.main()
