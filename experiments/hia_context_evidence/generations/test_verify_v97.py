"""Original process-owner smoke test and evidence refusal tests.

No compiler invocation. Supply the clean 13e checkout as the first argument.
"""
from copy import deepcopy
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest


HERE = Path(__file__).resolve().parent
SPEC = importlib.util.spec_from_file_location("v97_review", HERE / "verify_v97.py")
review = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(review)
review.run = run = review.load_driver()


class RetainedReceiptChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = TemporaryDirectory()
        cls.addClassCleanup(cls.temp.cleanup)
        cls.folder = Path(cls.temp.name).resolve()
        cls.selection = run.bootstrap(BASELINE, cls.folder)[2]
        from tools.hia_selfhost_process_owner import run_owned
        cls.receipt = run_owned([sys.executable, "-I", "-S", "-B", str(run.DRIVER), "--help"],
            cwd=cls.folder, env=run.CLEAN_ENV, stdout_path=cls.folder / "controller.stdout.raw",
            stderr_path=cls.folder / "controller.stderr.raw",
            receipt_path=cls.folder / "controller-owner.json", qualification_seconds=180, cleanup_seconds=3)

    def test_real_help_process_has_reconciled_owner_and_deadline(self):
        cap = run.Captures(self.selection)
        event = review.check_owner(cap, self.folder, self.receipt, ["--help"])
        self.assertEqual(event["pid"], self.receipt["qualification_pid"])
        self.assertLessEqual(event["launch"], event["exit"])
        self.assertTrue(self.receipt["cleanup"]["observed_echild"])
        cap.recheck()

    def test_original_command_required(self):
        with self.assertRaisesRegex(review.Mismatch, "owner_request"):
            review.check_owner(run.Captures(self.selection), self.folder, self.receipt, ["--check-source"])

    def test_original_receipt_required(self):
        changed = deepcopy(self.receipt)
        changed["parent_pid"] += 1
        with self.assertRaisesRegex(review.Mismatch, "owner_copy"):
            review.check_owner(run.Captures(self.selection), self.folder, changed, ["--help"])

    def test_echild_required(self):
        changed = deepcopy(self.receipt)
        changed["cleanup"]["observed_echild"] = False
        with self.assertRaises(ValueError):
            review.check_owner(run.Captures(self.selection), self.folder, changed, ["--help"])

    def test_nonexperiment_has_no_success_and_no_path_data(self):
        previous = sorted(self.folder.iterdir())
        proc = subprocess.run([sys.executable, "-I", "-S", "-B", str(HERE / "verify_v97.py"),
            "--baseline-root", str(BASELINE), "--output", str(self.folder),
            "--module-manifest-sha256", "0" * 64, "--report-sha256", "0" * 64],
            cwd=self.folder, env=run.CLEAN_ENV, text=True, capture_output=True)
        self.assertEqual(proc.returncode, 1)
        self.assertEqual(proc.stderr, "")
        self.assertEqual(json.loads(proc.stdout)["status"], "HOLD")
        self.assertNotIn(str(self.folder), proc.stdout)
        self.assertNotIn(str(BASELINE), proc.stdout)
        self.assertEqual(sorted(self.folder.iterdir()), previous)


if __name__ == "__main__":
    BASELINE = Path(sys.argv.pop(1))
    unittest.main()
