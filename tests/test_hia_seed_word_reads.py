"""Exact pure-read helper bounds and complete retained source bodies."""
import ast
import copy
from hashlib import sha256
from pathlib import Path
import unittest

from hepta.hia_agent_assembly import render_assembly
from tools import generate_hia_seed_cold_endian_shift_backend as endian
from tools import generate_hia_seed_cold_bulk_word_backend as bulk
from tools.generate_hia_worker_config_json import document
from tools.hia_seed_word_reads import PARENTS, guarded_word_read_program


ROOT = Path(__file__).resolve().parents[1]
PROFILES = (("endian-shift", endian, "seed_cold_endian_shift_backend"),
            ("bulk-word", bulk, "seed_cold_bulk_word_backend"))


class GuardedWordReadSourceTests(unittest.TestCase):
    def test_only_two_pure_reads_gain_a_guard_and_original_bodies_remain(self):
        for profile, author, module in PROFILES:
            with self.subTest(profile=profile):
                parent = author.constant_program()
                self.assertEqual(sha256(parent.encode()).hexdigest(), PARENTS[profile])
                # This retained test isolates the pure word-read phase. The
                # complete production author is separately checked below.
                word_phase = endian.word_program() if profile == "endian-shift" else author.program()
                old = ast.parse(parent); current = ast.parse(word_phase)
                before = {node.name: node for node in old.body}
                after = {node.name: node for node in current.body}
                self.assertEqual(set(before), set(after))
                for name in before.keys() - {"word", "get"}:
                    self.assertEqual(ast.dump(before[name]), ast.dump(after[name]), name)
                for name, view in (("word", "s"), ("get", "w")):
                    first, *retained = after[name].body
                    expected = ast.parse(f"if at <= length({view}) and length({view}) - at >= 8:\n"
                                         f"    return word_load({view}, at)\n").body[0]
                    self.assertEqual(ast.dump(first), ast.dump(expected))
                    self.assertEqual([ast.dump(node) for node in retained],
                                     [ast.dump(node) for node in before[name].body])
                inverse = copy.deepcopy(current)
                for node in inverse.body:
                    if node.name in ("word", "get"):
                        node.body.pop(0)
                self.assertEqual(ast.dump(inverse), ast.dump(old))

    def test_changed_parent_reapplication_and_cross_profile_are_refused(self):
        for profile, author, module in PROFILES:
            parent = author.constant_program()
            for changed in (parent + "\n", author.program(),
                            parent.replace("while i < 8", "while i < 7", 1),
                            parent.replace("registers > 2048", "registers > 4096")):
                with self.subTest(profile=profile, digest=sha256(changed.encode()).hexdigest()):
                    self.assertNotEqual(changed, parent)
                    with self.assertRaises(ValueError):
                        guarded_word_read_program(changed, profile=profile)
            for other in ("unknown", "bulk-word" if profile == "endian-shift" else "endian-shift"):
                with self.assertRaises(ValueError):
                    guarded_word_read_program(parent, profile=other)

    def test_checked_in_hia_is_the_current_real_author_output(self):
        for profile, author, module in PROFILES:
            raw = render_assembly(document(author.program(), module)).encode()
            self.assertEqual(raw, (ROOT / "examples/hia_bootstrap" / (module + ".hepta")).read_bytes())


if __name__ == "__main__":
    unittest.main()
