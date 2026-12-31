"""Harmless ordinary Python children exercise cold owner lifecycle only.

No HIA machine artifact, ELF metadata change, native compiler or remote process
is involved. Session changes model the normal linker capture implementation.
"""
from __future__ import annotations

import ctypes
import errno
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from tools import hia_selfhost_process_owner as owner


FAMILY = r'''
import json,os,subprocess,sys,time
from pathlib import Path
folder=Path(sys.argv[1]); mode=sys.argv[2]
def record(role):
    raw=(json.dumps({'role':role,'pid':os.getpid(),'ppid':os.getppid(),
                     'pgid':os.getpgid(0),'sid':os.getsid(0)})+'\n').encode()
    fd=os.open(folder/'family.jsonl',os.O_WRONLY|os.O_APPEND|os.O_CREAT,0o600)
    os.write(fd,raw);os.close(fd)
record('leader')
child=os.fork()
if child==0:
    os.setsid()
    record('new_session_child')
    grandchild=os.fork()
    if grandchild==0:
        os.setsid()
        record('new_session_grandchild')
        (folder/'ready').write_text('ready')
        time.sleep(20)
        raise SystemExit(0)
    time.sleep(20)
    raise SystemExit(0)
deadline=time.monotonic()+3
while not (folder/'ready').exists():
    if time.monotonic()>=deadline: raise RuntimeError('fake family readiness deadline')
    time.sleep(.005)
os.write(1,b'family-ready\n')
if mode=='timeout':time.sleep(20)
raise SystemExit(7 if mode=='failure' else 0)
'''


