"""Real Linux seal syscalls when Python omits optional symbolic constants.

These controls stop immediately before child execution or extension loading;
they do not qualify an installed native executable or a cold construction.
"""
from contextlib import contextmanager
import errno
import fcntl
from hashlib import sha256
import importlib
import os
from pathlib import Path
from types import SimpleNamespace
import tempfile
import unittest
from unittest import mock

from hepta import hia_agent_read_page_native as page
from hepta import hia_agent_store_native as store
from hepta import hia_native_continuation as continuation
from hepta import hia_scalar_reference_native as scalar

NAMES = ('F_ADD_SEALS', 'F_GET_SEALS', 'F_SEAL_SEAL', 'F_SEAL_SHRINK',
         'F_SEAL_GROW', 'F_SEAL_WRITE')


@contextmanager
def without_named_seals():
    missing = object()
    saved = {name: getattr(fcntl, name, missing) for name in NAMES}
    for name, value in saved.items():
        if value is not missing:
            delattr(fcntl, name)
    try:
        yield
    finally:
        for name, value in saved.items():
            if value is not missing:
                setattr(fcntl, name, value)


class AtExecutionBoundary(Exception):
    pass


class LinuxSealCompatibilityTests(unittest.TestCase):
    def assert_sealed(self, fd, raw):
        self.assertEqual(fcntl.fcntl(fd, 1034), 15)
        self.assertEqual(os.pread(fd, len(raw) + 1, 0), raw)
        for change in (lambda: os.pwrite(fd, b'x', 0),
                       lambda: os.ftruncate(fd, len(raw) + 1),
                       lambda: os.ftruncate(fd, len(raw) - 1)):
            with self.assertRaises(OSError) as raised:
                change()
            self.assertEqual(raised.exception.errno, errno.EPERM)

    def assert_closed(self, fd):
        with self.assertRaises(OSError) as raised:
            os.fstat(fd)
        self.assertEqual(raised.exception.errno, errno.EBADF)

    def test_scalar_writer_and_child_reader_use_real_sealed_bytes(self):
        raw = b'captured scalar reference\0payload'
        with without_named_seals():
            with scalar.sealed_reference_bytes(raw[:9], raw[9:]) as fd:
                self.assert_sealed(fd, raw)
                child_fd = os.dup(fd)
                record = {'fd': child_fd, 'sha256': sha256(raw).hexdigest()}
                with scalar._sealed_reference_record(record) as (received, image):
                    self.assertEqual(received, child_fd)
                    self.assertEqual(image, raw)
                    self.assert_sealed(received, raw)
                self.assert_closed(child_fd)
        self.assert_closed(fd)

    def test_scalar_reader_rejects_every_incomplete_seal_mask(self):
        raw = b'unsealed scalar reference'
        for mask in range(15):
            with self.subTest(mask=mask), without_named_seals():
                fd = os.memfd_create('hia-seal-negative', os.MFD_CLOEXEC | os.MFD_ALLOW_SEALING)
                os.write(fd, raw)
                if mask:
                    fcntl.fcntl(fd, 1033, mask)
                record = {'fd': fd, 'sha256': sha256(raw).hexdigest()}
                with self.assertRaisesRegex(ValueError, 'not sealed'):
                    with scalar._sealed_reference_record(record):
                        self.fail('incomplete seal set was admitted')
                self.assert_closed(fd)

    def test_store_capture_uses_real_seals_and_closes_descriptor(self):
        raw = b'captured Store image'
        with without_named_seals(), store._sealed_image(raw) as fd:
            self.assertGreaterEqual(fd, 37)
            self.assert_sealed(fd, raw)
        self.assert_closed(fd)

    def test_read_page_captures_header_before_execution_boundary(self):
        raw = b'captured retained page header'
        fd = os.memfd_create('hia-page-seal-control', os.MFD_CLOEXEC | os.MFD_ALLOW_SEALING)
        observed = []
        def inspect(executable, received):
            self.assertEqual(executable, b'executable')
            self.assertEqual(received, fd)
            self.assert_sealed(received, raw)
            observed.append(received)
            return b'boundary inspected'
        try:
            instance = object.__new__(page.NativeAgentReadPage)
            with without_named_seals(), mock.patch.object(
                    page.NativeAgentReadPage, '_standalone_page', side_effect=inspect):
                self.assertEqual(instance._captured_page(b'executable', fd, raw),
                                 b'boundary inspected')
            self.assertEqual(observed, [fd])
        finally:
            os.close(fd)

    def test_continuation_seals_admitted_file_before_child_start(self):
        raw = b'captured ordinary continuation executable'
        observed = []
        closed = []
        def inspect(argv, **kwargs):
            fd = kwargs['pass_fds'][0]
            self.assertEqual(argv, ['/proc/self/fd/' + str(fd)])
            self.assert_sealed(fd, raw)
            observed.append(fd)
            raise AtExecutionBoundary()
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / 'continuation'
            path.write_bytes(raw)
            path.chmod(0o500)
            session = SimpleNamespace(finished=False, owner=SimpleNamespace(),
                                      _close=lambda: closed.append(True))
            with without_named_seals():
                selected = continuation.NativeContinuation(path, sha256(raw).hexdigest(),
                                                           pool_bytes=64)
                with mock.patch.object(continuation.subprocess, 'Popen', side_effect=inspect):
                    with self.assertRaises(AtExecutionBoundary):
                        selected.run(session)
            self.assertTrue(session._native_started)
            self.assertEqual(closed, [True])
            self.assertEqual(len(observed), 1)
            self.assert_closed(observed[0])
            self.assertEqual(path.read_bytes(), raw)

    def test_three_mechanical_loaders_seal_before_linker_and_close(self):
        raw = b'captured mechanical extension bytes'
        for name in ('hia_cell_frame', 'hia_native_image', 'hia_slot_mechanical'):
            with self.subTest(module=name):
                module = importlib.import_module('hepta.' + name)
                start = len(module._LOADER_CUSTODY)
                observed = []
                def inspect(extension, path, **kwargs):
                    fd = int(path.rsplit('/', 1)[1])
                    self.assert_sealed(fd, raw)
                    observed.append(fd)
                    raise AtExecutionBoundary()
                with without_named_seals(), mock.patch.object(
                        module.importlib.util, 'spec_from_file_location', side_effect=inspect):
                    with self.assertRaises(AtExecutionBoundary):
                        module._load_sealed({'binary': raw})
                self.assertEqual(len(observed), 1)
                self.assert_closed(observed[0])
                self.assertEqual(len(module._LOADER_CUSTODY), start + 1)
                owner = module._LOADER_CUSTODY[-1]
                self.assertEqual(owner[0], observed[0])
                self.assertTrue(owner[2])
                self.assertEqual(owner[3], 'CLOSED')


if __name__ == '__main__':
    unittest.main()
