"""Admit one metadata addition without broadening old source domains."""
import json
import unittest
from tools import hia_current_constructor_source_authority as current


class CurrentConstructorSourceAuthorityTests(unittest.TestCase):
    def test_complete_five_predecessors_and_physical_capture(self):
        from tools.build_hia_native_distribution import _capture_native_sources
        old, profile = current.predecessors()
        self.assertEqual({name: current.pin(raw) for name, raw in old.items()}, current.BEFORE)
        captured = {}
        sources = _capture_native_sources(current.ROOT, captured)
        names = json.loads(current.read_default(current.AUTHORITY))["paths"]
        self.assertEqual(set(sources), set(names))
        self.assertEqual(len(sources), 1879)
        self.assertEqual(set(names) - set(json.loads(old[current.AUTHORITY])["paths"]),
                         {current.consumers.METADATA})
        self.assertEqual(sources[current.consumers.METADATA], profile["native_metadata"])
        self.assertEqual(json.loads(current.read_default(current.COLD_FILES))["files"],
                         [name for name in names if name != current.CONTRACT])

    def test_original_catalog_profiles_reject_new_physical_domain(self):
        with self.assertRaises(ValueError):
            current.previous.inverse_authority(current.read_default(current.AUTHORITY))
        with self.assertRaises(ValueError):
            current.previous.inverse_cold(current.read_default(current.COLD_FILES))

    def test_extra_source_or_duplicate_cannot_enter_single_addition(self):
        authority = json.loads(current.read_default(current.AUTHORITY))
        for name in (authority["paths"][0], "docs/unregistered.json"):
            changed = dict(authority, paths=sorted([*authority["paths"], name]))
            with self.subTest(name=name), self.assertRaises(ValueError):
                current.catalogs(current.canonical(changed), current.read_default(current.COLD_FILES))

    def test_late_metadata_drift_and_delivery_scope(self):
        count = 0

        def read(name):
            nonlocal count
            raw = current.read_default(name)
            if name == current.consumers.METADATA:
                count += 1
                if count > 1:
                    return raw + b" "
            return raw

        with self.assertRaisesRegex(ValueError, "terminal readback"):
            current.predecessors(read)
        self.assertGreater(count, 1)
        _, profile = current.predecessors()
        self.assertEqual(profile["construction_stages"], 7)
        for name in (*current.FALSE_CLAIMS, "native_source_contract_generated",
                     "original_construction_plans_changed", "native_limits_changed"):
            self.assertIs(profile[name], False)


if __name__ == "__main__":
    unittest.main()
