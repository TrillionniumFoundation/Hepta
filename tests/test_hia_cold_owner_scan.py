"""Execute the current native owner policy across vanished /proc identities.

These controls compile the checked HIA source with the three distributed
native v1 seeds. They observe the policy ABI and real Linux waitid results;
they do not stand in for the complete cold campaign or its release receipt.
"""
from __future__ import annotations

import ctypes
import errno
from hashlib import sha256
import json
import mmap
import os
from pathlib import Path
import platform
import struct
import subprocess
import sys
import unittest

from hepta.hia_agent_assembly import render_assembly
from tools.build_hia_ndu_evaluator import _sealed
from tools.generate_hia_artifact_publication import document
from tools.generate_hia_cold_replay_owner import policy_source


ROOT = Path(__file__).resolve().parents[1]
NATIVE = (sys.platform == "linux" and platform.machine().lower() in {"x86_64", "amd64"}
          and hasattr(os, "memfd_create"))
MASK = (1 << 64) - 1
WAIT_FLAGS = 0x41000005  # __WALL | WNOWAIT | WNOHANG | WEXITED


def get(buffer, offset):
    return struct.unpack_from("<Q", buffer, offset)[0]


def put(buffer, offset, value):
    struct.pack_into("<Q", buffer, offset, value & MASK)


def process_stat(pid, parent, *, start=1234):
    # Fields 3..22, including a comm with embedded closing parentheses.
    fields = ["S", str(parent), "23", "24", *(["0"] * 15), str(start)]
    return (str(pid) + " (owner ) fixture) " + " ".join(fields) + "\n").encode()


_CLONE_WAIT = r'''
import ctypes, errno, json, os
libc = ctypes.CDLL(None, use_errno=True)
libc.syscall.restype = ctypes.c_long
pid = libc.syscall(56, 0, 0, 0, 0, 0)  # fork-like clone with no exit signal
if pid == 0:
    libc._exit(13)
if pid < 0:
    raise OSError(ctypes.get_errno(), "clone")
try:
    info = ctypes.create_string_buffer(128)
    ctypes.set_errno(0)
    ordinary = libc.syscall(247, 1, pid, ctypes.byref(info), 0x01000005, 0)
    ordinary = -ctypes.get_errno() if ordinary == -1 else ordinary
    assert ordinary == -errno.ECHILD
    # Block until the clone is waitable without consuming it.
    assert libc.syscall(247, 1, pid, ctypes.byref(info), 0x41000004, 0) == 0
    ctypes.memset(info, 0, 128)
    result = libc.syscall(247, 1, pid, ctypes.byref(info), 0x41000005, 0)
    assert result == 0
    assert int.from_bytes(info.raw[16:20], "little") == pid
    print(json.dumps({"pid": pid, "result": result, "siginfo": info.raw.hex()}))
finally:
    assert os.waitpid(pid, 0x40000000) == (pid, 13 << 8)
'''


