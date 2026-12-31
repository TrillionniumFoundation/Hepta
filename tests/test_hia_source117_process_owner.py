"""Actual bounded process controls for the source117 controller adapter.

These are ordinary Python process fixtures. They execute no HIA compiler,
native artifact, source author, installation or original 117-step gate.
"""
from __future__ import annotations

from contextlib import contextmanager
import ctypes
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import tempfile
import unittest

from tools import hia_selfhost_process_owner as original
from tools.hia_source117_process_owner import run_source_command


FAMILY = r'''
import json,os,signal,sys,time
from pathlib import Path
folder=Path(sys.argv[1]);mode=sys.argv[2]
if mode=="ignore-term":
    signal.signal(signal.SIGTERM,signal.SIG_IGN)
def record(role):
    raw=Path("/proc/%d/stat"%os.getpid()).read_text()
    fields=raw[raw.rfind(")")+2:].split()
    value={"role":role,"pid":os.getpid(),"ppid":os.getppid(),
           "pgid":os.getpgid(0),"sid":os.getsid(0),"start_ticks":int(fields[19]),
           "term_ignored":signal.getsignal(signal.SIGTERM)==signal.SIG_IGN}
    fd=os.open(folder/"family.jsonl",os.O_WRONLY|os.O_APPEND|os.O_CREAT,0o600)
    os.write(fd,(json.dumps(value)+"\n").encode());os.close(fd)
record("leader")
child=os.fork()
if child==0:
    os.setsid();record("new_session_child")
    grandchild=os.fork()
    if grandchild==0:
        os.setsid();record("new_session_grandchild")
        (folder/"ready").write_text("ready")
        time.sleep(30)
        raise SystemExit(0)
    time.sleep(30)
    raise SystemExit(0)
deadline=time.monotonic()+3
while not (folder/"ready").exists():
    if time.monotonic()>=deadline:raise RuntimeError("fixture readiness deadline")
    time.sleep(.005)
os.write(1,b"family-ready\n")
if mode=="killed-parent":
    os.kill(os.getpid(),signal.SIGKILL)
time.sleep(30)
'''


@contextmanager
def fixture(label):
    retained = os.environ.get("HIA_SOURCE117_LIFECYCLE_RESULTS")
    if retained is None:
        with tempfile.TemporaryDirectory(prefix="hia-source117-" + label + "-") as value:
            yield Path(value)
    else:
        base = Path(retained)
        base.mkdir(parents=True, exist_ok=True)
        yield Path(tempfile.mkdtemp(prefix=label + "-", dir=base))


