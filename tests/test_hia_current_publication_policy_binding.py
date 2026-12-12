"""The ordinary reader retains all three publication policy source inverses."""
from copy import deepcopy
from pathlib import Path
import unittest

from tools import hia_current_publication_policy_binding as policy

ROOT = Path(__file__).resolve().parents[1]


class CurrentPublicationPolicyBindingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.selected = policy.CurrentPublicationPolicyInputs(ROOT)

    def test_nine_complete_edges_join_the_three_actual_physical_sources(self):
        selected = self.selected
        self.assertEqual(len(selected.generations), 4)
        self.assertEqual(selected.generations[0], selected.previous)
        self.assertEqual(selected.generations[-1], selected.current)
        for name in policy.NATIVE_PATHS:
            self.assertEqual(selected.current[name], (ROOT / name).read_bytes())
            self.assertEqual(selected.physical.rows[name][0], selected.current[name])
            self.assertEqual(policy.pin(selected.previous[name]), {
                "bytes": policy.admission.BASE_BYTES[name], "sha256": policy.admission.BASE_SHA[name]})
        record = selected.record()
        self.assertEqual(record["complete_unique_paths"], 3)
        self.assertEqual(record["complete_relation_edges"], 9)
        self.assertEqual(len(record["relations"]), 3)
        self.assertEqual(record["actual_current_sources"], policy.CURRENT_PINS)
        self.assertFalse(record["physical_capture_rewritten"])
        self.assertFalse(record["historical_qualification_transferred"])
        self.assertFalse(record["native_execution_claimed"])
        selected.verify()

    def test_historical_callback_cannot_replace_the_actual_physical_source(self):
        name = policy.admission.SOURCE
        def read(path):
            return self.selected.previous[name] if path == name else (ROOT / path).read_bytes()
        with self.assertRaisesRegex(ValueError, "callback differs from actual complete bytes"):
            policy.CurrentPublicationPolicyInputs(ROOT, read)
        self.selected.verify()

    def test_complete_inverse_maps_and_intermediate_endpoints_are_frozen(self):
        selected = self.selected
        name = policy.admission.PACKER
        original = selected.previous[name]
        selected.previous[name] += b"\n"
        with self.assertRaisesRegex(ValueError, "source owner or inverse chain changed"):
            selected.verify()
        selected.previous[name] = original
        intermediate = selected.generations[1][name]
        selected.generations[1][name] += b"\n"
        with self.assertRaisesRegex(ValueError, "source owner or inverse chain changed"):
            selected.verify()
        selected.generations[1][name] = intermediate
        selected.verify()

    def test_old_root4_fixture_domain_remains_insufficient_for_current_policies(self):
        outer = policy.root_binding._outer()
        names = set(outer.COMPONENT_CURRENT_PATHS) | set(policy.root_binding.NATIVE_PATHS)
        self.assertEqual(len(names), 34)
        self.assertTrue(names.isdisjoint(policy.NATIVE_PATHS))
        current = {name: b"" for name in names}
        with self.assertRaisesRegex(ValueError, "publication policy fixture domain differs"):
            policy.checked_preimages(current, deepcopy(current))

    def test_in_place_control_changes_are_rejected_without_rewriting_sources(self):
        selected = self.selected
        name = policy.admission.SOURCE
        size = policy.CURRENT_PINS[name]["bytes"]
        try:
            policy.CURRENT_PINS[name]["bytes"] += 1
            with self.assertRaisesRegex(ValueError, "source owner or inverse chain changed"):
                selected.verify()
        finally:
            policy.CURRENT_PINS[name]["bytes"] = size
        magic = policy.admission.MAGICS["MAGIC_WORD"]
        try:
            policy.admission.MAGICS["MAGIC_WORD"] = b"changed!"
            with self.assertRaisesRegex(ValueError, "source owner or inverse chain changed"):
                selected.verify()
        finally:
            policy.admission.MAGICS["MAGIC_WORD"] = magic
        selected.verify()


if __name__ == "__main__":
    unittest.main()
