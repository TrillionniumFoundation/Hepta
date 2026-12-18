"""Complete current frontend topology, source-domain and normal-entry controls.

These are source-only controls. The old component and full-cold native gates
remain separate and retain their own limits and complete case inventories.
"""
from copy import deepcopy
import ast
import json
from pathlib import Path
import struct
import unittest

from tools import hia_current_front_inline_profile as profile


class CurrentFrontInlineSourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root = Path(__file__).resolve().parents[1]
        cls.old = (cls.root / profile.reference.CURRENT_BUNDLE).read_bytes()
        cls.new = profile.compose_recipe(cls.old)
        arguments = {"source_phase_profile": profile.original.SOURCE_FRAME_PROFILE,
                     "qualification_factory_profile": profile.original.QUALIFICATION_FACTORY_PROFILE}
        cls.previous = profile.component.graph(cls.root, **arguments)
        cls.current = profile.graph(cls.root, **arguments)

    def test_complete_actual_selected_source_capture(self):
        captured = profile.previous.ndu.Capture(self.root)
        try:
            value = profile.selected_authority(captured)
            self.assertEqual(len(profile.component.parse_native_source_authority(value)), 1921)
        finally:
            captured.verify()

    def test_complete_recipe_and_all_original_records(self):
        self.assertEqual(profile.inverse_recipe(self.new), self.old)
        self.assertEqual(profile.compose_recipe(self.new), self.new)
        self.assertEqual(struct.unpack_from("<3Q", self.new, 16), (60, 60, 907))
        self.assertEqual(self.new[256:256 + 58 * 384], self.old[256:256 + 58 * 384])
        self.assertEqual(self.new[256 + 60 * 384:256 + 120 * 384],
                         self.old[256 + 58 * 384:256 + 118 * 384])

    def test_changed_header_root_phase_budget_and_binding_refused(self):
        for offset in (80, 300, 256 + 60 * 384 + 48, 256 + 58 * 384 + 90, 256 + 120 * 384 + 40):
            with self.subTest(offset=offset):
                changed = bytearray(self.new)
                changed[offset] ^= 1
                with self.assertRaises(ValueError):
                    profile.inverse_recipe(bytes(changed))

    def test_complete_catalog_inverses_and_only_new_recipe(self):
        for cold, name in ((False, profile.AUTHORITY), (True, profile.COLD_FILES)):
            with self.subTest(cold=cold):
                raw = (self.root / name).read_bytes()
                old = profile.predecessor_catalog(raw, cold=cold)
                self.assertEqual(profile.compose_catalog(old, cold=cold), raw)
                field = "files" if cold else "paths"
                self.assertEqual(set(json.loads(raw)[field]) - set(json.loads(old)[field]), {profile.CURRENT_BUNDLE})
                self.assertEqual(len(json.loads(raw)[field]), 1920 if cold else 1921)

    def test_extra_catalog_field_refused(self):
        for cold, name in ((False, profile.AUTHORITY), (True, profile.COLD_FILES)):
            value = json.loads((self.root / name).read_bytes())
            value["unreviewed"] = True
            with self.subTest(cold=cold), self.assertRaises(ValueError):
                profile.predecessor_catalog(profile.document(value), cold=cold)

    def test_duplicate_catalog_path_refused(self):
        for cold, name in ((False, profile.AUTHORITY), (True, profile.COLD_FILES)):
            value = json.loads((self.root / name).read_bytes())
            field = "files" if cold else "paths"
            value[field].append(value[field][0])
            with self.subTest(cold=cold), self.assertRaises(ValueError):
                profile.predecessor_catalog(profile.document(value), cold=cold)

    def test_complete_normal_wrappers_reproduce_and_invert(self):
        for kind, selected, retained in (("prepare", profile.PREPARE_PATH, profile.previous.PREPARE_PATH),
                                         ("worker", profile.WORKER_PATH, profile.previous.WORKER_PATH)):
            old = (self.root / retained).read_bytes()
            raw = (self.root / selected).read_bytes()
            with self.subTest(kind=kind):
                self.assertEqual(profile.wrapper_source(kind, old), raw)
                self.assertEqual(profile.inverse_wrapper(kind, raw), old)
                ast.parse(raw)

    def test_unrelated_normal_wrapper_mutation_refused(self):
        for kind, name in (("prepare", profile.PREPARE_PATH), ("worker", profile.WORKER_PATH)):
            with self.subTest(kind=kind), self.assertRaises(ValueError):
                profile.inverse_wrapper(kind, (self.root / name).read_bytes() + b"\n# unrelated\n")

    def test_complete_current_ndu_author_inverse(self):
        raw = (self.root / "tools/hia_current_emit64_ndu_profile.py").read_bytes()
        selected = profile.selected_ndu_source(raw)
        ast.parse(selected)
        self.assertIn(b"expected_paths = 1921", selected)
        with self.assertRaises(ValueError):
            profile.selected_ndu_source(raw + b"\n")

    def test_complete_ten_module_constructor_inverse(self):
        constructor = profile.appended_front_author()
        self.assertEqual(constructor.__name__, "append_frontends")

    def test_all_seven_plans_and_forty_additional_calls(self):
        relation = profile.graph_relation(self.previous, self.current)
        self.assertEqual(relation["additional_native_calls"], 40)
        self.assertEqual(relation["original_roots_retained"], 58)
        self.assertEqual(relation["qualification_phases"], 60)
        self.assertLessEqual(max(len(stage.bindings) for stage in self.current.stages), 64)
        self.assertEqual((relation["whole_cold_work_seconds"], relation["whole_cold_cleanup_seconds"]), (180, 3))

    def test_unrelated_original_plan_mutation_refused(self):
        current = deepcopy(self.current)
        raw, metadata = current.stages[0].p.nodes[0]
        changed = bytearray(raw)
        changed[0] ^= 1
        current.stages[0].p.nodes[0] = bytes(changed), metadata
        with self.assertRaises(ValueError):
            profile.graph_relation(self.previous, current)

    def test_missing_actual_frontend_call_refused(self):
        current = deepcopy(self.current)
        start = len(self.previous.stages[3].p.nodes)
        nodes = current.stages[3].p.nodes
        index = next(i for i in range(start, len(nodes)) if nodes[i][1]["operation"] == 5)
        del nodes[index]
        with self.assertRaises(ValueError):
            profile.graph_relation(self.previous, current)

    def test_changed_original_stage_binding_refused(self):
        current = deepcopy(self.current)
        current.stages[0].bindings[0]["alias"] += "-changed"
        with self.assertRaises(ValueError):
            profile.graph_relation(self.previous, current)


if __name__ == "__main__":
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(CurrentFrontInlineSourceTests)
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    if (result.testsRun != 14 or not result.wasSuccessful() or result.skipped
            or result.expectedFailures or result.unexpectedSuccesses):
        raise SystemExit(1)
