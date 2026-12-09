"""Physical source-contract reads; these controls do not qualify native code."""
from contextlib import contextmanager
from hashlib import sha256
import errno
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

from tests.test_hia_native_input_capture import bounded_attempt
from tools import generate_hia_source_release_cold_admit as admit
from tools import hia_native_worker_source_authority as authority
from tools import hia_release_contract as release


class ObservedRead:
    """Forward actual file reads and optionally change the file before reading."""
    def __init__(self, stream, records, action):
        self.stream = stream
        self.records = records
        self.action = action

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


class SourceContractInputCaptureTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory(prefix="hia-contract-capture-")))
        self.contract = self.root / release.CONTRACT_PATH
        self.contract.parent.mkdir(parents=True)
        self.contract.write_bytes(b'{"fixture_only":true}\n')
        self.metadata = self.root / admit.NATIVE_METADATA
        self.metadata.write_bytes(b'{"profile":"fixture-only","source_identity":{"files":{}}}\n')
        self.source = self.root / "samples/probe.hepta"
        self.source.parent.mkdir()
        self.source.write_bytes(b"fixture source; never compiled\n")
        self.catalog = self.root / "catalog.json"
        self.names = sorted((release.CONTRACT_PATH, admit.NATIVE_METADATA, "samples/probe.hepta"))
        self.catalog.write_text(json.dumps({"schema": authority.SCHEMA, "paths": self.names}), encoding="ascii")

    def fds(self):
        return len(list(Path("/proc/self/fd").iterdir()))

    def refuse(self, function):
        before = self.fds()
        try:
            with bounded_attempt(), self.assertRaises((ValueError, OSError)):
                function()
        finally:
            self.assertEqual(self.fds(), before, "source-contract read leaked a descriptor")

    def readers(self):
        return (
            ("contract", self.contract, lambda: release.read_contract(self.root)),
            ("authority", self.catalog, lambda: authority.load_native_source_authority(self.catalog)),
            ("native-member", self.source, lambda: admit.native_authority_contract(self.root, self.catalog)),
        )

    def fifo(self, path):
        path.rename(path.with_name(path.name + ".original"))
        os.mkfifo(path, 0o600)

    def replace_identical(self, path, raw):
        replacement = path.with_name(path.name + ".replacement")
        replacement.write_bytes(raw)
        os.replace(replacement, path)

    def rewrite_identical(self, path, raw):
        before = path.stat()
        with open(path, "r+b", buffering=0) as stream:
            stream.write(raw)
            os.fsync(stream.fileno())
        os.utime(path, ns=(before.st_atime_ns, before.st_mtime_ns))
        after = path.stat()
        self.assertEqual((after.st_ino, after.st_size, after.st_mtime_ns),
                         (before.st_ino, before.st_size, before.st_mtime_ns))
        self.assertNotEqual(after.st_ctime_ns, before.st_ctime_ns)

    @contextmanager
    def before_open(self, target, action):
        original_path_open, original_os_open = Path.open, os.open
        changed = []
        def take(path):
            if Path(path) == target and not changed:
                changed.append(True)
                action()
        def path_open(path, *args, **kwargs):
            mode = kwargs.get("mode", args[0] if args else "r")
            if mode == "rb":
                take(path)
            return original_path_open(path, *args, **kwargs)
        def os_open(path, flags, *args, **kwargs):
            if (flags & os.O_ACCMODE) == os.O_RDONLY:
                take(path)
            return original_os_open(path, flags, *args, **kwargs)
        with patch.object(Path, "open", path_open), patch.object(os, "open", os_open):
            yield changed

    @contextmanager
    def after_native_stat(self, action):
        original = Path.stat
        changed = []
        def stat(path, *args, **kwargs):
            result = original(path, *args, **kwargs)
            if (path == self.source and not changed
                    and sys._getframe(1).f_code is admit.native_authority_contract.__code__):
                changed.append(True)
                action()
            return result
        with patch.object(Path, "stat", stat):
            yield changed

    @contextmanager
    def observe_reads(self, target, action=None):
        original_path_open, original_fdopen = Path.open, os.fdopen
        records, changed = [], []
        def observe(stream):
            if os.readlink("/proc/self/fd/" + str(stream.fileno())) != str(target):
                return stream
            def once():
                if action is not None and not changed:
                    changed.append(True)
                    action()
            return ObservedRead(stream, records, once)
        def path_open(path, *args, **kwargs):
            stream = original_path_open(path, *args, **kwargs)
            mode = kwargs.get("mode", args[0] if args else "r")
            return observe(stream) if mode == "rb" else stream
        def fdopen(fd, *args, **kwargs):
            stream = original_fdopen(fd, *args, **kwargs)
            mode = kwargs.get("mode", args[0] if args else "r")
            return observe(stream) if mode == "rb" else stream
        with patch.object(Path, "open", path_open), patch.object(os, "fdopen", fdopen):
            yield records, changed

    def test_release_contract_fifo_is_refused_without_waiting_for_a_writer(self):
        self.fifo(self.contract)
        self.refuse(lambda: release.validate_release_contract(self.root))

    def test_authority_fifo_is_refused_without_waiting_for_a_writer(self):
        self.fifo(self.catalog)
        self.refuse(lambda: authority.load_native_source_authority(self.catalog))

    def test_native_member_initial_fifo_is_refused(self):
        self.fifo(self.source)
        self.refuse(lambda: admit.native_authority_contract(self.root, self.catalog))

    def test_json_readers_refuse_a_fifo_swapped_before_open(self):
        for name, target, call in self.readers()[:2]:
            with self.subTest(reader=name):
                with self.before_open(target, lambda: self.fifo(target)) as changed:
                    self.refuse(call)
                self.assertEqual(changed, [True])

    def test_native_member_refuses_a_fifo_after_its_original_stat(self):
        with self.after_native_stat(lambda: self.fifo(self.source)) as changed:
            self.refuse(lambda: admit.native_authority_contract(self.root, self.catalog))
        self.assertEqual(changed, [True])

    def test_json_readers_refuse_a_new_inode_with_identical_bytes_before_open(self):
        for name, target, call in self.readers()[:2]:
            with self.subTest(reader=name):
                raw = target.read_bytes()
                with self.before_open(target, lambda: self.replace_identical(target, raw)) as changed:
                    self.refuse(call)
                self.assertEqual(changed, [True])
                self.assertEqual(target.read_bytes(), raw)

    def test_native_member_refuses_a_new_identical_inode_after_original_stat(self):
        raw = self.source.read_bytes()
        with self.after_native_stat(lambda: self.replace_identical(self.source, raw)) as changed:
            self.refuse(lambda: admit.native_authority_contract(self.root, self.catalog))
        self.assertEqual(changed, [True])
        self.assertEqual(self.source.read_bytes(), raw)

    def test_authority_original_extent_limit_is_checked_before_reading(self):
        self.catalog.write_bytes(self.catalog.read_bytes() + b" " * 1048577)
        with self.observe_reads(self.catalog) as (reads, changed):
            self.refuse(lambda: authority.load_native_source_authority(self.catalog))
        self.assertEqual(reads, [], "oversized authority was read before its existing 1 MiB refusal")
        self.assertEqual(changed, [])

    def test_contract_has_no_new_arbitrary_document_size_limit(self):
        self.contract.write_bytes(b'{}' + b' ' * 2097152)
        self.assertEqual(release.read_contract(self.root), {})

    def test_json_readers_preserve_stable_symlinks_and_hardlinks(self):
        for name, target, call in self.readers()[:2]:
            with self.subTest(reader=name):
                expected = call()
                original = target.with_name(target.name + ".original")
                target.rename(original)
                target.symlink_to(original.name)
                self.assertEqual(call(), expected)
                target.unlink()
                os.link(original, target)
                self.assertEqual(call(), expected)

    def test_native_member_preserves_hardlinks_and_refuses_symlinks(self):
        expected = admit.native_authority_contract(self.root, self.catalog)
        original = self.source.with_name("hardlink")
        os.link(self.source, original)
        self.assertEqual(admit.native_authority_contract(self.root, self.catalog), expected)
        self.source.unlink()
        self.source.symlink_to(original.name)
        self.refuse(lambda: admit.native_authority_contract(self.root, self.catalog))

    def test_growth_during_read_is_bounded_and_refused(self):
        for name, target, call in self.readers():
            with self.subTest(reader=name):
                raw = target.read_bytes()
                def grow():
                    with open(target, "ab", buffering=0) as stream:
                        stream.write(b" " * 65536)
                with self.observe_reads(target, grow) as (reads, changed):
                    self.refuse(call)
                self.assertEqual(changed, [True])
                self.assertLessEqual(sum(item["returned"] for item in reads), len(raw) + 1)
                target.write_bytes(raw)

    def test_native_member_cannot_select_a_fresh_stamp_after_original_stat(self):
        raw = self.source.read_bytes()
        with self.after_native_stat(lambda: self.rewrite_identical(self.source, raw)) as changed:
            self.refuse(lambda: admit.native_authority_contract(self.root, self.catalog))
        self.assertEqual(changed, [True])
        self.assertEqual(self.source.read_bytes(), raw)

    def test_same_inode_same_bytes_and_restored_mtime_during_read_is_refused(self):
        for name, target, call in self.readers():
            with self.subTest(reader=name):
                raw = target.read_bytes()
                with self.observe_reads(target, lambda: self.rewrite_identical(target, raw)) as (reads, changed):
                    self.refuse(call)
                self.assertEqual(changed, [True])
                self.assertEqual(target.read_bytes(), raw)

    def test_new_hardlink_during_read_is_refused(self):
        for name, target, call in self.readers():
            with self.subTest(reader=name):
                link = target.with_name(target.name + ".late-hardlink")
                with self.observe_reads(target, lambda: os.link(target, link)) as (reads, changed):
                    self.refuse(call)
                self.assertEqual(changed, [True])
                link.unlink()

    def test_new_identical_inode_during_read_is_refused(self):
        for name, target, call in self.readers():
            with self.subTest(reader=name):
                raw = target.read_bytes()
                with self.observe_reads(target, lambda: self.replace_identical(target, raw)) as (reads, changed):
                    self.refuse(call)
                self.assertEqual(changed, [True])
                self.assertEqual(target.read_bytes(), raw)

    def test_actual_read_error_closes_the_admitted_descriptor(self):
        for name, target, call in self.readers():
            with self.subTest(reader=name):
                def fail():
                    raise OSError(errno.EIO, "injected descriptor read failure")
                with self.observe_reads(target, fail) as (reads, changed):
                    self.refuse(call)
                self.assertEqual(changed, [True])
                self.assertEqual(reads, [])


if __name__ == "__main__":
    unittest.main()