@unittest.skipUnless(sys.platform == "linux", "cold owner is explicitly Linux-only")
class ColdProcessOwnerTests(unittest.TestCase):
    observations = []

    def run_command(self, folder, command, *, seconds=5, cleanup=3):
        root = Path(folder)
        result = owner.run_owned(command, cwd=root, env={"PATH": "/usr/bin:/bin", "LANG": "C.UTF-8"},
            stdout_path=root / "stdout.log", stderr_path=root / "stderr.log",
            receipt_path=root / "owner.json", qualification_seconds=seconds, cleanup_seconds=cleanup)
        self.observations.append({"test": self.id(), "result": result,
            "files_hex": {p.name: p.read_bytes().hex() for p in root.iterdir()
                          if p.is_file() and not p.is_symlink()}})
        return result

    def assert_gone(self, report):
        self.assertTrue(report["cleanup"]["complete"], report)
        self.assertTrue(report["cleanup"]["observed_echild"])
        self.assertTrue(report["cleanup"]["leader_reaped"])
        self.assertEqual(report["cleanup"]["remaining_direct_children"], [])
        for item in report["direct_and_adopted_children"]:
            self.assertFalse(Path("/proc/%d" % item["pid"]).exists(), item)

    def test_default_qualification_and_cleanup_budgets_are_distinct(self):
        self.assertEqual(owner.QUALIFICATION_SECONDS, 180)
        self.assertEqual(owner.CLEANUP_SECONDS, 3)

    def test_normal_raw_streams_and_parent_subreaper_unchanged(self):
        libc = ctypes.CDLL(None)
        before, after = ctypes.c_int(), ctypes.c_int()
        self.assertEqual(libc.prctl(37, ctypes.byref(before), 0, 0, 0), 0)
        with tempfile.TemporaryDirectory(prefix="hia-owner-normal-") as folder:
            command = [sys.executable, "-I", "-S", "-B", "-c",
                       "import os;os.write(1,b'out\\x00\\r\\n');os.write(2,b'err\\xff')"]
            result = self.run_command(folder, command)
            self.assertEqual(result["status"], "OWNED_PROCESS_COMPLETED", result)
            self.assertEqual(result["returncode"], 0)
            self.assert_gone(result)
            self.assertEqual((Path(folder) / "stdout.log").read_bytes(), b"out\x00\r\n")
            self.assertEqual((Path(folder) / "stderr.log").read_bytes(), b"err\xff")
        self.assertEqual(libc.prctl(37, ctypes.byref(after), 0, 0, 0), 0)
        self.assertEqual(after.value, before.value)

    def run_family(self, mode):
        with tempfile.TemporaryDirectory(prefix="hia-owner-family-") as folder:
            result = self.run_command(folder, [sys.executable, "-I", "-S", "-B", "-c", FAMILY, folder, mode],
                                      seconds=1.5 if mode == "timeout" else 5)
            records = [json.loads(line) for line in (Path(folder) / "family.jsonl").read_bytes().splitlines()]
            self.assertEqual({r["role"] for r in records}, {"leader", "new_session_child", "new_session_grandchild"})
            self.assertEqual(len({r["sid"] for r in records}), 3)
            self.assertEqual((Path(folder) / "stdout.log").read_bytes(), b"family-ready\n")
            self.assert_gone(result)
            self.assertEqual({r["pid"] for r in records}, {r["pid"] for r in result["direct_and_adopted_children"]})
            reaped = [r for r in result["events"] if r["kind"] == "owned_child_reaped"]
            self.assertEqual({r["pid"] for r in reaped}, {r["pid"] for r in records})
            self.assertFalse(result["historical_descendant_inventory_complete"])
            return result

    def test_timeout_reaps_normal_cross_session_child_and_grandchild(self):
        result = self.run_family("timeout")
        self.assertEqual(result["status"], "QUALIFICATION_TIMEOUT", result)
        self.assertTrue(result["timed_out"])
        self.assertFalse(result["exit_observed_before_deadline"])
        self.assertEqual(result["returncode"], -9)

    def test_zero_exit_does_not_leave_cross_session_descendants_running(self):
        result = self.run_family("success")
        self.assertEqual(result["status"], "OWNED_PROCESS_COMPLETED", result)
        self.assertEqual(result["returncode"], 0)
        self.assertTrue(result["exit_observed_before_deadline"])

    def test_nonzero_exit_retains_original_status_and_cleans_descendants(self):
        result = self.run_family("failure")
        self.assertEqual(result["status"], "QUALIFICATION_FAILED", result)
        self.assertEqual(result["returncode"], 7)

    def test_unconfirmed_cleanup_cannot_be_completed(self):
        # The only child has already exited before cleanup. A deliberately
        # exhausted one-nanosecond cleanup budget must still refuse admission.
        with tempfile.TemporaryDirectory(prefix="hia-owner-tail-limit-") as folder:
            result = self.run_command(folder, [sys.executable, "-I", "-S", "-B", "-c", "pass"], cleanup=1e-9)
            self.assertEqual(result["status"], "CLEANUP_HOLD", result)
            self.assertFalse(result["cleanup"]["complete"])
            self.assertTrue(result["cleanup"]["deadline_exceeded"])
            self.assertTrue(result["exit_observed_before_deadline"])
            # Its sole terminal child is reaped on disposal; no executing fake
            # descendant is deliberately left behind by this negative control.
            self.assertFalse(Path("/proc/%d" % result["qualification_pid"]).exists())

    def test_empty_truncated_and_nonobject_receipts_hold_without_cleanup_claim(self):
        # Real harmless replacement supervisors model quota-interrupted writes.
        # They launch no qualification child and exit7 after publishing exactly
        # the selected malformed bytes. No cold success is synthesized.
        actual_launch = owner.subprocess.Popen
        script = ("import json,sys;from pathlib import Path;"
                  "r=json.loads(Path(sys.argv[1]).read_bytes());"
                  "Path(r['receipt_path']).write_bytes(bytes.fromhex(sys.argv[2]));"
                  "sys.exit(7)")
        for payload in (b'', b'{\"schema\":', b'[]', b'null', b'\xff'):
            with self.subTest(payload=payload), tempfile.TemporaryDirectory(prefix="hia-owner-invalid-receipt-") as folder:
                def substituted(command, **kwargs):
                    request_path = command[command.index('--request') + 1]
                    return actual_launch([sys.executable, '-I', '-S', '-B', '-c', script,
                                          request_path, payload.hex()], **kwargs)
                with patch.object(owner.subprocess, 'Popen', side_effect=substituted):
                    result = self.run_command(folder, [sys.executable, '-c', 'pass'])
                self.assertEqual(result['status'], 'OWNER_RECEIPT_INVALID_HOLD')
                self.assertEqual(result['supervisor_returncode'], 7)
                self.assertIsNone(result['returncode'])
                self.assertFalse(result['cleanup']['complete'])
                self.assertEqual(result['receipt_bytes'], len(payload))
                self.assertEqual((Path(folder) / 'owner.json').read_bytes(), payload)


    def test_owner_exit_notification_and_unavailable_pidfd_keep_status(self):
        descriptors = lambda: {p.name for p in Path("/proc/self/fd").iterdir()}
        for available in (True, False):
            with self.subTest(pidfd_available=available):
                before = descriptors()
                with subprocess.Popen([sys.executable, "-I", "-S", "-B", "-c", "raise SystemExit(7)"],
                                      stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                                      stderr=subprocess.DEVNULL) as process:
                    if available:
                        self.assertEqual(owner.wait_owner_exit(process, 3), 7)
                    else:
                        with patch.object(owner.os, "pidfd_open",
                                          side_effect=OSError(errno.ENOSYS, "unavailable")):
                            self.assertEqual(owner.wait_owner_exit(process, 3), 7)
                    self.assertEqual(process.returncode, 7)
                self.assertEqual(descriptors(), before)

    def test_owner_wait_deadline_leaves_live_owner_for_original_cleanup(self):
        before = {p.name for p in Path("/proc/self/fd").iterdir()}
        with subprocess.Popen([sys.executable, "-I", "-S", "-B", "-c", "import time;time.sleep(20)"],
                              stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                              stderr=subprocess.DEVNULL) as process:
            try:
                with self.assertRaises(subprocess.TimeoutExpired):
                    owner.wait_owner_exit(process, 0.01)
                self.assertIsNone(process.poll())
            finally:
                process.kill()
                process.wait(timeout=3)
        self.assertEqual({p.name for p in Path("/proc/self/fd").iterdir()}, before)

    def test_kernel_task_list_and_missing_file_ppid_scan_observe_same_child(self):
        original_open = Path.open
        child_file = Path("/proc/self/task") / str(os.getpid()) / "children"
        def missing(path, *args, **kwargs):
            if path == child_file:
                raise FileNotFoundError(str(path))
            return original_open(path, *args, **kwargs)
        with subprocess.Popen([sys.executable, "-I", "-S", "-B", "-c", "import time;time.sleep(20)"],
                              stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                              stderr=subprocess.DEVNULL) as process:
            try:
                direct = owner.children()
                with patch.object(Path, "open", missing):
                    scanned = owner.children()
                self.assertEqual(set(direct), set(scanned))
                self.assertIn(process.pid, direct)
            finally:
                process.kill()
                process.wait(timeout=3)

    def test_platform_and_budget_refuse_before_launch(self):
        with tempfile.TemporaryDirectory(prefix="hia-owner-refuse-") as folder, \
                patch.object(owner.subprocess, "Popen") as launch:
            with patch.object(owner.sys, "platform", "darwin"), self.assertRaises(owner.OwnerFailure):
                self.run_command(folder, [sys.executable, "-c", "pass"])
            for seconds in (True, 0, -1, float("nan"), float("inf"), 181):
                with self.subTest(seconds=seconds), self.assertRaises(owner.OwnerFailure):
                    self.run_command(folder, [sys.executable, "-c", "pass"], seconds=seconds)
            launch.assert_not_called()



