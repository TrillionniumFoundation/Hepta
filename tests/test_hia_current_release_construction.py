"""Regression controls for the explicit current native-construction source pair."""
from __future__ import annotations

from collections import Counter
import copy
import hashlib
import importlib
from pathlib import Path
import shutil
import struct
import tempfile
import unittest

from tools import hia_current_release_construction as profile
from tools.hia_native_release_dependencies import read_recipe, registered_dags

ROOT = Path(__file__).resolve().parents[1]
AUTHORS = (
    "generate_hia_value_native_release",
    "generate_hia_program_llvm_engine_native_release",
    "generate_hia_program_llvm_budget_native_release",
    "generate_hia_program_llvm_public_native_release",
    "generate_hia_proof_native_release",
)


def wire_nodes(raw):
    """Independent wire walk used to compare effects and mutation extents."""
    magic, count, publications = struct.unpack_from("<8s2Q", raw)
    if magic != b"HIASTD01":
        raise ValueError("wrong fixture wire")
    at, result = 24, []
    for _ in range(count):
        start = at
        op, handle, argc, size = struct.unpack_from("<4Q", raw, at)
        at += 32
        args = struct.unpack_from("<" + "Q" * argc, raw, at)
        at += 8 * argc
        payload_at = at
        payload = raw[at:at + size]
        at += size
        result.append((op, handle, args, payload, start, payload_at, at))
    if at != len(raw):
        raise ValueError("wrong fixture extent")
    return publications, result


def record(pair):
    return {"bytes": pair[0], "sha256": pair[1]}


