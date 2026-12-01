"""Actual commands cannot reuse receipts for changed sources, files or budgets."""
import copy
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch

from tools.hia_qualification_status import _stop, build_status, capture, read_json, render_status, run_gate, validate_plan


class BoundQualificationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.repo = self.root / "repo"
        self.repo.mkdir()
        self.git("init", "--quiet", "--object-format=sha1")
        for name, value in (("user.name", "Qualification fixture"), ("user.email", "fixture@example.invalid"),
                            ("commit.gpgsign", "false"), ("core.hooksPath", "/dev/null")):
            self.git("config", name, value)
        for name in ("checker", "catalog", "image"):
            (self.repo / name).write_bytes(("original " + name).encode())
        (self.repo / "gate.py").write_text("print('actual original gate')\n")
        self.commit()
        executable = Path(sys.executable).resolve()
        executable_hash = sha256(executable.read_bytes()).hexdigest()
        self.plan = {"schema": "hepta.hia.qualification-plan.v1", "sources": {
            "hepta": {"root": str(self.repo), "head": self.git("rev-parse", "HEAD").strip()}},
            "files": {"compiler": {"role": "compiler", "path": str(executable), "sha256": executable_hash}},
            "gates": {"original": {"cwd_source": "hepta", "argv": [str(executable), "-I", "-B", "gate.py"],
                        "executable_sha256": executable_hash, "timeout_seconds": 5, "max_output_bytes": 65536}}}
        for role, name in (("checker", "checker"), ("catalog", "catalog"), ("installed_image", "image")):
            self.plan["files"][name] = {"role": role, "path": str(self.repo / name),
                                      "sha256": sha256((self.repo / name).read_bytes()).hexdigest()}

    def git(self, *args):
        return subprocess.check_output(["git", "-C", str(self.repo), *args], text=True)

    def commit(self):
        self.git("add", ".")
        self.git("commit", "--quiet", "-m", "qualification inputs")

    def change_gate(self, code):
        (self.repo / "gate.py").write_text(code)
        self.commit()
        self.plan["sources"]["hepta"]["head"] = self.git("rev-parse", "HEAD").strip()

    def test_real_clean_gate_and_status_bind_every_input(self):
        out = self.root / "run"
        receipt = run_gate(self.plan, "original", out)
        self.assertTrue(receipt["ok"])
        status = build_status(self.plan, [out / "report.json"])
        self.assertTrue(status["all_required_gates_passed"])
        self.assertEqual(status["gates"][0]["status"], "passed")
        self.assertEqual(status["current_subject"], receipt["subject"])
        self.assertFalse(status["running_process_image_observed"])
        self.assertFalse(status["serialized_receipt_is_authority"])

    def test_original_failure_is_retained_and_missing_gate_cannot_pass(self):
        self.change_gate("import sys\nprint('actual rejection',file=sys.stderr)\nsys.exit(7)\n")
        out = self.root / "failure"
        result = run_gate(self.plan, "original", out)
        self.assertFalse(result["ok"])
        self.assertEqual(result["exit_code"], 7)
        self.assertIn("actual rejection", (out / "stderr").read_text())
        self.assertEqual(build_status(self.plan, [out / "report.json"])["gates"][0]["status"], "failed")
        self.assertEqual(build_status(self.plan, [])["gates"][0]["status"], "missing")

    def test_budget_or_command_change_cannot_relabel_an_old_pass(self):
        out = self.root / "run"
        self.assertTrue(run_gate(self.plan, "original", out)["ok"])
        for key, value in (("timeout_seconds", 6), ("argv", [str(Path(sys.executable).resolve()), "-c", "pass"])):
            plan = copy.deepcopy(self.plan)
            plan["gates"]["original"][key] = value
            with self.subTest(key=key):
                status = build_status(plan, [out / "report.json"])
                self.assertFalse(status["all_required_gates_passed"])
                self.assertEqual(status["gates"][0]["status"], "stale")

    def test_hidden_source_change_and_installed_image_change_fail_closed(self):
        out = self.root / "run"
        self.assertTrue(run_gate(self.plan, "original", out)["ok"])
        self.git("update-index", "--assume-unchanged", "gate.py")
        (self.repo / "gate.py").write_text("print('uncommitted hidden code')\n")
        self.assertEqual(self.git("status", "--porcelain"), "")
        status = build_status(self.plan, [out / "report.json"])
        self.assertEqual(status["gates"][0]["status"], "unobservable")
        self.assertFalse(status["all_required_gates_passed"])
        (self.repo / "image").write_bytes(b"different native image")
        with self.assertRaises(ValueError):
            capture(self.plan)

    def test_source_modification_by_successful_child_cannot_pass(self):
        self.change_gate("from pathlib import Path\nPath('checker').write_text('changed during execution')\n")
        result = run_gate(self.plan, "original", self.root / "mutation")
        self.assertEqual(result["exit_code"], 0)
        self.assertFalse(result["ok"])
        self.assertEqual(result["status"], "blocked")

    def test_timeout_and_output_overflow_never_pass_or_fill_evidence_disk(self):
        self.change_gate("import time\ntime.sleep(30)\n")
        self.plan["gates"]["original"]["timeout_seconds"] = 1
        result = run_gate(self.plan, "original", self.root / "timeout")
        self.assertFalse(result["ok"])
        self.assertTrue(result["timed_out"])
        self.change_gate("import sys\nsys.stdout.write('x'*100000)\n")
        self.plan["gates"]["original"]["max_output_bytes"] = 127
        out = self.root / "overflow"
        result = run_gate(self.plan, "original", out)
        self.assertFalse(result["ok"])
        self.assertTrue(result["output_limit_exceeded"])
        self.assertEqual((out / "stdout").stat().st_size + (out / "stderr").stat().st_size, 127)

    def test_changed_or_missing_logs_and_duplicate_receipts_cannot_pass(self):
        out = self.root / "run"
        self.assertTrue(run_gate(self.plan, "original", out)["ok"])
        with self.assertRaisesRegex(ValueError, "duplicate"):
            build_status(self.plan, [out / "report.json", out / "report.json"])
        (out / "stdout").write_bytes(b"rewritten observations")
        self.assertEqual(build_status(self.plan, [out / "report.json"])["gates"][0]["status"], "evidence_changed")
        (out / "stdout").unlink()
        self.assertFalse(build_status(self.plan, [out / "report.json"])["all_required_gates_passed"])

    def test_invalid_json_missing_roles_and_html_content_are_refused_or_escaped(self):
        path = self.root / "ambiguous.json"
        path.write_text('{"ok":true,"ok":false}')
        with self.assertRaisesRegex(ValueError, "duplicate"):
            read_json(path)
        plan = copy.deepcopy(self.plan)
        del plan["files"]["image"]
        with self.assertRaisesRegex(ValueError, "installed image"):
            validate_plan(plan)
        status = build_status(self.plan, [])
        status["observation_error"] = {"message": "<script>alert('x')</script>"}
        self.assertNotIn("<script>", render_status(status))

    def test_reaped_process_cleanup_does_not_signal_a_reused_group(self):
        process = Mock(returncode=0, pid=12345)
        with patch("tools.hia_qualification_status.os.killpg", side_effect=AssertionError("reused PID signaled")):
            self.assertEqual(_stop(process), 0)
        process.wait.assert_not_called()

    def test_forged_large_log_cannot_trigger_hashing_beyond_the_bound(self):
        out = self.root / "run"
        self.assertTrue(run_gate(self.plan, "original", out)["ok"])
        receipt = read_json(out / "report.json")
        receipt["streams"]["stdout"]["bytes"] = self.plan["gates"]["original"]["max_output_bytes"] + 1
        (out / "report.json").write_text(json.dumps(receipt))
        with patch("tools.hia_qualification_status.update_stable_regular_hash",
                   side_effect=AssertionError("oversized receipt reached the file reader")):
            self.assertEqual(build_status(self.plan, [out / "report.json"])["gates"][0]["status"], "evidence_changed")


if __name__ == "__main__":
    unittest.main()
