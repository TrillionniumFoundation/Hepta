"""The derived construction frontend does not replace any original trust root."""
import struct
import unittest

from tools.generate_hia_cold_toolchain_build import (
    ROOT, BOOTSTRAP, COLD_ASSEMBLY, FRONT, Build, stage_semantic,
)


class ColdConstructionFrontTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.build = Build(ROOT)
        stage_semantic(cls.build)
        cls.stage = cls.build.stages[0]
        cls.rows = cls.stage.p.describe()

    def test_original_four_root_equalities_and_published_paths_remain(self):
        labels = {row["label"] for row in self.rows if row["operation"] == 6}
        for name in ("generic-filter", "v1", "assembly", "projector"):
            self.assertIn("bootstrap-" + name + "-entire-image-equality", labels)
        publications = {row["name"]: row for row in self.build.publications}
        for name in BOOTSTRAP[:4]:
            self.assertEqual(publications[name]["path"], name)
            self.assertEqual(publications[name]["flags"], 1)
        self.assertEqual(publications[COLD_ASSEMBLY]["path"], "")
        self.assertEqual(publications[COLD_ASSEMBLY]["flags"], 0)
        self.assertEqual(self.stage.A, self.stage.bound[(0, 0)])

    def test_each_extra_emission_uses_the_same_current_projected_wire(self):
        calls = {row["label"]: row for row in self.rows if row["operation"] == 5}
        labels = {row["label"] for row in self.rows}
        for role in FRONT:
            profile = "word" if role.startswith("seed_front_bulk/") else "v1"
            original = calls[role + ":independent-" + profile + "-machine-emission"]
            derived = calls[role + ":derived-cold-frontend-machine-emission"]
            self.assertEqual(original["args"][1], derived["args"][1])
            self.assertEqual(derived["args"][0], self.stage.seeds["cold-bulk-word"])
            self.assertIn(derived["label"] + ":exit-zero", labels)
            self.assertIn(derived["label"] + ":stderr-empty", labels)
            self.assertEqual(calls[role + ":actual-source-to-Core"]["args"][0],
                             self.stage.bound[(0, 0)])
        # Only data framing is literal; no machine-image fixture is embedded.
        for raw, row in self.stage.p.nodes:
            if row["operation"] == 2:
                words = struct.unpack_from("<4Q", raw)
                payload = raw[32 + words[2] * 8:]
                self.assertFalse(payload.startswith(b"\x7fELF"))

    def test_later_construction_uses_the_derived_temporary_publication(self):
        stage = self.build.stage("test-following-stage").semantic_roots()
        row = next(row for row in stage.bindings if row["alias"] == COLD_ASSEMBLY)
        self.assertEqual(row["kind"], 2)
        self.assertEqual(row["index"], self.build.by_publication[COLD_ASSEMBLY])
        self.assertEqual(stage.A, stage.bound[(2, row["index"])])
        self.assertNotIn(BOOTSTRAP[0], [row["alias"] for row in stage.bindings])

    def test_post_bootstrap_sha_rebuild_has_no_prior_stage_dependency(self):
        from tools.generate_hia_cold_source_bootstrap import independent_roots
        from tools.generate_hia_cold_toolchain_build import cold_sha
        build = Build(ROOT, plan_prefix="examples/hia_bootstrap/cold_source_bootstrap_plans/")
        stage = independent_roots(build.stage("source-bootstrap"))
        cold_sha(stage)
        sources = {row["source"] for row in stage.bindings if row["kind"] == 1}
        self.assertIn("examples/hia_bootstrap/seed_cold_endian_shift_backend.hepta", sources)
        self.assertFalse(any(row["kind"] == 2 for row in stage.bindings))
        calls = {row["label"]: row for row in stage.p.describe() if row["operation"] == 5}
        original = calls["seed_cold_endian_shift_backend:independent-v1-machine-emission"]
        self.assertEqual(original["args"][0], stage.bound[(0, 2)])
        fast = calls["cold_sha256_nonalias_rolling:independent-cold-endian-shift-machine-emission"]
        self.assertEqual(fast["args"][0], stage.seeds["cold-endian-shift"])
        self.assertEqual(stage.A, stage.bound[(0, 0)])

    def test_independent_post_cold_root_selection_and_duplicate_refusal(self):
        other = Build(ROOT, plan_prefix="examples/hia_bootstrap/cold_source_bootstrap_plans/")
        stage = other.stage("source-bootstrap").semantic_roots()
        self.assertEqual(stage.A, stage.bound[(0, 0)])
        self.assertNotIn(COLD_ASSEMBLY, [row["alias"] for row in stage.bindings])
        with self.assertRaises(ValueError):
            self.stage.frontend_pair(FRONT[0], "word")
        with self.assertRaises(ValueError):
            stage.frontend_pair("unreviewed_frontend", "word")


if __name__ == "__main__":
    unittest.main()
