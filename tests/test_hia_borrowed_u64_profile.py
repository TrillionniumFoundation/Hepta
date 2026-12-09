"""Actual native ABI and error-route regression for the explicit u64 profile."""
from pathlib import Path
import json
import platform
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


@unittest.skipUnless(sys.platform == "linux" and platform.machine() == "x86_64",
                     "the borrowed-u64 profile is qualified for Linux x86-64")
class BorrowedU64NativeTests(unittest.TestCase):
    def test_native_generations_full_width_refusals_and_original_error_observations(self):
        with tempfile.TemporaryDirectory(prefix="hia-borrowed-u64-test-") as directory:
            output = Path(directory) / "qualification"
            result = subprocess.run(
                [sys.executable, "-I", "-B", str(ROOT / "tools/qualify_hia_borrowed_u64.py"),
                 "--source-root", str(ROOT), "--output", str(output)],
                stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=180,
            )
            self.assertEqual(result.returncode, 0,
                             result.stdout.decode(errors="replace") + result.stderr.decode(errors="replace"))
            report = json.loads((output / "qualification.json").read_bytes())
            self.assertTrue(report["passed"])
            self.assertFalse(report["whole_cold_qualified"])
            self.assertFalse(report["source_root_modified_by_experiment"])
            self.assertEqual(report["generations"]["experimental-B1"],
                             report["generations"]["experimental-B2"])
            checks = {row["name"]: row for row in report["checks"]}
            self.assertEqual(checks["full-error-route-native-semantic-equivalence"]["observations"], 1050)
            self.assertEqual(checks["legacy-u32-and-exec-shape-retained"]["legacy_modules"], 6)
            self.assertEqual(checks["legacy-u32-and-exec-shape-retained"]["new_profile_negative_cases"], 9)
            self.assertEqual(checks["u64-preserves-scalar-effect-version-and-loan-refusals"]["observations"], 8)
            self.assertEqual(checks["replacement-packer-copies-only-complete-HIA-image"]["assembly_prefix_bytes_in_replacement"], 0)
            self.assertEqual(checks["actual-legacy-exec-unchanged"]["stdout_hex"], "2a")


if __name__ == "__main__":
    unittest.main()
