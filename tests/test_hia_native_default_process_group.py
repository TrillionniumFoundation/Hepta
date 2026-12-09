"""Default-install observations must close the complete launched process group.

Real descendants run under a disposable test subreaper. A separate reaper
thread owns only the known grandchild, so an orphan zombie cannot stand in for
a still-running process. The production observer does not acquire subreaper
state from these tests.
"""
from __future__ import annotations

import ctypes
from hashlib import sha256
import json
import os
from pathlib import Path
import runpy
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
from tools import qualify_hia_native_default_distribution as subject

LATE_OUTPUT = b"owned-late-output\n"
DESCENDANT = r"""
import os, pathlib, signal, sys, time
read_fd, write_fd = os.pipe()
pid = os.fork()
if pid:
    os.close(write_fd)
    os.read(read_fd, 1)
    os._exit(0)
os.close(read_fd)
if sys.argv[2] == 'timeout':
    signal.signal(signal.SIGTERM, signal.SIG_IGN)
pathlib.Path(sys.argv[1]).write_text(str(os.getpid()))
os.write(write_fd, b'1')
os.close(write_fd)
if sys.argv[2] == 'delayed':
    time.sleep(0.2)
    os.write(1, b'owned-late-output\n')
    os._exit(0)
while True:
    time.sleep(1)
"""


def observe(scenario, directory, capture_source=None):
    """Run one real process-family observation in a private interpreter."""
    libc = ctypes.CDLL(None, use_errno=True)
    if libc.prctl(36, 1, 0, 0, 0) != 0:
        raise OSError(ctypes.get_errno(), "PR_SET_CHILD_SUBREAPER")
    capture = subject.capture
    if capture_source is not None:
        capture = runpy.run_path(capture_source, run_name="_capture_baseline")["capture"]
    pid_path = directory / "descendant.pid"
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
                # The original leader may not have exited yet. Never reap
                # that leader: Popen owns it in the production observer.
                time.sleep(0.002)
                continue
            if waited == pid:
                reaped.update(pid=pid, returncode=os.waitstatus_to_exitcode(status))
                return
            time.sleep(0.002)

    thread = threading.Thread(target=reap, daemon=True)
    thread.start()
    command = [sys.executable, "-B", "-c", DESCENDANT, str(pid_path), scenario]
    interrupted = KeyboardInterrupt("original observer interruption")
    result = {}

    def interrupt_after_leader(child, *_args):
        child.wait(timeout=2)
        raise interrupted

    try:
        try:
            if scenario == "interrupt":
                with patch.object(owner, "_wait_process_group", interrupt_after_leader):
                    row = capture(directory, scenario, command, timeout=2)
            else:
                row = capture(directory, scenario, command,
                              timeout=0.15 if scenario == "timeout" else 2)
            result.update(returned=True, row=row)
        except BaseException as error:
            result.update(returned=False, error=type(error).__name__,
                          original_interruption=error is interrupted)
        result["output_at_return"] = (directory / (scenario + ".stdout")).read_bytes().hex()
        result["row"] = json.loads((directory / (scenario + ".json")).read_text())
        # Baseline capture can return before the descendant. Waiting here also
        # provides an independent final readback for the delayed-output case.
        thread.join(timeout=4)
        result["descendant"] = dict(reaped)
        result["output_after_reap"] = (directory / (scenario + ".stdout")).read_bytes().hex()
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
            raise AssertionError("test descendant cleanup was not confirmed")