class CurrentConstructionProfileTests(unittest.TestCase):
    def old_and_current(self, path):
        current = (ROOT / path).read_bytes()
        old = profile.transform_construction_recipe(
            current, recipe_path=path, reverse=True)
        return old, current

    def fixture(self, root):
        paths = set(profile.RECIPE_PROFILES) | set(profile.FROZEN_RECEIPTS)
        paths.add(profile.SELFHOST_SOURCE)
        for path in paths:
            target = root / path
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / path, target)

    def test_all_sixteen_complete_old_current_pairs_are_reversible(self):
        self.assertEqual(len(profile.RECIPE_PROFILES), 16)
        registered = {
            "examples/hia_bootstrap/release_stage_" + name + ".hiastd"
            for name in registered_dags(ROOT)
        }
        self.assertEqual(len(registered), 29)
        registered.update({
            'examples/hia_bootstrap/release_stage_future.hiastd',
            'examples/hia_bootstrap/release_stage_generation_lease.hiastd',
        })
        self.assertEqual(len(registered), 31)
        self.assertLessEqual(set(profile.RECIPE_PROFILES), registered)
        for path, entry in profile.RECIPE_PROFILES.items():
            with self.subTest(path=path):
                old, current = self.old_and_current(path)
                self.assertEqual((len(old), hashlib.sha256(old).hexdigest()), entry["old"])
                self.assertEqual((len(current), hashlib.sha256(current).hexdigest()), entry["current"])
                self.assertEqual(profile.transform_construction_recipe(old, recipe_path=path), current)
                self.assertEqual(profile.transform_construction_recipe(current, recipe_path=path), current)
                self.assertEqual(profile.transform_construction_recipe(old, recipe_path=path, reverse=True), old)
                previous, now = read_recipe(old), read_recipe(current)
                for key in ("nodes", "publications", "sources", "bytes"):
                    self.assertEqual(previous[key], now[key])

    def test_only_declared_toolchain_literal_and_slice_fields_change(self):
        changed_count = 0
        for path, entry in profile.RECIPE_PROFILES.items():
            old, current = self.old_and_current(path)
            old_pubs, before = wire_nodes(old)
            new_pubs, after = wire_nodes(current)
            self.assertEqual(old_pubs, new_pubs)
            self.assertEqual(len(before), len(after))
            changes = {row[0]: row for row in entry["changes"]}
            self.assertEqual(Counter(n[0] for n in before), Counter(n[0] for n in after))
            for index, (a, b) in enumerate(zip(before, after, strict=True)):
                with self.subTest(path=path, node=index):
                    if index not in changes:
                        self.assertEqual(a, b)
                        continue
                    changed_count += 1
                    self.assertNotEqual(a, b)
                    self.assertEqual(a[:2], b[:2])
                    self.assertEqual(a[4:], b[4:])
                    _, handle, role, field = changes[index]
                    self.assertEqual(a[1], handle)
                    previous, now = profile.TOOLCHAIN_PINS[role]
                    if field == "body_slice":
                        self.assertEqual(a[0], 15)
                        self.assertEqual(a[2], (b[2][0], 0, previous[0]))
                        self.assertEqual(b[2], (a[2][0], 0, now[0]))
                        self.assertEqual(a[3], b"")
                        self.assertEqual(b[3], b"")
                    else:
                        self.assertEqual(a[0], 12)
                        self.assertEqual(a[2], ())
                        self.assertEqual(b[2], ())
                        if field == "sha256":
                            self.assertEqual(a[3].hex(), previous[1])
                            self.assertEqual(b[3].hex(), now[1])
                        else:
                            footer = 64 if field == "framed_bytes" else 0
                            self.assertEqual(struct.unpack("<Q", a[3])[0], previous[0] + footer)
                            self.assertEqual(struct.unpack("<Q", b[3])[0], now[0] + footer)
        self.assertEqual(changed_count, 180)

    def test_every_changed_old_and_current_pin_rejects_a_single_byte_mutation(self):
        for path, entry in profile.RECIPE_PROFILES.items():
            old, current = self.old_and_current(path)
            for reverse, raw in ((False, old), (True, current)):
                _, nodes = wire_nodes(raw)
                for index, _, role, field in entry["changes"]:
                    at = nodes[index][4] + 32 + 16 if field == "body_slice" else nodes[index][5]
                    mutant = bytearray(raw)
                    mutant[at] ^= 1
                    with self.subTest(path=path, node=index, role=role, reverse=reverse):
                        with self.assertRaisesRegex(ValueError, "complete construction recipe identity"):
                            profile.transform_construction_recipe(
                                bytes(mutant), recipe_path=path, reverse=reverse)

    def test_graph_structure_and_non_toolchain_drift_are_rejected(self):
        for path, entry in profile.RECIPE_PROFILES.items():
            old, _ = self.old_and_current(path)
            changed = {row[0] for row in entry["changes"]}
            _, nodes = wire_nodes(old)
            at = next(node[4] for i, node in enumerate(nodes) if i not in changed)
            mutant = bytearray(old)
            mutant[at] ^= 1
            malformed = (old + b"\0", old[:-1], bytes(mutant),
                         b"BADMAGIC" + old[8:], old[:8] + struct.pack("<Q", 0) + old[16:])
            for raw in malformed:
                with self.subTest(path=path, bytes=len(raw)):
                    with self.assertRaises(ValueError):
                        profile.transform_construction_recipe(raw, recipe_path=path)

    def test_recipe_path_profile_and_request_types_are_exact(self):
        path = next(iter(profile.RECIPE_PROFILES))
        old, _ = self.old_and_current(path)
        other = next(name for name in profile.RECIPE_PROFILES if name != path)
        for name in (other, "../" + path, Path(path), path + ".old", None):
            with self.subTest(path=name), self.assertRaises(ValueError):
                profile.transform_construction_recipe(old, recipe_path=name)
        for value in ("", "selfhost-word-read-v2", None, True):
            with self.subTest(profile=value), self.assertRaises(ValueError):
                profile.transform_construction_recipe(old, recipe_path=path, profile=value)
        for raw in (bytearray(old), memoryview(old), old.hex(), None):
            with self.subTest(type=type(raw)), self.assertRaises(ValueError):
                profile.transform_construction_recipe(raw, recipe_path=path)
        with self.assertRaises(ValueError):
            profile.transform_construction_recipe(old, recipe_path=path, reverse=1)

    def test_role_pins_require_complete_typed_historical_records(self):
        for role, (previous, current) in profile.TOOLCHAIN_PINS.items():
            source_path = profile.SELFHOST_SOURCE if role in ("selfhost_source", "selfhost_flat") else None
            good = record(previous)
            self.assertEqual(profile.current_construction_pin(
                role, good, source_path=source_path), record(current))
            variants = [
                {"bytes": True, "sha256": previous[1]},
                {"bytes": float(previous[0]), "sha256": previous[1]},
                {"bytes": str(previous[0]), "sha256": previous[1]},
                {"bytes": previous[0] + 1, "sha256": previous[1]},
                {"bytes": previous[0], "sha256": "0" * 64},
                {"bytes": previous[0], "sha256": previous[1].upper()},
                {"bytes": previous[0], "sha256": previous[1], "extra": 0},
                {"sha256": previous[1]}, list(good.items()), None,
            ]
            for variant in variants:
                with self.subTest(role=role, variant=variant), self.assertRaises(ValueError):
                    profile.current_construction_pin(role, variant, source_path=source_path)
            with self.assertRaises(ValueError):
                profile.current_construction_pin(role, good, source_path="examples/hia_bootstrap/not_selfhost.hepta")
            with self.assertRaises(ValueError):
                profile.current_construction_pin(role, good, source_path=source_path, profile="unknown")
        with self.assertRaises(ValueError):
            profile.current_construction_pin("unknown", record(next(iter(profile.TOOLCHAIN_PINS.values()))[0]))

    def test_correct_historical_record_for_another_role_is_rejected(self):
        for role, (previous, _) in profile.TOOLCHAIN_PINS.items():
            source_path = profile.SELFHOST_SOURCE if role in ("selfhost_source", "selfhost_flat") else None
            for other, (other_previous, _) in profile.TOOLCHAIN_PINS.items():
                if other != role:
                    with self.subTest(role=role, other=other), self.assertRaises(ValueError):
                        profile.current_construction_pin(role, record(other_previous), source_path=source_path)

    def test_all_five_authors_regenerate_exact_current_graphs(self):
        for name in AUTHORS:
            with self.subTest(author=name):
                author = importlib.import_module("tools." + name)
                recipe, _, _ = author.build_recipe()
                self.assertEqual(recipe.binary(), (ROOT / author.RECIPE).read_bytes())
                literals = {node[1]: node[3] for node in recipe.nodes if node[0] == 12}
                for raw, handle in recipe.constants.items():
                    self.assertEqual(literals[handle], raw)

    def test_frozen_receipts_and_ordinary_product_assertions_are_retained(self):
        self.assertEqual(len(profile.FROZEN_RECEIPTS), 22)
        for path, expected in profile.FROZEN_RECEIPTS.items():
            raw = (ROOT / path).read_bytes()
            self.assertEqual((len(raw), hashlib.sha256(raw).hexdigest()), expected)
        for path in profile.RECIPE_PROFILES:
            old, current = self.old_and_current(path)
            _, before = wire_nodes(old)
            _, after = wire_nodes(current)
            # All comparisons and publications keep their exact arguments and order.
            self.assertEqual([n[:4] for n in before if n[0] in (7, 8, 9, 10)],
                             [n[:4] for n in after if n[0] in (7, 8, 9, 10)])

    def test_writer_validates_all_graphs_before_any_write(self):
        with tempfile.TemporaryDirectory(prefix="hia-current-construction-") as directory:
            root = Path(directory)
            self.fixture(root)
            for path in profile.RECIPE_PROFILES:
                raw = (root / path).read_bytes()
                (root / path).write_bytes(profile.transform_construction_recipe(
                    raw, recipe_path=path, reverse=True))
            last = list(profile.RECIPE_PROFILES)[-1]
            (root / last).write_bytes((root / last).read_bytes() + b"\0")
            before = {p: (root / p).read_bytes() for p in profile.RECIPE_PROFILES}
            with self.assertRaises(ValueError):
                profile.author_current_recipes(root, write=True)
            self.assertEqual(before, {p: (root / p).read_bytes() for p in profile.RECIPE_PROFILES})

    def test_changed_receipt_or_selfhost_source_cannot_author_a_profile(self):
        for changed in (next(iter(profile.FROZEN_RECEIPTS)), profile.SELFHOST_SOURCE):
            with self.subTest(changed=changed), tempfile.TemporaryDirectory(prefix="hia-current-construction-") as directory:
                root = Path(directory)
                self.fixture(root)
                target = root / changed
                target.write_bytes(target.read_bytes() + b"\n")
                before = {p: (root / p).read_bytes() for p in profile.RECIPE_PROFILES}
                with self.assertRaises(ValueError):
                    profile.author_current_recipes(root, write=True)
                self.assertEqual(before, {p: (root / p).read_bytes() for p in profile.RECIPE_PROFILES})

    def test_binder_rejects_wrong_receipt_path_content_and_non_toolchain_edit(self):
        author = importlib.import_module("tools." + AUTHORS[0])
        recipe, _, _ = author.build_recipe()
        raw_receipt = (ROOT / author.RECEIPT).read_bytes()
        common = dict(recipe_path=author.RECIPE, root=ROOT)
        for path, raw in ((author.RECEIPT + ".old", raw_receipt),
                          (author.RECEIPT, raw_receipt + b"\n")):
            with self.assertRaises(ValueError):
                profile.bind_current_construction_profile(
                    copy.deepcopy(recipe), receipt_path=path, receipt_bytes=raw, **common)
        mutant = copy.deepcopy(recipe)
        node = mutant.nodes[0]
        mutant.nodes[0] = (node[0], node[1], node[2], node[3] + b"\0")
        with self.assertRaises(ValueError):
            profile.bind_current_construction_profile(
                mutant, receipt_path=author.RECEIPT, receipt_bytes=raw_receipt, **common)

    def test_check_mode_matches_all_current_recipes_without_writing(self):
        before = {p: (ROOT / p).read_bytes() for p in profile.RECIPE_PROFILES}
        rows = profile.author_current_recipes(ROOT)
        self.assertEqual({row["path"] for row in rows}, set(before))
        self.assertEqual(before, {p: (ROOT / p).read_bytes() for p in before})


if __name__ == "__main__":
    unittest.main()
