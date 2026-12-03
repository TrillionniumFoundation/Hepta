"""Authorship boundary controls for the separate cached-edge candidate."""
import ast
import copy
from hashlib import sha256
from pathlib import Path
import unittest

from tools.generate_hia_seed_cold_bulk_word_backend import (
    word_read_program, program, document, render_assembly,
)
from tools.hia_seed_edge_registers import PARENT_SHA256, edge_register_program

ROOT = Path(__file__).resolve().parents[1]


class CachedEdgeRegisterSourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.parent = word_read_program()
        cls.candidate = program()
        cls.parent_functions = {n.name: n for n in ast.parse(cls.parent).body}
        cls.functions = {n.name: n for n in ast.parse(cls.candidate).body}

    def test_exact_parent_and_complete_original_fallback(self):
        self.assertEqual(sha256(self.parent.encode()).hexdigest(), PARENT_SHA256)
        self.assertEqual(set(self.functions) - set(self.parent_functions),
                         {"edge_register_number", "edge_cached_registers"})
        for name, node in self.parent_functions.items():
            if name != "instruction_cached":
                self.assertEqual(ast.dump(node), ast.dump(self.functions[name]), name)

    def test_only_three_cached_branch_edges_select_new_helper(self):
        changed = copy.deepcopy(self.functions["instruction_cached"])
        sites = [n for n in ast.walk(changed)
                 if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)
                 and n.func.id == "edge_cached_registers"]
        self.assertEqual(len(sites), 3)
        for call in sites:
            call.func.id = "edge"
        self.assertEqual(ast.dump(changed),
                         ast.dump(self.parent_functions["instruction_cached"]))
        for name, node in self.functions.items():
            if name == "instruction_cached":
                continue
            self.assertFalse(any(isinstance(n, ast.Call) and isinstance(n.func, ast.Name)
                                 and n.func.id == "edge_cached_registers"
                                 for n in ast.walk(node)), name)

    def test_parent_changes_refuse_before_generation(self):
        for changed in (self.parent + "\n", self.parent.replace("return 0", "return 1", 1),
                        self.parent.replace("def edge(", "def another_edge(", 1)):
            self.assertNotEqual(changed, self.parent)
            with self.assertRaisesRegex(ValueError, "parent source differs"):
                edge_register_program(changed)

    def test_generated_source_matches_and_original_capacity_is_not_raised(self):
        doc = document(self.candidate, "seed_cold_bulk_word_backend")
        encoded = render_assembly(doc).encode()
        self.assertEqual(encoded, (ROOT / "examples/hia_bootstrap/seed_cold_bulk_word_backend.hepta").read_bytes())
        self.assertEqual(sha256(encoded).hexdigest(),
                         "de386674e4eb837aba686bc67547e782621df6c6924d87f3f6a8df2d3bb73e48")
        functions = doc["functions"]
        counts = (len(functions), sum(len(f["blocks"]) for f in functions),
                  sum(len(b["ops"]) for f in functions for b in f["blocks"]))
        self.assertEqual(counts, (59, 652, 2952))
        self.assertTrue(all(count <= limit for count, limit in zip(counts, (128, 1536, 8192))))


if __name__ == "__main__":
    unittest.main()

