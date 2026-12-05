"""Real preparation descendants, deadlines, sealed input and failure receipts."""
import ctypes
from hashlib import sha256
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

from tools import hia_native_prepare_process as preparation


@unittest.skipUnless(sys.platform == "linux", "native preparation ownership requires Linux")
class PreparationProcessTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.environment = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")

    def capture(self, code, *, timeout=3, raw=None, started_ns=None):
        return preparation.capture([sys.executable, "-I", "-S", "-B", "-c", code],
            cwd=self.root, env=self.environment, output=self.root, label="author",
            raw=raw, timeout=timeout, started_ns=started_ns)

    def assert_reaped(self, result):
        self.assertTrue(result["cleanup"]["complete"])
        self.assertTrue(result["cleanup"]["observed_echild"])
        self.assertEqual(result["cleanup"]["remaining_direct_children"], [])
        events = result["events"]
        observed = {(row["pid"], row["start_ticks"]) for row in events
                    if row["kind"] == "owned_child_observed"}
        reaped = {(row["pid"], row["start_ticks"]) for row in events
                  if row["kind"] == "owned_child_reaped"}
        self.assertEqual(observed, reaped)
        for pid, ticks in observed:
            try:
                current = preparation.owner.process_identity(pid)
            except (FileNotFoundError, ProcessLookupError):
                continue
            self.assertNotEqual(current["start_ticks"], ticks, "an owned descendant survived its receipt")

    def test_success_preserves_output_and_callers_signal_and_subreaper_state(self):
        libc = ctypes.CDLL(None, use_errno=True)
        def state():
            value = ctypes.c_int()
            self.assertEqual(libc.prctl(37, ctypes.byref(value), 0, 0, 0), 0)
            return value.value, signal.getsignal(signal.SIGCHLD)
        before = state()
        process, receipt = self.capture("import os; os.write(1,b'output\\x00'); os.write(2,b'diagnostic\\n')")
        self.assertEqual(state(), before)
        self.assertEqual((process.returncode, process.stdout, process.stderr), (0, b"output\0", b"diagnostic\n"))
        self.assertTrue(receipt["preparation_completed"])
        self.assertEqual(receipt["terminated_descendants"], 0)
        self.assert_reaped(receipt)

    def test_timeout_owns_and_reaps_a_setsid_descendant(self):
        child = "import os,time; print(os.getpid(),flush=True); time.sleep(60)"
        code = ("import subprocess,sys,time; p=subprocess.Popen([sys.executable,'-I','-S','-B','-c',"
                + repr(child) + "],start_new_session=True); print(p.pid,flush=True); time.sleep(60)")
        process, receipt = self.capture(code, timeout=.6)
        self.assertFalse(receipt["preparation_completed"])
        self.assertTrue(receipt["timed_out"])
        self.assertEqual(receipt["status"], "QUALIFICATION_TIMEOUT")
        self.assertLessEqual(receipt["qualification_seconds"], .6)
        self.assertLess(process.returncode, 0)
        self.assertTrue(process.stdout)
        self.assertGreaterEqual(len(receipt["direct_and_adopted_children"]), 2)
        self.assertGreaterEqual(receipt["terminated_descendants"], 2)
        self.assert_reaped(receipt)

    def test_leader_exit_zero_does_not_admit_abandoned_child_work(self):
        child = "import time; time.sleep(60)"
        code = ("import subprocess,sys; p=subprocess.Popen([sys.executable,'-I','-S','-B','-c',"
                + repr(child) + "],start_new_session=True); print(p.pid,flush=True)")
        process, receipt = self.capture(code)
        self.assertEqual(process.returncode, 0)
        self.assertFalse(receipt["timed_out"])
        self.assertFalse(receipt["preparation_completed"])
        self.assertGreaterEqual(receipt["terminated_descendants"], 1)
        self.assert_reaped(receipt)

    def test_binary_stdin_is_exact_sealed_and_reaches_the_actual_author(self):
        raw = bytes(range(256)) * 512 + b"\0tail\xff"
        code = ("import fcntl,hashlib,json,sys; b=sys.stdin.buffer.read(); "
                "print(json.dumps({'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),"
                "'seals':fcntl.fcntl(0,getattr(fcntl,'F_GET_SEALS',1034))}))")
        process, receipt = self.capture(code, raw=raw)
        self.assertTrue(receipt["preparation_completed"], process.stderr)
        result = json.loads(process.stdout)
        self.assertEqual(result, {"bytes": len(raw), "sha256": sha256(raw).hexdigest(), "seals": 15})
        self.assertEqual((self.root / "author.input").read_bytes(), raw)
        self.assert_reaped(receipt)

    def test_binary_stdin_wrapper_preserves_the_exact_requested_environment(self):
        process, receipt = preparation.capture(["/usr/bin/env", "-0"],
            cwd=self.root, env={"PATH": ""}, output=self.root, label="environment",
            raw=b"native author input", timeout=3)
        self.assertTrue(receipt["preparation_completed"], process.stderr)
        self.assertEqual(process.stdout, b"PATH=\0")
        self.assert_reaped(receipt)

    def test_other_source_root_refuses_before_git_or_output_creation(self):
        from tools import hia_native_cold_prepare
        other_source = self.root / "other-source"
        other_source.mkdir()
        output = self.root / "preparation-output"
        argv = ["hia-native-cold-prepare", "--source", str(other_source),
                "--base", "0" * 40, "--preseed", str(self.root / "preseed"),
                "--output", str(output)]
        with patch.object(sys, "argv", argv), patch.object(
                hia_native_cold_prepare.subprocess, "check_output",
                side_effect=AssertionError("another source root reached git")) as git:
            with self.assertRaisesRegex(ValueError, "selected source directory"):
                hia_native_cold_prepare.main()
        git.assert_not_called()
        self.assertFalse(output.exists())

    def test_changed_input_refuses_before_exec(self):
        original = preparation._stdin_command
        def changed(command, path, raw, environment):
            result = original(command, path, raw, environment)
            path.write_bytes(b"other")
            return result
        with patch.object(preparation, "_stdin_command", changed):
            process, receipt = self.capture("from pathlib import Path; Path('executed').touch()", raw=b"right")
        self.assertFalse(receipt["preparation_completed"])
        self.assertNotEqual(process.returncode, 0)
        self.assertIn(b"preparation input changed", process.stderr)
        self.assertFalse((self.root / "executed").exists())
        self.assert_reaped(receipt)

    def test_nonzero_author_keeps_both_original_streams(self):
        process, receipt = self.capture("import os; os.write(1,b'partial'); os.write(2,b'refused'); raise SystemExit(7)")
        self.assertEqual((process.returncode, process.stdout, process.stderr), (7, b"partial", b"refused"))
        self.assertFalse(receipt["preparation_completed"])
        self.assertEqual(receipt["status"], "QUALIFICATION_FAILED")
        self.assertEqual((self.root / "author.stdout").read_bytes(), b"partial")
        self.assertEqual((self.root / "author.stderr").read_bytes(), b"refused")
        self.assert_reaped(receipt)

    def test_expired_shared_deadline_never_starts_another_author(self):
        start = time.monotonic_ns() - 2_000_000_000
        process, receipt = self.capture("from pathlib import Path; Path('executed').touch()",
                                        timeout=1, started_ns=start)
        request = json.loads((self.root / "author.owner.json.request.json").read_bytes())
        self.assertEqual(request["started_ns"], start)
        self.assertEqual(request["deadline_ns"], start + 1_000_000_000)
        self.assertEqual(receipt["work_deadline_ns"], request["deadline_ns"])
        self.assertFalse(receipt["qualification_started"])
        self.assertTrue(receipt["timed_out"])
        self.assertFalse(receipt["preparation_completed"])
        self.assertFalse((self.root / "executed").exists())
        self.assertIsNone(process.returncode)
        self.assert_reaped(receipt)

    def test_work_budget_cannot_exceed_original_120_seconds(self):
        with self.assertRaisesRegex(preparation.owner.OwnerFailure, "original bound"):
            self.capture("raise SystemExit(0)", timeout=120.001)
        self.assertEqual(list(self.root.iterdir()), [])


if __name__ == "__main__":
    unittest.main()
