"""Preserve original construction admission in the explicit current-root domain.

Controls consume complete frozen public inputs. Publishing the reconstructed
outputs must not change which historical input domain these controls exercise.
The observer consumes the original public inputs captured at 0c5c33b45a6e.
"""
from copy import deepcopy
from pathlib import Path
import json
import unittest

from tools import construct_hia_native_distribution_frontend as original
from tools import observe_hia_current_source_entry as current

ROOT = Path(__file__).resolve().parents[1]


class CurrentSourceEntryDomainTests(unittest.TestCase):
    def setUp(self):
        fixture = json.loads((ROOT / "tests/fixtures/hia_current_source_entry_original_inputs_v1.json").read_bytes())
        self.assertEqual(fixture["schema"], "hia.current-source-entry-original-inputs.v1")
        self.assertEqual(fixture["source"], {
            "head": "0c5c33b45a6e8df33fe3ac5bf28d61f17197764c",
            "tree": "ed1e5d973e0c8acf61db9bf8b717ba7d09641f4f",
        })
        self.assertIs(fixture["qualification_transferred"], False)
        source_manifest = "native/frontend/linux-x86_64/sources.hiasxm"
        expected = {
            current.BOOTSTRAP_MANIFEST: current.BOOTSTRAP_MANIFEST_PIN,
            current.FRONTEND_MANIFEST: current.FRONTEND_MANIFEST_PIN,
            source_manifest: {
                "bytes": 1422,
                "sha256": "0bc4426d2d5eec3f8c93d7684df7ee42333fe0252c53688a966e162b20915d5f",
            },
        }
        self.assertEqual(set(fixture["files"]), set(expected))
        captured = {}
        for name, required in expected.items():
            row = fixture["files"][name]
            raw = bytes.fromhex(row["hex"])
            self.assertEqual(current.content(row), required)
            self.assertEqual(current.pin(raw), required)
            captured[name] = raw
        self.bootstrap = json.loads(captured[current.BOOTSTRAP_MANIFEST])
        self.frontend = json.loads(captured[current.FRONTEND_MANIFEST])
        self.source_manifest = captured[source_manifest]
        self.published_bootstrap = fixture["native_published_bootstrap_output"]

    def test_published_output_cannot_masquerade_as_original_input_domain(self):
        raw = bytes.fromhex(self.published_bootstrap["hex"])
        expected = {
            "bytes": 17371,
            "sha256": "391d23e5faef4b5799fbfe3bbb862fd72ea672e4148d7aa87e80d67267d2726c",
        }
        self.assertEqual(current.content(self.published_bootstrap), expected)
        self.assertEqual(current.pin(raw), expected)
        self.assertNotEqual(current.pin(raw), current.BOOTSTRAP_MANIFEST_PIN)
        with self.assertRaisesRegex(ValueError, "complete historical root"):
            current.current_root_pins(original.ORIGINAL_ROOT_PINS, json.loads(raw), original.ROOT_NAMES)

    def test_current_public_domain_preserves_original_seven_root_admission(self):
        before = deepcopy(original.ORIGINAL_ROOT_PINS)
        selected = current.current_root_pins(before, self.bootstrap, original.ROOT_NAMES)
        self.assertEqual(original.ORIGINAL_ROOT_PINS, before)
        self.assertEqual({name for name in selected if selected[name] != before[name]},
                         {"hia-cold-qualification-driver", "hia-cold-process-owner"})
        self.assertEqual(selected, {name: current.content(self.bootstrap["executables"][name])
                                    for name in original.ROOT_NAMES})

    def test_changed_actual_root_cannot_enter_current_domain(self):
        for name in original.ROOT_NAMES:
            with self.subTest(root=name):
                changed = deepcopy(self.bootstrap)
                changed["executables"][name]["sha256"] = "0" * 64
                with self.assertRaisesRegex(ValueError, "current public seven-root"):
                    current.current_root_pins(original.ORIGINAL_ROOT_PINS, changed, original.ROOT_NAMES)

    def test_original_driver_owner_cannot_be_silently_selected_as_current(self):
        changed = deepcopy(self.bootstrap)
        for name in current.CURRENT_DERIVED_ROOTS:
            changed["executables"][name].update(original.ORIGINAL_ROOT_PINS[name])
        with self.assertRaisesRegex(ValueError, "current public seven-root"):
            current.current_root_pins(original.ORIGINAL_ROOT_PINS, changed, original.ROOT_NAMES)

    def test_changed_historical_root_declaration_is_refused(self):
        changed = deepcopy(self.bootstrap)
        changed["historical_initial_root_inputs"]["hia-seed-assembly"]["bytes"] += 1
        with self.assertRaisesRegex(ValueError, "complete historical root"):
            current.current_root_pins(original.ORIGINAL_ROOT_PINS, changed, original.ROOT_NAMES)

    def test_derivation_cannot_transfer_a_whole_cold_claim(self):
        for field in ("current_root_derivation", "current_owner_root_derivation"):
            with self.subTest(derivation=field):
                changed = deepcopy(self.bootstrap)
                changed[field]["whole_cold_qualification_claimed"] = True
                with self.assertRaisesRegex(ValueError, "published current"):
                    current.current_root_pins(original.ORIGINAL_ROOT_PINS, changed, original.ROOT_NAMES)

    def test_complete_original_frontend_domain_precedes_offset_selection(self):
        sources = self.frontend["native_sources"]
        expected = current.reviewed_frontend_layout(self.frontend, sources,
            self.source_manifest, original.source_manifest)
        self.assertEqual(expected, {"offsets": {"entry_pins": 832}})
        changed = deepcopy(sources)
        first = next(iter(changed))
        changed[first]["sha256"] = "0" * 64
        malformed_offset = deepcopy(self.frontend)
        malformed_offset["entry_binding"]["table_offset"] = None
        with self.assertRaisesRegex(ValueError, "complete fourteen-source"):
            current.reviewed_frontend_layout(malformed_offset, changed,
                self.source_manifest, original.source_manifest)

    def test_missing_extra_or_changed_source_manifest_cannot_reuse_offset(self):
        sources = self.frontend["native_sources"]
        missing = deepcopy(sources)
        missing.pop(next(iter(missing)))
        extra = dict(sources, **{"examples/hia_bootstrap/unregistered.hepta": current.pin(b"other")})
        for selected in (missing, extra):
            with self.subTest(domain=len(selected)), self.assertRaisesRegex(ValueError, "complete fourteen-source"):
                current.reviewed_frontend_layout(self.frontend, selected,
                    self.source_manifest, original.source_manifest)
        with self.assertRaisesRegex(ValueError, "complete old frontend source manifest"):
            current.reviewed_frontend_layout(self.frontend, sources,
                self.source_manifest + b"x", original.source_manifest)


if __name__ == "__main__":
    unittest.main()
