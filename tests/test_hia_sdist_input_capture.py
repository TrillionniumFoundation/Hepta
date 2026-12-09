"""Actual source-staging read cuts; no native build qualification is granted."""
from contextlib import contextmanager
import errno
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from tools import build_hia_native_distribution as native
from tools import hia_native_sdist as staging
from tests.test_hia_native_input_capture import bounded_attempt
from tests import test_hia_native_sdist_declared_sources as declared_tests


class ActualRead:
    """Forward actual bytes and record only reads of the selected physical input."""
    def __init__(self, stream, records, action=None):
        self.stream, self.records, self.action = stream, records, action

    def __enter__(self):
        self.stream.__enter__()
        return self

    def __exit__(self, *args):
        return self.stream.__exit__(*args)

    def fileno(self):
        return self.stream.fileno()

    def read(self, amount=-1):
        if self.action is not None:
            action, self.action = self.action, None
            action()
        raw = self.stream.read(amount)
        self.records.append({"requested": amount, "returned": len(raw)})
        return raw


class SourceStagingCaptureTests(unittest.TestCase):
    def setUp(self):
        self.base = Path(self.enterContext(tempfile.TemporaryDirectory(
            prefix="hia-staging-capture-")))
        self.source, self.target = self.base / "source", self.base / "target"
        self.source.mkdir()
        self.target.mkdir()
        self.name, self.raw = "input.bin", b"retained staging input\n"
        self.path = self.source / self.name
        self.path.write_bytes(self.raw)

    def refuse(self, action):
        before = len(list(Path("/proc/self/fd").iterdir()))
        try:
            with bounded_attempt(), self.assertRaises((ValueError, OSError)):
                action()
        finally:
            self.assertEqual(len(list(Path("/proc/self/fd").iterdir())), before)

    def frontend(self):
        with patch.object(staging, "REQUIRED", (self.name,)):
            return staging.stage_frontend_sources(self.target, self.source)

    def declared(self):
        fixture = declared_tests.DeclaredSourceClosureTests("runTest")
        self.addCleanup(fixture.doCleanups)
        fixture.setUp()
        return fixture

    @contextmanager
    def after_pin(self, path, action):
        real = native.fingerprint
        fired = []
        def capture(name, **kwargs):
            value = real(name, **kwargs)
            if Path(name) == path and not fired:
                fired.append(True)
                action()
            return value
        with patch.object(native, "fingerprint", side_effect=capture):
            yield fired

    def fifo(self, path):
        path.rename(path.with_name(path.name + ".retained"))
        os.mkfifo(path, 0o600)

    @contextmanager
    def watch_after_pin(self, path, *, mutation=None, read_action=None):
        """Observe real Path.open and fdopen reads after the first complete hash."""
        real_pin, real_open, real_fdopen = native.fingerprint, Path.open, os.fdopen
        admitted, reads, fired = [], [], []
        def capture(name, **kwargs):
            value = real_pin(name, **kwargs)
            if Path(name) == path and not admitted:
                admitted.append(True)
                if mutation is not None:
                    mutation()
            return value
        def observe(stream):
            def before_read():
                if read_action is not None and not fired:
                    fired.append(True)
                    read_action()
            return ActualRead(stream, reads, before_read)
        def path_open(name, mode="r", *args, **kwargs):
            stream = real_open(name, mode, *args, **kwargs)
            return observe(stream) if Path(name) == path and mode == "rb" and admitted else stream
        def fdopen(fd, *args, **kwargs):
            stream = real_fdopen(fd, *args, **kwargs)
            selected = os.readlink("/proc/self/fd/" + str(fd)) == str(path)
            return observe(stream) if selected and admitted else stream
        with patch.object(native, "fingerprint", side_effect=capture), \
                patch.object(Path, "open", path_open), \
                patch.object(os, "fdopen", side_effect=fdopen):
            yield reads, admitted, fired

    def test_frontend_source_fifo_after_fingerprint_is_refused_without_blocking(self):
        with self.after_pin(self.path, lambda: self.fifo(self.path)) as fired:
            self.refuse(self.frontend)
        self.assertEqual(fired, [True])

    def test_existing_target_fifo_after_is_file_is_refused_without_blocking(self):
        target = self.target / self.name
        target.write_bytes(self.raw)
        real, fired = Path.is_file, []
        def check(path, *args, **kwargs):
            result = real(path, *args, **kwargs)
            if Path(path) == target and result and not fired:
                fired.append(True)
                self.fifo(target)
            return result
        with patch.object(Path, "is_file", check):
            self.refuse(self.frontend)
        self.assertEqual(fired, [True])

    def test_manifest_fifo_after_fingerprint_is_refused_before_marker(self):
        fixture = self.declared()
        fixture.write("MANIFEST.in", b"include tools/hosted_builder.py\n")
        path = fixture.source / "MANIFEST.in"
        with self.after_pin(path, lambda: self.fifo(path)) as fired:
            self.refuse(lambda: staging.stage_source_snapshot(fixture.target, fixture.source))
        self.assertEqual(fired, [True])
        self.assertFalse((fixture.target / staging.MARKER).exists())

    def test_snapshot_source_fifo_after_fingerprint_is_refused_before_marker(self):
        fixture = self.declared()
        path = fixture.source / "tools/hosted_builder.py"
        with self.after_pin(path, lambda: self.fifo(path)) as fired:
            self.refuse(lambda: staging.stage_source_snapshot(fixture.target, fixture.source))
        self.assertEqual(fired, [True])
        self.assertFalse((fixture.target / staging.MARKER).exists())

    def test_new_equal_bytes_inode_is_refused_before_reading_its_bytes(self):
        def replace():
            self.path.rename(self.source / "retained")
            self.path.write_bytes(self.raw)
        with self.watch_after_pin(self.path, mutation=replace) as (reads, admitted, _):
            self.refuse(self.frontend)
        self.assertEqual(admitted, [True])
        self.assertEqual(reads, [])

    def test_same_inode_write_with_restored_mtime_is_refused_before_read(self):
        before = self.path.stat()
        def change():
            self.path.write_bytes(self.raw)
            os.utime(self.path, ns=(before.st_atime_ns, before.st_mtime_ns))
        with self.watch_after_pin(self.path, mutation=change) as (reads, admitted, _):
            self.refuse(self.frontend)
        self.assertEqual(admitted, [True])
        self.assertEqual(reads, [])

    def test_source_symlink_after_fingerprint_is_refused_before_following_it(self):
        outside = self.base / "outside"
        outside.write_bytes(self.raw)
        def redirect():
            self.path.rename(self.source / "retained")
            self.path.symlink_to(outside)
        with self.watch_after_pin(self.path, mutation=redirect) as (reads, admitted, _):
            self.refuse(self.frontend)
        self.assertEqual(admitted, [True])
        self.assertEqual(reads, [])
        self.assertEqual(outside.read_bytes(), self.raw)

    def assert_growth_bound(self, path, action):
        original_size = path.stat().st_size
        def grow():
            with path.open("ab") as output:
                output.write(b"growing input" * 1024)
        with self.watch_after_pin(path, read_action=grow) as (reads, admitted, fired):
            self.refuse(action)
        self.assertEqual(admitted, [True])
        self.assertEqual(fired, [True])
        self.assertTrue(reads)
        self.assertLessEqual(sum(row["returned"] for row in reads), original_size + 1)

    def test_frontend_growth_during_read_is_bounded_to_original_extent_plus_one(self):
        self.assert_growth_bound(self.path, self.frontend)

    def test_snapshot_growth_during_copy_is_bounded_to_original_extent_plus_one(self):
        fixture = self.declared()
        self.assert_growth_bound(fixture.source / "tools/hosted_builder.py",
            lambda: staging.stage_source_snapshot(fixture.target, fixture.source))
        self.assertFalse((fixture.target / staging.MARKER).exists())

    def test_real_read_error_closes_the_descriptor_and_refuses_staging(self):
        def fail():
            raise OSError(errno.EIO, "injected actual read boundary failure")
        with self.watch_after_pin(self.path, read_action=fail) as (reads, admitted, fired):
            self.refuse(self.frontend)
        self.assertEqual(admitted, [True])
        self.assertEqual(fired, [True])
        self.assertEqual(reads, [])

    def test_empty_input_and_stable_hardlinks_keep_existing_mode_policy(self):
        self.raw = b""
        self.path.write_bytes(self.raw)
        self.path.chmod(0o644)
        os.link(self.path, self.source / "source-link")
        target = self.target / self.name
        target.write_bytes(self.raw)
        target.chmod(0o644)
        os.link(target, self.base / "target-link")
        before = native.fingerprint(self.path)
        staged = native.fingerprint(target)
        pins = self.frontend()
        self.assertEqual(pins, {self.name: staging._pin(b"")})
        self.assertEqual(native.fingerprint(self.path), before)
        self.assertEqual(native.fingerprint(target), staged)


if __name__ == "__main__":
    unittest.main()
