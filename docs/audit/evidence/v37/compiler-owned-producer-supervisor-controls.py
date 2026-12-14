"""Deterministic controls for Source supervision; no real child or signal is allowed."""
from __future__ import annotations

from contextlib import contextmanager, ExitStack
import importlib.util
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("bounded_source_method", ROOT / "source_observation.py")
method = importlib.util.module_from_spec(spec)
spec.loader.exec_module(method)
AUDIT = {"subprocess.Popen": 0, "os.kill": 0, "os.killpg": 0}


def audit(event, args):
    if event in AUDIT:
        AUDIT[event] += 1
        raise AssertionError("Source supervision control attempted a real child or signal")
sys.addaudithook(audit)


class FakeProcess:
    pid = 91731

    def __init__(self, events, exit_code=0):
        self.events = events
        self.reaped = False
        self.exit_code = exit_code

    def wait(self, timeout):
        if self.reaped or not 0 < timeout <= 3:
            raise AssertionError("invalid repeated or unbounded leader wait")
        self.events.append(("wait", timeout))
        self.reaped = True
        return self.exit_code


class SourceSupervisorControls(unittest.TestCase):
    @contextmanager
    def controlled(self, *, output=None, query=None, sid=None, clock=None):
        with tempfile.TemporaryDirectory(prefix="hia-source-supervisor-controls-") as folder:
            directory = Path(folder).resolve()
            events = []
            process = FakeProcess(events)
            observed = SimpleNamespace(si_pid=process.pid)
            query_count = 0

            def waitid(which, pid, flags):
                nonlocal query_count
                self.assertFalse(process.reaped)
                self.assertEqual((which, pid), (os.P_PID, process.pid))
                self.assertTrue(flags & os.WNOWAIT)
                query_count += 1
                events.append(("waitid", flags))
                if query is not None:
                    return query(query_count, observed)
                return observed

            def group(pid):
                self.assertFalse(process.reaped)
                self.assertEqual(pid, process.pid)
                events.append(("pgid", pid))
                return pid

            def session(pid):
                self.assertFalse(process.reaped)
                self.assertEqual(pid, process.pid)
                events.append(("sid", pid))
                return sid(sum(1 for item in events if item[0] == "sid")) if sid else pid

            def killpg(pid, which):
                self.assertFalse(process.reaped)
                self.assertEqual(pid, process.pid)
                self.assertEqual(events[-2:], [("pgid", pid), ("sid", pid)])
                events.append(("signal", int(which)))

            def popen(argv, **kwargs):
                self.assertTrue(kwargs["start_new_session"])
                self.assertEqual(kwargs["stdin"], subprocess.DEVNULL)
                events.append(("Popen", tuple(argv)))
                if output is not None:
                    output(kwargs["stdout"], kwargs["stderr"])
                return process

            with ExitStack() as stack:
                stack.enter_context(patch.object(method.subprocess, "Popen", side_effect=popen))
                stack.enter_context(patch.object(method.os, "waitid", side_effect=waitid))
                stack.enter_context(patch.object(method.os, "getpgid", side_effect=group))
                stack.enter_context(patch.object(method.os, "getsid", side_effect=session))
                stack.enter_context(patch.object(method.os, "killpg", side_effect=killpg))
                stack.enter_context(patch.object(method.signal, "getsignal", return_value=signal.SIG_DFL))
                stack.enter_context(patch.object(method.time, "sleep", return_value=None))
                if clock is not None:
                    stack.enter_context(patch.object(method.time, "monotonic", side_effect=clock))
                yield directory, events, process

    def run_phase(self, directory, label="normal"):
        return method.run_phase(label, ["controlled-python", "Source-only"], 30.0,
            source=directory, env={}, evidence=directory, deadline=method.time.monotonic() + 600.0)

    def receipt(self, directory, label="normal"):
        return json.loads((directory / (label + ".command.json")).read_text())

    def assert_order(self, events):
        kinds = [item[0] for item in events]
        self.assertEqual([item[1] for item in events if item[0] == "signal"],
                         [int(signal.SIGTERM), int(signal.SIGKILL)])
        self.assertEqual(kinds.count("wait"), 1)
        self.assertLess(max(i for i, kind in enumerate(kinds) if kind == "signal"), kinds.index("wait"))
        self.assertNotIn("signal", kinds[kinds.index("wait") + 1:])

    def test_default_sigchld_gate_precedes_popen(self):
        with self.controlled() as (directory, events, _process), \
                patch.object(method.signal, "getsignal", return_value=signal.SIG_IGN):
            with self.assertRaisesRegex(RuntimeError, "default SIGCHLD"):
                self.run_phase(directory)
            self.assertNotIn("Popen", [item[0] for item in events])
            self.assertEqual(self.receipt(directory)["status"], "FAILED")

    def test_missing_nonreaping_waitid_gate_precedes_popen(self):
        with self.controlled() as (directory, events, _process):
            original = method.os.WNOWAIT
            delattr(method.os, "WNOWAIT")
            try:
                with self.assertRaisesRegex(RuntimeError, "unreaped Linux"):
                    self.run_phase(directory)
            finally:
                method.os.WNOWAIT = original
            self.assertNotIn("Popen", [item[0] for item in events])

    def test_fast_exit_preserves_identity_through_both_signals_then_reaps(self):
        with self.controlled() as (directory, events, process):
            record = self.run_phase(directory)
            self.assertEqual(record["status"], "EXIT_ZERO")
            self.assertTrue(process.reaped)
            self.assert_order(events)
            self.assertFalse(record["cleanup"]["ECHILD_claimed"])
            self.assertFalse(record["cleanup"]["escaped_descendants_excluded"])
            self.assertTrue(record["stdout"]["complete"])
            self.assertTrue(record["stderr"]["complete"])

    def test_query_exception_cleans_before_propagating_same_original_exception(self):
        original = OSError("controlled wait query failed")
        def query(number, value):
            if number == 1:
                raise original
            return value
        with self.controlled(query=query) as (directory, events, process):
            with self.assertRaises(OSError) as raised:
                self.run_phase(directory)
            self.assertIs(raised.exception, original)
            self.assertTrue(process.reaped)
            self.assert_order(events)
            record = self.receipt(directory)
            self.assertEqual(record["status"], "FAILED")
            self.assertEqual(record["original_failure"]["message"], str(original))
            self.assertTrue(record["cleanup"]["leader_reaped"])

    def test_stream_stat_exception_also_cleans_before_original_failure(self):
        original_stat = Path.stat
        original = OSError("controlled stream stat failed")
        done = False
        def observed_stat(path, *args, **kwargs):
            nonlocal done
            if path.name == "normal.stdout" and not done:
                done = True
                raise original
            return original_stat(path, *args, **kwargs)
        with self.controlled() as (directory, events, process), \
                patch.object(Path, "stat", observed_stat):
            with self.assertRaises(OSError) as raised:
                self.run_phase(directory)
            self.assertIs(raised.exception, original)
            self.assertTrue(process.reaped)
            self.assert_order(events)
            self.assertEqual(self.receipt(directory)["status"], "FAILED")

    def test_keyboard_interrupt_is_not_replaced_or_swallowed_by_cleanup(self):
        original = KeyboardInterrupt("controlled interruption")
        def query(number, value):
            if number == 1:
                raise original
            return value
        with self.controlled(query=query) as (directory, events, process):
            with self.assertRaises(KeyboardInterrupt) as raised:
                self.run_phase(directory)
            self.assertIs(raised.exception, original)
            self.assertTrue(process.reaped)
            self.assert_order(events)

    def test_new_control_signal_during_cleanup_is_not_hidden_by_original_io_failure(self):
        original = OSError("controlled first query failed")
        interrupt = KeyboardInterrupt("controlled cleanup interruption")
        def query(number, _value):
            raise original if number == 1 else interrupt
        with self.controlled(query=query) as (directory, events, process):
            with self.assertRaises(KeyboardInterrupt) as raised:
                self.run_phase(directory)
            self.assertIs(raised.exception, interrupt)
            self.assertFalse(process.reaped)
            self.assertNotIn("signal", [item[0] for item in events])
            record = self.receipt(directory)
            self.assertEqual(record["original_failure"]["type"], "OSError")
            self.assertEqual(record["cleanup_failure"]["type"], "KeyboardInterrupt")

    def test_missing_original_wait_relation_never_signals_reusable_numeric_group(self):
        original = ChildProcessError("controlled original leader was already reaped")
        def query(_number, _value):
            raise original
        with self.controlled(query=query) as (directory, events, process):
            with self.assertRaises(ChildProcessError) as raised:
                self.run_phase(directory)
            self.assertIs(raised.exception, original)
            self.assertFalse(process.reaped)
            self.assertNotIn("signal", [item[0] for item in events])
            self.assertNotIn("wait", [item[0] for item in events])
            self.assertEqual(self.receipt(directory)["cleanup"]["status"], "FAILED")

    def test_first_signal_sid_mismatch_is_refused_before_any_signal(self):
        with self.controlled(sid=lambda count: -1) as (directory, events, process):
            with self.assertRaisesRegex(RuntimeError, "PGID/SID"):
                self.run_phase(directory)
            self.assertFalse(process.reaped)
            self.assertNotIn("signal", [item[0] for item in events])
            self.assertEqual(self.receipt(directory)["status"], "FAILED")

    def test_second_signal_rechecks_sid_without_post_reap_signal(self):
        with self.controlled(sid=lambda count: FakeProcess.pid if count == 1 else -1) as (
                directory, events, process):
            with self.assertRaisesRegex(RuntimeError, "PGID/SID"):
                self.run_phase(directory)
            self.assertEqual([item[1] for item in events if item[0] == "signal"],
                             [int(signal.SIGTERM)])
            self.assertFalse(process.reaped)
            self.assertNotIn("wait", [item[0] for item in events])

    def test_each_oversized_fast_exit_stream_is_incomplete_and_refused(self):
        for channel in (0, 1):
            def output(out, err):
                stream = (out, err)[channel]
                stream.write(b"x" * (method.STREAM_CAP + 1))
                stream.flush()
            with self.subTest(channel=channel), self.controlled(output=output) as (
                    directory, events, process):
                with self.assertRaisesRegex(RuntimeError, "original boundary"):
                    self.run_phase(directory)
                record = self.receipt(directory)
                self.assertTrue(process.reaped)
                self.assert_order(events)
                self.assertTrue(record["capture_cap_exceeded"])
                retained = record[("stdout", "stderr")[channel]]
                self.assertFalse(retained["complete"])
                self.assertIsNone(retained["pin"])
                self.assertEqual(retained["observed_prefix"]["bytes"], method.STREAM_CAP)

    def test_deadline_even_for_fast_exit_keeps_original_failure(self):
        values = iter([0.0, 0.0, 31.0, 31.01, 31.02, 31.03, 31.04, 31.05, 31.06, 31.07])
        last = 31.08
        def clock():
            nonlocal last
            last = next(values, last)
            return last
        with self.controlled(clock=clock) as (directory, events, process):
            with self.assertRaisesRegex(RuntimeError, "original boundary"):
                self.run_phase(directory)
            self.assertTrue(process.reaped)
            self.assert_order(events)
            self.assertTrue(self.receipt(directory)["timed_out"])

    def test_late_or_failed_leader_reap_never_yields_exit_zero(self):
        with self.controlled() as (directory, events, process), \
                patch.object(process, "wait", side_effect=subprocess.TimeoutExpired("controlled", 3)):
            with self.assertRaises(subprocess.TimeoutExpired):
                self.run_phase(directory)
            record = self.receipt(directory)
            self.assertEqual(record["status"], "FAILED")
            self.assertFalse(record["cleanup"]["leader_reaped"])
            self.assertEqual([item[1] for item in events if item[0] == "signal"],
                             [int(signal.SIGTERM), int(signal.SIGKILL)])

    def test_source_unique_ids_accept_actual_shape_and_refuse_missing_duplicate_or_skipped(self):
        lines = [name + " (__main__." + method.SOURCE_CLASS + "." + name + ") ... ok"
                 for name in method.SOURCE_METHODS]
        raw = ("\n".join(lines) + "\n\nRan 7 tests in 0.1s\n\nOK\n").encode()
        ids = method.require_source_stderr(raw)
        self.assertEqual(len(ids), 7)
        for changed in (
                ("\n".join(lines[:-1]) + "\n\nRan 7 tests in 0.1s\n\nOK\n").encode(),
                raw.replace(lines[0].encode(), lines[1].encode()),
                raw.replace(b" ... ok", b" ... skipped 'controlled'", 1)):
            with self.subTest(raw=changed[:80]), self.assertRaises(ValueError):
                method.require_source_stderr(changed)


if __name__ == "__main__":
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(SourceSupervisorControls)
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    report = {
        "status": "PASS" if result.wasSuccessful() and not result.skipped and result.testsRun == 14 else "FAIL",
        "tests_run": result.testsRun, "errors": len(result.errors), "failures": len(result.failures),
        "skipped": len(result.skipped), "real_children": AUDIT["subprocess.Popen"],
        "real_signals": AUDIT["os.kill"] + AUDIT["os.killpg"], "audit_events": AUDIT,
    }
    print(json.dumps(report, sort_keys=True), flush=True)
    raise SystemExit(0 if report["status"] == "PASS" and not any(AUDIT.values()) else 1)
