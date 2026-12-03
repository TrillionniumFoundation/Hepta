"""Exact legacy Page bytes and explicit complete-native-source wrapper controls.

These are source/recipe controls. Actual native Page -> Core -> Worker execution
is a separate qualification and cannot be inferred from this test module.
"""
from __future__ import annotations

import copy
from hashlib import sha256
import json
from pathlib import Path
import struct
import unittest
from unittest.mock import patch

from tools import generate_hia_artifact_page_manifest as author
from tools import hia_artifact_page_worker_recipe as page_recipe
from tools import generate_hia_worker_install_recipes as install
from tools.hia_worker_protocol_model import worker_model

ROOT = Path(__file__).resolve().parents[1]



class _NoEffects:
    def __getattr__(self, name):
        raise AssertionError("invalid selector touched recipe: " + name)


class _RecipeTrace:
    def __init__(self):
        self.events = []

    def leaf(self, name):
        self.events.append(("leaf", name))
        return ("leaf", name)

    def source(self, name):
        self.events.append(("source", name))
        return ("source", name)

    def import_product(self, name):
        self.events.append(("import", name))
        return ("import", name)

    def wire(self, magic, words, parts):
        self.events.append(("wire", magic, words, parts))
        return ("wire", magic, words, parts)

    def run(self, executable, wire):
        self.events.append(("run", executable, wire))
        return ("run", executable, wire)

    def publish(self, name, value):
        self.events.append(("publish", name, value))


class ArtifactPageNativeSourceProfileTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.legacy = author.render()
        cls.current = author.render(profile=author.CURRENT_PROFILE)
        cls.authority = ROOT / "docs/HIA_NATIVE_SOURCE_AUTHORITY.json"

    def test_default_profile_preserves_complete_original_three_outputs(self):
        source, table, spec = self.legacy
        self.assertEqual(
            (len(source), sha256(source).hexdigest()),
            (114755, "bc8b29ce1756942fa90db0b0e4aa9f772cff2ed3a0690f0c2728a645da865b27"),
        )
        self.assertEqual(
            (len(table), sha256(table).hexdigest()),
            (2261, "c6071ec8e1e8dfb7f52258b2572e28dc38f9ac8df6d1aa69e93312ed0ab72d8a"),
        )
        outputs = (source, table, (json.dumps(spec, sort_keys=True, indent=2) + "\n").encode())
        for name, raw in zip(author.profile_paths(author.LEGACY_PROFILE), outputs, strict=True):
            self.assertEqual((ROOT / name).read_bytes(), raw, name)
        self.assertEqual([(r["mode"], r["role"]) for r in spec["records"]],
                         [(1, 1), (1, 2), (2, 0), (3, 0)])
        self.assertNotIn("scheduler_profile", spec)

    def test_current_outputs_are_distinct_and_complete_checked_in_bytes(self):
        source, table, spec = self.current
        old_paths = author.profile_paths(author.LEGACY_PROFILE)
        new_paths = author.profile_paths(author.CURRENT_PROFILE)
        self.assertTrue(set(old_paths).isdisjoint(new_paths))
        self.assertEqual(spec["scheduler_profile"], author.CURRENT_PROFILE)
        self.assertEqual(spec["native_source_map_max_bytes"], 1048576)
        self.assertEqual(spec["legacy_mode_3_max_bytes"], 65536)
        self.assertEqual(spec["source_path"], new_paths[0])
        self.assertEqual(spec["table_path"], new_paths[1])
        outputs = (source, table, (json.dumps(spec, sort_keys=True, indent=2) + "\n").encode())
        for name, raw in zip(new_paths, outputs, strict=True):
            self.assertEqual((ROOT / name).read_bytes(), raw, name)
        self.assertNotEqual(source, self.legacy[0])
        self.assertNotEqual(table, self.legacy[1])
        self.assertLessEqual(len(table), 1048576)

    def test_all_legacy_table_records_survive_byte_for_byte(self):
        old = author.recipes()
        current = author.recipes(profile=author.CURRENT_PROFILE)
        self.assertEqual(len(old), 4)
        self.assertEqual(len(current), 5)
        self.assertEqual([r.encode() for r in old], [r.encode() for r in current[:4]])
        self.assertEqual(self.current[1][32:len(self.legacy[1])], self.legacy[1][32:])
        self.assertEqual(len({(r.mode, r.role) for r in current}), 5)

    def test_current_record_changes_only_mode_and_complete_source_map_bound(self):
        old = author.recipes()[-1]
        expected = copy.deepcopy(old)
        expected.mode = 4
        expected.validators[0] = (1, 0, 2, 1048576, b"")
        current = author.recipes(profile=author.CURRENT_PROFILE)[-1]
        self.assertEqual(current.encode(), expected.encode())
        self.assertEqual(old.validators[0], (1, 0, 2, 65536, b""))
        self.assertEqual(current.validators[1:], old.validators[1:])
        self.assertEqual(current.operations, old.operations)
        self.assertEqual(current.slots, old.slots)

    def test_unknown_profiles_refuse_before_any_recipe_effect(self):
        for selected in (None, True, False, 3, 4, 4.0, "", "current", "native-source-authority-v2", []):
            with self.subTest(profile=repr(selected)):
                with self.assertRaises(ValueError):
                    author.profile_paths(selected)
                with self.assertRaises(ValueError):
                    author.recipes(profile=selected)
                with self.assertRaises(ValueError):
                    page_recipe.wrap_page(_NoEffects(), b"", source_profile=selected)

    def test_default_wrap_and_explicit_legacy_have_same_full_events(self):
        first, second = _RecipeTrace(), _RecipeTrace()
        page_recipe.wrap_page(first, ("complete-map",))
        page_recipe.wrap_page(second, ("complete-map",), source_profile=author.LEGACY_PROFILE)
        self.assertEqual(first.events, second.events)
        wire = next(e for e in first.events if e[0] == "wire")
        self.assertEqual(wire[2], (3, 0, 3))
        self.assertIn(("leaf", Path(author.SOURCE_PATH).name), first.events)
        self.assertIn(("source", author.TABLE_PATH), first.events)

    def test_explicit_current_wrapper_selects_actual_separate_source_and_table(self):
        recipe = _RecipeTrace()
        page_recipe.wrap_page(recipe, ("complete-map",), source_profile=author.CURRENT_PROFILE)
        self.assertIn(("leaf", Path(author.CURRENT_SOURCE_PATH).name), recipe.events)
        self.assertIn(("source", author.CURRENT_TABLE_PATH), recipe.events)
        wire = next(e for e in recipe.events if e[0] == "wire")
        self.assertEqual(wire[2], (4, 0, 3))
        self.assertEqual(wire[3][0], ("complete-map",))
        self.assertEqual(wire[3][-1], ("source", author.CURRENT_TABLE_PATH))

    def test_full_native_profile_preserves_all_other_nodes_and_source_pins(self):
        real_wrap = page_recipe.wrap_page
        for protocol in ("02", "03"):
            model = worker_model(ROOT, self.authority, protocol=protocol)
            before = copy.deepcopy(model)
            legacy = install.WorkerRecipe(protocol)
            def force_legacy(recipe, scheduling, *, source_profile):
                self.assertEqual(source_profile, author.CURRENT_PROFILE)
                return real_wrap(recipe, scheduling, source_profile=author.LEGACY_PROFILE)
            with patch.object(page_recipe, "wrap_page", force_legacy):
                install.profile(legacy, model)
            legacy.release_dead_views()
            current = install.WorkerRecipe(protocol)
            install.profile(current, model)
            current.release_dead_views()
            self.assertEqual(model, before)
            self.assertEqual(len(current.nodes), len(legacy.nodes))
            self.assertEqual(current.published, legacy.published)
            changed = [i for i, (a, b) in enumerate(zip(current.nodes, legacy.nodes, strict=True))
                       if a != b]
            self.assertEqual(changed, [57, 72, 74])
            for index in changed[:2]:
                self.assertEqual(current.nodes[index][:3], legacy.nodes[index][:3])
            self.assertEqual(current.nodes[74][:3], legacy.nodes[74][:3])
            self.assertEqual(current.nodes[74][3], struct.pack("<8s3Q", b"HIAPMF01", 4, 0, 3))
            self.assertEqual(legacy.nodes[74][3], struct.pack("<8s3Q", b"HIAPMF01", 3, 0, 3))
            if protocol == "03":
                self.assertEqual(
                    (len(legacy.binary()), sha256(legacy.binary()).hexdigest()),
                    (11248, "27ff5c8167f61ee3f8bfcafe61d723622109081f16daee0110239583e8405785"),
                )
            self.assertEqual(set(model["runtime_files"]),
                             {p for p in model["native_source_authority"]["paths"]
                              if Path(p).suffix in {".hepta", ".S", ".s", ".inc", ".hiastd"}})

    def test_non_native_profiles_and_protocol01_keep_original_selector(self):
        real_wrap = page_recipe.wrap_page
        for protocol in ("02", "03"):
            model = worker_model(ROOT, protocol=protocol)
            recipe = install.WorkerRecipe(protocol)
            selected = []
            def witness(recipe, scheduling, *, source_profile):
                selected.append(source_profile)
                return real_wrap(recipe, scheduling, source_profile=source_profile)
            with patch.object(page_recipe, "wrap_page", witness):
                install.profile(recipe, model)
            self.assertEqual(selected, [author.LEGACY_PROFILE])
        for authority in (None, self.authority):
            model = worker_model(ROOT, authority, protocol="01")
            recipe = install.WorkerRecipe("01")
            with patch.object(page_recipe, "wrap_page", side_effect=AssertionError("protocol01 Page call")):
                install.profile(recipe, model)
            self.assertNotIn("page-worker.json", recipe.published)


if __name__ == "__main__":
    unittest.main()
