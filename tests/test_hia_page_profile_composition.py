"""Actual current Page source composition, separate from retained author views."""
from hashlib import sha256
import json
from pathlib import Path
import struct
import unittest

from tools import generate_hia_artifact_page_manifest as page
from tests.hia_page_profile_composition_scope import predecessor_profile, Prepared

ROOT = Path(__file__).resolve().parents[1]


class CurrentPageProfileCompositionTests(unittest.TestCase):
    def test_actual_legacy_and_current_outputs_and_exact_complete_scheduler(self):
        authority = ROOT / "docs/HIA_NATIVE_SOURCE_AUTHORITY.json"
        old = page.render()
        current = page.render(authority, profile=page.CURRENT_PROFILE)
        for profile, (source, table, model) in (
                (page.LEGACY_PROFILE, old), (page.CURRENT_PROFILE, current)):
            outputs = source, table, (json.dumps(model, sort_keys=True, indent=2) + "\n").encode()
            for path, raw in zip(page.profile_paths(profile), outputs, strict=True):
                self.assertEqual((ROOT / path).read_bytes(), raw, path)
        self.assertEqual(current[1][32:len(old[1])], old[1][32:])
        extent = page.native_scheduler_size(authority)
        records = page.recipes(authority, profile=page.CURRENT_PROFILE)
        self.assertEqual(records[-1].validators[0], (1, 0, extent, extent, b""))
        self.assertGreater(extent, 65536)
        self.assertLessEqual(extent, 1 << 20)
        self.assertEqual(current[2]["native_scheduler_composition"]["complete_scheduler_bytes"], extent)

    def test_two_path_inverse_rejects_unrelated_current_profile_changes(self):
        for protocol, name in (("02", "worker_install_v2_profile.hiastd"),
                               ("03", "worker_install_profile.hiastd")):
            raw = (ROOT / "examples/hia_bootstrap" / name).read_bytes()
            self.assertEqual(predecessor_profile(raw, protocol)[:8], b"HIASTD01")
            for changed in (raw[:-1], raw + b"x", raw[:-1] + bytes([raw[-1] ^ 1])):
                with self.subTest(protocol=protocol, bytes=len(changed)):
                    with self.assertRaises(ValueError):
                        predecessor_profile(changed, protocol)

    def test_original_native_observer_has_only_two_explicit_current_path_rebindings(self):
        from tools.qualify_hia_current_page_composition import prepare, _REBINDS
        original, prepared = prepare()
        inverse = prepared
        self.assertEqual(len(_REBINDS), 2)
        for before, after in reversed(_REBINDS):
            self.assertEqual(inverse.count(after), 1)
            inverse = inverse.replace(after, before)
        self.assertEqual(inverse, original)
        self.assertIn(b"SECONDS == 120 and CLEANUP_SECONDS == 3", prepared)

    def test_retained_views_are_sealed_and_never_claim_native_execution(self):
        for which in ("retained-profile", "native-composition"):
            prepared = Prepared(which)
            evidence = prepared.evidence()
            self.assertFalse(evidence["native_business_or_installation_qualified"])
            path = next(iter(prepared.views))
            original = prepared.views[path]
            prepared.views[path] = original + b"x"
            with self.assertRaisesRegex(ValueError, "view changed"):
                prepared.verify()
            prepared.views[path] = original
            prepared.verify()


from tests.hia_page_retired_profile_controls import bind as _bind_retired_profile_inputs
_bind_retired_profile_inputs(globals())


if __name__ == "__main__":
    unittest.main()