@unittest.skipUnless(sys.platform == "linux", "source controller ownership is explicitly Linux-only")
class Source117ProcessOwnerTests(unittest.TestCase):
    def run_command(self, root, command, seconds=5):
        result = run_source_command(
            command, cwd=root,
            env={"PATH": "/usr/bin:/bin", "LANG": "C.UTF-8", "GITHUB_WORKSPACE": str(root)},
            stdout_path=root / "stdout.log", stderr_path=root / "stderr.log",
            receipt_path=root / "owner.json", budget_seconds=seconds)
        print(json.dumps({"test": self.id(), "result": result}), flush=True)
        self.assertIs(result["native_qualified"], False)
        self.assertEqual(result["qualification_seconds"], seconds)
        self.assertEqual(result["cleanup_seconds"], 3)
        return result

    def assert_gone(self, result):
        self.assertTrue(result["cleanup"]["complete"], result)
        self.assertTrue(result["cleanup"]["observed_echild"], result)
        self.assertTrue(result["cleanup"]["leader_reaped"], result)
        self.assertEqual(result["cleanup"]["remaining_direct_children"], [])
        for item in result["direct_and_adopted_children"]:
            try:
                current = original.process_identity(item["pid"])
            except (FileNotFoundError, ProcessLookupError):
                continue
            self.assertNotEqual(current["start_ticks"], item["start_ticks"], item)

    def run_family(self, mode):
        with fixture(mode) as root:
            seconds = 5 if mode == "killed-parent" else 1.5
            result = self.run_command(
                root, [sys.executable, "-I", "-S", "-B", "-c", FAMILY, str(root), mode], seconds)
            records = [json.loads(line) for line in (root / "family.jsonl").read_bytes().splitlines()]
            self.assertEqual({r["role"] for r in records},
                             {"leader", "new_session_child", "new_session_grandchild"})
            self.assertEqual(len({r["sid"] for r in records}), 3)
            self.assertEqual((root / "stdout.log").read_bytes(), b"family-ready\n")
            expected = {(r["pid"], r["start_ticks"]) for r in records}
            self.assertEqual(expected, {(r["pid"], r["start_ticks"])
                                        for r in result["direct_and_adopted_children"]})
            reaped = [r for r in result["events"] if r["kind"] == "owned_child_reaped"]
            self.assertEqual(expected, {(r["pid"], r["start_ticks"]) for r in reaped})
            self.assertFalse(result["historical_descendant_inventory_complete"])
            self.assert_gone(result)
            return result, records

    def test_outer_timeout_reaps_two_separate_sessions(self):
        result, _ = self.run_family("timeout")
        self.assertEqual(result["status"], "QUALIFICATION_TIMEOUT", result)
        self.assertTrue(result["timed_out"])
        self.assertFalse(result["exit_observed_before_deadline"])
        self.assertEqual(result["returncode"], -signal.SIGKILL)

    def test_killed_parent_keeps_failure_and_reaps_other_session(self):
        result, _ = self.run_family("killed-parent")
        self.assertEqual(result["status"], "QUALIFICATION_FAILED", result)
        self.assertFalse(result["timed_out"])
        self.assertTrue(result["exit_observed_before_deadline"])
        self.assertEqual(result["returncode"], -signal.SIGKILL)

    def test_term_ignoring_family_is_killed_and_reaped(self):
        result, records = self.run_family("ignore-term")
        self.assertTrue(all(row["term_ignored"] for row in records))
        self.assertEqual(result["status"], "QUALIFICATION_TIMEOUT", result)
        signalled = {(row["pid"], row["start_ticks"]) for row in result["events"]
                     if row["kind"] == "owned_child_sigkill"}
        self.assertEqual(signalled, {(row["pid"], row["start_ticks"]) for row in records})
        self.assertEqual(result["returncode"], -signal.SIGKILL)

    def test_caller_subreaper_and_unrelated_child_are_unchanged(self):
        libc = ctypes.CDLL(None)
        before, after = ctypes.c_int(), ctypes.c_int()
        self.assertEqual(libc.prctl(37, ctypes.byref(before), 0, 0, 0), 0)
        with fixture("caller-domain") as root, subprocess.Popen(
                [sys.executable, "-I", "-S", "-B", "-c", "import time;time.sleep(30)"],
                stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL) as unrelated:
            try:
                script = "import os;os.write(1,os.environ['GITHUB_WORKSPACE'].encode());os.write(2,b'err\\x00')"
                result = self.run_command(root, [sys.executable, "-I", "-S", "-B", "-c", script])
                self.assertEqual(result["status"], "OWNED_PROCESS_COMPLETED", result)
                self.assertEqual(result["returncode"], 0)
                self.assertEqual((root / "stdout.log").read_bytes(), str(root).encode())
                self.assertEqual((root / "stderr.log").read_bytes(), b"err\x00")
                self.assertNotIn(unrelated.pid, {row["pid"] for row in result["direct_and_adopted_children"]})
                self.assertIsNone(unrelated.poll())
                self.assert_gone(result)
            finally:
                unrelated.kill()
                unrelated.wait(timeout=3)
        self.assertEqual(libc.prctl(37, ctypes.byref(after), 0, 0, 0), 0)
        self.assertEqual(after.value, before.value)

    def test_original_cold_budget_still_refuses_181_before_launch(self):
        self.assertEqual(original.QUALIFICATION_SECONDS, 180)
        self.assertEqual(original.CLEANUP_SECONDS, 3)
        with fixture("cold-budget") as root:
            with self.assertRaises(original.OwnerFailure):
                original.run_owned(
                    [sys.executable, "-I", "-S", "-B", "-c", "pass"], cwd=root,
                    env={"PATH": "/usr/bin:/bin"}, stdout_path=root / "stdout.log",
                    stderr_path=root / "stderr.log", receipt_path=root / "owner.json",
                    qualification_seconds=181, cleanup_seconds=3)
            self.assertEqual(list(root.iterdir()), [])


if __name__ == "__main__":
    unittest.main()
