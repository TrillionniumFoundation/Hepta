"""Current service custody and explicit historical comparisons remain separate."""
from contextlib import ExitStack
import copy
import ctypes
import json
import mmap
from pathlib import Path
import subprocess
import unittest
from unittest.mock import patch

from tools import hia_audit_package_successor as engine
from tools import hia_behavior_integrated_service_successor as successor
from tools import hia_behavior_typed_service_successor as typed
from tools import hia_bootstrap_carrier_predecessor as carrier

ROOT = Path(__file__).resolve().parents[1]


class IntegratedServiceSourceTests(unittest.TestCase):
    def test_actual_capture_retains_both_full_historical_comparisons(self):
        actual = (ROOT / successor.SERVICE).read_bytes()
        view, history = carrier.prepare(ROOT)
        selection = history._integrated_service_input
        self.assertEqual(selection.actual, actual)
        self.assertEqual(history["captures"][successor.SERVICE][0], actual)
        self.assertEqual(successor.identity(actual), successor.CURRENT)
        self.assertEqual(successor.identity(selection.typed_comparison), typed.CURRENT)
        self.assertEqual(successor.identity(selection.comparison), typed.COMPARISON)
        self.assertEqual(len(history["captures"]), 502)
        report = history["preparation"][successor.REPORT_KEY]
        self.assertEqual(report["retained_stage_files"], 472)
        self.assertEqual(report["retained_entries"], 12)
        self.assertEqual(report["extra_support_source_count"], 6)
        self.assertEqual(report["total_observed_source_count"], 508)
        self.assertFalse(set(selection.extra_sources).intersection(history["captures"]))
        self.assertEqual(set(selection.extra_sources), set(successor.EXTRA_SUPPORT))
        self.assertEqual(report["qualification"], typed.QUALIFICATION)
        self.assertFalse(report["historical_qualification_transferred"])
        self.assertFalse(report["physical_capture_rewritten"])
        self.assertFalse(report["original_assertions_rewritten"])
        self.assertNotEqual(view[successor.SERVICE], actual)
        carrier.verify_unchanged(history)
        self.assertEqual((ROOT / successor.SERVICE).read_bytes(), actual)

    def test_relation_construction_uses_no_child_or_native_execution(self):
        with ExitStack() as stack:
            forbidden = [stack.enter_context(patch.object(module, name,
                side_effect=AssertionError("comparison must not execute code")))
                for module, name in ((subprocess, "Popen"), (ctypes, "CDLL"),
                                     (ctypes, "PyDLL"), (mmap, "mmap"))]
            _, history = carrier.prepare(ROOT)
            carrier.verify_unchanged(history)
            for item in forbidden:
                item.assert_not_called()

    def test_unknown_current_source_has_no_historical_fallback(self):
        original = (ROOT / successor.SERVICE).read_bytes()
        for changed in (original[:-1], original + b"\n", b"# unknown\n"):
            def take(path, changed=changed):
                return changed if Path(path) == ROOT / successor.SERVICE else Path(path).read_bytes()
            with self.subTest(size=len(changed)), self.assertRaises(ValueError):
                carrier.prepare(ROOT, take=take)

    def test_complete_relation_checks_unchanged_bytes_and_each_direction(self):
        profile = json.loads((ROOT / successor.PROFILE).read_bytes())
        actual = (ROOT / successor.SERVICE).read_bytes()
        relation = profile["service_relation"]
        prior = engine.project(actual, relation, reverse=True)
        self.assertEqual(successor.identity(prior), typed.CURRENT)
        self.assertEqual(engine.project(prior, relation, reverse=False), actual)
        for changed in (actual[:-1], b"!" + actual[1:], actual + b"\n"):
            with self.subTest(size=len(changed)), self.assertRaises(ValueError):
                engine.project(changed, relation, reverse=True)
        broken = copy.deepcopy(relation)
        broken["edits"][-1]["old_hex"] += "00"
        with self.assertRaises(ValueError):
            engine.project(actual, broken, reverse=True)

    def test_both_comparisons_actual_capture_and_claims_are_frozen(self):
        for field in ("actual", "typed_comparison", "comparison", "report"):
            _, history = carrier.prepare(ROOT)
            selection = history._integrated_service_input
            if field == "report":
                selection.report["qualification"]["current_graph_qualified"] = True
            else:
                setattr(selection, field, getattr(selection, field) + b"\n")
            with self.subTest(field=field), self.assertRaises(ValueError):
                carrier.verify_unchanged(history)

    def test_extra_support_is_bound_independently_at_terminal_readback(self):
        _, history = carrier.prepare(ROOT)
        selection = history._integrated_service_input
        for name in successor.EXTRA_SUPPORT:
            raw, mode = selection.extra_sources[name]
            self.assertEqual(raw, (ROOT / name).read_bytes())
            self.assertEqual(selection.report["extra_support_sources"][name],
                             {**successor.identity(raw), "mode": mode})
        saved = selection.support.rows[successor.PROFILE]
        selection.support.rows[successor.PROFILE] = (saved[0] + b"\n", saved[1])
        with self.assertRaises(ValueError):
            carrier.verify_unchanged(history)


if __name__ == "__main__":
    unittest.main()
