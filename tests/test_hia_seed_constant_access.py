"""Pinned parent, original admission and current HIA author boundaries."""
import ast
import copy
from hashlib import sha256
from pathlib import Path
import unittest

from hepta.hia_agent_assembly import render_assembly
from tools import generate_hia_seed_cold_endian_shift_backend as endian
from tools import generate_hia_seed_cold_bulk_word_backend as bulk
from tools.generate_hia_worker_config_json import document
from tools.hia_seed_constant_access import PARENTS, constant_access_program
from tools.hia_seed_constant_access_controls import cases

ROOT = Path(__file__).resolve().parents[1]
PROFILES = (("endian-shift", endian, "instruction", "seed_cold_endian_shift_backend"),
            ("bulk-word", bulk, "instruction_cached", "seed_cold_bulk_word_backend"))
ADDED = {"fixed_access_index", "resource_fixed_access"}


class ConstantAccessSourceTests(unittest.TestCase):
    def test_only_resource_dispatch_and_disjoint_entry_mirror_change(self):
        for profile, author, instruction, module in PROFILES:
            with self.subTest(profile=profile):
                parent = author.original_program()
                self.assertEqual(sha256(parent.encode()).hexdigest(), PARENTS[profile])
                old = ast.parse(parent); current = ast.parse(author.constant_program())
                before = {node.name: node for node in old.body}
                after = {node.name: node for node in current.body}
                self.assertEqual(set(after) - set(before), ADDED)
                changed = {instruction, "mark_shift_entries"}
                for name in before.keys() - changed:
                    self.assertEqual(ast.dump(before[name]), ast.dump(after[name]), name)
                restored = copy.deepcopy(current)
                restored.body = [before[node.name] if node.name in changed else node
                                 for node in restored.body if node.name not in ADDED]
                self.assertEqual(ast.dump(restored), ast.dump(old))
                mark = after["mark_shift_entries"]
                writes = [n for n in ast.walk(mark) if isinstance(n, ast.Call)
                          and isinstance(n.func, ast.Name) and n.func.id == "put"]
                self.assertEqual(len(writes), 10)
                self.assertEqual(sum(isinstance(n.args[1], ast.BinOp)
                                     and isinstance(n.args[1].left, ast.Constant)
                                     and n.args[1].left.value == 700000 for n in writes), 5)
                self.assertGreaterEqual(700000, 147456 + 32768 * 16)
                self.assertLessEqual(700000 + 16384 * 8, 1048576)
                raw = render_assembly(document(author.program(), module)).encode()
                self.assertEqual(raw, (ROOT / "examples/hia_bootstrap" / (module + ".hepta")).read_bytes())

    def test_changed_parent_reapplication_and_wrong_profile_are_refused(self):
        for profile, author, instruction, module in PROFILES:
            parent = author.original_program()
            for changed in (parent + "\n", parent.replace("registers > 2048", "registers > 4096"),
                            parent.replace("length(w) < 1048576", "length(w) < 831072"), author.program()):
                with self.subTest(profile=profile, digest=sha256(changed.encode()).hexdigest()):
                    self.assertNotEqual(changed, parent)
                    with self.assertRaises(ValueError):
                        constant_access_program(changed, profile=profile)
            other = "bulk-word" if profile == "endian-shift" else "endian-shift"
            with self.assertRaises(ValueError):
                constant_access_program(parent, profile=other)
            with self.assertRaises(ValueError):
                constant_access_program(parent, profile="unknown")

    def test_independent_wire_controls_cover_control_entries_and_fallbacks(self):
        for profile, count in (("endian-shift", 26), ("bulk-word", 23)):
            rows = cases(profile)
            self.assertEqual(len(rows), count)
            names = {row["name"] for row in rows}
            self.assertEqual(len(names), count)
            for kind in ("forward", "backward", "function"):
                for target in ("cast", "resource"):
                    self.assertIn(kind + "-" + target + "-entry", names)
            self.assertIn("conditional-entry-0", names)
            self.assertIn("conditional-entry-1", names)
            self.assertTrue(any(row["index"] == (1 << 64) - 1 for row in rows))
            self.assertTrue(all(row["wire"].startswith(b"HIAERW02") for row in rows))


if __name__ == "__main__":
    unittest.main()
