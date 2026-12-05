"""Complete frontend predecessor retention and explicit guarded-VM topology."""
from pathlib import Path
import json
import struct
import unittest
from tools import generate_hia_cold_toolchain_build as original
from tools import hia_front_word_c2_profile as current
from tools import hia_native_front_word_c2_prepare as prepare
from tools import hia_native_cold_prepare as prior_prepare
from tools import hia_c2_source_history as history
from tests.hia_front_word_c2_retained_scope import scope
from tests.test_hia_c2_source_history import C2SourceHistoryTests

ROOT = Path(__file__).resolve().parents[1]
RetainedFrontendProfileTests = scope("front_profile")["CurrentFrontendC2ProfileTests"]


class CombinedFrontendWordC2ProfileTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.parent = (ROOT / current.front.CURRENT_BUNDLE).read_bytes()
        cls.bundle = (ROOT / current.CURRENT_BUNDLE).read_bytes()
        cls.authority = (ROOT / "docs/HIA_NATIVE_SOURCE_AUTHORITY.json").read_bytes()
        cls.prior = current.graph(ROOT, current=False)
        cls.selected = current.graph(ROOT, current=True)

    def test_complete_frontend_bundle_and_authority_inverses(self):
        self.assertEqual(current.pin(self.parent), current.FRONT_BUNDLE_PIN)
        self.assertEqual(current.compose_recipe(self.parent), self.bundle)
        self.assertEqual(current.compose_recipe(self.bundle), self.bundle)
        self.assertEqual(current.inverse_recipe(self.bundle), self.parent)
        self.assertEqual(current.pin(current.inverse_authority(self.authority)), current.FRONT_AUTHORITY_PIN)
        self.assertEqual(current.compose_authority(self.authority), self.authority)
        self.assertEqual(len(json.loads(self.authority)["paths"]), 1910)
        self.assertEqual(current.pin(current.complete_common_authority(self.authority)), current.front.AUTHORITY_PIN)

    def test_all_57_roots_60_phases_and_original_limits_remain(self):
        self.assertEqual(struct.unpack_from("<3Q", self.bundle, 16), (59, 60, 907))
        end = 256 + 57 * 384
        self.assertEqual(self.bundle[256:end], self.parent[256:end])
        self.assertEqual(self.bundle[end + 768:end + 768 + 60 * 384], self.parent[end:end + 60 * 384])
        self.assertEqual(self.bundle[40:96], self.parent[40:96])
        self.assertEqual(self.bundle[112:256], self.parent[112:256])
        self.assertEqual(original.phase_sources(self.bundle), original.phase_sources(self.parent))
        meta = json.loads(history.metadata_predecessor((ROOT / "docs/HIA_NATIVE_SELFHOST_METADATA.json").read_bytes()))["native_cold_qualification"]
        self.assertEqual((meta["qualification_wall_limit_seconds"], meta["cleanup_wall_limit_seconds"]), (180, 3))
        self.assertEqual(len(meta["phase_plan_catalog"]), 60)
        self.assertEqual(sum(row["node_count"] for row in meta["phase_plan_catalog"]), 479882)
        self.assertEqual(len(meta["checks"]), 14)

    def test_only_47_vm_and_two_30m_role_fields_change(self):
        start = 256 + (57 + 60) * 384
        counts = {"vm": 0, "vm_30m": 0}
        for index in range(907):
            old = self.parent[start + index * 288:start + (index + 1) * 288]
            new = self.bundle[start + 768 + index * 288:start + 768 + (index + 1) * 288]
            kind, role = struct.unpack_from("<2Q", old)
            size = struct.unpack_from("<Q", old, 24)[0]
            alias = old[160:160 + size].decode("ascii")
            selected = next((row for row in current.VM_ROWS
                             if kind == 0 and role == row[3] and alias == row[4]), None)
            if selected:
                inverse = bytearray(new)
                struct.pack_into("<Q", inverse, 8, role)
                self.assertEqual(bytes(inverse), old)
                self.assertEqual(struct.unpack_from("<Q", new, 8)[0], selected[0])
                counts[alias] += 1
            else:
                self.assertEqual(new, old)
        self.assertEqual(counts, {"vm": 47, "vm_30m": 2})

    def test_prior_vm_frontend_current_roots_phases_and_extents_cannot_change(self):
        for at in (16, 96, 256 + 7 * 384 + 192, 256 + 55 * 384 + 64,
                   256 + 57 * 384 + 24, 256 + 58 * 384 + 64,
                   256 + 59 * 384 + 104, 256 + (59 + 60) * 384 + 8):
            raw = bytearray(self.bundle); raw[at] ^= 1
            with self.subTest(at=at), self.assertRaises(ValueError):
                current.inverse_recipe(bytes(raw))
        for raw in (self.bundle[:-1], self.bundle + b"\0", b"HIAQBT01" + bytes(248)):
            with self.assertRaises(ValueError):
                current.inverse_recipe(raw)

    def test_every_extension_member_and_whole_prior_authority_are_required(self):
        value = json.loads(self.authority)
        for path in (*current.EXTRA_SOURCES, *current.front.EXTRA_SOURCES):
            changed = dict(value, paths=[p for p in value["paths"] if p != path])
            with self.subTest(path=path), self.assertRaises(ValueError):
                current.inverse_authority((json.dumps(changed, indent=2) + "\n").encode())
        changed = dict(value, paths=sorted([*value["paths"], "examples/hia_bootstrap/unregistered.hepta"]))
        with self.assertRaises(ValueError):
            current.inverse_authority((json.dumps(changed, indent=2) + "\n").encode())
        changed = dict(value, paths=sorted([p for p in value["paths"] if p != current.EXTRA_SOURCES[0]]
                                          + [current.EXTRA_SOURCES[0] + ".relabel"]))
        with self.assertRaises(ValueError):
            current.inverse_authority((json.dumps(changed, indent=2) + "\n").encode())
        with self.assertRaises(ValueError):
            current.inverse_authority(self.authority + b"\n")

    def test_all_prior_nodes_bindings_and_publications_are_retained(self):
        self.assertEqual(len(self.prior.stages), 7)
        self.assertEqual(len(self.selected.stages), 7)
        added = {original.artifact(index, name) for index, name, *_ in current.VM_ROWS}
        self.assertEqual([row for row in self.selected.publications if row["name"] not in added], self.prior.publications)
        for before, after in zip(self.prior.stages, self.selected.stages):
            self.assertEqual(before.name, after.name)
            if before.name == "complete-vms":
                self.assertEqual(after.p.nodes[:len(before.p.nodes)], before.p.nodes)
                self.assertEqual(after.bindings[:len(before.bindings)], before.bindings)
                self.assertEqual(after.publications[:len(before.publications)], before.publications)
                self.assertEqual([row["name"] for row in after.publications[len(before.publications):]], sorted(added))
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
                            item["source"] = current.front.CURRENT_BUNDLE
                        result.append(item)
                    return result
                self.assertEqual(normalize(before.bindings, self.prior), normalize(after.bindings, self.selected))
        self.assertEqual(self.selected.combined_bundle_uses, 1)
        self.assertLessEqual(max(len(stage.bindings) for stage in self.selected.stages), 64)

    def test_private_vm_author_preserves_old_scope_and_all_native_sources(self):
        before = dict(vars(current.reference))
        fn = current.appended_vm_author()
        self.assertEqual(vars(current.reference), before)
        self.assertIsNot(fn.__globals__, vars(current.reference))
        self.assertEqual(current.reference.VM_ROWS[0][0], 55)
        self.assertEqual(current.VM_ROWS[0][0], 57)
        sources = {row["source"] for row in self.selected.stages[3].bindings if row["kind"] == 1}
        for path in (*[row["output"] for row in current.reference.words.PROFILES.values()],
                     *[original.BOOT + current.front.front.selected_role(role) + ".hepta"
                       for role in current.front.front.PARENTS]):
            self.assertIn(path, sources)
        for path in (original.BOOT + "owned_reference.hepta", original.BOOT + "cold_export_reference_vm.hepta"):
            self.assertIn(path, sources)

    def test_original_preparation_full_source_globals_and_ast_are_retained(self):
        before = dict(vars(prior_prepare))
        fn = prepare.preparation_function()
        self.assertEqual(current.pin(Path(prior_prepare.__file__).read_bytes()), current.PREPARE_PIN)
        self.assertEqual(vars(prior_prepare), before)
        self.assertIsNot(fn.__globals__, vars(prior_prepare))
        self.assertEqual({key for key in before if fn.__globals__[key] is not before[key]}, {"main"})


if __name__ == "__main__":
    unittest.main()
