"""Real process-group controls for the seven-stage construction observer.

The isolated test subreaper reaps only its adopted fixture descendant. It does
not change production supervision or substitute a native construction result.
"""
from __future__ import annotations

from contextlib import redirect_stdout
import ctypes
from hashlib import sha256
import io
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools import build_hia_native_distribution as owner
from tools import hia_native_cold_construct as subject
from tests.test_hia_native_default_process_group import DESCENDANT, LATE_OUTPUT


def observe(scenario, output):
    libc = ctypes.CDLL(None, use_errno=True)
    if libc.prctl(36, 1, 0, 0, 0) != 0:
        raise OSError(ctypes.get_errno(), "PR_SET_CHILD_SUBREAPER")
    pid_path = output / "descendant.pid"
    reaped = {}
    finish = threading.Event()

    def reap():
        deadline = time.monotonic() + 8
        while time.monotonic() < deadline and not finish.is_set():
            try:
                pid = int(pid_path.read_text())
            except (FileNotFoundError, ValueError):
                time.sleep(0.002)
                continue
            try:
                waited, status = os.waitpid(pid, os.WNOHANG)
            except ChildProcessError:
                time.sleep(0.002)
                continue
            if waited == pid:
                reaped.update(pid=pid, returncode=os.waitstatus_to_exitcode(status))
                return
            time.sleep(0.002)

    thread = threading.Thread(target=reap, daemon=True)
    thread.start()
    command = [sys.executable, "-B", "-c", DESCENDANT, str(pid_path), scenario]
    report = {"passed": False}
    original = KeyboardInterrupt("construction interrupted")
    result = {}

    def save():
        (output / "qualification.json").write_text(json.dumps(report))

    def interrupt_after_leader(child, *_args):
        child.wait(timeout=2)
        raise original

    try:
        try:
            with redirect_stdout(io.StringIO()), \
                    patch.object(subject, "OUTER_OBSERVER_SECONDS", 1 if scenario == "timeout" else 2):
                if scenario == "interrupt":
                    with patch.object(owner, "_wait_process_group", interrupt_after_leader):
                        code = subject.capture_construction(command, output, report, save,
                                                            started_ns=time.monotonic_ns())
                else:
                    code = subject.capture_construction(command, output, report, save,
                                                        started_ns=time.monotonic_ns())
            result.update(returned=True, returncode=code)
        except BaseException as error:
            result.update(returned=False, error=type(error).__name__,
                          original_interruption=error is original)
        result["output_at_return"] = (output / "stdout.bin").read_bytes().hex()
        result["report"] = json.loads((output / "qualification.json").read_text())
        thread.join(timeout=4)
        result["descendant"] = dict(reaped)
        result["output_after_reap"] = (output / "stdout.bin").read_bytes().hex()
        return result
    finally:
        if thread.is_alive() and pid_path.exists():
            try:
                os.kill(int(pid_path.read_text()), signal.SIGKILL)
            except ProcessLookupError:
                pass
            thread.join(timeout=2)
        finish.set()
        thread.join(timeout=1)
        if thread.is_alive() or (pid_path.exists() and not reaped):
            raise AssertionError("construction fixture cleanup was not confirmed")


