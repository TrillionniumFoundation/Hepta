"""Physical input races in the Python ABI adapter, not native qualification."""
from contextlib import contextmanager
from hashlib import sha256
import os
from pathlib import Path
import signal
import tempfile
import unittest
from unittest.mock import patch

from tools import build_hia_native_distribution as native


class ReadBoundaryDeadline(Exception):
    """The reader failed to reject an input before the external safety timer."""


@contextmanager
def bounded_attempt():
    previous = signal.getsignal(signal.SIGALRM)
    def expired(signum, frame):
        raise ReadBoundaryDeadline("physical input read blocked for one second")
    signal.signal(signal.SIGALRM, expired)
    old_timer = signal.setitimer(signal.ITIMER_REAL, 1)
    try:
        yield
    finally:
        signal.setitimer(signal.ITIMER_REAL, *old_timer)
        signal.signal(signal.SIGALRM, previous)


class ObservedRead:
    """Forward actual descriptor reads; record bytes without fabricating data."""
    def __init__(self, stream, records, before_first=None):
        self.stream = stream
        self.records = records
        self.before_first = before_first

    def __enter__(self):
        self.stream.__enter__()
        return self

    def __exit__(self, *args):
        return self.stream.__exit__(*args)

    def fileno(self):
        return self.stream.fileno()

    def read(self, amount=-1):
        if self.before_first is not None:
            action, self.before_first = self.before_first, None
            action()
        raw = self.stream.read(amount)
        self.records.append({"requested": amount, "returned": len(raw)})
        return raw


class NativeInputCaptureTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory(prefix="hia-input-capture-")))
        self.path = self.root / "input"
        self.raw = b"retained input\x00bytes\n"
        self.path.write_bytes(self.raw)

    def fds(self):
        return len(list(Path("/proc/self/fd").iterdir()))

    def refuse(self, function):
        before = self.fds()
        try:
            with bounded_attempt(), self.assertRaises((ValueError, OSError)):
                function()
        finally:
            self.assertEqual(self.fds(), before, "input refusal leaked a descriptor")

    def receipt(self):
        return {"path": str(self.path), "bytes": len(self.raw), "sha256": sha256(self.raw).hexdigest()}

    @contextmanager
    def fifo_after_first_fingerprint(self):
        original = native.fingerprint
        replaced = []
        def take(path, **options):
            result = original(path, **options)
            if Path(path) == self.path and not replaced:
                self.path.rename(self.root / "retained-original")
                os.mkfifo(self.path, 0o600)
                replaced.append(True)
            return result
        with patch.object(native, "fingerprint", side_effect=take):
            yield replaced

    def test_exact_receipt_empty_file_and_stable_hardlink_are_preserved(self):
        os.link(self.path, self.root / "hardlink")
        captured = {}
        self.assertEqual(native._read_bound_file(self.receipt(), captured), self.raw)
        self.assertEqual(captured[str(self.path)]["identity"][4], 2)
        self.assertEqual(native._read_bound_file(self.receipt(), captured), self.raw)
        self.path.write_bytes(b"")
        self.raw = b""
        self.assertEqual(native._read_bound_file(self.receipt(), {}), b"")

    def test_receipt_fifo_replacement_after_hash_is_refused_without_blocking(self):
        captured = {}
        with self.fifo_after_first_fingerprint() as replaced:
            self.refuse(lambda: native._read_bound_file(self.receipt(), captured))
        self.assertEqual(replaced, [True])
        self.assertEqual(captured, {})

    def test_wheel_fifo_replacement_after_hash_is_refused_without_blocking(self):
        with self.fifo_after_first_fingerprint() as replaced:
            self.refuse(lambda: native.verify_native_wheel(self.path))
        self.assertEqual(replaced, [True])

    def test_receipt_different_size_digest_or_mode_is_rejected(self):
        for field, value in (("bytes", len(self.raw) + 1), ("sha256", "0" * 64), ("mode", 0)):
            with self.subTest(field=field):
                self.refuse(lambda: native._read_bound_file({**self.receipt(), field: value}, {}))

    def test_receipt_limit_and_root_are_preserved(self):
        self.refuse(lambda: native._read_bound_file(self.receipt(), {}, maximum=len(self.raw) - 1))
        elsewhere = self.root / "different-root"
        elsewhere.mkdir()
        self.refuse(lambda: native._read_bound_file(self.receipt(), {}, within=elsewhere))

    def test_receipt_extent_is_enforced_before_hashing_input_bytes(self):
        real_fdopen, reads = native.os.fdopen, []
        self.path.write_bytes(self.raw + b"excess" * 1024)
        def observe(fd, *args, **kwargs):
            return ObservedRead(real_fdopen(fd, *args, **kwargs), reads)
        with patch.object(native.os, "fdopen", side_effect=observe):
            self.refuse(lambda: native._read_bound_file(self.receipt(), {}))
        self.assertEqual(reads, [], "hashed an input beyond the receipt's declared extent")

    def test_repeated_capture_cannot_change_physical_identity(self):
        captured = {}
        native._read_bound_file(self.receipt(), captured)
        self.path.rename(self.root / "original")
        self.path.write_bytes(self.raw)
        self.refuse(lambda: native._read_bound_file(self.receipt(), captured))

    def test_fingerprint_rejects_symlink_without_reading_target(self):
        self.path.rename(self.root / "target")
        self.path.symlink_to(self.root / "target")
        self.refuse(lambda: native.fingerprint(self.path))

    def changed_before_open(self, kind):
        real_open, real_fdopen = native.os.open, native.os.fdopen
        replaced, reads = [], []
        def open_changed(path, flags, *args, **kwargs):
            if Path(path) == self.path and not replaced:
                self.path.rename(self.root / "retained-original")
                if kind == "fifo":
                    os.mkfifo(self.path, 0o600)
                else:
                    self.path.write_bytes(self.raw)
                replaced.append(True)
            return real_open(path, flags, *args, **kwargs)
        def observe(fd, *args, **kwargs):
            return ObservedRead(real_fdopen(fd, *args, **kwargs), reads)
        with patch.object(native.os, "open", side_effect=open_changed), \
                patch.object(native.os, "fdopen", side_effect=observe):
            self.refuse(lambda: native.fingerprint(self.path))
        self.assertEqual(replaced, [True])
        self.assertEqual(reads, [], "read bytes before admitting the opened descriptor")

    def test_fingerprint_fifo_replacement_is_rejected_before_any_read(self):
        self.changed_before_open("fifo")

    def test_fingerprint_new_regular_inode_is_rejected_before_any_read(self):
        self.changed_before_open("regular")

    def test_fingerprint_growth_is_bounded_to_original_extent_plus_one(self):
        real_fdopen, reads = native.os.fdopen, []
        def append():
            with self.path.open("ab") as output:
                output.write(b"growth" * 1024)
        def observe(fd, *args, **kwargs):
            return ObservedRead(real_fdopen(fd, *args, **kwargs), reads, append)
        with patch.object(native.os, "fdopen", side_effect=observe):
            self.refuse(lambda: native.fingerprint(self.path))
        self.assertTrue(reads)
        self.assertLessEqual(sum(row["returned"] for row in reads), len(self.raw) + 1)

    def test_descriptor_is_closed_if_stream_creation_fails(self):
        before = self.fds()
        with patch.object(native.os, "fdopen", side_effect=RuntimeError("stream setup failure")):
            with self.assertRaisesRegex(RuntimeError, "stream setup failure"):
                native.fingerprint(self.path)
        self.assertEqual(self.fds(), before)

    def test_prepared_metadata_fifo_is_rejected_without_blocking(self):
        directory = self.root / native.DIST
        directory.mkdir()
        os.mkfifo(directory / "METADATA", 0o600)
        (directory / "WHEEL").write_bytes(native.WHEEL_SET)
        self.refuse(lambda: native.validate_prepared_metadata(directory))

    def test_prepared_metadata_stable_symlinks_keep_existing_semantics(self):
        directory = self.root / native.DIST
        directory.mkdir()
        for name, raw in (("METADATA", native.METADATA), ("WHEEL", native.WHEEL_SET)):
            target = self.root / name
            target.write_bytes(raw)
            (directory / name).symlink_to(target)
        native.validate_prepared_metadata(directory)


if __name__ == "__main__":
    unittest.main()
