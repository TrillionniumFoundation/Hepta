"""Freeze the strictly matched layout claim before any actual measurement."""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import hia_kernel_sse2_profile as profile


class PrimaryLayoutBoundary(unittest.TestCase):
    def test_uncontrolled_malloc_rows_do_not_enter_primary_layout_claim(self):
        report = profile.initial_report()
        selected = {tuple(x) for x in report["primary_comparison_keys"]}
        rows = [x for x in profile.inventory() if tuple(x["key"]) in selected]
        self.assertEqual(len(rows), 417)
        self.assertEqual(sum(x["phase"] == "controlled-layout" for x in rows), 414)
        self.assertEqual(sum(x["mode"] == "scalar" for x in rows), 3)
        self.assertTrue(all(x["phase"] == "controlled-layout" or x["mode"] == "scalar" for x in rows))
        self.assertEqual(len(report["cases"]), 3113)
        self.assertEqual(report["new_comparison_denominator"], 624)


if __name__ == "__main__":
    unittest.main(verbosity=2)
