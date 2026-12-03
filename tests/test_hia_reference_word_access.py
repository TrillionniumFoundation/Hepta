"""Complete source inverses and independent finite reference-access semantics."""
import ast
import copy
from pathlib import Path
import tempfile
import unittest

from hepta.hia_agent_assembly import render_assembly
from tools.hia_reference_word_access import (
    ORIGINALS, PROFILES, TARGETS, compose, helper_source, parent_document,
    rendered, restore,
)
from tools.hia_reference_word_controls import Case, MASK, Observer, cases, oracle

ROOT = Path(__file__).resolve().parents[1]


class ReferenceWordAccessTests(unittest.TestCase):
    def test_complete_original_profiles_inverse_and_physical_author_products(self):
        for profile, spec in PROFILES.items():
            parent = parent_document(profile)
            current = compose(profile)
            self.assertEqual(restore(current, profile), parent)
            self.assertEqual((ROOT / spec["output"]).read_bytes(), rendered(profile))
            self.assertEqual(render_assembly(restore(current, profile)),
                             render_assembly(parent))
            unchanged = copy.deepcopy(current)
            unchanged["module"] = parent["module"]
            for index, fn in enumerate(unchanged["functions"]):
                if fn["name"] in TARGETS.values():
                    unchanged["functions"][index] = parent["functions"][index]
            self.assertEqual(unchanged, parent)
            self.assertEqual(len(current["functions"]), 86)

    def test_every_original_fallback_statement_is_exactly_preserved(self):
        for name, source in ORIGINALS.items():
            old = ast.parse(source).body[0]
            new = ast.parse(helper_source(name)).body[0]
            self.assertIsInstance(new.body[0], ast.If)
            self.assertEqual(ast.dump(ast.Module(body=new.body[1:], type_ignores=[])),
                             ast.dump(ast.Module(body=old.body, type_ignores=[])))

    def test_inverse_rejects_target_retained_and_metadata_mutations(self):
        for profile in PROFILES:
            current = compose(profile)
            changed = copy.deepcopy(current)
            changed["module"] += "_tampered"
            with self.assertRaisesRegex(ValueError, "complete current"):
                restore(changed, profile)
            changed = copy.deepcopy(current)
            changed["functions"][0]["params"][0]["type"] = "mutbuf"
            with self.assertRaisesRegex(ValueError, "complete current"):
                restore(changed, profile)
            changed = copy.deepcopy(current)
            fn = next(f for f in changed["functions"] if f["name"] == TARGETS["uint"])
            op = next(op for block in fn["blocks"] for op in block["ops"]
                      if op["op"] == "buffer.load.u64.le")
            op["op"] = "buffer.load.u64.be"
            with self.assertRaisesRegex(ValueError, "complete current"):
                restore(changed, profile)
            changed = copy.deepcopy(current)
            changed["functions"].reverse()
            with self.assertRaisesRegex(ValueError, "complete current"):
                restore(changed, profile)

    def test_changed_complete_parent_bytes_refuse(self):
        for profile, spec in PROFILES.items():
            with tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                path = root / spec["parent"]
                path.parent.mkdir(parents=True)
                path.write_bytes((ROOT / spec["parent"]).read_bytes() + b"\n")
                with self.assertRaisesRegex(ValueError, "complete fixed reference"):
                    parent_document(profile, root=root)

    def test_finite_exact_byte_oracle_and_partial_write_traps(self):
        original = {name: Observer(name) for name in ORIGINALS}
        current = {name: Observer(name, current=True) for name in ORIGINALS}
        counts = {"return": 0, "trap": 0, "word": 0}
        for case in cases():
            expected = oracle(case)
            before = original[case.name].observe(case)
            after = current[case.name].observe(case)
            self.assertEqual(before, expected, case.identity())
            self.assertEqual(after, expected, case.identity())
            should_word = int((case.name == "get" or case.size == 8)
                              and case.at <= len(case.data)
                              and len(case.data) - case.at >= 8)
            self.assertEqual(current[case.name].word_calls, should_word, case.identity())
            counts[expected[0]] += 1
            counts["word"] += should_word
        self.assertGreater(counts["return"], 0)
        self.assertGreater(counts["trap"], 0)
        self.assertGreater(counts["word"], 0)

    def test_guard_and_byte_order_mutants_have_independent_witnesses(self):
        partial = Case("write", bytes(range(16)), 13, 8, MASK)
        expected = oracle(partial)
        self.assertEqual(expected, ("trap", 16, bytes(range(13)) + b"\xff" * 3))
        self.assertNotEqual(Observer("write", current=True, unsafe_extent=True).observe(partial),
                            expected)
        ordered = Case("get", bytes(range(1, 9)), 0, 8, 0)
        self.assertEqual(oracle(ordered)[1], 0x0807060504030201)
        self.assertNotEqual(Observer("get", current=True, big_endian=True).observe(ordered),
                            oracle(ordered))


if __name__ == "__main__":
    unittest.main()
