"""Complete c2 inverses and explicit frontend-only native construction topology."""
from pathlib import Path
from hashlib import sha256
import json
import struct
import unittest
from tools import generate_hia_cold_toolchain_build as original
from tools import hia_front_inline_c2_profile as current
from tools import hia_native_front_inline_c2_prepare as prepare
from tools import hia_native_cold_prepare as prior_prepare

ROOT = Path(__file__).resolve().parents[1]


class CurrentFrontendC2ProfileTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.parent = (ROOT / original.BUNDLE_RECIPE).read_bytes()
        cls.bundle = (ROOT / current.CURRENT_BUNDLE).read_bytes()
        cls.authority = (ROOT / "docs/HIA_NATIVE_SOURCE_AUTHORITY.json").read_bytes()
        cls.prior = current.graph(ROOT, current=False)
        cls.selected = current.graph(ROOT, current=True)

    def test_complete_fixed_parent_recipe_and_authority_inverses(self):
        self.assertEqual(current.pin(self.parent), current.BUNDLE_PIN)
        self.assertEqual(current.compose_recipe(self.parent), self.bundle)
        self.assertEqual(current.compose_recipe(self.bundle), self.bundle)
        self.assertEqual(current.inverse_recipe(self.bundle), self.parent)
        self.assertEqual(current.pin(current.inverse_authority(self.authority)), current.AUTHORITY_PIN)
        self.assertEqual(current.compose_authority(self.authority), self.authority)
        self.assertEqual(len(json.loads(self.authority)["paths"]), 1907)
        original53 = original.original_qualification_recipe(current.inverse_recipe(self.bundle))
        self.assertEqual(sha256(original53).hexdigest(), original.ORIGINAL_QUALIFICATION_RECIPE_SHA256)

    def test_all_55_roots_all_60_phases_and_original_budgets_are_retained(self):
        self.assertEqual(struct.unpack_from("<3Q", self.bundle, 16), (57, 60, 907))
        end = 256 + 55 * 384
        self.assertEqual(self.bundle[256:end], self.parent[256:end])
        self.assertEqual(self.bundle[end + 768:end + 768 + 60 * 384], self.parent[end:end + 60 * 384])
        self.assertEqual(self.bundle[40:96], self.parent[40:96])
        self.assertEqual(self.bundle[112:256], self.parent[112:256])
        self.assertEqual(original.phase_sources(self.bundle), original.phase_sources(self.parent))
        metadata = json.loads((ROOT / "docs/HIA_NATIVE_SELFHOST_METADATA.json").read_bytes())
        qualification = metadata["native_cold_qualification"]
        self.assertEqual(qualification["qualification_wall_limit_seconds"], 180)
        self.assertEqual(qualification["cleanup_wall_limit_seconds"], 3)
        self.assertEqual(len(qualification["phase_plan_catalog"]), 60)
        self.assertEqual(sum(row["node_count"] for row in qualification["phase_plan_catalog"]), 479882)
        self.assertEqual(len(qualification["checks"]), 14)

    def test_only_exact_104_frontend_aliases_change(self):
        old_start = 256 + (55 + 60) * 384
        counts = {"assembly": 0, "projector": 0}
        for i in range(907):
            before = self.parent[old_start + i * 288:old_start + (i + 1) * 288]
            after = self.bundle[old_start + 768 + i * 288:old_start + 768 + (i + 1) * 288]
            kind, role = struct.unpack_from("<2Q", before)
            size = struct.unpack_from("<Q", before, 24)[0]
            alias = before[160:160 + size].decode("ascii")
            expected = next((row for row in current.FRONT_ROWS
                             if kind == 0 and role == row[2] and alias == row[3]), None)
            if expected:
                inverse = bytearray(after)
                struct.pack_into("<Q", inverse, 8, role)
                self.assertEqual(bytes(inverse), before)
                self.assertEqual(struct.unpack_from("<Q", after, 8)[0], expected[0])
                counts[alias] += 1
            else:
                self.assertEqual(after, before)
        self.assertEqual(counts, {"assembly": 52, "projector": 52})

    def test_changed_original_or_current_bundle_fields_are_refused(self):
        for at in (16, 96, 256 + 7 * 384 + 192, 256 + 53 * 384 + 64,
                   256 + 55 * 384 + 24, 256 + 56 * 384 + 64,
                   256 + 57 * 384 + 104, 256 + (57 + 60) * 384 + 8):
            bad = bytearray(self.bundle)
            bad[at] ^= 1
            with self.subTest(at=at), self.assertRaises(ValueError):
                current.inverse_recipe(bytes(bad))
        for raw in (self.bundle[:-1], self.bundle + b"\0", b"HIAQBT01" + bytes(248)):
            with self.assertRaises(ValueError):
                current.inverse_recipe(raw)

    def test_partial_same_count_and_unrelated_authority_changes_are_refused(self):
        value = json.loads(self.authority)
        variants = [dict(value, paths=value["paths"][:-1]),
                    dict(value, paths=sorted([*value["paths"], "examples/hia_bootstrap/undeclared.hepta"])),
                    dict(value, paths=sorted([p for p in value["paths"] if p != current.EXTRA_SOURCES[0]]
                                            + [current.EXTRA_SOURCES[0] + ".relabel"]))]
        for changed in variants:
            with self.assertRaises(ValueError):
                current.inverse_authority((json.dumps(changed, indent=2) + "\n").encode())
        with self.assertRaises(ValueError):
            current.inverse_authority(self.authority + b"\n")

    def test_every_original_plan_node_publication_and_binding_is_preserved(self):
        self.assertEqual(len(self.prior.stages), 7)
        self.assertEqual(len(self.selected.stages), 7)
        additional = {original.artifact(index, name) for index, name, *_ in current.FRONT_ROWS}
        self.assertEqual([row for row in self.selected.publications if row["name"] not in additional],
                         self.prior.publications)
        for before, after in zip(self.prior.stages, self.selected.stages):
            self.assertEqual(before.name, after.name)
            if before.name == "complete-vms":
                self.assertEqual(after.p.nodes[:len(before.p.nodes)], before.p.nodes)
                self.assertEqual(after.bindings[:len(before.bindings)], before.bindings)
                self.assertEqual(after.publications[:len(before.publications)], before.publications)
                self.assertEqual([row["name"] for row in after.publications[len(before.publications):]],
                                 sorted(additional))
                self.assertGreater(len(after.p.nodes), len(before.p.nodes))
            else:
                self.assertEqual(before.p.pack(), after.p.pack())
                def normalize(rows, build):
                    result = []
                    for row in rows:
                        item = dict(row)
                        if item["kind"] == 2:
                            item["index"] = build.publications[item["index"]]["name"]
                        if item.get("source") == current.CURRENT_BUNDLE:
                            item["source"] = original.BUNDLE_RECIPE
                        result.append(item)
                    return result
                self.assertEqual(normalize(before.bindings, self.prior), normalize(after.bindings, self.selected))
        self.assertEqual(self.selected.front_bundle_uses, 1)
        self.assertLessEqual(max(len(stage.bindings) for stage in self.selected.stages), 64)

    def test_ten_frontends_use_original_native_projection_and_fresh_cold_backend(self):
        stage = self.selected.stages[3]
        prior = self.prior.stages[3]
        self.assertEqual(stage.name, "complete-vms")
        expected = [current.front.selected_role(role) for role in current.front.PARENTS]
        calls = {row["label"]: row for row in stage.p.describe() if row["operation"] == 5}
        for role in expected:
            self.assertNotIn(role, prior.flats)
            self.assertIn(original.BOOT + role + ".hepta",
                          [row["source"] for row in stage.bindings if row["kind"] == 1])
            self.assertEqual(calls[role + ":independent-cold-bulk-word-machine-emission"]["args"][0],
                             stage.seeds["cold-bulk-word"])
            self.assertEqual(calls[role + ":actual-source-to-Core"]["args"][0], stage.A)
        self.assertEqual(len(current.EXTRA_SOURCES), 9)
        self.assertFalse(any("reference_word" in path or "vm_word" in path for path in current.EXTRA_SOURCES))

    def test_prior_preparation_bytes_globals_and_complete_AST_are_retained(self):
        before = dict(vars(prior_prepare))
        function = prepare.preparation_function()
        self.assertEqual(current.pin(Path(prior_prepare.__file__).read_bytes()), current.PREPARE_PIN)
        self.assertEqual(vars(prior_prepare), before)
        self.assertIsNot(function.__globals__, vars(prior_prepare))
        self.assertEqual({key for key in before if function.__globals__[key] is not before[key]}, {"main"})


if __name__ == "__main__":
    unittest.main()
