"""Real Linux sealing controls independent of native compiler construction."""
import errno
import fcntl
from hashlib import sha256
import os
from pathlib import Path
import subprocess
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from hepta import hia_scalar_reference_native as native


@unittest.skipUnless(sys.platform == 'linux' and hasattr(os, 'memfd_create'), 'Linux memfd sealing')
class ScalarReferenceSealingTests(unittest.TestCase):
    def assert_closed(self, fd):
        with self.assertRaises(OSError) as raised:
            os.fstat(fd)
        self.assertEqual(raised.exception.errno, errno.EBADF)

    def record_descriptor(self, raw, seals):
        fd = os.memfd_create('hia-reference-record-control', os.MFD_CLOEXEC | os.MFD_ALLOW_SEALING)
        try:
            self.assertEqual(os.write(fd, raw), len(raw))
            fcntl.fcntl(fd, getattr(fcntl, 'F_ADD_SEALS', 1033), seals)
            return fd
        except BaseException:
            os.close(fd)
            raise

    def test_complete_mask_with_and_without_python_constant_names(self):
        self.assertEqual(native._seals(SimpleNamespace()), 15)
        names = dict(F_SEAL_SEAL=1, F_SEAL_SHRINK=2, F_SEAL_GROW=4, F_SEAL_WRITE=8)
        self.assertEqual(native._seals(SimpleNamespace(**names)), 15)
        for name in names:
            values = dict(names); del values[name]
            self.assertEqual(native._seals(SimpleNamespace(**values)), 15)

    def test_real_full_seals_prevent_write_grow_and_shrink(self):
        image, part = b'reference-image\0', b'additional-captured-part'
        with native.sealed_reference_bytes(image, part) as fd:
            self.assertEqual(fcntl.fcntl(fd, getattr(fcntl, 'F_GET_SEALS', 1034)) & 15, 15)
            self.assertEqual(os.pread(fd, len(image + part) + 1, 0), image + part)
            for change in (lambda: os.pwrite(fd, b'X', 0),
                           lambda: os.ftruncate(fd, len(image + part) + 1),
                           lambda: os.ftruncate(fd, len(image + part) - 1)):
                with self.assertRaises(OSError) as raised:
                    change()
                self.assertEqual(raised.exception.errno, errno.EPERM)
        self.assert_closed(fd)

    def test_real_sealing_and_record_readback_without_python_constant_names(self):
        # Reproduce the supported Linux Python build whose fcntl extension was
        # compiled without these optional header names. The actual kernel and
        # fcntl syscall remain in use throughout this control.
        constants = {'F_ADD_SEALS', 'F_GET_SEALS', 'F_SEAL_SEAL',
                     'F_SEAL_SHRINK', 'F_SEAL_GROW', 'F_SEAL_WRITE'}
        namespace = {name: value for name, value in vars(fcntl).items()
                     if name not in constants}
        image = b'actual-kernel-sealing-without-python-header-constants'
        with patch.dict(fcntl.__dict__, namespace, clear=True):
            self.assertTrue(all(not hasattr(fcntl, name) for name in constants))
            with native.sealed_reference_bytes(image) as original:
                self.assertEqual(fcntl.fcntl(original, 1034) & 15, 15)
                with self.assertRaises(OSError) as raised:
                    os.pwrite(original, b'X', 0)
                self.assertEqual(raised.exception.errno, errno.EPERM)
                duplicate = os.dup(original)
                with native._sealed_reference_record(
                        {'fd': duplicate, 'sha256': sha256(image).hexdigest()}) as value:
                    self.assertEqual(value, (duplicate, image))
                self.assert_closed(duplicate)
            self.assert_closed(original)

    def test_real_captured_native_executable_runs_from_sealed_descriptor(self):
        # This is only a harmless local executable/descriptor control. It is not
        # a source-derived compiler, a reference evaluator or a release gate.
        image = Path('/usr/bin/true').read_bytes()
        self.assertEqual(image[:4], b'\x7fELF')
        with native.sealed_reference_bytes(image) as fd:
            result = subprocess.run(['/proc/self/fd/' + str(fd)], pass_fds=(fd,),
                env={'PATH': ''}, capture_output=True, timeout=5)
            self.assertEqual((result.returncode, result.stdout, result.stderr), (0, b'', b''))
            self.assertEqual(os.pread(fd, len(image) + 1, 0), image)
        self.assert_closed(fd)

    def test_exact_record_reader_retains_full_bytes_and_closes_owned_duplicate(self):
        image = b'full-native-reference-bytes'
        with native.sealed_reference_bytes(image) as original:
            fd = os.dup(original)
            with native._sealed_reference_record({'fd': fd, 'sha256': sha256(image).hexdigest()}) as value:
                self.assertEqual(value, (fd, image))
            self.assert_closed(fd)
            self.assertEqual(os.pread(original, len(image) + 1, 0), image)
        self.assert_closed(original)

    def test_each_missing_real_kernel_seal_is_rejected_and_descriptor_closed(self):
        image = b'never-admit-an-unsealed-reference'
        for missing in (1, 2, 4, 8, 15):
            fd = self.record_descriptor(image, 15 & ~missing)
            with self.subTest(missing=missing), self.assertRaisesRegex(ValueError, 'not sealed'):
                with native._sealed_reference_record({'fd': fd, 'sha256': sha256(image).hexdigest()}):
                    self.fail('unsealed input reached the caller')
            self.assert_closed(fd)

    def test_wrong_digest_and_empty_extent_are_rejected_with_terminal_closure(self):
        for image, digest, message in ((b'exact image', '0' * 64, 'identity differs'),
                                       (b'', sha256(b'').hexdigest(), 'not sealed')):
            fd = self.record_descriptor(image, 15)
            with self.subTest(image=image), self.assertRaisesRegex(ValueError, message):
                with native._sealed_reference_record({'fd': fd, 'sha256': digest}):
                    self.fail('invalid image reached the caller')
            self.assert_closed(fd)

    def test_real_kernel_add_seals_error_is_not_a_path_or_unsealed_fallback(self):
        actual = os.memfd_create
        opened = []
        def without_sealing(name, flags):
            fd = actual(name, flags & ~os.MFD_ALLOW_SEALING)
            opened.append(fd)
            return fd
        with patch.object(native.os, 'memfd_create', side_effect=without_sealing):
            with self.assertRaises(OSError) as raised:
                with native.sealed_reference_bytes(b'refused by the real kernel'):
                    self.fail('kernel refusal was ignored')
        self.assertEqual(raised.exception.errno, errno.EPERM)
        self.assertEqual(len(opened), 1)
        self.assert_closed(opened[0])

    def test_incomplete_seal_readback_is_rejected_before_yield(self):
        actual = fcntl.fcntl
        readbacks = []
        def incomplete(fd, command, *args):
            result = actual(fd, command, *args)
            if command == getattr(fcntl, 'F_GET_SEALS', 1034):
                self.assertEqual(result & 15, 15)
                readbacks.append(fd)
                return result & ~8
            return result
        with patch.object(fcntl, 'fcntl', side_effect=incomplete):
            with self.assertRaisesRegex(OSError, 'complete kernel seals'):
                with native.sealed_reference_bytes(b'kernel sealed, reported incomplete by the control'):
                    self.fail('incomplete observation reached the caller')
        self.assertEqual(len(readbacks), 1)
        self.assert_closed(readbacks[0])

    def test_kernel_readback_error_is_not_ignored(self):
        actual = fcntl.fcntl
        readbacks = []
        def failed(fd, command, *args):
            if command == getattr(fcntl, 'F_GET_SEALS', 1034):
                readbacks.append(fd)
                raise OSError(errno.EIO, 'controlled readback error')
            return actual(fd, command, *args)
        with patch.object(fcntl, 'fcntl', side_effect=failed):
            with self.assertRaises(OSError) as raised:
                with native.sealed_reference_bytes(b'no accepted unobserved seals'):
                    self.fail('readback error reached the caller')
        self.assertEqual(raised.exception.errno, errno.EIO)
        self.assertEqual(len(readbacks), 1)
        self.assert_closed(readbacks[0])

    def test_caller_exception_closes_the_original_sealed_descriptor(self):
        with self.assertRaisesRegex(RuntimeError, 'controlled caller failure'):
            with native.sealed_reference_bytes(b'owned descriptor') as fd:
                raise RuntimeError('controlled caller failure')
        self.assert_closed(fd)


if __name__ == '__main__':
    unittest.main()
