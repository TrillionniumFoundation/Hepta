"""Actual current custody and complete immutable historical behavior controls."""
from contextlib import ExitStack
import copy
import ctypes
import json
import mmap
from pathlib import Path
import subprocess
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from tools import hia_behavior_current_service_successor as current

ROOT = Path(__file__).resolve().parents[1]


class CurrentBehaviorCustodyTests(unittest.TestCase):
    def test_complete_current_capture_is_distinct_from_the_original_private_domain(self):
        actual = (ROOT / current.SERVICE).read_bytes()
        with current.prepared(ROOT) as custody:
            self.assertEqual(current.identity(actual), current.CURRENT)
            self.assertEqual(custody.captures[current.SERVICE][0], actual)
            self.assertEqual(custody.actual, actual)
            self.assertEqual(current.identity(custody.comparison), current.integrated.CURRENT)
            self.assertEqual(custody.inner["captures"][current.SERVICE][0], custody.comparison)
            self.assertEqual(len(custody.captures), 502)
            self.assertEqual(len(custody.inner["captures"]), 502)
            self.assertEqual(len(custody.inner["entries"]), 12)
            self.assertEqual(set(custody.captures), set(custody.inner["captures"]))
            for name, row in custody.captures.items():
                expected = (custody.comparisons[name], row[1]) if name in custody.comparisons else row
                self.assertEqual(custody.inner["captures"][name], expected)
                self.assertEqual(row[0], (ROOT / name).read_bytes())
            self.assertEqual(len(custody.comparisons), current.COHORT_COUNT + 1)
            self.assertFalse(set(custody.extra_sources).intersection(custody.captures))
            self.assertEqual(set(custody.extra_sources), set(current.EXTRA_SUPPORT))
            self.assertEqual(custody.report["qualification"], current.QUALIFICATION)
            for key in ("comparison_is_current_physical_source", "current_capture_rewritten",
                        "original_assertions_rewritten", "historical_qualification_transferred"):
                self.assertIs(custody.report[key], False)
            self.assertNotEqual(custody.view[current.SERVICE], actual)
            self.assertIs(custody.report["current_behavior_source3_qualified"], False)
            self.assertEqual(custody.report["current_native_validation_open"],
                             list(current.CURRENT_VALIDATION_OPEN))
            custody.verify()
        self.assertEqual((ROOT / current.SERVICE).read_bytes(), actual)
        self.assertFalse(custody.stage.exists())
        with self.assertRaises(ValueError):
            custody.verify()

    def test_original_readers_fixtures_and_all_control_method_sources_are_unchanged(self):
        with current.prepared(ROOT) as custody:
            for name in current.RETAINED_SUPPORT:
                original = (ROOT / name).read_bytes()
                self.assertEqual((custody.stage / name).read_bytes(), original)
                self.assertEqual(current.pin(original), custody.selected["retained_support"][name])
            self.assertEqual(custody.selected["control_domains"]["imports"]["modules"],
                             list(current.CONTROL_MODULES["imports"]))
            self.assertEqual(len(custody.selected["control_domains"]["imports"]["ids"]), 13)
            self.assertEqual(custody.inner["preparation"][current.integrated.REPORT_KEY]
                             ["retained_stage_files"], 472)
            self.assertEqual(custody.inner["preparation"][current.integrated.REPORT_KEY]
                             ["extra_support_source_count"], 6)

    def test_whole_service_relation_checks_every_byte_and_both_directions(self):
        support = current.typed._SupportCapture(ROOT)
        selected = current._profile(support)
        actual = (ROOT / current.SERVICE).read_bytes()
        prior = current.project_service(actual, selected)
        self.assertEqual(current.identity(prior), current.integrated.CURRENT)
        self.assertEqual(current.engine.project(prior, selected["service_relation"], reverse=False), actual)
        for changed in (actual[:-1], actual + b"\n", b"!" + actual[1:]):
            with self.subTest(size=len(changed)), self.assertRaises(ValueError):
                current.project_service(changed, selected)
        broken = copy.deepcopy(selected)
        broken["service_relation"]["edits"][-1]["old_hex"] += "00"
        with self.assertRaises(ValueError):
            current.project_service(actual, broken)

    def test_every_named_cohort_source_has_complete_inverse_and_forward_bytes(self):
        with current.prepared(ROOT) as custody:
            self.assertEqual(len(custody._cohort["relations"]), 125)
            fixed = json.loads((ROOT / current.carrier.BEHAVIOR_FIXTURE).read_bytes())
            self.assertFalse(set(custody._cohort["relations"]).intersection(fixed["entries"]))
            self.assertFalse(set(custody._cohort["relations"]).intersection(current.AUTHORITIES))
            for name, relation in custody._cohort["relations"].items():
                actual = custody.captures[name][0]
                comparison = custody.comparisons[name]
                self.assertEqual(current.engine.project(actual, relation, reverse=True), comparison)
                self.assertEqual(current.engine.project(comparison, relation, reverse=False), actual)
                self.assertEqual(current.identity(comparison),
                                 custody.selected["cohort_sources"][name]["cohort"])
                with self.subTest(path=name), self.assertRaises(ValueError):
                    current.engine.project(actual + b"\n", relation, reverse=True)
            self.assertEqual(custody.report["historical_cohort"]["head"], current.COHORT_HEAD)
            self.assertIs(custody.report["historical_cohort"]["fixed_original_entries_reprojected"], False)

    def test_archive_truncation_trailing_member_and_false_decoded_extent_are_refused(self):
        support = current.typed._SupportCapture(ROOT)
        selected = current._profile(support)
        archive = (ROOT / current.ARCHIVE).read_bytes()
        for raw in (archive[:-1], archive + b"trailing", archive + archive):
            changed = copy.deepcopy(selected)
            changed["cohort_archive"].update(current.pin(raw))
            with self.subTest(size=len(raw)), self.assertRaises((ValueError, current.zlib.error)):
                current._cohort_archive(SimpleNamespace(read=lambda name, raw=raw: raw), changed)
        for extent in (True, 0, selected["cohort_archive"]["decoded_bytes"] - 1,
                       16 * 1024 * 1024 + 1):
            changed = copy.deepcopy(selected)
            changed["cohort_archive"]["decoded_bytes"] = extent
            with self.subTest(extent=extent), self.assertRaises(ValueError):
                current._cohort_archive(SimpleNamespace(read=lambda name: archive), changed)

    def test_admission_uses_no_child_native_library_or_executable_memory(self):
        with ExitStack() as stack:
            forbidden = [stack.enter_context(patch.object(module, name,
                side_effect=AssertionError("source comparison must not execute a product")))
                for module, name in ((subprocess, "Popen"), (ctypes, "CDLL"),
                                     (ctypes, "PyDLL"), (mmap, "mmap"))]
            with current.prepared(ROOT) as custody:
                custody.verify()
            for item in forbidden:
                item.assert_not_called()

    def test_a_logical_substitution_cannot_become_the_actual_current_capture(self):
        actual = (ROOT / current.SERVICE).read_bytes()
        for replacement in (actual[:-1], actual + b"\n", b"# unknown\n"):
            def take(path, replacement=replacement):
                return replacement if Path(path) == ROOT / current.SERVICE else Path(path).read_bytes()
            with self.subTest(size=len(replacement)), self.assertRaises(ValueError):
                current.Custody(ROOT, take=take)

    def test_current_capture_comparison_profile_support_and_claims_are_frozen(self):
        for field in ("actual", "comparison", "profile", "support", "capture", "qualification",
                      "current_source3", "cohort_relation"):
            with self.subTest(field=field), self.assertRaises(ValueError):
                with current.prepared(ROOT) as custody:
                    if field in ("actual", "comparison"):
                        setattr(custody, field, getattr(custody, field) + b"\n")
                    elif field == "profile":
                        custody.selected["current"]["sha256"] = "0" * 64
                    elif field == "support":
                        raw, mode = custody.support.rows[current.PROFILE]
                        custody.support.rows[current.PROFILE] = (raw + b"\n", mode)
                    elif field == "capture":
                        raw, mode = custody._captures[current.SERVICE]
                        custody._captures[current.SERVICE] = (raw + b"\n", mode)
                    elif field == "qualification":
                        custody.report["qualification"]["current_graph_qualified"] = True
                    elif field == "current_source3":
                        custody.report["current_behavior_source3_qualified"] = True
                    else:
                        relation = next(iter(custody._cohort["relations"].values()))
                        relation["edits"][-1]["new_hex"] += "00"
                    custody.verify()

    def test_private_historical_bytes_mode_extra_file_and_empty_directory_are_checked(self):
        for action in ("bytes", "mode", "file", "directory"):
            with self.subTest(action=action), self.assertRaises(ValueError):
                with current.prepared(ROOT) as custody:
                    path = custody.stage / current.SERVICE
                    if action == "bytes":
                        path.write_bytes(path.read_bytes() + b"\n")
                    elif action == "mode":
                        path.chmod(path.stat().st_mode ^ 0o100)
                    elif action == "file":
                        (custody.stage / "unreviewed").write_text("extra\n")
                    else:
                        (custody.stage / "unreviewed-directory").mkdir()
                    custody.verify()

    def test_complete_control_consumption_rejects_anomalies_partial_receipts_and_boolean_counts(self):
        expected = ["tests.example.Case.test_one"]
        full = {key: list(expected) for key in ("planned", "started", "finished", "successes")}
        full.update(tests_run=1, subtests=[])
        full.update({key: [] for key in ("errors", "failures", "skipped",
                                         "expected_failures", "unexpected_successes")})
        self.assertTrue(current._complete_controls(full, expected))
        for key in ("planned", "started", "finished", "successes"):
            changed = copy.deepcopy(full)
            changed[key] = []
            with self.subTest(key=key):
                self.assertFalse(current._complete_controls(changed, expected))
        for key in ("errors", "failures", "skipped", "expected_failures", "unexpected_successes"):
            changed = copy.deepcopy(full)
            changed[key] = ["real anomaly"]
            with self.subTest(key=key):
                self.assertFalse(current._complete_controls(changed, expected))
        changed = copy.deepcopy(full)
        changed["tests_run"] = True
        self.assertFalse(current._complete_controls(changed, expected))
        self.assertFalse(current._complete_controls(full, []))

    def test_real_original_imports_keep_three_complete_methods_and_all_329_observations(self):
        with tempfile.TemporaryDirectory(prefix="hia-current-original-imports-") as value:
            report = current.run(ROOT, Path(value) / "evidence")
            self.assertEqual(report["status"], "PASS")
            self.assertTrue(report["physical_and_comparison_unchanged"])
            self.assertTrue(report["retained_gate_physical_root_is_comparison"])
            self.assertEqual(report["current_custody"]["physical_current_service"], current.CURRENT)
            self.assertEqual(report["current_physical_after"],
                             report["current_custody"]["current_physical_sources"])
            original = report["retained_gate"]
            self.assertEqual(original["consumption"]["planned"], list(current.retained_gate.IDS))
            self.assertEqual(original["consumption"]["started"], list(current.retained_gate.IDS))
            self.assertEqual(original["consumption"]["finished"], list(current.retained_gate.IDS))
            self.assertEqual(len(original["consumption"]["subtests"]), 329)
            self.assertEqual(original["physical_before"][current.SERVICE],
                             {**current.integrated.CURRENT,
                              "mode": (ROOT / current.SERVICE).stat().st_mode & 0o777})
            self.assertEqual(report["qualification"], current.QUALIFICATION)
            self.assertIs(report["current_behavior_source3_qualified"], False)
            self.assertEqual(report["qualification_domain"], "RETAINED_HISTORICAL_COMPARISON_ONLY")


if __name__ == "__main__":
    unittest.main()
