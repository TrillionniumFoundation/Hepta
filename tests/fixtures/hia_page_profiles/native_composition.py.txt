"""Keep historical Page framing separate from complete native source composition.

These author controls bind the retained legacy bytes, the explicit native
recipe selector, and invalid or over-budget complete authorities. Actual native
calls are retained by tools.qualify_hia_native_page_composition.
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
        source, table, spec = page.render(self.authority)
        self.assertEqual(table[32:len(legacy_table)], legacy_table[32:])
        self.assertEqual(struct.unpack_from("<Q", table, 16)[0], 5)
        self.assertEqual(struct.unpack_from("<Q", legacy_table, 16)[0], 4)
        self.assertNotEqual(source, legacy_source)
        extent = page.native_scheduler_size(self.authority)
        native = spec["native_scheduler_composition"]
        self.assertEqual(native["mode"], 4)
        self.assertEqual(native["complete_scheduler_bytes"], extent)
        self.assertLessEqual(extent, 1 << 20)
        self.assertEqual(native["source_authority_sha256"],
                         sha256(self.authority.read_bytes()).hexdigest())
        self.assertEqual(native["historical_maximum_bytes"], 65536)
        # The current generated product must be the explicit native table.
        self.assertEqual(table, (ROOT / page.TABLE_PATH).read_bytes())
        self.assertEqual(source, (ROOT / page.SOURCE_PATH).read_bytes())

    def test_native_profile_changes_only_the_explicit_page_mode(self):
        expected = {
            "worker_install_profile.hiastd":
                "27ff5c8167f61ee3f8bfcafe61d723622109081f16daee0110239583e8405785",
            "worker_install_v2_profile.hiastd":
                "15c0d8571076779138d99d7231c53bbe0825ccb53c35ee593a688a5bba1ec2e5"}
        for name, historical_pin in expected.items():
            with self.subTest(name=name):
                raw = bytearray((ROOT / "examples/hia_bootstrap" / name).read_bytes())
                self.assertEqual(raw[:8], b"HIASTD01")
                count, _ = struct.unpack_from("<2Q", raw, 8)
                at, selected = 24, []
                for _ in range(count):
                    operation, _, argc, size = struct.unpack_from("<4Q", raw, at)
                    payload = at + 32 + argc * 8
                    end = payload + size
                    self.assertLessEqual(end, len(raw))
                    if operation == 12 and raw[payload:payload + 8] == b"HIAPMF01":
                        self.assertEqual(size, 32)
                        self.assertEqual(struct.unpack_from("<3Q", raw, payload + 8), (4, 0, 3))
                        selected.append(payload + 8)
                    at = end
                self.assertEqual(at, len(raw))
                self.assertEqual(len(selected), 1)
                raw[selected[0]] = 3
                self.assertEqual(sha256(raw).hexdigest(), historical_pin)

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
