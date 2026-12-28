"""Failure reporting for cross-host preflight fixture startup and teardown."""
import contextlib
import importlib.util
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest import mock


SOURCE = Path(__file__).with_name("hia_cross_host_preflight_integration.py")
SPEC = importlib.util.spec_from_file_location("cross_host_preflight_cli", SOURCE)
cli = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(cli)


class ReportingTests(unittest.TestCase):
    def test_setup_error_preserves_cause_and_writes_failed_report(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            report = root / "report.json"
            stderr = io.StringIO()
            with mock.patch.object(cli.fixtures, "RUNTIME_CHECKOUT", None), \
                    mock.patch.object(cli.fixtures, "RUNTIME_REVISION", None), \
                    mock.patch.object(cli.CrossHostIntegration, "setUpClass",
                                      side_effect=RuntimeError("fixture unavailable")), \
                    contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(stderr):
                code = cli.main(["--runtime-checkout", directory,
                                 "--runtime-revision", "a" * 40, "--report", str(report)])
            self.assertEqual(code, 1)
            self.assertIn("fixture unavailable", stderr.getvalue())
            result = json.loads(report.read_bytes())
            self.assertEqual(result["status"], "FAIL")
            self.assertEqual(result["tests_run"], 0)
            self.assertEqual(len(result["cases"]), 1)
            self.assertIn("setUpClass", result["cases"][0]["case"])
            self.assertEqual(result["cases"][0]["status"], "error")
            self.assertIsNone(result["cases"][0]["duration_seconds"])
            self.assertIsNone(result["real_local_mcp_processes"])
            self.assertIsNone(result["real_git_fixtures"])

    def test_teardown_error_does_not_inherit_finished_case_duration(self):
        class Fixture(unittest.TestCase):
            def test_case(self):
                pass

            @classmethod
            def tearDownClass(cls):
                raise RuntimeError("cleanup failed")

        runner = unittest.TextTestRunner(stream=io.StringIO(), resultclass=cli.RecordingResult)
        result = runner.run(unittest.defaultTestLoader.loadTestsFromTestCase(Fixture))
        self.assertFalse(result.wasSuccessful())
        self.assertEqual(result.testsRun, 1)
        case, cleanup = result.case_records
        self.assertEqual(case["status"], "passed")
        self.assertGreaterEqual(case["duration_seconds"], 0)
        self.assertIn("tearDownClass", cleanup["case"])
        self.assertEqual(cleanup["status"], "error")
        self.assertIsNone(cleanup["duration_seconds"])


if __name__ == "__main__":
    unittest.main()
