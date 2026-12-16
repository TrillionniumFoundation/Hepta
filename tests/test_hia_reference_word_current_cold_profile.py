"""Current cold topology regressions for the explicit guarded reference VMs."""
import copy
from hashlib import sha256
import json
from pathlib import Path
import struct
import subprocess
import sys
import unittest

from tools import hia_reference_word_current_cold_profile as profile

ROOT = Path(__file__).resolve().parents[1]
OPTIONS = dict(source_phase_profile=profile.original.SOURCE_FRAME_PROFILE,
               qualification_factory_profile=profile.original.QUALIFICATION_FACTORY_PROFILE)
PARENT_PLANS = (
    ("semantic-roots", 66897, "af063bc4094306e1181e410c0b76f873309f758ce68f1d67199f9094bcd192ea"),
    ("orchestration", 67084, "69e5657e6c323b4c0f1dc954e408b74fff6f706e8a409096fa969c5e07b0addd"),
    ("native-tools", 73133, "9a3eb3425132bf0cd87dfd522ca82d5649dc2da087aee8db2953050e3c9f66f5"),
    ("complete-vms", 16695, "7cad2f35f2d6caf0a9dde2c0bdc731b74d4fc8d5dd62543c7c849f126adbcf58"),
    ("inventories-0", 17563, "381fcd9e2e342a5ccde0c6fa9ef6076e85337dc43e03648e0f0f826704155fc2"),
    ("inventories-1", 17563, "02f59fd8facd82f6118c4bccc7941c6c8115ff3a60b53623b1f73f612d1ef504"),
    ("descriptor-and-entries", 8329, "7cc13f52e754bdaa6c233a06b5cfd22df2846ceb46840386f51f22baf422fca4"),
)


class CurrentReferenceWordProfileTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.parent = (ROOT / profile.original.BUNDLE_RECIPE).read_bytes()
        cls.current = (ROOT / profile.CURRENT_BUNDLE).read_bytes()
        cls.old_graph = profile.graph(ROOT, current=False, **OPTIONS)
        cls.new_graph = profile.graph(ROOT, **OPTIONS)

    def test_recipe_preserves_current_factory_and_sixty_phases(self):
        self.assertEqual(profile.inverse_recipe(self.current), self.parent)
        self.assertEqual(profile.compose_recipe(self.parent), self.current)
        self.assertEqual(profile.compose_recipe(self.current), self.current)
        self.assertEqual(self.parent[256:256 + 56 * 384], self.current[256:256 + 56 * 384])
        self.assertEqual(self.parent[256 + 56 * 384:256 + 116 * 384],
                         self.current[256 + 58 * 384:256 + 118 * 384])
        old_start, new_start = 256 + 116 * 384, 256 + 118 * 384
        changed = []
        for index in range(907):
            old = self.parent[old_start + index * 288:old_start + (index + 1) * 288]
            new = self.current[new_start + index * 288:new_start + (index + 1) * 288]
            if old != new:
                self.assertEqual(old[:8] + old[16:], new[:8] + new[16:])
                changed.append(struct.unpack_from("<Q", new, 8)[0])
        self.assertEqual(changed.count(56), 47)
        self.assertEqual(changed.count(57), 2)
        self.assertEqual(len(changed), 49)

    def test_recipe_rejects_changed_factory_phase_and_consumer(self):
        for offset in (256 + 55 * 384 + 64, 256 + 58 * 384 + 200,
                       256 + 118 * 384 + 24, len(self.current) - 1):
            with self.subTest(offset=offset):
                changed = bytearray(self.current)
                changed[offset] ^= 1
                with self.assertRaises(ValueError):
                    profile.inverse_recipe(bytes(changed))

    def test_original_graph_matches_frozen_complete_plan_pins(self):
        # Fixed predecessor pins remain valid after the normal serializer writes
        # the new plans to their normal output locations.
        self.assertEqual(len(self.old_graph.stages), len(PARENT_PLANS))
        metadata = {"stages": [], "publications": self.old_graph.publications}
        for stage, expected in zip(self.old_graph.stages, PARENT_PLANS):
            with self.subTest(stage=stage.name):
                raw = stage.p.pack()
                self.assertEqual((stage.name, len(raw), sha256(raw).hexdigest()), expected)
                metadata["stages"].append({"bindings": stage.bindings,
                    "publications": stage.publications, "publication_start": stage.publication_start,
                    "publication_count": len(stage.publications)})
        raw = json.dumps(metadata, sort_keys=True, separators=(",", ":")).encode()
        self.assertEqual((len(raw), sha256(raw).hexdigest()),
                         (35257, "62dcc7ee56d134576f1a4bf6f97da02acf5999e829a114efb815004d263ed9c6"))

    def test_added_vms_retain_old_operations_and_header_guards(self):
        for index, (old, new) in enumerate(zip(self.old_graph.stages, self.new_graph.stages)):
            if index == 3:
                self.assertEqual(new.p.nodes[:len(old.p.nodes)], old.p.nodes)
                self.assertEqual(new.bindings[:len(old.bindings)], old.bindings)
                self.assertEqual(len(new.bindings), len(old.bindings) + 2)
                appended = new.p.nodes[len(old.p.nodes):]
                calls = [row for _, row in appended if row["operation"] == 5]
                self.assertEqual(len(calls), 16)
                self.assertTrue(all(row["args"][2] == 20 for row in calls))
                guards = [row for _, row in appended if row["operation"] == 7
                          and row["args"][1:4] == [56, 8, 0]]
                self.assertEqual(len(guards), 4)
                continue
            self.assertEqual(new.p.nodes, old.p.nodes)
            restored = copy.deepcopy(new.bindings)
            for row in restored:
                if row["kind"] == 2 and row["index"] >= 66:
                    row["index"] -= 2
                if row.get("source") == profile.CURRENT_BUNDLE:
                    row["source"] = profile.original.BUNDLE_RECIPE
            self.assertEqual(restored, old.bindings)
        removed = {profile.original.artifact(row[0], row[1]) for row in profile.VM_ROWS}
        self.assertEqual([row for row in self.new_graph.publications if row["name"] not in removed],
                         self.old_graph.publications)
        self.assertLessEqual(max(len(stage.bindings) for stage in self.new_graph.stages), 64)

    def test_authority_and_preparation_have_complete_parent_inverses(self):
        authority = (ROOT / "docs/HIA_NATIVE_SOURCE_AUTHORITY.json").read_bytes()
        parent = profile.inverse_authority(authority)
        self.assertEqual(profile.pin(parent), profile.AUTHORITY_PIN)
        self.assertEqual(profile.compose_authority(parent), authority)
        self.assertEqual(set(json.loads(authority)["paths"]) - set(json.loads(parent)["paths"]),
                         {profile.CURRENT_BUNDLE})
        prepare = (ROOT / "tools/hia_native_cold_prepare.py").read_bytes()
        self.assertEqual(profile.pin(profile.inverse_prepare(prepare)), profile.PREPARE_PIN)

    def test_current_base_caller_retains_both_complete_prior_versions(self):
        current = (ROOT / "tools/hia_native_cold_prepare.py").read_bytes()
        self.assertEqual(profile.pin(current), profile.PREPARE_CURRENT_BASE_PIN)
        before, after = profile.NDU_PREPARE_CHOICES
        self.assertEqual(current.count(after), 1)
        previous = current.replace(after, before, 1)
        self.assertEqual(profile.pin(previous), profile.PREPARE_REFERENCE_PIN)
        self.assertEqual(previous.count(before), 1)
        self.assertEqual(previous.replace(before, after, 1), current)
        retained = profile.inverse_prepare(previous)
        self.assertEqual(profile.pin(retained), profile.PREPARE_PIN)
        self.assertEqual(profile.inverse_prepare(retained), retained)
        self.assertEqual(profile.inverse_prepare(current), retained)

    def test_current_base_caller_rejects_unreviewed_selection_and_body_changes(self):
        current = (ROOT / "tools/hia_native_cold_prepare.py").read_bytes()
        before, after = profile.NDU_PREPARE_CHOICES
        previous = current.replace(after, before, 1)
        retained = profile.inverse_prepare(previous)
        mutations = (
            (b'timeout=120, child_env=None', b'timeout=121, child_env=None'),
            (b'timeout=30, child_env={"PATH": ""}', b'timeout=31, child_env={"PATH": ""}'),
            (b'assert head == args.base', b'assert head != args.base'),
            (b'[*ndu_arguments, "--check"]', b'[*ndu_arguments, "--check", "--other"]'),
        )
        for label, raw in (("retained", retained), ("reference", previous), ("current-base", current)):
            with self.subTest(version=label, mutation="trailing-byte"):
                with self.assertRaises(ValueError):
                    profile.inverse_prepare(raw + b"\n")
            for old, new in mutations:
                with self.subTest(version=label, mutation=old):
                    self.assertEqual(raw.count(old), 1)
                    with self.assertRaises(ValueError):
                        profile.inverse_prepare(raw.replace(old, new, 1))
        variants = (
            b'choices=("current-base-ndu-v1", "current-composition-ndu-v1")',
            b'choices=("current-composition-ndu-v1", "current-base-ndu-v1", "extra")',
            b'choices=("current-composition-ndu-v1", "current-base-ndu-v1", "current-base-ndu-v1")',
        )
        for variant in variants:
            with self.subTest(selection=variant), self.assertRaises(ValueError):
                profile.inverse_prepare(current.replace(after, variant, 1))
        addition = profile.PREPARE_ADDITIONS[0].encode()
        self.assertEqual(current.count(addition), 1)
        moved = current.replace(addition, b"", 1) + addition
        with self.assertRaises(ValueError):
            profile.inverse_prepare(moved)

    def test_cli_requires_current_frame_and_factory_profiles(self):
        base = [sys.executable, "-B", str(ROOT / "tools/hia_native_cold_prepare.py"),
                "--source", str(ROOT), "--base", "unused", "--preseed", "unused",
                "--output", "unused", "--reference-vm-profile", profile.PROFILE]
        for extra in ([], ["--source-phase-profile", profile.original.SOURCE_FRAME_PROFILE]):
            with self.subTest(extra=extra):
                process = subprocess.run(base + extra, capture_output=True, timeout=10)
                self.assertEqual(process.returncode, 2)
                self.assertIn(b"requires the current source-phase and factory profiles", process.stderr)


if __name__ == "__main__":
    unittest.main()
