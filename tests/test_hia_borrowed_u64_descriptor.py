"""Current native descriptor profile and complete retained topology controls."""
from pathlib import Path
import json
import struct
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from tools import hia_borrowed_u64_cold_profile as cold
from tools import hia_borrowed_u64_operator_profile as operator


class BorrowedU64DescriptorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.current = (ROOT / cold.BUNDLE).read_bytes()
        cls.previous = cold.bundle_predecessor(cls.current)

    def test_complete_recipe_inverse_preserves_all_nonprofile_data(self):
        self.assertEqual(cold.pin(self.current), cold.CURRENT_BUNDLE)
        self.assertEqual(cold.pin(self.previous), cold.PREVIOUS_BUNDLE)
        self.assertEqual(len(self.current), len(self.previous))
        self.assertEqual(self.current[:160], self.previous[:160])
        self.assertEqual(self.current[256:], self.previous[256:])
        self.assertEqual(struct.unpack_from("<4Q", self.current, 8), (1, 59, 60, 907))
        self.assertEqual(struct.unpack_from("<Q", self.current, 56), (48,))
        self.assertEqual(self.current[160:256], cold.CURRENT_PROFILE.encode().ljust(96, b"\0"))
        self.assertEqual(self.previous[160:256], cold.PREVIOUS_PROFILE.encode().ljust(96, b"\0"))
        self.assertEqual(sum(a != b for a, b in zip(self.current, self.previous)), 16)

    def test_current_composition_retains_complete_fifty_seven_root_parent(self):
        parent = (ROOT / cold.service.prior.front.CURRENT_BUNDLE).read_bytes()
        self.assertEqual(cold.service.prior.inverse_recipe(self.previous), parent)
        self.assertEqual(cold.compose_recipe(parent), self.current)
        self.assertEqual(cold.compose_recipe(self.previous), self.current)
        with self.assertRaises(ValueError):
            cold.service.prior.inverse_recipe(self.current)

    def test_unknown_profiles_truncation_padding_and_topology_changes_refuse(self):
        variants = [self.previous, self.current[:-1], self.current + b"\0",
                    b"BADMAGIC" + self.current[8:]]
        for offset in (16, 24, 32, 56, 160, 207, 208, 255, 256, len(self.current) - 1):
            changed = bytearray(self.current)
            changed[offset] ^= 1
            variants.append(bytes(changed))
        for raw in variants:
            with self.subTest(pin=cold.pin(raw)):
                with self.assertRaises(ValueError):
                    cold.bundle_predecessor(raw)
        with self.assertRaises(ValueError):
            cold.bundle_predecessor(bytearray(self.current))

    def test_metadata_and_native_descriptor_use_the_same_profile(self):
        metadata = json.loads((ROOT / cold.METADATA).read_bytes())
        operator.metadata_predecessor((ROOT / cold.METADATA).read_bytes())
        self.assertEqual(metadata["profile"], cold.CURRENT_PROFILE)
        self.assertEqual(cold._bundle_profile(self.current, metadata["profile"]),
                         metadata["profile"].encode())
        with self.assertRaises(ValueError):
            cold._bundle_profile(self.previous, metadata["profile"])
        with self.assertRaises(ValueError):
            cold._bundle_profile(self.current, cold.PREVIOUS_PROFILE)

    def test_all_seven_original_construction_graphs_remain_byte_exact(self):
        plan = json.loads((ROOT / "examples/hia_bootstrap/cold_build_plans/build-plan.json").read_bytes())
        build = operator.graph(ROOT)
        self.assertEqual(len(build.stages), 7)
        self.assertEqual(len(plan["stages"]), 7)
        bundle_uses = []
        for stage, row in zip(build.stages, plan["stages"]):
            self.assertEqual(stage.name, row["name"])
            self.assertEqual(stage.p.pack(), (ROOT / row["plan"]).read_bytes())
            self.assertEqual(stage.bindings, row["bindings"])
            self.assertLessEqual(len(stage.bindings), 64)
            bundle_uses.extend((stage.name, entry["source"])
                               for entry in stage.bindings if entry.get("source") == cold.BUNDLE)
        self.assertEqual(bundle_uses, [("descriptor-and-entries", cold.BUNDLE)])


if __name__ == "__main__":
    unittest.main()
