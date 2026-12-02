"""The separately derived tools preserve the original cold qualification graph."""
from hashlib import sha256
import struct
import unittest

from tools import generate_hia_cold_toolchain_build as build


class ColdQualificationHelperTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.current = (build.ROOT / build.BUNDLE_RECIPE).read_bytes()
        cls.original = build.original_qualification_recipe(cls.current)
        cls.extended = build.qualification_helper_recipe(cls.current)
        cls.graph = build.Build(build.ROOT)
        build.stage_semantic(cls.graph)
        cls.stage = cls.graph.stages[0]

    def test_complete_predecessor_and_idempotent_extension(self):
        self.assertEqual(len(self.original), 304864)
        self.assertEqual(sha256(self.original).hexdigest(),
                         "cb3ff5a00c0a282aa29d08b255e4f4c9f51d58d87dc7f7d97c880144d43ac7e0")
        self.assertEqual(build.original_qualification_recipe(self.extended), self.original)
        self.assertEqual(build.qualification_helper_recipe(self.extended), self.extended)
        self.assertEqual(struct.unpack_from("<3Q", self.extended, 16), (55, 60, 907))

    def test_every_original_root_and_phase_record_remains_exact(self):
        self.assertEqual(self.extended[256:256 + 53 * 384],
                         self.original[256:256 + 53 * 384])
        self.assertEqual(self.extended[256 + 55 * 384:256 + 115 * 384],
                         self.original[256 + 53 * 384:256 + 113 * 384])
        self.assertEqual(self.extended[56:96], self.original[56:96])
        self.assertEqual(build.phase_sources(self.extended), build.phase_sources(self.original))
        self.assertEqual(len(build.phase_sources(self.extended)), 60)

    def test_only_declared_compiler_bindings_change(self):
        old_start, new_start = 256 + 113 * 384, 256 + 115 * 384
        replacements = {"assembly": (4, 53), "projector": (5, 54)}
        counts = {name: 0 for name in replacements}
        for index in range(907):
            before = self.original[old_start + index * 288:old_start + (index + 1) * 288]
            after = self.extended[new_start + index * 288:new_start + (index + 1) * 288]
            kind, role = struct.unpack_from("<2Q", before)
            size = struct.unpack_from("<Q", before, 24)[0]
            alias = before[160:160 + size].decode("ascii")
            if kind == 0 and alias in replacements and role == replacements[alias][0]:
                self.assertEqual(after[:8], before[:8])
                self.assertEqual(after[16:], before[16:])
                self.assertEqual(struct.unpack_from("<Q", after, 8)[0], replacements[alias][1])
                counts[alias] += 1
            else:
                self.assertEqual(after, before)
        self.assertEqual(counts["assembly"], 52)
        self.assertGreater(counts["projector"], 0)

    def test_changed_original_or_helper_fields_are_rejected(self):
        # These alter actual trust-root, phase, binding and helper identity bytes.
        locations = (256 + 4 * 384 + 192, 256 + 5 * 384 + 64,
                     256 + 55 * 384 + 104, 256 + 115 * 384 + 8,
                     256 + 53 * 384 + 24, 256 + 53 * 384 + 32,
                     256 + 54 * 384 + 64, 256 + 54 * 384 + 192)
        for location in locations:
            changed = bytearray(self.extended)
            changed[location] ^= 1
            with self.subTest(location=location), self.assertRaises(ValueError):
                build.qualification_helper_recipe(bytes(changed))
        for invalid in (self.extended[:-1], self.extended + b"\0",
                        self.original[:-1], b"HIAQBT01" + bytes(248)):
            with self.subTest(size=len(invalid)), self.assertRaises(ValueError):
                build.qualification_helper_recipe(invalid)
        partial = bytearray(self.extended)
        struct.pack_into("<Q", partial, 16, 54)
        with self.assertRaises(ValueError):
            build.qualification_helper_recipe(partial)

    def test_original_root_equalities_and_separate_native_publications(self):
        rows = self.stage.p.describe()
        equality_labels = {row["label"] for row in rows if row["operation"] == 6}
        for name in ("generic-filter", "v1", "assembly", "projector"):
            self.assertIn("bootstrap-" + name + "-entire-image-equality", equality_labels)
        publications = {row["name"]: row for row in self.graph.publications}
        for name in build.BOOTSTRAP[:4]:
            self.assertEqual(publications[name]["path"], name)
        for index, name, _, _ in build.QUALIFICATION_HELPERS:
            row = publications[build.artifact(index, name)]
            self.assertEqual(row["path"], build.root_path(index, name))
            self.assertEqual(row["mode"], 0o500)
            self.assertEqual(row["flags"], 1)
            self.assertNotIn(row["path"], build.BOOTSTRAP)
        self.assertEqual(publications[build.COLD_ASSEMBLY]["path"], "")
        self.assertEqual(publications[build.COLD_ASSEMBLY]["flags"], 0)

    def test_projector_emissions_use_same_current_wire_and_original_roots(self):
        calls = {row["label"]: row for row in self.stage.p.describe()
                 if row["operation"] == 5}
        name = build.PROJECTOR_FRONT
        original = calls[name + ":independent-word-machine-emission"]
        derived = calls[name + ":derived-cold-frontend-machine-emission"]
        self.assertEqual(original["args"][1], derived["args"][1])
        self.assertEqual(derived["args"][0], self.stage.seeds["cold-bulk-word"])
        self.assertEqual(calls[name + ":actual-source-to-Core"]["args"][0],
                         self.stage.bound[(0, 0)])
        labels = {row["label"] for row in self.stage.p.describe()}
        for label in (original["label"], derived["label"], "derive-qualification-projector"):
            self.assertIn(label + ":exit-zero", labels)
            self.assertIn(label + ":stderr-empty", labels)


if __name__ == "__main__":
    unittest.main()
