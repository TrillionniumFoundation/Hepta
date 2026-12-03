"""Full-source inverses and independent fixed-read boundary reasoning."""
import copy
from hashlib import sha256
import json
from pathlib import Path
import tempfile
import unittest

from hepta.hia_agent_assembly import assemble_program
from tools import hia_front_inline_reads as author

ROOT = Path(__file__).resolve().parents[1]
MASK = (1 << 64) - 1


def old_virtual_read(length, index):
    if index <= length and length - index >= 8:
        return ("return", sum(((index + i) & 255) << (8 * i) for i in range(8)))
    value = 0
    for i in range(8):
        at = (index + i) & MASK
        if at >= length:
            return ("bounds",)
        value |= (at & 255) << (8 * i)
    return ("return", value)


def direct_virtual_read(length, index):
    if index > length or length - index < 8:
        return ("bounds",)
    return ("return", sum(((index + i) & 255) << (8 * i) for i in range(8)))


class FrontendInlineReadSourceTests(unittest.TestCase):
    def test_full_parent_inverses_generated_sources_and_all_876_calls(self):
        count = 0
        for role, spec in author.PARENTS.items():
            with self.subTest(role=role):
                parent = author.parent_document(role)
                candidate = author.compose(role)
                self.assertEqual(author.restore(candidate, role), parent)
                self.assertEqual(len(candidate["functions"]), spec["functions"])
                self.assertEqual(candidate["module"], parent["module"])
                for name in spec["targets"]:
                    before = next(fn for fn in parent["functions"] if fn["name"] == name)
                    after = next(fn for fn in candidate["functions"] if fn["name"] == name)
                    self.assertEqual(before, after)
                raw = (ROOT / "examples/hia_bootstrap" / (author.selected_role(role) + ".hepta")).read_bytes()
                self.assertEqual(json.loads(assemble_program(raw).canonical_bytes), candidate)
                _, edits = author.inline_calls(parent)
                self.assertEqual(len(edits), spec["calls"])
                self.assertTrue(all(e["original"]["op"] == "call" for e in edits))
                self.assertTrue(all([x["op"] for x in e["replacement"]]
                                    == ["int.cast", "buffer.load.u64.le"] for e in edits))
                count += len(edits)
        self.assertEqual(count, 876)

    def test_changed_surroundings_helper_and_output_order_fail_complete_inverse(self):
        role = "seed_front_bulk/core_cli/assembly_pretty"
        parent = author.parent_document(role)
        candidate, edits = author.inline_calls(parent)
        mutations = []
        changed = copy.deepcopy(candidate); changed["module"] += "_changed"; mutations.append(changed)
        changed = copy.deepcopy(candidate); changed["functions"].reverse(); mutations.append(changed)
        changed = copy.deepcopy(candidate); changed["functions"][-1]["effects"].append("external"); mutations.append(changed)
        for index, value in ((0, "checked"), (1, "buffer.load.u64.be")):
            changed = copy.deepcopy(candidate); e = edits[0]
            op = changed["functions"][e["function_index"]]["blocks"][e["block_index"]]["ops"][e["current_op_index"] + index]
            if index == 0:
                op["attrs"]["mode"] = value
            else:
                op["op"] = value
            mutations.append(changed)
        for changed in mutations:
            with self.assertRaises(ValueError):
                author.inverse_calls(changed, parent)

    def test_returning_and_trapping_domains_across_uint64_wrap_boundaries(self):
        values = tuple(range(41)) + tuple(MASK - i for i in range(17))
        checked = 0
        for length in values:
            for index in values:
                self.assertEqual(old_virtual_read(length, index), direct_virtual_read(length, index),
                                 (length, index))
                checked += 1
        self.assertEqual(checked, 3364)
        self.assertEqual(old_virtual_read(MASK, MASK - 7), ("bounds",))
        self.assertEqual(direct_virtual_read(7, 0), ("bounds",))
        self.assertEqual(direct_virtual_read(8, 0)[0], "return")

    def test_full_parent_byte_mutations_and_author_mutations_fail(self):
        role = "seed_front_bulk/core_cli/assembly_pretty"
        path = "examples/hia_bootstrap/" + role + ".hepta"
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for name in (*author.AUTHOR_PINS, path):
                target = root / name; target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes((ROOT / name).read_bytes())
            self.assertEqual(author.parent_document(role, root=root), author.parent_document(role))
            target = root / path; original = target.read_bytes(); target.write_bytes(original + b"\n")
            with self.assertRaises(ValueError):
                author.parent_document(role, root=root)
            target.write_bytes(original)
            name = next(iter(author.AUTHOR_PINS)); target = root / name
            target.write_bytes(target.read_bytes() + b"\n")
            with self.assertRaises(ValueError):
                author.parent_document(role, root=root)

    def test_unknown_profile_and_colliding_temporary_are_rejected(self):
        with self.assertRaises(ValueError):
            author.parent_document("seed_front_bulk/unknown")
        parent = author.parent_document("seed_front_bulk/core_cli/assembly_pretty")
        _, edits = author.inline_calls(parent)
        changed = copy.deepcopy(parent)
        fn = changed["functions"][edits[0]["function_index"]]
        fn["entry"] = "frontend_inline_read_offset_0"
        with self.assertRaises(ValueError):
            author.inline_calls(changed)

    def test_manifest_has_eight_new_modules_and_two_exact_original_selections(self):
        path = ROOT / "examples/hia_bootstrap/seed_front_inline_reads/source_map.json"
        report = json.loads(path.read_bytes())
        self.assertFalse(report["whole_cold_qualified"])
        self.assertEqual(len(report["modules"]), 10)
        self.assertEqual(sum(row["selected"] != row["original"] for row in report["modules"]), 8)
        for row in report["modules"]:
            parent = (ROOT / "examples/hia_bootstrap" / (row["original"] + ".hepta")).read_bytes()
            current = (ROOT / "examples/hia_bootstrap" / (row["selected"] + ".hepta")).read_bytes()
            self.assertEqual(author.pin(parent), row["parent"])
            self.assertEqual(author.pin(current), row["candidate"])
            self.assertEqual(author.selected_role(row["original"]), row["selected"])


if __name__ == "__main__":
    unittest.main()