class NativeColdConstructionProcessTests(unittest.TestCase):
    def observation(self, scenario):
        with tempfile.TemporaryDirectory(prefix="hia-construction-process-") as temporary:
            process = subprocess.run(
                [sys.executable, "-I", "-B", str(Path(__file__).resolve()),
                 "--observe", scenario, temporary],
                capture_output=True, text=True, timeout=12,
            )
            self.assertEqual(process.returncode, 0, process.stderr)
            self.assertEqual(process.stderr, "")
            return json.loads(process.stdout)

    def test_late_group_output_is_complete_before_capture_returns(self):
        observed = self.observation("delayed")
        report = observed["report"]
        self.assertTrue(observed["returned"])
        self.assertEqual(observed["returncode"], 0)
        self.assertEqual(observed["descendant"]["returncode"], 0)
        self.assertEqual(observed["output_at_return"], LATE_OUTPUT.hex())
        self.assertEqual(observed["output_after_reap"], LATE_OUTPUT.hex())
        self.assertEqual(report["stdout"], {"bytes": len(LATE_OUTPUT),
                                           "sha256": sha256(LATE_OUTPUT).hexdigest()})
        self.assertTrue(report["leader_terminal"])
        self.assertTrue(report["process_group_terminal"])
        self.assertTrue(report["terminal"])
        self.assertFalse(report["passed"], "capture alone cannot qualify native construction")

    def test_leader_zero_with_term_ignoring_descendant_still_times_out(self):
        observed = self.observation("timeout")
        report = observed["report"]
        self.assertFalse(observed["returned"])
        self.assertEqual(observed["error"], "TimeoutExpired")
        self.assertEqual(report["returncode"], 0)
        self.assertEqual(observed["descendant"]["returncode"], -signal.SIGKILL)
        self.assertTrue(report["outer_observer_timeout"])
        self.assertTrue(report["cleanup_confirmed"])
        self.assertEqual(report["cleanup_wall_limit_seconds"], 3)
        self.assertLess(report["cleanup_elapsed_ns"], 3_000_000_000)
        self.assertTrue(report["terminal"])
        self.assertFalse(report["passed"])

    def test_original_interruption_is_propagated_after_real_group_cleanup(self):
        observed = self.observation("interrupt")
        report = observed["report"]
        self.assertFalse(observed["returned"])
        self.assertEqual(observed["error"], "KeyboardInterrupt")
        self.assertTrue(observed["original_interruption"])
        self.assertEqual(observed["descendant"]["returncode"], -signal.SIGTERM)
        self.assertFalse(report.get("outer_observer_timeout", False))
        self.assertTrue(report["cleanup_confirmed"])
        self.assertTrue(report["terminal"])
        self.assertFalse(report["passed"])

    def test_unconfirmed_group_never_seals_output_or_claims_terminal(self):
        original = subprocess.TimeoutExpired(["construction"], 360)

        def uncertain_wait(child, *_args):
            child.wait(timeout=2)
            raise original

        with tempfile.TemporaryDirectory(prefix="hia-construction-unconfirmed-") as temporary:
            output = Path(temporary)
            report = {"passed": False}
            with redirect_stdout(io.StringIO()), \
                    patch.object(owner, "_wait_process_group", uncertain_wait), \
                    patch.object(owner, "_cleanup_process_group", return_value=False):
                with self.assertRaises(subprocess.TimeoutExpired) as error:
                    subject.capture_construction(["/usr/bin/true"], output, report,
                                                 lambda: None, started_ns=time.monotonic_ns())
            self.assertIs(error.exception, original)
            self.assertTrue(report["leader_terminal"])
            self.assertFalse(report["process_group_terminal"])
            self.assertFalse(report["terminal"])
            self.assertFalse(report["passed"])
            self.assertNotIn("stdout", report)
            self.assertNotIn("stderr", report)
            self.assertTrue((output / "stdout.bin").is_file())
            self.assertTrue((output / "stderr.bin").is_file())

    def test_original_outer_deadline_is_shared_with_the_complete_group_wait(self):
        self.assertEqual(subject.OUTER_OBSERVER_SECONDS, 360)
        original_wait = owner._wait_process_group
        observed = []

        def wait(child, command, deadline_ns, timeout):
            observed.append((deadline_ns, timeout))
            return original_wait(child, command, deadline_ns, timeout)

        with tempfile.TemporaryDirectory(prefix="hia-construction-deadline-") as temporary:
            report = {"passed": False}
            started = time.monotonic_ns()
            with redirect_stdout(io.StringIO()), patch.object(owner, "_wait_process_group", wait):
                code = subject.capture_construction(["/usr/bin/true"], Path(temporary), report,
                                                    lambda: None, started_ns=started)
            self.assertEqual(code, 0)
            self.assertEqual(observed, [(started + 360_000_000_000, 360)])
            self.assertEqual(report["outer_observer_limit_seconds"], 360)
            self.assertTrue(report["terminal"])
            self.assertFalse(report["passed"])

    def test_missing_executable_does_not_claim_terminal_ownership(self):
        with tempfile.TemporaryDirectory(prefix="hia-construction-spawn-") as temporary:
            output = Path(temporary)
            report = {"passed": False}
            with self.assertRaises(FileNotFoundError):
                subject.capture_construction([str(output / "absent-command")], output, report,
                                             lambda: None, started_ns=time.monotonic_ns())
            self.assertIsNone(report["returncode"])
            self.assertFalse(report["leader_terminal"])
            self.assertFalse(report["process_group_terminal"])
            self.assertFalse(report["terminal"])
            self.assertNotIn("stdout", report)
            self.assertNotIn("stderr", report)


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--observe":
        print(json.dumps(observe(sys.argv[2], Path(sys.argv[3])), sort_keys=True))
    else:
        unittest.main()
