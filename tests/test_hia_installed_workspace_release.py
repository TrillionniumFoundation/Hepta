"""Real Linux observer controls; synthetic bytes never claim cold qualification."""
from __future__ import annotations

import fcntl
from hashlib import sha256
import importlib.util
import json
import os
from pathlib import Path
import resource
import signal
import struct
import subprocess
import sys
import tempfile
import time
import unittest

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("installed_workspace_observer",
    ROOT / "tools/qualify_hia_installed_workspace_release.py")
observer = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(observer)


class InstalledWorkspaceObserverTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="hia-installed-workspace-controls-")
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name).resolve()

    def test_original_three_module_business_vectors_are_source_bound(self):
        text = (ROOT / observer.FIXTURE).read_text()
        self.assertEqual(observer.original_vectors(text), observer.VECTORS)
        bad = text.replace("(5,1024)", "(5,1023)")
        self.assertNotEqual(bad, text)
        with self.assertRaisesRegex(ValueError, "vectors differ"):
            observer.original_vectors(bad)
        self.assertEqual(len(observer.REQUESTS), 11)
        self.assertEqual(observer.REQUEST_BYTES, json.dumps(observer.REQUESTS, sort_keys=True).encode())

    def test_regular_custody_rejects_redirected_hardlinked_and_changed_files(self):
        path = self.root / "actual"
        path.write_bytes(b"actual physical control")
        self.assertEqual(observer.read_regular(path, expected=observer.pin(path.read_bytes())), path.read_bytes())
        with self.assertRaisesRegex(ValueError, "expected physical bytes"):
            observer.read_regular(path, expected={"bytes": len(path.read_bytes()), "sha256": "0" * 64})
        link = self.root / "link"
        link.symlink_to(path)
        with self.assertRaises(OSError):
            observer.read_regular(link)
        folder = self.root / "folder"
        folder.mkdir()
        (folder / "a").write_bytes(b"a")
        (self.root / "parent-link").symlink_to(folder, target_is_directory=True)
        with self.assertRaises(OSError):
            observer.read_regular(self.root / "parent-link/a")
        hard = self.root / "hard"
        os.link(path, hard)
        with self.assertRaisesRegex(ValueError, "unsafe bounded regular"):
            observer.read_regular(path)
        hard.unlink()
        path.chmod(0o666)
        with self.assertRaisesRegex(ValueError, "unsafe bounded regular"):
            observer.read_regular(path)

    def test_real_kernel_code_seals_prevent_mutation(self):
        descriptor = observer.seal(b"real sealed native-identity control", "workspace-seal-control")
        try:
            self.assertEqual(fcntl.fcntl(descriptor, 1034), 15)
            with self.assertRaises(PermissionError):
                os.pwrite(descriptor, b"x", 0)
            with self.assertRaises(PermissionError):
                os.ftruncate(descriptor, 0)
            self.assertEqual(os.pread(descriptor, 100, 0), b"real sealed native-identity control")
        finally:
            os.close(descriptor)

    def test_direct_call_frame_preserves_parent_fd_extent_and_word_layout(self):
        raw = observer.request_frame(123, 7, 4096, (255, 1024, 3))
        self.assertEqual(struct.unpack("<8s8Q3Q", raw[:-6]), (
            b"HIADRX01", 123, 256 << 20, 10, 7, 4096, 3, 0, 6, 255, 1024, 3))
        self.assertEqual(raw[-6:], b"digest")
        for values in ((True,), (-1,), (1 << 64,)):
            with self.subTest(values=values), self.assertRaises(ValueError):
                observer.request_frame(123, 7, 4096, values)
        for fd in (0, True):
            with self.subTest(fd=fd), self.assertRaises(ValueError):
                observer.request_frame(123, fd, 4096, (1,))
        for raw in (b"", b"HIADRR01" + b"\0" * 8, b"HIADRR02" + b"\0" * 16):
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                observer.response_word(raw)
        self.assertEqual(observer.response_word(struct.pack("<8sQQ", b"HIADRR01", 19, 23)), (19, 23))

    def test_installer_and_selection_receipts_cannot_promote_wrong_identity(self):
        package = b"explicit non-native package control"
        receipt = {"schema": "hepta.hia.release-install.v1", "sha256": sha256(package).hexdigest(),
                   "files": 3, "bytes": len(package), "published": True}
        self.assertEqual(observer.validate_install_receipt(json.dumps(receipt).encode(), package), receipt)
        for field, value in (("sha256", "0" * 64), ("files", 2), ("published", False), ("bytes", 1)):
            with self.subTest(field=field), self.assertRaises(ValueError):
                observer.validate_install_receipt(json.dumps(dict(receipt, **{field: value})).encode(), package)
        state = {"schema": "hepta.hia.release-selection.v1", "operation": "verify", "sequence": 3,
                 "current": "1" * 64, "previous": "2" * 64, "release_verified": True}
        self.assertEqual(observer.validate_selection(json.dumps(state).encode(),
            "verify", 3, "1" * 64, "2" * 64, verified=True), state)
        for key, value in (("sequence", 2), ("current", "2" * 64), ("previous", None),
                           ("release_verified", False), ("extra", True), ("sequence", True)):
            with self.subTest(key=key), self.assertRaises(ValueError):
                observer.validate_selection(json.dumps(dict(state, **{key: value})).encode(),
                    "verify", 3, "1" * 64, "2" * 64, verified=True)

    def test_host_filesystem_guard_blocks_real_release_mutations(self):
        evidence, staging, releases = (self.root / name for name in ("evidence", "staging", "releases"))
        for path in (evidence, staging, releases):
            path.mkdir()
        target = releases / "existing"
        target.write_bytes(b"unchanged")
        guard = observer.HostWriteGuard(evidence, staging)
        sys.addaudithook(guard)
        try:
            for action in (lambda: target.write_bytes(b"changed"),
                           lambda: target.unlink(),
                           lambda: target.rename(releases / "moved"),
                           lambda: target.chmod(0o777),
                           lambda: (releases / "new").mkdir(),
                           lambda: (releases / "redirect").symlink_to(staging)):
                with self.assertRaises(PermissionError):
                    action()
            (evidence / "report").write_bytes(b"permitted observer evidence")
            self.assertEqual(target.read_bytes(), b"unchanged")
            self.assertFalse((releases / "new").exists())
            self.assertGreaterEqual(guard.denied, 6)
        finally:
            guard.enabled = False

    def test_host_guard_allows_actual_fifo_ipc_but_refuses_regular_write_descriptors(self):
        evidence, staging, releases = (self.root / name for name in ("evidence", "staging", "releases"))
        for path in (evidence, staging, releases):
            path.mkdir()
        path = releases / "unchanged"
        path.write_bytes(b"preserved original file")
        descriptor = os.open(path, os.O_WRONLY)
        guard = observer.HostWriteGuard(evidence, staging)
        sys.addaudithook(guard)
        try:
            result = subprocess.run([sys.executable, "-I", "-S", "-c",
                "import sys;sys.stdout.buffer.write(sys.stdin.buffer.read())"],
                input=b"actual anonymous pipe bytes", capture_output=True, timeout=5)
            self.assertEqual((result.returncode, result.stdout, result.stderr),
                             (0, b"actual anonymous pipe bytes", b""))
            with self.assertRaisesRegex(ValueError, "descriptor filesystem mutation"):
                os.fdopen(descriptor, "wb", closefd=False)
            self.assertEqual(path.read_bytes(), b"preserved original file")
        finally:
            guard.enabled = False
            os.close(descriptor)

    def test_real_replay_audit_allows_pipe_transport_and_rejects_host_file_writes(self):
        prefix = observer.REPLAY_CHILD.split("cfg=json.loads", 1)[0]
        self.assertIn("sys.addaudithook(denied)", prefix)
        suffix = r'''
result=subprocess.run([sys.executable,"-I","-S","-c","import sys;sys.stdout.buffer.write(sys.stdin.buffer.read())"],
    input=b"real replay pipe",capture_output=True,timeout=5)
assert (result.returncode,result.stdout,result.stderr)==(0,b"real replay pipe",b"")
try:open(sys.argv[1],"wb")
except AssertionError:pass
else:raise AssertionError("host file mutation accepted")
print("REAL_PIPE_AND_WRITE_REFUSAL_PASS")
'''
        target = self.root / "must-not-exist"
        result = subprocess.run([sys.executable, "-I", "-S", "-B", "-c", prefix + suffix, str(target)],
            capture_output=True, timeout=5)
        self.assertEqual((result.returncode, result.stdout, result.stderr),
                         (0, b"REAL_PIPE_AND_WRITE_REFUSAL_PASS\n", b""))
        self.assertFalse(target.exists())

    def test_isolated_replay_rejects_wrong_sealed_image_before_any_native_exec(self):
        caller = observer.seal(b"non-executable identity fixture", "wrong-pin-caller")
        image = observer.seal(b"non-executable image fixture", "wrong-pin-image")
        try:
            cfg = {"caller_fd": caller, "caller_sha256": sha256(b"non-executable identity fixture").hexdigest(),
                   "image_fd": image, "image_sha256": "0" * 64, "image_bytes": 28,
                   "requests": observer.REQUEST_BYTES.decode(), "request_sha256": sha256(observer.REQUEST_BYTES).hexdigest(),
                   "version": 8}
            env = {"PATH": "", "LANG": "C", "LC_ALL": "C"}
            if "LD_LIBRARY_PATH" in os.environ:
                env["LD_LIBRARY_PATH"] = os.environ["LD_LIBRARY_PATH"]
            result = subprocess.run([sys.executable, "-I", "-S", "-B", "-c", observer.REPLAY_CHILD],
                input=observer.canonical(cfg), pass_fds=(caller, image), capture_output=True, env=env, timeout=5)
            self.assertNotEqual(result.returncode, 0)
            self.assertEqual(result.stdout, b"")
            self.assertIn(b"sealed image identity differs", result.stderr)
            self.assertNotIn(b"Exec format error", result.stderr)
        finally:
            os.close(caller)
            os.close(image)

    def test_absolute_cleanup_handles_a_real_sigterm_ignoring_process(self):
        code = "import signal,time,sys;signal.signal(signal.SIGTERM,signal.SIG_IGN);print('ready',flush=True);time.sleep(30)"
        child = subprocess.Popen([sys.executable, "-I", "-S", "-c", code], stdout=subprocess.PIPE,
            stderr=subprocess.PIPE, start_new_session=True)
        try:
            self.assertEqual(child.stdout.readline(), b"ready\n")
            started = time.monotonic()
            observer.kill_and_reap(child, started + 3)
            elapsed = time.monotonic() - started
            self.assertEqual(child.returncode, -signal.SIGKILL)
            self.assertLess(elapsed, 3)
            with self.assertRaises(ProcessLookupError):
                os.killpg(child.pid, 0)
        finally:
            if child.poll() is None:
                child.kill()
                child.wait()
            child.stdout.close()
            child.stderr.close()

    def test_dynamic_or_wrong_architecture_roles_are_rejected(self):
        raw = bytearray(120)
        raw[:8] = b"\x7fELF\x02\x01\x01\0"
        struct.pack_into("<HH", raw, 16, 2, 62)
        struct.pack_into("<Q", raw, 32, 64)
        struct.pack_into("<HH", raw, 54, 56, 1)
        struct.pack_into("<I", raw, 64, 1)
        observer.static_native(bytes(raw))
        for tag in (2, 3):
            struct.pack_into("<I", raw, 64, tag)
            with self.subTest(tag=tag), self.assertRaisesRegex(ValueError, "dynamic"):
                observer.static_native(bytes(raw))
        struct.pack_into("<I", raw, 64, 1)
        struct.pack_into("<H", raw, 18, 183)
        with self.assertRaisesRegex(ValueError, "x86-64"):
            observer.static_native(bytes(raw))


if __name__ == "__main__":
    unittest.main()