class DefaultDistributionProcessGroupTests(unittest.TestCase):
    def observation(self, scenario):
        with tempfile.TemporaryDirectory(prefix="hia-default-group-") as temporary:
            process = subprocess.run(
                [sys.executable, "-I", "-B", str(Path(__file__).resolve()),
                 "--observe", scenario, temporary],
                capture_output=True, text=True, timeout=12,
            )
            self.assertEqual(process.returncode, 0, process.stderr)
            self.assertEqual(process.stderr, "")
            return json.loads(process.stdout)

    def test_delayed_descendant_output_is_sealed_only_after_the_whole_group_exits(self):
        observed = self.observation("delayed")
        row = observed["row"]
        self.assertTrue(observed["returned"])
        self.assertEqual(observed["descendant"]["returncode"], 0)
        self.assertEqual(observed["output_at_return"], LATE_OUTPUT.hex())
        self.assertEqual(observed["output_after_reap"], LATE_OUTPUT.hex())
        self.assertEqual(row["stdout"], {"bytes": len(LATE_OUTPUT),
                                        "sha256": sha256(LATE_OUTPUT).hexdigest()})
        self.assertTrue(row["passed"])
        self.assertTrue(row["leader_terminal"])
        self.assertTrue(row["process_group_terminal"])
        self.assertTrue(row["terminal"])

    def test_successful_leader_does_not_hide_a_term_ignoring_descendant_timeout(self):
        observed = self.observation("timeout")
        row = observed["row"]
        self.assertFalse(observed["returned"])
        self.assertEqual(observed["error"], "TimeoutExpired")
        self.assertEqual(observed["descendant"]["returncode"], -signal.SIGKILL)
        self.assertFalse(row["passed"])
        self.assertTrue(row["timed_out"])
        self.assertTrue(row["cleanup_confirmed"])
        self.assertEqual(row["cleanup_wall_limit_seconds"], 3)
        self.assertLess(row["cleanup_elapsed_ns"], 3_000_000_000)
        self.assertTrue(row["leader_terminal"])
        self.assertTrue(row["process_group_terminal"])
        self.assertTrue(row["terminal"])

    def test_interruption_cleans_real_descendant_and_propagates_the_original_exception(self):
        observed = self.observation("interrupt")
        row = observed["row"]
        self.assertFalse(observed["returned"])
        self.assertEqual(observed["error"], "KeyboardInterrupt")
        self.assertTrue(observed["original_interruption"])
        self.assertEqual(observed["descendant"]["returncode"], -signal.SIGTERM)
        self.assertFalse(row["passed"])
        self.assertFalse(row.get("timed_out", False))
        self.assertTrue(row["cleanup_confirmed"])
        self.assertTrue(row["terminal"])

    def test_unconfirmed_group_cannot_be_terminal_even_after_the_leader_is_reaped(self):
        original = subprocess.TimeoutExpired(["observed-command"], 0.1)

        def uncertain_wait(child, *_args):
            child.wait(timeout=2)
            raise original

        with tempfile.TemporaryDirectory(prefix="hia-default-unconfirmed-") as temporary:
            directory = Path(temporary)
            with patch.object(owner, "_wait_process_group", uncertain_wait), \
                    patch.object(owner, "_cleanup_process_group", return_value=False):
                with self.assertRaises(subprocess.TimeoutExpired) as error:
                    subject.capture(directory, "unconfirmed", ["/usr/bin/true"], timeout=0.1)
            self.assertIs(error.exception, original)
            row = json.loads((directory / "unconfirmed.json").read_text())
            self.assertFalse(row["passed"])
            self.assertTrue(row["timed_out"])
            self.assertTrue(row["leader_terminal"])
            self.assertFalse(row["process_group_terminal"])
            self.assertFalse(row["terminal"])

    def test_nonzero_exit_remains_a_complete_observation_for_expected_cli_refusals(self):
        with tempfile.TemporaryDirectory(prefix="hia-default-nonzero-") as temporary:
            row = subject.capture(Path(temporary), "refusal", [sys.executable, "-B", "-c", "raise SystemExit(7)"])
            self.assertEqual(row["returncode"], 7)
            self.assertTrue(row["passed"])
            self.assertTrue(row["terminal"])

    def test_spawn_failure_cannot_claim_a_terminal_process_group(self):
        with tempfile.TemporaryDirectory(prefix="hia-default-spawn-") as temporary:
            directory = Path(temporary)
            with self.assertRaises(FileNotFoundError):
                subject.capture(directory, "missing", [directory / "absent-command"])
            row = json.loads((directory / "missing.json").read_text())
            self.assertFalse(row["passed"])
            self.assertFalse(row["leader_terminal"])
            self.assertFalse(row["process_group_terminal"])
            self.assertFalse(row["terminal"])


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--observe":
        source = sys.argv[4] if len(sys.argv) > 4 else None
        print(json.dumps(observe(sys.argv[2], Path(sys.argv[3]), source), sort_keys=True))
    else:
        unittest.main()
