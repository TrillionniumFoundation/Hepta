"""Whole-profile source controls; no native or cold qualification is inferred."""
from copy import deepcopy
import ast
import json
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from tools import hia_current_argument_journal_profile as profile


class CurrentArgumentJournalSourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root = Path(__file__).resolve().parents[1]
        arguments = {"source_phase_profile": profile.original.SOURCE_FRAME_PROFILE,
                     "qualification_factory_profile": profile.original.QUALIFICATION_FACTORY_PROFILE}
        cls.before = profile.previous.graph(cls.root, **arguments)
        cls.after = profile.graph(cls.root, **arguments)

    def test_complete_actual_selected_source_capture_and_core_inverse(self):
        captured = profile.previous.previous.ndu.Capture(self.root)
        try:
            raw = profile.selected_authority(captured)
            self.assertEqual(len(profile.component.parse_native_source_authority(raw)), 1922)
            proof = profile.driver_relation(captured)
            self.assertEqual((proof["retained_functions"], proof["blocks"], proof["operations"]),
                             (74, 1292, 6544))
            self.assertTrue(proof["full_source_inverse"] and proof["full_core_inverse"])
        finally:
            captured.verify()

    def test_complete_catalog_inverse_retains_predecessor(self):
        for cold, name in ((False, profile.AUTHORITY), (True, profile.COLD_FILES)):
            raw = (self.root / name).read_bytes()
            before = profile.predecessor_catalog(raw, cold=cold)
            field = "files" if cold else "paths"
            with self.subTest(cold=cold):
                self.assertEqual(profile.compose_catalog(before, cold=cold), raw)
                self.assertEqual(profile.compose_catalog(raw, cold=cold), raw)
                self.assertEqual(set(json.loads(raw)[field]) - set(json.loads(before)[field]), {profile.DRIVER})
                self.assertIn(profile.OLD_DRIVER, json.loads(before)[field])
                self.assertEqual(len(json.loads(raw)[field]), 1921 if cold else 1922)

    def test_catalog_duplicate_unknown_and_removed_old_source_refused(self):
        raw = (self.root / profile.AUTHORITY).read_bytes()
        for kind in ("duplicate", "extra-field", "remove-old", "replace-other"):
            value = json.loads(raw)
            if kind == "duplicate":
                value["paths"].append(value["paths"][0])
            elif kind == "extra-field":
                value["unreviewed"] = True
            elif kind == "remove-old":
                value["paths"].remove(profile.OLD_DRIVER)
            else:
                value["paths"][0] += ".changed"
                value["paths"].sort()
            with self.subTest(kind=kind), self.assertRaises(ValueError):
                profile.predecessor_catalog(profile.document(value))

    def test_all_seven_native_plans_and_publications_unchanged(self):
        relation = profile.graph_relation(self.before, self.after)
        self.assertEqual(relation["additional_native_calls"], 0)
        self.assertEqual(relation["source_substitutions"], 1)
        self.assertEqual((relation["qualification_roots"], relation["qualification_phases"],
                          relation["qualification_bindings"]), (60, 60, 907))
        self.assertEqual((relation["whole_cold_work_seconds"], relation["whole_cold_cleanup_seconds"]), (180, 3))
        self.assertTrue(all(old.p.pack() == new.p.pack() for old, new in zip(self.before.stages, self.after.stages)))
        self.assertEqual(self.before.publications, self.after.publications)

    def test_only_actual_orchestration_source_binding_changes(self):
        pairs = [(old, new) for old_stage, new_stage in zip(self.before.stages, self.after.stages)
                 for old, new in zip(old_stage.bindings, new_stage.bindings) if old != new]
        self.assertEqual(len(pairs), 1)
        old, new = pairs[0]
        self.assertEqual(old["source"], profile.OLD_DRIVER)
        self.assertEqual(new, dict(old, source=profile.DRIVER))
        stage = next(item for item in self.after.stages if item.name == "orchestration")
        self.assertEqual(stage.profile("cold_qualification_driver"), "cold-bulk-word")

    def test_native_plan_mutation_refused(self):
        changed = deepcopy(self.after)
        raw, metadata = changed.stages[0].p.nodes[0]
        mutable = bytearray(raw)
        mutable[-1] ^= 1
        changed.stages[0].p.nodes[0] = bytes(mutable), metadata
        with self.assertRaises(ValueError):
            profile.graph_relation(self.before, changed)

    def test_missing_or_unrelated_binding_change_refused(self):
        for kind in ("missing", "unrelated"):
            changed = deepcopy(self.after)
            if kind == "missing":
                stage = next(item for item in changed.stages if item.name == "orchestration")
                next(row for row in stage.bindings if row.get("source") == profile.DRIVER)["source"] = profile.OLD_DRIVER
            else:
                changed.stages[0].bindings[0]["alias"] += "-changed"
            with self.subTest(kind=kind), self.assertRaises(ValueError):
                profile.graph_relation(self.before, changed)

    def test_all_qualification_recipe_records_are_original(self):
        raw = (self.root / profile.CURRENT_BUNDLE).read_bytes()
        original = (self.root / profile.previous.reference.CURRENT_BUNDLE).read_bytes()
        self.assertEqual(raw, profile.previous.compose_recipe(original))
        self.assertEqual(len(profile.original.phase_sources(raw)), 60)

    def test_three_complete_normal_wrappers_and_whole_inverses(self):
        for kind, (name, parent, _) in profile.WRAPPERS.items():
            prior = (self.root / parent).read_bytes()
            raw = (self.root / name).read_bytes()
            with self.subTest(kind=kind):
                self.assertEqual(profile.wrapper_source(kind, prior), raw)
                self.assertEqual(profile.inverse_wrapper(kind, raw), prior)
                ast.parse(raw)

    def test_unrelated_normal_wrapper_mutation_refused(self):
        for kind, (name, _, _) in profile.WRAPPERS.items():
            with self.subTest(kind=kind), self.assertRaises(ValueError):
                profile.inverse_wrapper(kind, (self.root / name).read_bytes() + b"\n# changed\n")

    def test_new_preseed_rebuilds_actual_driver_with_original_comparison(self):
        old = ast.parse((self.root / profile.OLD_PRESEED).read_bytes())
        new = ast.parse((self.root / profile.PRESEED_PATH).read_bytes())
        def method(tree):
            builder = next(node for node in tree.body if isinstance(node, ast.ClassDef) and node.name == "Builder")
            return next(node for node in builder.body if isinstance(node, ast.FunctionDef) and node.name == "construct")
        before, after = method(old), method(new)
        replacements = []
        for node in ast.walk(after):
            if isinstance(node, ast.Constant) and node.value == profile.DRIVER_ROLE:
                node.value = "cold_qualification_driver"
                replacements.append("role")
            elif isinstance(node, ast.Constant) and node.value == profile.DRIVER:
                node.value = profile.OLD_DRIVER
                replacements.append("source")
        self.assertEqual(sorted(replacements), ["role", "source", "source"])
        self.assertEqual(ast.dump(before, include_attributes=False), ast.dump(after, include_attributes=False))

    def test_normal_entry_optimized_assertions_refused_before_path_read(self):
        with patch.object(profile.sys, "flags", SimpleNamespace(optimize=1)), patch.object(profile, "Path") as path:
            with self.assertRaisesRegex(ValueError, "assertions"):
                profile.check_wrapper("unread", "preseed")
            path.assert_not_called()

    def test_complete_retained_graph_constructor_has_no_body_edits(self):
        self.assertEqual(profile.retained_function("graph", {"CurrentBuild": profile.CurrentBuild}).__name__, "graph")
        self.assertEqual(profile.retained_function("generate", {}, profile.GENERATE_EDITS).__name__, "generate")

    def test_complete_ndu_selector_body_only_changes_authority_count(self):
        raw = (self.root / "tools/hia_current_emit64_ndu_profile.py").read_bytes()
        old = ast.parse(raw)
        new = ast.parse(profile.selected_ndu_source(raw))
        old_functions = {node.name: node for node in old.body if isinstance(node, ast.FunctionDef)}
        new_functions = {node.name: node for node in new.body if isinstance(node, ast.FunctionDef)}
        self.assertEqual(set(old_functions), set(new_functions))
        for node in ast.walk(new_functions["checked_observation"]):
            if isinstance(node, ast.Constant) and node.value == 1922:
                node.value = 1920
        for name in old_functions.keys() - {"_actual_authority"}:
            self.assertEqual(ast.dump(old_functions[name], include_attributes=False),
                             ast.dump(new_functions[name], include_attributes=False), name)
        with self.assertRaises(ValueError):
            profile.selected_ndu_source(raw + b"\n")

    def test_journal_source_is_outside_observed_complete_ndu_domain(self):
        emit = profile.previous.previous.emit_ndu
        raw = (self.root / emit.RANK).read_bytes()
        self.assertEqual(profile.pin(raw), emit.PINS[emit.RANK])
        sources = json.loads(raw)["source_files"]
        self.assertEqual(len(sources), 89)
        self.assertFalse({profile.OLD_DRIVER, profile.DRIVER}.intersection(sources))

    def test_unknown_normal_entry_and_profile_refused(self):
        with self.assertRaises(ValueError):
            profile.wrapper_source("unreviewed", b"")
        with self.assertRaises(ValueError):
            profile.package_policy(profile=profile.previous.NDU_PROFILE, root=self.root)


if __name__ == "__main__":
    result = unittest.TextTestRunner(verbosity=2).run(
        unittest.defaultTestLoader.loadTestsFromTestCase(CurrentArgumentJournalSourceTests))
    if (result.testsRun != 16 or not result.wasSuccessful() or result.skipped
            or result.expectedFailures or result.unexpectedSuccesses):
        raise SystemExit(1)
