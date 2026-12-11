"""Current protocol 03 authoring stays separate from retired Page data."""
import json
import os
from pathlib import Path
import sys
import unittest

from tools import hia_page_retired_profile as history

ROOT = Path(__file__).resolve().parents[1]


class RetiredPageProfileTests(unittest.TestCase):
    def test_actual_current_03_complete_profile_regenerates_without_historical_selection(self):
        from tools import generate_hia_worker_install_recipes as author
        from tools import hia_worker_protocol_model as model
        from tools import hia_worker_protocols as protocols
        self.assertEqual(protocols.PROTOCOLS, ("03",))
        self.assertIs(author.worker_model, model.worker_model)
        authority = ROOT / history.RetainedWorkerAuthor.AUTHORITY
        actual_model = model.worker_model(ROOT, authority, protocol="03")
        self.assertEqual(actual_model["native_source_authority"]["paths"],
                         json.loads(authority.read_bytes())["paths"])
        recipe = author.WorkerRecipe("03")
        author.profile(recipe, actual_model)
        recipe.release_dead_views()
        actual = (ROOT / history.CURRENT_PROFILE).read_bytes()
        self.assertEqual(recipe.binary(), actual)
        self.assertEqual(history.pin(actual), history.CURRENT_PIN)
        self.assertFalse(os.path.lexists(ROOT / history.PROFILE))

    def test_complete_old_worker_functions_are_private_and_cannot_replace_current_protocols(self):
        from tools import hia_worker_protocols as current
        from tools import hia_worker_protocol_model as model
        from tools import generate_hia_worker_install_recipes as install
        originals = {module.__name__: module for module in (current, model, install)}
        selected = history.RetiredProfile()
        retained = history.RetainedWorkerAuthor(selected)
        expected = {
            "tools/hia_worker_protocols.py": (3399, "4c54be46a0ec54d030b7497cc30f80a68b7475549fe4c57e9b65f3c00916045b"),
            "tools/hia_worker_protocol_model.py": (3609, "e59845b1a3c019fc7cfab8b3f90a90c837a5bd992668ec829e24fb4c3b0da44f"),
            "tools/generate_hia_worker_install_recipes.py": (17092, "6b97b67fe020eb8f57ee5bced3420e9214355ea3a401f3b4797ecc5e5a71d1c7"),
        }
        for name, (size, digest) in expected.items():
            self.assertEqual(history.pin(retained.materialized.read(name)),
                             {"bytes": size, "sha256": digest})
        old_model = retained.worker_model(ROOT, ROOT / retained.AUTHORITY, protocol="02")
        self.assertEqual(len(old_model["native_source_authority"]["paths"]), 1934)
        self.assertEqual(len(old_model["helpers"]), 41)
        for name, module in originals.items():
            self.assertIs(sys.modules[name], module)
        self.assertEqual(current.PROTOCOLS, ("03",))
        for number in ("01", "02"):
            with self.assertRaises(ValueError):
                current.protocol(number)
        review = retained.observation()
        self.assertFalse(review["current_protocol_module_replaced"])
        self.assertFalse(review["historical_inputs_are_current_sources"])
        self.assertFalse(review["native_execution_claimed"])
        retained.verify()

    def test_full_earlier_profile_inputs_remain_separate_and_retired_path_stays_absent(self):
        current = (ROOT / history.CURRENT_PROFILE).read_bytes()
        with history.original_two_profile_inputs(ROOT) as (old_root, observation):
            self.assertEqual(history.pin((old_root / history.PROFILE).read_bytes()), history.PROFILE_PIN)
            self.assertEqual(history.pin((old_root / history.CURRENT_PROFILE).read_bytes()),
                             history.PREVIOUS_CURRENT_PIN)
            self.assertNotEqual((old_root / history.CURRENT_PROFILE).read_bytes(), current)
            self.assertTrue(observation["current_source_path_absent"])
            self.assertFalse(observation["historical_input_is_current_physical_source"])
            self.assertFalse(observation["whole_native_delivery_qualified"])
            self.assertNotIn(history.PROFILE, observation["current_physical_inputs"])
        self.assertEqual((ROOT / history.CURRENT_PROFILE).read_bytes(), current)
        self.assertFalse(os.path.lexists(ROOT / history.PROFILE))


if __name__ == "__main__":
    unittest.main()
