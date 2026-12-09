"""Trace startup and cleanup controls; recorded processes grant no native qualification."""
from pathlib import Path
import json
import os
import select
import signal
import subprocess
import sys
import tempfile
import threading
import unittest
from unittest.mock import patch

from tools import build_hia_native_distribution as native


PROBE_TRACE = '901 execve("/usr/bin/true", ["/usr/bin/true"], 0x0 /* 4 vars */) = 0\n'
OWNER = "/fixture/native-owner"
OWNER_TRACE = '902 execve("/fixture/native-owner", ["/fixture/native-owner"], 0x0) = 0\n'


class RecordedProcess:
    """Explicit process observations, never an executed product image."""
    def __init__(self, outcomes, pid):
        self.outcomes = iter(outcomes)
        self.pid = pid
        self.returncode = None
        self.waits = []
        self.group_checks = 0
        self.group_absent = False
        self.group_signalled = False

    def wait(self, *, timeout):
        self.waits.append(timeout)
        outcome = next(self.outcomes)
        if isinstance(outcome, BaseException):
            raise outcome
        self.returncode = outcome
        return outcome


class NativeDistributionTraceTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory(prefix="hia-trace-controls-")))
        self.counter = 0

    def attempt(self, cases, error=None, *, timeout=756):
        self.counter += 1
        output = self.root / str(self.counter)
        output.mkdir(mode=0o700)
        report = {"calls": [], "passed": False, "qualification_granted_by_bridge": False}
        starts, children = [], []

        def start(command, **options):
            if children and cases[len(starts) - 1].get("require_group_exit_before_next_start"):
                self.assertTrue(children[-1].group_absent)
            starts.append((command, options))
            case = cases[len(starts) - 1]
            if "launch_error" in case:
                raise case["launch_error"]
            options["stdout"].write(case.get("stdout", b""))
            options["stderr"].write(case.get("stderr", b""))
            trace = case.get("trace", PROBE_TRACE)
            if trace is not None:
                Path(command[command.index("-o") + 1]).write_text(trace)
            child = RecordedProcess(case.get("outcomes", (0,)), 43123 + len(starts))
            children.append(child)
            return child

        def signal_group(pid, termination):
            index = next(index for index, child in enumerate(children) if child.pid == pid)
            child, case = children[index], cases[index]
            if termination:
                child.group_signalled = True
            elif child.returncode is not None and not case.get("group_persists"):
                child.group_checks += 1
                if case.get("group_waits_for_signal") and not child.group_signalled:
                    return
                if child.group_checks > case.get("group_alive_polls", 0):
                    child.group_absent = True
                    raise ProcessLookupError(pid)

        with patch.object(native.subprocess, "Popen", side_effect=start), \
                patch.object(native.os, "killpg", side_effect=signal_group) as kill:
            if error is not None:
                with self.assertRaises(error) as caught:
                    native._native_call(output, "native-owner", [OWNER], timeout, report)
                result = caught.exception
            else:
                result = native._native_call(output, "native-owner", [OWNER], timeout, report)
            signals = [call.args for call in kill.call_args_list if call.args[1] != 0]
        self.assertEqual(json.loads((output / "build.json").read_bytes()), report)
        self.assertFalse(report["passed"])
        self.assertFalse(report["qualification_granted_by_bridge"])
        self.assertEqual(len(report["calls"]), 1)
        row = report["calls"][0]
        if not row["native_started"]:
            self.assertFalse((output / "native-owner.stdout").exists())
            self.assertFalse(row["native_descendants_only"])
            self.assertFalse(row["terminal"])
        if starts:
            command, options = starts[0]
            self.assertEqual(command[:7], ["/usr/bin/strace", "-D", "-f", "--seccomp-bpf", "-qq",
                                           "-e", "trace=execve,execveat"])
            self.assertEqual(command[-2:], ["--", "/usr/bin/true"])
            self.assertTrue(options["start_new_session"])
            self.assertEqual(options["env"], {"PATH": "", "LANG": "C", "LC_ALL": "C", "TZ": "UTC"})
        return result, row, starts, children, signals

    def test_ptrace_denial_never_starts_native_owner_and_retains_diagnostics(self):
        refusal = b"strace: ptrace(PTRACE_SEIZE): Operation not permitted\n"
        result, row, starts, children, signals = self.attempt(
            [{"stderr": refusal, "trace": "", "outcomes": (1,)}], ValueError)
        self.assertIn("native trace capability unavailable", str(result))
        self.assertIn("Operation not permitted", str(result))
        self.assertEqual(len(starts), 1)
        self.assertEqual(signals, [])
        self.assertLessEqual(children[0].waits[0], 5)
        self.assertEqual(row["trace_preflight"]["stderr"], native._pin(refusal))
        self.assertFalse(row["trace_preflight"]["passed"])
        self.assertTrue(row["trace_preflight"]["terminal"])

    def test_zero_exit_without_complete_actual_exec_trace_is_not_capability(self):
        for trace in (None, "", PROBE_TRACE.replace(" = 0", " = -1 EPERM"),
                      PROBE_TRACE.replace("/usr/bin/true", "/another/program"),
                      PROBE_TRACE + PROBE_TRACE, PROBE_TRACE + '902 execveat(3, "", [], 0, AT_EMPTY_PATH) = 0\n'):
            with self.subTest(trace=trace):
                _, row, starts, _, _ = self.attempt([{"trace": trace}], ValueError)
                self.assertEqual(len(starts), 1)
                self.assertFalse(row["trace_preflight"]["passed"])

    def test_unexpected_probe_output_or_nonzero_exit_cannot_start_owner(self):
        for case in ({"stdout": b"unexpected"}, {"stderr": b"warning"}, {"outcomes": (1,)}):
            with self.subTest(case=case):
                _, row, starts, _, _ = self.attempt([case], ValueError)
                self.assertEqual(len(starts), 1)
                self.assertFalse(row["trace_preflight"]["passed"])

    def test_missing_tracer_is_explicit_unavailable_without_owner_launch(self):
        result, row, starts, _, _ = self.attempt(
            [{"launch_error": FileNotFoundError("/usr/bin/strace absent")}], ValueError)
        self.assertIn("native trace capability unavailable", str(result))
        self.assertEqual(len(starts), 1)
        self.assertFalse(row["trace_preflight"]["terminal"])

    def test_blocked_probe_is_group_terminated_with_bounded_reaping(self):
        expired = subprocess.TimeoutExpired("recorded tracer", 5)
        result, row, starts, children, signals = self.attempt(
            [{"outcomes": (expired, -signal.SIGTERM)}], ValueError)
        self.assertIn("native trace capability unavailable", str(result))
        self.assertEqual(signals, [(children[0].pid, signal.SIGTERM)])
        self.assertEqual(len(starts), 1)
        self.assertEqual(len(children[0].waits), 2)
        self.assertLessEqual(children[0].waits[1], 2)
        self.assertTrue(row["trace_preflight"]["timed_out"])
        self.assertTrue(row["trace_preflight"]["terminal"])

    def test_stubborn_probe_is_killed_inside_same_cleanup_budget(self):
        expired = subprocess.TimeoutExpired("recorded tracer", 5)
        _, row, starts, children, signals = self.attempt(
            [{"outcomes": (expired, expired, -signal.SIGKILL)}], ValueError)
        self.assertEqual(signals, [(children[0].pid, signal.SIGTERM), (children[0].pid, signal.SIGKILL)])
        self.assertEqual(len(starts), 1)
        self.assertLessEqual(sum(children[0].waits[1:]), 3)
        self.assertTrue(row["trace_preflight"]["terminal"])

    def test_unconfirmed_probe_cleanup_stays_failed_and_never_starts_owner(self):
        expired = subprocess.TimeoutExpired("recorded tracer", 5)
        result, row, starts, children, signals = self.attempt(
            [{"outcomes": (expired, expired, expired)}], ValueError)
        self.assertIn("cleanup unconfirmed", str(result))
        self.assertFalse(row["trace_preflight"]["terminal"])
        self.assertFalse(row["trace_preflight"]["passed"])
        self.assertEqual(len(starts), 1)
        self.assertEqual(len(signals), 2)
        self.assertLessEqual(sum(children[0].waits[1:]), 3)

    def test_interrupt_cleans_probe_group_and_propagates_without_owner(self):
        _, row, starts, children, signals = self.attempt(
            [{"outcomes": (KeyboardInterrupt(), -signal.SIGTERM)}], KeyboardInterrupt)
        self.assertEqual(len(starts), 1)
        self.assertEqual(signals, [(children[0].pid, signal.SIGTERM)])
        self.assertTrue(row["trace_preflight"]["terminal"])
        self.assertFalse(row["trace_preflight"]["timed_out"])

    def test_terminal_leader_with_unconfirmed_group_is_not_reported_clean(self):
        expired = subprocess.TimeoutExpired("recorded tracer", 5)
        result, row, starts, children, signals = self.attempt(
            [{"outcomes": (expired, -signal.SIGTERM), "group_persists": True}], ValueError)
        self.assertIn("cleanup unconfirmed", str(result))
        self.assertTrue(row["trace_preflight"]["leader_terminal"])
        self.assertFalse(row["trace_preflight"]["terminal"])
        self.assertFalse(row["trace_preflight"]["cleanup_confirmed"])
        self.assertFalse(row["trace_preflight"]["passed"])
        self.assertEqual(len(starts), 1)
        self.assertEqual(signals, [(children[0].pid, signal.SIGTERM), (children[0].pid, signal.SIGKILL)])

    def test_owner_timeout_preserves_original_error_and_bounded_kill_wait(self):
        expired = subprocess.TimeoutExpired("recorded native owner", 756)
        result, row, starts, children, signals = self.attempt(
            [{}, {"trace": OWNER_TRACE, "outcomes": (expired, expired, -signal.SIGKILL)}],
            subprocess.TimeoutExpired)
        self.assertIs(result, expired)
        self.assertEqual(len(starts), 2)
        self.assertEqual(signals, [(children[1].pid, signal.SIGTERM), (children[1].pid, signal.SIGKILL)])
        self.assertEqual(len(children[1].waits), 3)
        self.assertLessEqual(sum(children[1].waits[1:]), 3)
        self.assertTrue(row["timed_out"])
        self.assertTrue(row["leader_terminal"])
        self.assertTrue(row["terminal"])
        self.assertTrue(row["cleanup_confirmed"])
        self.assertFalse(row["native_descendants_only"])

    def test_owner_unconfirmed_group_preserves_original_failure(self):
        expired = subprocess.TimeoutExpired("recorded native owner", 756)
        result, row, starts, children, signals = self.attempt(
            [{}, {"trace": OWNER_TRACE, "outcomes": (expired, -signal.SIGTERM), "group_persists": True}],
            subprocess.TimeoutExpired)
        self.assertIs(result, expired)
        self.assertIn("cleanup unconfirmed", "\n".join(result.__notes__))
        self.assertEqual(len(starts), 2)
        self.assertEqual(signals, [(children[1].pid, signal.SIGTERM), (children[1].pid, signal.SIGKILL)])
        self.assertTrue(row["leader_terminal"])
        self.assertFalse(row["terminal"])
        self.assertFalse(row["cleanup_confirmed"])
        self.assertFalse(row["native_descendants_only"])

    def test_owner_unreaped_leader_never_waits_without_timeout(self):
        expired = subprocess.TimeoutExpired("recorded native owner", 756)
        result, row, starts, children, signals = self.attempt(
            [{}, {"trace": OWNER_TRACE, "outcomes": (expired, expired, expired)}],
            subprocess.TimeoutExpired)
        self.assertIs(result, expired)
        self.assertIn("cleanup unconfirmed", "\n".join(result.__notes__))
        self.assertEqual(len(starts), 2)
        self.assertEqual(signals, [(children[1].pid, signal.SIGTERM), (children[1].pid, signal.SIGKILL)])
        self.assertEqual(len(children[1].waits), 3)
        self.assertLessEqual(sum(children[1].waits[1:]), 3)
        self.assertFalse(row["leader_terminal"])
        self.assertFalse(row["terminal"])
        self.assertFalse(row["cleanup_confirmed"])
        self.assertFalse(row["native_descendants_only"])

    def test_success_waits_for_delayed_probe_and_owner_group_exit(self):
        result, row, starts, children, signals = self.attempt(
            [{"group_alive_polls": 2, "require_group_exit_before_next_start": True},
             {"trace": OWNER_TRACE, "stdout": b"recorded owner receipt\n", "group_alive_polls": 2}])
        self.assertEqual(result, b"recorded owner receipt\n")
        self.assertEqual(len(starts), 2)
        self.assertEqual(signals, [])
        self.assertTrue(all(child.group_absent for child in children))
        self.assertTrue(row["trace_preflight"]["passed"])
        self.assertTrue(row["trace_preflight"]["terminal"])
        self.assertTrue(row["native_descendants_only"])
        self.assertTrue(row["leader_terminal"])
        self.assertTrue(row["terminal"])

    def test_zero_exit_probe_group_timeout_cannot_grant_capability(self):
        result, row, starts, children, signals = self.attempt(
            [{"group_waits_for_signal": True}, {"trace": OWNER_TRACE}], ValueError, timeout=0.05)
        self.assertIn("native trace capability unavailable", str(result))
        self.assertEqual(len(starts), 1)
        self.assertEqual(signals, [(children[0].pid, signal.SIGTERM)])
        self.assertEqual(row["trace_preflight"]["returncode"], 0)
        self.assertTrue(row["trace_preflight"]["timed_out"])
        self.assertTrue(row["trace_preflight"]["cleanup_confirmed"])
        self.assertFalse(row["trace_preflight"]["passed"])
        self.assertFalse(row["native_started"])

    def test_zero_exit_owner_group_timeout_cannot_grant_trace_admission(self):
        _, row, starts, children, signals = self.attempt(
            [{}, {"trace": OWNER_TRACE, "group_waits_for_signal": True}],
            subprocess.TimeoutExpired, timeout=0.05)
        self.assertEqual(len(starts), 2)
        self.assertEqual(signals, [(children[1].pid, signal.SIGTERM)])
        self.assertEqual(row["returncode"], 0)
        self.assertTrue(row["trace_preflight"]["passed"])
        self.assertTrue(row["timed_out"])
        self.assertTrue(row["leader_terminal"])
        self.assertTrue(row["terminal"])
        self.assertTrue(row["cleanup_confirmed"])
        self.assertFalse(row["native_descendants_only"])

    def test_actual_group_companion_is_killed_after_leader_exits_on_term(self):
        self.actual_group_cleanup_control(owner=False)

    def test_actual_owner_interrupt_cleans_entire_group_and_propagates(self):
        self.actual_group_cleanup_control(owner=True)

    def actual_group_cleanup_control(self, *, owner):
        """Real isolated group and signals; startup/failure observations are recorded."""
        leader = subprocess.Popen(
            [sys.executable, "-B", "-c", "import time; print('ready', flush=True); time.sleep(30)"],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, process_group=0)
        companion = reaper = None
        try:
            self.assertTrue(select.select([leader.stdout], [], [], 2)[0])
            self.assertEqual(leader.stdout.readline(), b"ready\n")
            companion = subprocess.Popen(
                [sys.executable, "-B", "-c",
                 "import signal,time; signal.signal(signal.SIGTERM,signal.SIG_IGN); "
                 "print('ready',flush=True); time.sleep(30)"],
                stdout=subprocess.PIPE, stderr=subprocess.PIPE, process_group=leader.pid)
            self.assertTrue(select.select([companion.stdout], [], [], 2)[0])
            self.assertEqual(companion.stdout.readline(), b"ready\n")
            # This fixture owns both children, so reap the companion just as
            # the system reaper would reap the detached tracer after SIGKILL.
            reaper = threading.Thread(target=companion.wait, daemon=True)
            reaper.start()
            initial_failure = (KeyboardInterrupt("recorded native owner interruption") if owner
                               else subprocess.TimeoutExpired("recorded probe startup", 5))

            class Probe:
                pid = leader.pid
                first_wait = True

                @property
                def returncode(self):
                    return leader.returncode

                def wait(self, *, timeout):
                    if self.first_wait:
                        self.first_wait = False
                        raise initial_failure
                    return leader.wait(timeout=timeout)

            def start_process(command, **options):
                if owner and command[-1] == "/usr/bin/true":
                    Path(command[command.index("-o") + 1]).write_text(PROBE_TRACE)
                    return RecordedProcess((0,), 2_147_483_647)
                return Probe()

            output = self.root / "actual-process-group"
            output.mkdir(mode=0o700)
            report = {"calls": [], "passed": False, "qualification_granted_by_bridge": False}
            with patch.object(native.subprocess, "Popen", side_effect=start_process) as start:
                with self.assertRaises(KeyboardInterrupt if owner else ValueError) as caught:
                    native._native_call(output, "native-owner", [OWNER], 756, report)
            if owner:
                self.assertIs(caught.exception, initial_failure)
            with self.assertRaises(ProcessLookupError):
                os.killpg(leader.pid, 0)
            self.assertEqual(leader.returncode, -signal.SIGTERM)
            self.assertEqual(companion.returncode, -signal.SIGKILL)
            self.assertEqual(start.call_count, 2 if owner else 1)
            row = report["calls"][0]
            probe = row["trace_preflight"]
            cleaned = row if owner else probe
            self.assertTrue(cleaned["leader_terminal"])
            self.assertTrue(cleaned["terminal"])
            self.assertTrue(cleaned["cleanup_confirmed"])
            self.assertLess(cleaned["cleanup_elapsed_ns"], 3_000_000_000)
            self.assertEqual(probe["wall_limit_seconds"], 5)
            self.assertEqual(cleaned["cleanup_wall_limit_seconds"], 3)
            self.assertEqual(probe["passed"], owner)
            self.assertFalse(probe["native_qualification_claimed"])
            self.assertEqual(row["native_started"], owner)
            self.assertEqual(row["terminal"], owner)
            self.assertFalse(row["native_descendants_only"])
            self.assertFalse(report["passed"])
            self.assertFalse(report["qualification_granted_by_bridge"])
        finally:
            try:
                os.killpg(leader.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            for child in (leader, companion):
                if child is not None:
                    child.wait(timeout=3)
                    child.stdout.close()
                    child.stderr.close()
            if reaper is not None:
                reaper.join(timeout=1)

    def test_successful_probe_is_charged_to_unchanged_native_observer_budget(self):
        result, row, starts, children, signals = self.attempt(
            [{}, {"trace": OWNER_TRACE, "stdout": b"recorded owner receipt\n"}])
        self.assertEqual(result, b"recorded owner receipt\n")
        self.assertEqual(len(starts), 2)
        self.assertEqual(signals, [])
        self.assertEqual(starts[0][0][:7], starts[1][0][:7])
        self.assertEqual(starts[1][0][-2:], ["--", OWNER])
        self.assertEqual(row["timeout_seconds"], 756)
        self.assertGreater(children[1].waits[0], 0)
        self.assertLess(children[1].waits[0], 756)
        self.assertTrue(row["trace_preflight"]["passed"])
        self.assertFalse(row["trace_preflight"]["native_qualification_claimed"])
        self.assertTrue(row["native_descendants_only"])
        self.assertEqual(native.native_distribution_observer_timeout(cold_only=True), 756)
        self.assertEqual(native.native_distribution_observer_timeout(), 9114)

    def test_successful_probe_does_not_replace_real_owner_trace_admission(self):
        result, row, starts, _, _ = self.attempt(
            [{}, {"trace": '902 execve("/usr/bin/python", [], 0x0) = 0\n'}], ValueError)
        self.assertIn("unexpected descendant", str(result))
        self.assertEqual(len(starts), 2)
        self.assertTrue(row["trace_preflight"]["passed"])
        self.assertFalse(row["native_descendants_only"])


if __name__ == "__main__":
    unittest.main()