@unittest.skipUnless(sys.platform == "linux", "launch ownership is explicitly Linux-only")
class OwnerLaunchFileBatchTests(unittest.TestCase):
    @staticmethod
    def launch_paths(folder):
        base = Path(folder) / "owner.json"
        return tuple(Path(str(base) + suffix) for suffix in
                     (".request.json", ".stdout.log", ".stderr.log"))

    @staticmethod
    def descriptors():
        return {path.name for path in Path("/proc/self/fd").iterdir()}

    def run_to_launch(self, folder):
        root = Path(folder)
        return owner.run_owned([sys.executable, "-I", "-S", "-B", "-c", "pass"],
            cwd=root, env={"PATH": "/usr/bin:/bin", "LANG": "C.UTF-8"},
            stdout_path=root / "stdout.log", stderr_path=root / "stderr.log",
            receipt_path=root / "owner.json", qualification_seconds=20, cleanup_seconds=3)

    def test_all_three_files_durable_before_spawn_with_original_deadline(self):
        import time
        with tempfile.TemporaryDirectory(prefix="hia-owner-batch-order-") as folder:
            names = self.launch_paths(folder)
            streams, synced, first_request = {}, [], []
            actual_fdopen, actual_sync = owner.os.fdopen, owner.os.fsync
            before = self.descriptors()
            stopped = RuntimeError("stop before starting a supervisor")

            def captured_fdopen(descriptor, *args, **kwargs):
                name = Path(os.readlink("/proc/self/fd/" + str(descriptor)))
                stream = actual_fdopen(descriptor, *args, **kwargs)
                if name in names:
                    streams[name] = stream
                return stream

            def synchronized(descriptor):
                name = Path(os.readlink("/proc/self/fd/" + str(descriptor)))
                if name in names:
                    self.assertEqual(set(streams), set(names), "all launch files must exist before first fsync")
                    self.assertTrue(all(path.exists() for path in names))
                    request_raw = names[0].read_bytes()
                    request = json.loads(request_raw)
                    self.assertEqual(request_raw, owner.wire(request))
                    self.assertEqual(names[1].read_bytes(), b"")
                    self.assertEqual(names[2].read_bytes(), b"")
                    self.assertEqual(request["qualification_seconds"], 20)
                    self.assertEqual(request["cleanup_seconds"], 3)
                    self.assertEqual(request["deadline_ns"] - request["started_ns"], 20_000_000_000)
                    if not first_request:
                        first_request.append(request)
                        self.assertLessEqual(request["started_ns"], time.monotonic_ns())
                        time.sleep(0.03)  # Real preparation time must consume the original budget.
                    else:
                        self.assertEqual(request, first_request[0])
                    self.assertEqual(os.fstat(descriptor).st_mode & 0o777, 0o600)
                    synced.append(name)
                return actual_sync(descriptor)

            def before_spawn(command, **kwargs):
                self.assertEqual(synced, list(names))
                self.assertTrue(all(stream.closed for stream in streams.values()))
                request = json.loads(names[0].read_bytes())
                self.assertEqual(request, first_request[0])
                self.assertLess(request["deadline_ns"] - time.monotonic_ns(), 19_970_000_000)
                self.assertEqual(request["command"],
                    [sys.executable, "-I", "-S", "-B", "-c", "pass"])
                self.assertEqual(command[command.index("--request") + 1], str(names[0]))
                self.assertEqual(command[command.index("--request-sha256") + 1],
                                 owner.sha256(names[0].read_bytes()).hexdigest())
                raise stopped

            with patch.object(owner.os, "fdopen", side_effect=captured_fdopen), \
                    patch.object(owner.os, "fsync", side_effect=synchronized), \
                    patch.object(owner.subprocess, "Popen", side_effect=before_spawn) as launch:
                with self.assertRaises(RuntimeError) as caught:
                    self.run_to_launch(folder)
                self.assertIs(caught.exception, stopped)
                launch.assert_called_once()
            self.assertEqual(self.descriptors(), before)

    def preparation_fault(self, operation, position, *, cleanup_fault=False):
        with tempfile.TemporaryDirectory(prefix="hia-owner-batch-fault-") as folder:
            names = self.launch_paths(folder)
            chosen = names[position]
            primary = OSError(errno.ENOSPC, "original " + operation + " failure")
            secondary = OSError(errno.EIO, "independent close failure")
            before = self.descriptors()
            actual_open, actual_fdopen = owner.os.open, owner.os.fdopen
            actual_sync = owner.os.fsync
            streams, closed = [], []

            def opened(path, *args, **kwargs):
                if Path(path) == chosen and operation == "open":
                    raise primary
                return actual_open(path, *args, **kwargs)

            class Tracked:
                def __init__(self, stream, path):
                    self.stream, self.path = stream, path

                @property
                def closed(self):
                    return self.stream.closed

                def write(self, raw):
                    if self.path == chosen:
                        if operation == "write":
                            raise primary
                        if operation == "short-write":
                            return self.stream.write(raw[:-1])
                    return self.stream.write(raw)

                def flush(self):
                    if self.path == chosen and operation == "flush":
                        raise primary
                    return self.stream.flush()

                def fileno(self):
                    return self.stream.fileno()

                def close(self):
                    self.stream.close()
                    closed.append(self.path)
                    if cleanup_fault:
                        raise secondary
                    if self.path == chosen and operation == "close":
                        raise primary

                def __enter__(self):
                    return self

                def __exit__(self, *_args):
                    self.close()

            def adopted(descriptor, *args, **kwargs):
                name = Path(os.readlink("/proc/self/fd/" + str(descriptor)))
                if name == chosen and operation == "fdopen":
                    raise primary
                stream = actual_fdopen(descriptor, *args, **kwargs)
                if name in names:
                    stream = Tracked(stream, name)
                    streams.append(stream)
                return stream

            def synchronized(descriptor):
                name = Path(os.readlink("/proc/self/fd/" + str(descriptor)))
                if name == chosen and operation == "fsync":
                    raise primary
                return actual_sync(descriptor)

            with patch.object(owner.os, "open", side_effect=opened), \
                    patch.object(owner.os, "fdopen", side_effect=adopted), \
                    patch.object(owner.os, "fsync", side_effect=synchronized), \
                    patch.object(owner.subprocess, "Popen") as launch:
                expected = owner.OwnerFailure if operation == "short-write" else OSError
                with self.assertRaises(expected) as caught:
                    self.run_to_launch(folder)
                if operation == "short-write":
                    self.assertIn("owner launch input write incomplete", str(caught.exception))
                else:
                    self.assertIs(caught.exception, primary)
                if cleanup_fault:
                    self.assertTrue(any("independent close failure" in note
                                        for note in getattr(caught.exception, "__notes__", [])))
                launch.assert_not_called()
            self.assertTrue(all(stream.closed for stream in streams))
            self.assertEqual(len(closed), len(streams))
            self.assertEqual(self.descriptors(), before)

    def test_each_open_adoption_write_flush_and_sync_failure_never_spawns(self):
        for operation in ("open", "fdopen", "write", "flush", "fsync"):
            for position in range(3):
                with self.subTest(operation=operation, position=position):
                    self.preparation_fault(operation, position)

    def test_incomplete_request_write_refuses_before_spawn(self):
        self.preparation_fault("short-write", 0)

    def test_primary_failure_survives_every_close_failure(self):
        self.preparation_fault("fsync", 0, cleanup_fault=True)

    def test_close_only_failure_refuses_spawn_and_closes_other_files(self):
        for position in range(3):
            with self.subTest(position=position):
                self.preparation_fault("close", position)

    def test_existing_files_and_links_are_never_replaced(self):
        for position in range(3):
            for kind in ("regular", "symlink", "dangling-symlink"):
                with self.subTest(position=position, kind=kind), \
                        tempfile.TemporaryDirectory(prefix="hia-owner-batch-existing-") as folder:
                    root = Path(folder)
                    names = self.launch_paths(folder)
                    selected = names[position]
                    target = root / "unrelated"
                    if kind == "regular":
                        selected.write_bytes(b"original")
                    elif kind == "symlink":
                        target.write_bytes(b"unrelated original")
                        selected.symlink_to(target)
                    else:
                        selected.symlink_to(target)
                    before = selected.lstat()
                    descriptors = self.descriptors()
                    with patch.object(owner.subprocess, "Popen") as launch:
                        with self.assertRaises(FileExistsError):
                            self.run_to_launch(folder)
                        launch.assert_not_called()
                    after = selected.lstat()
                    self.assertEqual((before.st_dev, before.st_ino, before.st_mode),
                                     (after.st_dev, after.st_ino, after.st_mode))
                    if kind == "regular":
                        self.assertEqual(selected.read_bytes(), b"original")
                    elif kind == "symlink":
                        self.assertEqual(target.read_bytes(), b"unrelated original")
                    else:
                        self.assertFalse(target.exists())
                    self.assertEqual(self.descriptors(), descriptors)


if __name__ == "__main__":
    unittest.main()
