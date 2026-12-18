"""Exercise actual qualifier accounting with hosted unittest fixtures.

The native constructor is replaced and the helper receives a non-executable
image. No HIA policy or Worker is executed, and temporary reports are not native
qualification evidence. The controls exercise the real report/CLI decisions.
"""
from contextlib import ExitStack, redirect_stdout
from hashlib import sha256
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

from tools import qualify_hia_installed_release_ledger as ledger
from tools import qualify_hia_installed_release_ledger_helper as helper


def fixture_suite(kind):
    class Success(unittest.TestCase):
        def test_ok(self):
            self.assertEqual(1, 1)
    class ExpectedFailure(unittest.TestCase):
        @unittest.expectedFailure
        def test_failure(self):
            self.fail("deliberate hosted fixture")
    class UnexpectedSuccess(unittest.TestCase):
        @unittest.expectedFailure
        def test_success(self):
            pass
    class Skipped(unittest.TestCase):
        @unittest.skip("deliberate hosted fixture")
        def test_skip(self):
            pass
    class PartialSuite(unittest.TestSuite):
        def run(self, result, debug=False):
            next(iter(self)).run(result)
            return result
    if kind == "empty":
        return unittest.TestSuite()
    if kind == "incomplete":
        return PartialSuite([Success("test_ok"), Success("test_ok")])
    if kind == "xfail":
        return unittest.TestSuite([ExpectedFailure("test_failure")])
    if kind == "unexpected":
        return unittest.TestSuite([UnexpectedSuccess("test_success")])
    if kind == "skip":
        return unittest.TestSuite([Skipped("test_skip")])
    if kind == "complete":
        return unittest.TestSuite([Success("test_ok"), Success("test_ok")])
    raise ValueError(kind)


class InstalledReleaseGateTests(unittest.TestCase):
    def observe(self, tool, kind):
        with tempfile.TemporaryDirectory(prefix="installed-ledger-gate-") as temporary:
            root = Path(temporary)
            image = root / "non-executable-image.bin"
            image.write_bytes(b"not an executable: accounting fixture")
            output = root / "result"
            suite = fixture_suite(kind)
            expected = suite.countTestCases()
            with ExitStack() as scope:
                scope.enter_context(redirect_stdout(io.StringIO()))
                scope.enter_context(patch.object(
                    unittest.defaultTestLoader, "loadTestsFromTestCase", return_value=suite))
                if tool == "ledger":
                    source = root / "source.hepta"
                    source.write_bytes(b"not HIA: accounting fixture")
                    native = scope.enter_context(patch.object(
                        ledger, "NativeInstalledReleaseLedger", return_value=object()))
                    scope.enter_context(patch.object(ledger, "OBSERVATIONS", []))
                    scope.enter_context(patch.object(ledger, "POLICY", None))
                    scope.enter_context(patch.object(ledger, "OUTPUT", None))
                    report = ledger.qualify(
                        image, sha256(image.read_bytes()).hexdigest(),
                        source, sha256(source.read_bytes()).hexdigest(), output)
                    self.assertEqual(native.call_count, 1)
                    admitted = report["status"] == "PASS"
                else:
                    for name in ("OUTPUT", "SUBJECT", "IMAGE", "IMAGE_PIN", "OBSERVATIONS"):
                        scope.enter_context(patch.object(helper, name, getattr(helper, name)))
                    scope.enter_context(patch.object(helper, "OBSERVATIONS", []))
                    subject = helper.ROOT / "tests/fixtures/hia_installed_release/prepared_worker_release_subject.json"
                    argv = [str(helper.__file__), "--subject", str(subject), "--image", str(image),
                            "--image-sha256", sha256(image.read_bytes()).hexdigest(),
                            "--output", str(output)]
                    scope.enter_context(patch.object(sys, "argv", argv))
                    code = helper.main()
                    report = json.loads((output / "RESULT.json").read_bytes())
                    admitted = code == 0
                    self.assertEqual(admitted, report["passed"])
            self.assertEqual(report["tests_expected"], expected)
            self.assertEqual(report, json.loads((output / "RESULT.json").read_bytes()))
            return admitted, report

    def test_empty_suites_refuse_in_both_actual_reports(self):
        for tool in ("ledger", "helper"):
            with self.subTest(tool=tool):
                admitted, report = self.observe(tool, "empty")
                self.assertFalse(admitted)
                self.assertEqual(report["tests_expected"], 0)
                self.assertFalse(report["complete"])

    def test_declared_but_unrun_case_refuses_in_both_actual_reports(self):
        for tool in ("ledger", "helper"):
            with self.subTest(tool=tool):
                admitted, report = self.observe(tool, "incomplete")
                self.assertFalse(admitted)
                self.assertEqual(report["tests_expected"], 2)
                self.assertEqual(report.get("tests_run", report.get("tests")), 1)
                self.assertFalse(report["complete"])

    def test_expected_failure_is_not_a_native_qualification_pass(self):
        for tool in ("ledger", "helper"):
            with self.subTest(tool=tool):
                admitted, report = self.observe(tool, "xfail")
                self.assertFalse(admitted)
                self.assertTrue(report["complete"])
                self.assertEqual(report["expected_failures"], 1)
                self.assertEqual(report["unexpected_successes"], 0)

    def test_skip_and_unexpected_success_remain_explicit_refusals(self):
        for tool in ("ledger", "helper"):
            for kind in ("skip", "unexpected"):
                with self.subTest(tool=tool, kind=kind):
                    admitted, report = self.observe(tool, kind)
                    self.assertFalse(admitted)
                    self.assertTrue(report["complete"])
                    if kind == "unexpected":
                        self.assertEqual(report["unexpected_successes"], 1)
                    else:
                        self.assertEqual(report.get("skipped", report.get("skips")), 1)

    def test_complete_clean_fixture_runs_reach_both_existing_success_interfaces(self):
        for tool in ("ledger", "helper"):
            with self.subTest(tool=tool):
                admitted, report = self.observe(tool, "complete")
                self.assertTrue(admitted)
                self.assertTrue(report["complete"])
                self.assertEqual(report["tests_expected"], 2)
                self.assertEqual(report["expected_failures"], 0)
                self.assertEqual(report["unexpected_successes"], 0)


if __name__ == "__main__":
    unittest.main()
