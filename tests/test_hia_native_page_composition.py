"""Compose the Core Page profiles with complete native authority admission.

The exact D7 physical-path assertions are retained at source 8875d2a7 in
fixtures and in the historical checkout job. Current controls keep the legacy
bytes, use the separate Core current profile, and refuse malformed or oversized
complete authorities. These source checks do not qualify installed execution.
"""
from hashlib import sha256
import json
from pathlib import Path
import struct
import tempfile
import unittest

from tools import generate_hia_artifact_page_manifest as page
from tools.hia_native_worker_source_authority import checked_paths


ROOT = Path(__file__).resolve().parents[1]


class NativePageCompositionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.authority = ROOT / "docs/HIA_NATIVE_SOURCE_AUTHORITY.json"
        cls.paths = json.loads(cls.authority.read_bytes())["paths"]

    def test_historical_generation_is_byte_identical(self):
        source, table, spec = page.render()
        self.assertEqual(sha256(source).hexdigest(),
                         "bc8b29ce1756942fa90db0b0e4aa9f772cff2ed3a0690f0c2728a645da865b27")
        self.assertEqual(sha256(table).hexdigest(),
                         "c6071ec8e1e8dfb7f52258b2572e28dc38f9ac8df6d1aa69e93312ed0ab72d8a")
        raw = (json.dumps(spec, sort_keys=True, indent=2) + "\n").encode()
        self.assertEqual(sha256(raw).hexdigest(),
                         "aa9aebbe74bb945d9899d121ddd4674f19b48e1725e0798e786a3053e53f6da3")
        self.assertNotIn("native_scheduler_composition", spec)

    def test_native_table_preserves_every_historical_record(self):
        legacy_source, legacy_table, _ = page.render()
        source, table, spec = page.render(profile=page.CURRENT_PROFILE)
        self.assertEqual(table[32:len(legacy_table)], legacy_table[32:])
        self.assertEqual(struct.unpack_from("<Q", table, 16)[0], 5)
        self.assertEqual(struct.unpack_from("<Q", legacy_table, 16)[0], 4)
        self.assertNotEqual(source, legacy_source)
        extent = page.native_scheduler_size(self.authority)
        current = page.recipes(profile=page.CURRENT_PROFILE)[-1]
        self.assertEqual(current.mode, 4)
        self.assertEqual(current.validators[0], (1, 0, 2, 1 << 20, b""))
        self.assertLessEqual(extent, spec["native_source_map_max_bytes"])
        self.assertEqual(spec["legacy_mode_3_max_bytes"], 65536)
        self.assertEqual(table, (ROOT / page.CURRENT_TABLE_PATH).read_bytes())
        self.assertEqual(source, (ROOT / page.CURRENT_SOURCE_PATH).read_bytes())
        self.assertEqual(legacy_table, (ROOT / page.TABLE_PATH).read_bytes())
        self.assertEqual(legacy_source, (ROOT / page.SOURCE_PATH).read_bytes())

    def test_native_profile_selects_the_exact_current_source_table_and_mode(self):
        from tools import generate_hia_worker_install_recipes as install
        from tools.hia_worker_protocol_model import worker_model
        for protocol, name in (("03", "worker_install_profile.hiastd"),
                               ("02", "worker_install_v2_profile.hiastd")):
            with self.subTest(protocol=protocol):
                model = worker_model(ROOT, self.authority, protocol=protocol)
                recipe = install.WorkerRecipe(protocol)
                install.profile(recipe, model)
                recipe.release_dead_views()
                raw = (ROOT / "examples/hia_bootstrap" / name).read_bytes()
                self.assertEqual(raw, recipe.binary())
                self.assertIn(page.CURRENT_TABLE_PATH.encode(), raw)
                self.assertIn(Path(page.CURRENT_SOURCE_PATH).name.encode(), raw)
                self.assertNotIn(page.TABLE_PATH.encode(), raw)
                selections = [payload for operation, _, _, payload in recipe.nodes
                              if operation == 12 and payload[:8] == b"HIAPMF01"]
                self.assertEqual(selections, [struct.pack("<8s3Q", b"HIAPMF01", 4, 0, 3)])

    def test_invalid_and_complete_over_budget_authorities_do_not_fall_back(self):
        with tempfile.TemporaryDirectory(prefix="hia-page-author-") as folder:
            path = Path(folder) / "authority.json"
            def write(paths):
                path.write_text(json.dumps({"schema": "hepta.hia.native-source-authority.v1",
                                            "paths": paths}) + "\n")
            cases = [self.paths + [self.paths[-1]], list(reversed(self.paths)),
                     [p for p in self.paths
                      if p != "examples/hia_bootstrap/continuation_policy.hepta"]]
            for paths in cases:
                with self.subTest(kind="invalid", count=len(paths)):
                    write(paths)
                    with self.assertRaises(ValueError):
                        page.native_scheduler_size(path)
            added = []
            for index in range(205):
                suffix = "/unit-" + str(index).zfill(4) + ".hepta"
                prefix = "examples/hia_bootstrap/native_page_budget/"
                fill = ("x" * 240 + "/") * 16
                name = prefix + fill
                name += "x" * (4000 - len(name) - len(suffix)) + suffix
                self.assertEqual(len(name), 4000)
                added.append(name)
            expanded = sorted([*self.paths, *added])
            checked_paths(expanded)  # The original 1 MiB HIASPI01 input still fits.
            write(expanded)
            with self.assertRaisesRegex(ValueError, "original 1 MiB domain"):
                page.native_scheduler_size(path)


if __name__ == "__main__":
    unittest.main()
