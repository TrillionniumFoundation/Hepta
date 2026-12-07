"""Real Linux sealing controls for the existing NDU constructor transport.

The harmless executable below is a descriptor control, not a native compiler
or a qualified NDU build. The constructor's original budgets remain unchanged.
"""
import errno
import fcntl
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

from tools import build_hia_ndu_evaluator as native


@unittest.skipUnless(sys.platform == "linux" and hasattr(os, "memfd_create"), "Linux memfd sealing")
class NduConstructorSealingTests(unittest.TestCase):
    def assert_closed(self, fd):
        with self.assertRaises(OSError) as raised:
            os.fstat(fd)
        self.assertEqual(raised.exception.errno, errno.EBADF)

    def test_real_seals_without_python_names_prevent_write_grow_and_shrink(self):
        raw = b"captured native constructor bytes"
        absent = {"F_ADD_SEALS", "F_GET_SEALS"}
        remaining = {name: value for name, value in vars(fcntl).items() if name not in absent}
        with patch.dict(fcntl.__dict__, remaining, clear=True):
            fd = native._sealed(raw)
        try:
            self.assertEqual(fcntl.fcntl(fd, 1034), 15)
            self.assertEqual(os.pread(fd, len(raw) + 1, 0), raw)
            for operation in (lambda: os.pwrite(fd, b"X", 0),
                              lambda: os.ftruncate(fd, len(raw) + 1),
                              lambda: os.ftruncate(fd, len(raw) - 1)):
                with self.assertRaises(OSError) as raised:
                    operation()
                self.assertEqual(raised.exception.errno, errno.EPERM)
        finally:
            os.close(fd)
        self.assert_closed(fd)

    def test_original_command_transport_executes_actual_sealed_elf_and_records_terminal(self):
        # Some Linux distributions install true as a symlink to a multicall
        # ELF. Bind the physical file, then retain its explicit applet name
        # because the sealed descriptor becomes argv[0]. GNU true ignores it.
        executable = Path("/usr/bin/true").resolve(strict=True)
        image = executable.read_bytes()
        self.assertEqual(image[:4], b"\x7fELF")
        before = set(os.listdir("/proc/self/fd"))
        with tempfile.TemporaryDirectory() as folder:
            directory = Path(folder)
            output, receipt = native._run(directory, "descriptor-control", [executable, "true"], b"control input",
                                           executable=image)
            self.assertEqual(output, b"")
            self.assertEqual(receipt["status"], "exited")
            self.assertEqual(receipt["returncode"], 0)
            self.assertEqual(receipt["stderr_bytes"], 0)
            self.assertEqual(receipt["timeout_seconds"], 20)
            self.assertTrue(receipt["sealed_descriptor"])
            self.assertEqual(receipt["executable_sha256"], sha256(image).hexdigest())
            self.assertEqual(json.loads((directory / "descriptor-control.terminal.json").read_bytes()), receipt)
            self.assertEqual((directory / "descriptor-control.stdin").read_bytes(), b"control input")
            self.assertEqual((directory / "descriptor-control.stdout").read_bytes(), b"")
            self.assertEqual((directory / "descriptor-control.stderr").read_bytes(), b"")
        self.assertEqual(set(os.listdir("/proc/self/fd")), before)

    def test_real_kernel_add_seals_refusal_closes_descriptor(self):
        actual = os.memfd_create
        opened = []
        def without_sealing(name, flags):
            fd = actual(name, flags & ~os.MFD_ALLOW_SEALING)
            opened.append(fd)
            return fd
        with patch.object(native.os, "memfd_create", side_effect=without_sealing):
            with self.assertRaises(OSError) as raised:
                native._sealed(b"real kernel refusal")
        self.assertEqual(raised.exception.errno, errno.EPERM)
        self.assertEqual(len(opened), 1)
        self.assert_closed(opened[0])

    def test_incomplete_actual_kernel_readback_refuses_and_closes_descriptor(self):
        actual = fcntl.fcntl
        observed = []
        def incomplete(fd, command, *args):
            result = actual(fd, command, *args)
            if command == getattr(fcntl, "F_GET_SEALS", 1034):
                self.assertEqual(result, 15)
                observed.append(fd)
                return result & ~8
            return result
        with patch.object(fcntl, "fcntl", side_effect=incomplete):
            with self.assertRaisesRegex(OSError, "snapshot or seals differ"):
                native._sealed(b"incomplete observation control")
        self.assertEqual(len(observed), 1)
        self.assert_closed(observed[0])

    def test_kernel_readback_error_propagates_and_closes_descriptor(self):
        actual = fcntl.fcntl
        observed = []
        def failed(fd, command, *args):
            if command == getattr(fcntl, "F_GET_SEALS", 1034):
                observed.append(fd)
                raise OSError(errno.EIO, "controlled seal readback error")
            return actual(fd, command, *args)
        with patch.object(fcntl, "fcntl", side_effect=failed):
            with self.assertRaises(OSError) as raised:
                native._sealed(b"readback must complete")
        self.assertEqual(raised.exception.errno, errno.EIO)
        self.assertEqual(len(observed), 1)
        self.assert_closed(observed[0])


if __name__ == "__main__":
    unittest.main()