@unittest.skipUnless(NATIVE, "Linux x86-64 and executable sealed memfds are required")
class ColdOwnerNativeScanTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        source = (ROOT / "examples/hia_bootstrap/cold_replay_owner.hepta").read_bytes()
        if source != render_assembly(document(policy_source(), "cold_replay_owner")).encode():
            raise AssertionError("checked owner HIA differs from the complete current author")
        bootstrap = ROOT / "native/bootstrap/linux-x86_64"
        manifest = json.loads((bootstrap / "manifest.json").read_bytes())

        def native(name, raw, *arguments):
            row = manifest["executables"][name]
            image = (bootstrap / row["path"]).read_bytes()
            if {"bytes": len(image), "sha256": sha256(image).hexdigest()} != {
                    key: row[key] for key in ("bytes", "sha256")}:
                raise AssertionError("distributed native seed identity differs: " + name)
            descriptor = _sealed(image)
            try:
                result = subprocess.run(["/proc/self/fd/" + str(descriptor), *arguments],
                                        input=raw, capture_output=True, timeout=20,
                                        pass_fds=(descriptor,), env={"PATH": "", "LANG": "C"})
            finally:
                os.close(descriptor)
            if result.returncode != 0 or result.stderr or not result.stdout:
                raise AssertionError((name, result.returncode, result.stderr))
            return result.stdout

        core = native("hia-seed-assembly", source, "--agent-compact")
        wire = native("hia-seed-projector", b"[" + core + b',"f0",1]')
        flat = native("hia-seed-backend", wire)
        cls.image = mmap.mmap(-1, len(flat), prot=mmap.PROT_READ | mmap.PROT_WRITE)
        cls.addClassCleanup(cls.image.close)
        cls.image.write(flat)
        address = ctypes.addressof(ctypes.c_char.from_buffer(cls.image))
        libc = ctypes.CDLL(None, use_errno=True)
        libc.mprotect.argtypes = (ctypes.c_void_p, ctypes.c_size_t, ctypes.c_int)
        if libc.mprotect(address, len(flat), mmap.PROT_READ | mmap.PROT_EXEC) != 0:
            raise OSError(ctypes.get_errno(), "owner test executable mapping")
        signature = ctypes.CFUNCTYPE(ctypes.c_uint32, *([ctypes.c_void_p, ctypes.c_uint64] * 3))
        cls.native_entry = signature(address)

    def setUp(self):
        self.request = ctypes.create_string_buffer(144)
        self.output = ctypes.create_string_buffer(128)
        self.workspace = ctypes.create_string_buffer(4194304)
        put(self.workspace, 16, 100)
        put(self.workspace, 152, 17)
        put(self.workspace, 184, 19)
        put(self.workspace, 192, 12345)

    def advance(self, phase, result=0):
        put(self.workspace, 0, phase)
        put(self.workspace, 8, result)
        return type(self).native_entry(self.request, 144, self.output, 128,
                                      self.workspace, 4194304)

    def call(self, phase, result=0):
        self.assertEqual(self.advance(phase, result), 1)
        return get(self.workspace, 0), struct.unpack_from("<8Q", self.output)

    def assert_nonconsuming_probe(self):
        phase, call = self.call(305)
        self.assertEqual(phase, 313)
        self.assertEqual(call, (247, 1, 12345, 640, WAIT_FLAGS, 0, 0, 48))
        self.assertEqual(self.workspace.raw[640:768], bytes(128))
        self.assertEqual(get(self.workspace, 88), 0)

    def assert_failed_scan(self, result, *, phase=313, expected_error=305):
        next_phase, call = self.call(phase, result)
        self.assertEqual(next_phase, 500)
        self.assertEqual(call[0], 228)  # report begins with the original clock read
        self.assertEqual(get(self.workspace, 88), expected_error)

    def test_lost_stat_inode_is_closed_and_numeric_path_reopened_once(self):
        phase, call = self.call(304, -errno.ESRCH)
        self.assertEqual((phase, call), (305, (3, 19, 0, 0, 0, 0, 0, 0)))
        phase, call = self.call(305)
        self.assertEqual((phase, call), (303, (257, 17, 1024, 655360, 0, 0, 0, 12)))
        self.assertEqual(get(self.workspace, 360), 1)
        self.assertEqual(self.call(303, 20)[0], 304)
        self.assertEqual(self.call(304, -errno.ESRCH)[0], 305)
        self.assert_nonconsuming_probe()

    def test_unreadable_or_malformed_stat_requires_exact_kernel_probe(self):
        cases = [(0, b""), (65537, b""), (MASK, b""), (3, b"bad"),
                 (len(process_stat(54321, 100)), process_stat(54321, 100)),
                 (len(b"12345 (truncated) S 100\n"), b"12345 (truncated) S 100\n")]
        for count, raw in cases:
            with self.subTest(count=count, stat=raw):
                put(self.workspace, 272, count)
                self.workspace[65536:65536 + len(raw)] = raw
                self.workspace[640:768] = b"x" * 128
                self.assert_nonconsuming_probe()

    def test_only_echild_allows_unreadable_pid_to_be_skipped(self):
        phase, call = self.call(313, -errno.ECHILD)
        self.assertEqual((phase, call), (301, (217, 17, 131072, 16384, 0, 0, 0, 12)))
        self.assertEqual(get(self.workspace, 88), 0)
        self.assertEqual(get(self.workspace, 120), 0)

    def test_all_other_probe_results_preserve_failure(self):
        for result in (0, 1, -errno.EINTR, -errno.EINVAL, -errno.ESRCH,
                       -errno.EIO, -errno.EPERM, -errno.EAGAIN):
            with self.subTest(result=result):
                self.assert_failed_scan(result)

    def test_read_and_close_errors_do_not_bypass_original_refusals(self):
        for phase in (304, 305):
            for result in (-errno.EIO, -errno.EINTR, -errno.EPERM):
                with self.subTest(phase=phase, result=result):
                    self.assert_failed_scan(result, phase=phase, expected_error=phase)

    def test_valid_unrelated_stat_keeps_original_skip_without_waiting(self):
        raw = process_stat(12345, 999)
        self.workspace[65536:65536 + len(raw)] = raw
        put(self.workspace, 272, len(raw))
        self.assertEqual(self.call(305)[0], 301)
        self.assertEqual(get(self.workspace, 120), 0)
        self.assertEqual(get(self.workspace, 88), 0)

    def test_owned_stat_retains_complete_identity_and_original_wait(self):
        raw = process_stat(12345, 100)
        self.workspace[65536:65536 + len(raw)] = raw
        put(self.workspace, 272, len(raw))
        put(self.workspace, 232, 1)
        phase, call = self.call(305)
        self.assertEqual((phase, call), (307, (247, 1, 12345, 640, 0x01000005, 0, 0, 48)))
        self.assertEqual(get(self.workspace, 120), 1)
        self.assertEqual(struct.unpack_from("<6Q", self.workspace, 262144),
                         (12345, 1234, 23, 24, 100, 0))

    def waitid(self, pid, flags=WAIT_FLAGS):
        info = ctypes.create_string_buffer(128)
        libc = ctypes.CDLL(None, use_errno=True)
        libc.syscall.restype = ctypes.c_long
        ctypes.set_errno(0)
        result = libc.syscall(247, 1, pid, ctypes.byref(info), flags, 0)
        result = -ctypes.get_errno() if result == -1 else result
        self.workspace[640:768] = info.raw
        return result

    def test_actual_kernel_echild_is_the_only_skip_receipt(self):
        result = self.waitid(os.getpid())
        self.assertEqual(result, -errno.ECHILD)
        self.assertEqual(self.call(313, result)[0], 301)

    def test_actual_live_and_waitable_children_refuse_and_are_not_reaped(self):
        read_fd, write_fd = os.pipe()
        child = os.fork()
        if child == 0:
            os.close(write_fd)
            os.read(read_fd, 1)
            os._exit(7)
        os.close(read_fd)
        try:
            result = self.waitid(child)
            self.assertEqual(result, 0)
            self.assertEqual(get(self.workspace, 656), 0)
            self.assert_failed_scan(result)
            os.close(write_fd)
            write_fd = None
            self.assertEqual(self.waitid(child, WAIT_FLAGS & ~1), 0)
            self.assertEqual(self.waitid(child), 0)
            self.assertEqual(get(self.workspace, 656) & 0xFFFFFFFF, child)
            self.assert_failed_scan(0)
        finally:
            if write_fd is not None:
                os.close(write_fd)
            self.assertEqual(os.waitpid(child, 0), (child, 7 << 8))

    def test_wall_includes_real_clone_child_without_sigchld(self):
        result = subprocess.run([sys.executable, "-I", "-B", "-c", _CLONE_WAIT],
                                capture_output=True, text=True, timeout=10)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        report = json.loads(result.stdout)
        self.workspace[640:768] = bytes.fromhex(report["siginfo"])
        self.assertEqual(get(self.workspace, 656) & 0xFFFFFFFF, report["pid"])
        self.assert_failed_scan(report["result"])


if __name__ == "__main__":
    unittest.main()
