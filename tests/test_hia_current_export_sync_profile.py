"""Complete source/plan controls. These tests execute no native target."""
from __future__ import annotations
from copy import deepcopy
import ast
import json
from pathlib import Path
from types import SimpleNamespace
import unittest

from tools import hia_current_export_sync_profile as profile


class CurrentExportSyncControls(unittest.TestCase):
    def test_complete_retained_normal_entries_reconstructed(self):
        for kind, (target, parent, _) in profile.WRAPPERS.items():
            with self.subTest(kind=kind):
                old = (profile.ROOT / parent).read_bytes()
                actual = (profile.ROOT / target).read_bytes()
                self.assertEqual(profile.wrapper_source(kind, old), actual)
                self.assertEqual(profile.inverse_wrapper(kind, actual), old)

    def test_unrelated_prepare_budget_change_rejected(self):
        raw = (profile.ROOT / profile.PREPARE_PATH).read_bytes()
        self.assertIn(b'"qualification_wall_limit_seconds": 180', raw)
        with self.assertRaises(ValueError):
            profile.inverse_wrapper("prepare", raw.replace(
                b'"qualification_wall_limit_seconds": 180', b'"qualification_wall_limit_seconds": 181', 1))

    def test_unrelated_worker_module_change_rejected(self):
        raw = (profile.ROOT / profile.WORKER_PATH).read_bytes()
        with self.assertRaises(ValueError):
            profile.inverse_wrapper("worker", raw.replace(b"tools.generate_hia_sqlite_connection", b"tools.omitted_sqlite_connection", 1))

    def test_explicit_profile_required_and_preseed_retained(self):
        raw = (profile.ROOT / profile.PREPARE_PATH).read_text()
        self.assertIn('"--source-export-profile", required=True, choices=("current-source-export-batched-sync-v1",)', raw)
        self.assertIn('report["source_export_profile"] = args.source_export_profile', raw)
        self.assertNotIn("--without-entry", raw)
        self.assertEqual(set(profile.WRAPPERS), {"prepare", "worker"})
        self.assertNotIn(profile.previous.PRESEED_PATH, profile.WRAPPERS)

    def test_complete_source_authority_inverse(self):
        for name, cold in ((profile.AUTHORITY, False), (profile.COLD_FILES, True)):
            with self.subTest(cold=cold):
                old = (profile.ROOT / name).read_bytes()
                old = profile.predecessor_catalog(old, cold=cold)
                new = profile.compose_catalog(old, cold=cold)
                self.assertEqual(profile.predecessor_catalog(new, cold=cold), old)
                self.assertEqual(profile.compose_catalog(new, cold=cold), new)
                field = "files" if cold else "paths"
                a, b = json.loads(old)[field], json.loads(new)[field]
                self.assertEqual(b, sorted([*a, profile.EXPORTER]))
                self.assertIn(profile.OLD_EXPORTER, b)
                self.assertEqual(len(b), 1922 if cold else 1923)

    def test_extra_duplicate_and_missing_source_are_rejected(self):
        old = (profile.ROOT / profile.AUTHORITY).read_bytes()
        value = json.loads(profile.compose_catalog(old))
        for change in (lambda xs: sorted([*xs, "tools/unreviewed.py"]),
                       lambda xs: sorted([*xs, profile.EXPORTER]),
                       lambda xs: [x for x in xs if x != profile.OLD_EXPORTER]):
            bad = dict(value, paths=change(value["paths"]))
            with self.assertRaises(ValueError):
                profile.predecessor_catalog(profile.document(bad))

    def test_unrelated_retained_authority_member_is_rejected(self):
        value = json.loads(profile.compose_catalog((profile.ROOT / profile.AUTHORITY).read_bytes()))
        index = next(i for i, name in enumerate(value["paths"])
                     if name not in (profile.OLD_EXPORTER, profile.EXPORTER))
        value["paths"][index] = "unknown.hepta"
        value["paths"].sort()
        with self.assertRaises(ValueError):
            profile.predecessor_catalog(profile.document(value))

    def test_complete_original_ndu_source_inverse(self):
        raw = (profile.ROOT / "tools/hia_current_emit64_ndu_profile.py").read_bytes()
        before = profile.previous.selected_ndu_source(raw)
        after = profile.selected_ndu_source(raw)
        self.assertEqual(after.count(b"    expected_paths = 1923\n"), 1)
        self.assertEqual(after.replace(b"    expected_paths = 1923\n", b"    expected_paths = 1922\n", 1), before)
        a, b = ast.parse(before), ast.parse(after)
        fa = {x.name: ast.dump(x) for x in a.body if isinstance(x, ast.FunctionDef)}
        fb = {x.name: ast.dump(x) for x in b.body if isinstance(x, ast.FunctionDef)}
        self.assertEqual([k for k in fa if fa[k] != fb[k]], ["checked_observation"])

    def test_complete_exporter_and_original_core_relation(self):
        capture = profile.ndu.Capture(profile.ROOT)
        try:
            relation = profile.exporter_relation(capture)
            self.assertEqual(relation["changed_functions"], ["files", "walk"])
            self.assertTrue(relation["whole_original_core_reconstructed"])
        finally:
            capture.verify()

    def test_real_stage_uses_new_source_and_original_emission_profile(self):
        build = profile.CurrentBuild(profile.ROOT)
        stage = build.stage("orchestration")
        stage.source(profile.OLD_EXPORTER)
        self.assertEqual(build.exporter_uses, 1)
        self.assertEqual([row["source"] for row in stage.bindings if row["kind"] == 1], [profile.EXPORTER])
        self.assertEqual(stage.operational_profile("cold_source_export"), "cold-bulk-word")

    @staticmethod
    def fixture():
        stages = []
        names = ("semantic-roots", "orchestration", "native-tools", "complete-vms", "inventories", "more", "descriptor-and-entries")
        for i, name in enumerate(names):
            packet = SimpleNamespace(nodes=[i], pack=lambda i=i: bytes((i,)))
            bindings = [{"kind": 1, "source": profile.OLD_EXPORTER}] if i == 1 else []
            stages.append(SimpleNamespace(index=i, name=name, publication_start=i,
                publications=[{"name": name}], bindings=bindings, p=packet))
        before = SimpleNamespace(stages=stages, publications=[1, 2, 3], by_publication={"x": 0}, argument_driver_uses=1)
        after = deepcopy(before)
        after.stages[1].bindings[0]["source"] = profile.EXPORTER
        after.exporter_uses = 1
        return before, after

    def test_only_one_binding_changes_in_complete_plan_relation(self):
        before, after = self.fixture()
        result = profile.graph_relation(before, after)
        self.assertEqual(result["source_substitutions"], 1)
        self.assertEqual((result["whole_cold_work_seconds"], result["whole_cold_cleanup_seconds"]), (180, 3))
        self.assertEqual(result["qualification_phases"], 60)
        self.assertEqual(result["qualification_bindings"], 907)

    def test_missing_exporter_and_journal_substitutions_rejected(self):
        for field in ("exporter_uses", "argument_driver_uses"):
            before, after = self.fixture()
            setattr(after, field, 0)
            with self.assertRaises(ValueError):
                profile.graph_relation(before, after)

    def test_any_unrelated_native_node_or_publication_rejected(self):
        before, after = self.fixture()
        after.stages[0].p.nodes.append(123)
        with self.assertRaises(ValueError):
            profile.graph_relation(before, after)
        before, after = self.fixture()
        after.publications.append(4)
        with self.assertRaises(ValueError):
            profile.graph_relation(before, after)

    def test_complete_generate_function_inverse_compiles(self):
        function = profile.previous.retained_function("generate", {},
            (*profile.previous.GENERATE_EDITS, *profile.GENERATE_EDITS))
        self.assertEqual(function.__name__, "generate")


if __name__ == "__main__":
    unittest.main()
