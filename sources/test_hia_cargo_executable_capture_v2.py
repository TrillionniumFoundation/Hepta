#!/usr/bin/env python3
"""Finite filesystem controls for the dedicated Cargo executable capture v2.
No Cargo command or ELF is executed. Large fixtures are owned, temporary data.
"""
from __future__ import annotations
import argparse
import copy
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import shutil
import stat
import struct
import sys
import tempfile
import time
import traceback
import types
import unittest
from unittest import mock
import zipfile

MODULE_SHA256 = "7bcaee9f9483c018c3711306c04e8c4d8c3c6b0f8440269d44083f4eb1c84f47"
MODULE_BYTES = 13444
MAX_SECONDS = 180
REAL_CLOCK = time.monotonic_ns
FIELDS = ("st_dev", "st_ino", "st_mode", "st_nlink", "st_uid", "st_gid",
          "st_size", "st_mtime_ns", "st_ctime_ns")
CAPTURE = None
OUTPUT = None
DEADLINE = None

def physical(path):
    info = Path(path).lstat()
    return {key: getattr(info, key) for key in FIELDS}

def budget():
    if type(DEADLINE) is not int or REAL_CLOCK() >= DEADLINE:
        raise AssertionError("finite controls exceeded the shared original180 deadline")

def wire(value):
    return (json.dumps(value, sort_keys=True, separators=(",", ":"),
                       ensure_ascii=False, allow_nan=False) + "\n").encode()

def save(path, raw):
    path = Path(path)
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL |
                 os.O_NOFOLLOW | os.O_CLOEXEC, 0o600)
    try:
        view = memoryview(raw)
        while view:
            count = os.write(fd, view)
            if count <= 0:
                raise OSError("short evidence write")
            view = view[count:]
        os.fsync(fd)
    finally:
        os.close(fd)
    if path.read_bytes() != raw:
        raise AssertionError("evidence readback differs")
    return {"path": str(path), "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}

def elf(size=129):
    if size < 129:
        raise ValueError("complete ELF fixture requires its header, segment and text")
    ident = b"\x7fELF" + bytes((2, 1, 1, 0)) + b"\0" * 8
    header = struct.pack("<16sHHIQQQIHHHHHH", ident, 2, 62, 1,
                         0x400078, 64, 0, 0, 64, 56, 1, 0, 0, 0)
    segment = struct.pack("<IIQQQQQQ", 1, 5, 0, 0x400000, 0x400000,
                          size, size, 0x1000)
    text = b"\xb8\x3c\x00\x00\x00\x31\xff\x0f\x05"
    raw = header + segment + text
    if len(raw) != 129:
        raise AssertionError("ELF fixture construction")
    return raw

def digest_file(path):
    digest = hashlib.sha256()
    count = 0
    with Path(path).open("rb") as stream:
        while True:
            budget()
            raw = stream.read(65536)
            if not raw:
                break
            count += len(raw)
            digest.update(raw)
    return count, digest.hexdigest()

def row(path):
    count, digest = digest_file(path)
    return {"path": str(path), "bytes": count, "sha256": digest, "native9": physical(path)}

def forged_relation(left, right):
    before, copied = row(left), row(right)
    return {"schema": "hepta.audit.cargo-executable-transport.v2",
            "maximum_bytes": 2 << 30, "original_before": before,
            "original_after": copy.deepcopy(before), "ordinary_copy": copied,
            "bytes_equal": True, "source_mode_unchanged": True,
            "original_permission_or_link_changes": 0,
            "streaming_full_byte_comparison": True,
            "deadline_ns": DEADLINE, "finished_ns": REAL_CLOCK()}

class CaptureControls(unittest.TestCase):
    def setUp(self):
        budget()
        self.work = Path(tempfile.mkdtemp(prefix=self._testMethodName + "-", dir=OUTPUT / "fixtures"))
        self.evidence = OUTPUT / "cases" / self._testMethodName
        self.evidence.mkdir(mode=0o700, parents=True)
        self.events = []

    def note(self, label, **values):
        self.events.append({"label": label, "at_ns": REAL_CLOCK(), **copy.deepcopy(values)})

    def file(self, name, raw=None, mode=0o755):
        path = self.work / name
        path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        raw = elf() if raw is None else raw
        save(path, raw)
        path.chmod(mode)
        return path

    def destination(self, name):
        folder = self.work / name
        folder.mkdir(mode=0o700, parents=True)
        return folder / "hepta-runtime"

    def reject(self, function, label):
        with self.assertRaises(ValueError) as caught:
            function()
        self.note(label, exception=repr(caught.exception))
        return caught.exception

    def capture(self, name="case", raw=None, mode=0o755):
        original = self.file(name + "/original", raw, mode)
        destination = self.destination(name + "/out")
        before = physical(original)
        relation = CAPTURE.copy_completed_build(original, destination, DEADLINE)
        self.assertEqual(physical(original), before)
        self.assertEqual(relation["original_before"], relation["original_after"])
        self.note(name, relation=relation, source_after=physical(original))
        return original, destination, relation

    def tearDown(self):
        try:
            manifest, diagnostics = [], []
            for current, dirs, files in os.walk(self.work, followlinks=False):
                for name in sorted(dirs + files):
                    path = Path(current) / name
                    identity = physical(path)
                    item = {"relative": str(path.relative_to(self.work)), "native9": identity}
                    if stat.S_ISLNK(identity["st_mode"]):
                        item["link"] = os.readlink(path)
                    manifest.append(item)
                    if (name.startswith("CARGO_EXECUTABLE_") and name.endswith(".json")
                            and stat.S_ISREG(identity["st_mode"]) and identity["st_size"] <= 1 << 20):
                        raw = path.read_bytes()
                        target = self.evidence / "diagnostics" / path.relative_to(self.work)
                        diagnostics.append(save(target, raw))
            save(self.evidence / "OBSERVATION.json",
                 wire({"test": self.id(), "events": self.events,
                       "fixture_members_before_cleanup": manifest,
                       "complete_diagnostics": diagnostics,
                       "cargo_executions": 0, "elf_executions": 0}))
        finally:
            shutil.rmtree(self.work)
        self.assertFalse(self.work.exists(), "owned fixture cleanup incomplete")

    def test_01_small_real_elf_full_copy_and_recheck(self):
        original, copied, relation = self.capture()
        raw = elf()
        self.assertEqual(original.read_bytes(), raw)
        self.assertEqual(copied.read_bytes(), raw)
        self.assertEqual(relation["ordinary_copy"]["sha256"], hashlib.sha256(raw).hexdigest())
        self.assertEqual(stat.S_IMODE(copied.stat().st_mode), 0o500)
        self.assertEqual(copied.stat().st_nlink, 1)
        self.assertNotEqual((original.stat().st_dev, original.stat().st_ino),
                            (copied.stat().st_dev, copied.stat().st_ino))
        self.assertEqual(CAPTURE.recheck(relation, DEADLINE), relation["ordinary_copy"])
        save(self.evidence / "EXPECTED_ELF.bin", raw)

    def test_02_hardlinked_original_is_preserved(self):
        original = self.file("source")
        alias = self.work / "source-alias"
        os.link(original, alias)
        before = physical(original)
        self.assertEqual(before["st_nlink"], 2)
        copied = self.destination("out")
        relation = CAPTURE.copy_completed_build(original, copied, DEADLINE)
        self.assertEqual(physical(original), before)
        self.assertEqual(physical(alias), before)
        self.assertEqual(alias.read_bytes(), elf())
        self.assertEqual(relation["ordinary_copy"]["native9"]["st_nlink"], 1)
        self.assertNotEqual(copied.stat().st_ino, original.stat().st_ino)
        self.assertEqual(CAPTURE.recheck(relation, DEADLINE), relation["ordinary_copy"])
        self.note("retained_hardlink", relation=relation, source_before=before,
                  source_after=physical(original), alias_after=physical(alias))

    def test_03_illegal_permissions_and_missing_execute_are_rejected(self):
        for mode in (0o777, 0o775, 0o757, 0o4755, 0o2755, 0o1755, 0o644):
            with self.subTest(mode=oct(mode)):
                original = self.file("mode-" + oct(mode), mode=mode)
                before = physical(original)
                copied = self.destination("out-" + oct(mode))
                self.reject(lambda: CAPTURE.copy_completed_build(original, copied, DEADLINE),
                            "reject_mode_" + oct(mode))
                self.assertEqual(physical(original), before)
                self.assertEqual(original.read_bytes(), elf())
                self.assertFalse((copied.parent / "CARGO_EXECUTABLE_CAPTURE.json").exists())

    def test_04_source_symlink_and_symlink_parent_are_rejected(self):
        original = self.file("real/source")
        before = physical(original)
        link = self.work / "source-link"
        link.symlink_to(original)
        parent = self.work / "parent-link"
        parent.symlink_to(original.parent, target_is_directory=True)
        for index, path in enumerate((link, parent / original.name)):
            with self.subTest(path=str(path)):
                copied = self.destination("out-" + str(index))
                self.reject(lambda: CAPTURE.copy_completed_build(path, copied, DEADLINE),
                            "source_symlink")
        self.assertEqual(physical(original), before)
        self.assertEqual(original.read_bytes(), elf())
        self.assertTrue(link.is_symlink())
        self.assertTrue(parent.is_symlink())

    def test_05_nonregular_and_relative_sources_are_rejected(self):
        directory = self.work / "directory"
        directory.mkdir(mode=0o700)
        fifo = self.work / "fifo"
        os.mkfifo(fifo, 0o700)
        for index, path in enumerate((directory, fifo, Path("nonexistent-relative-cargo"))):
            with self.subTest(path=str(path)):
                copied = self.destination("out-" + str(index))
                self.reject(lambda: CAPTURE.copy_completed_build(path, copied, DEADLINE),
                            "nonregular_or_relative")
        self.assertTrue(stat.S_ISFIFO(fifo.lstat().st_mode))

    def test_06_incomplete_and_non_elf_sources_keep_failure_evidence(self):
        for index, raw in enumerate((b"", b"\x7f", b"\x7fE", b"\x7fEL", b"JUNK", b"text" * 64)):
            with self.subTest(length=len(raw)):
                original = self.file("source-" + str(index), raw)
                before = physical(original)
                copied = self.destination("out-" + str(index))
                self.reject(lambda: CAPTURE.copy_completed_build(original, copied, DEADLINE),
                            "not_complete_elf_magic")
                self.assertEqual(physical(original), before)
                self.assertTrue((copied.parent / "CARGO_EXECUTABLE_FAILURE.json").is_file())
                self.assertFalse((copied.parent / "CARGO_EXECUTABLE_CAPTURE.json").exists())

    def test_07_expired_or_wrong_type_deadlines_are_rejected(self):
        for index, deadline in enumerate((REAL_CLOCK() - 1, True, float(DEADLINE))):
            with self.subTest(deadline=repr(deadline)):
                original = self.file("source-" + str(index))
                before = physical(original)
                copied = self.destination("out-" + str(index))
                self.reject(lambda: CAPTURE.copy_completed_build(original, copied, deadline),
                            "invalid_or_expired_deadline")
                self.assertEqual(physical(original), before)
                self.assertFalse((copied.parent / "CARGO_EXECUTABLE_CAPTURE.json").exists())

    def test_08_destination_must_be_new_canonical_and_named(self):
        original = self.file("original")
        before = physical(original)
        existing = self.file("existing/hepta-runtime", b"retained destination", mode=0o600)
        existing_raw, existing_identity = existing.read_bytes(), physical(existing)
        symlink = self.work / "symlink-out" / "hepta-runtime"
        symlink.parent.mkdir(mode=0o700)
        symlink.symlink_to(existing)
        directory = self.work / "directory-out" / "hepta-runtime"
        directory.mkdir(mode=0o700, parents=True)
        real_parent = self.work / "real-parent"
        real_parent.mkdir(mode=0o700)
        link_parent = self.work / "link-parent"
        link_parent.symlink_to(real_parent, target_is_directory=True)
        wrong_name = self.work / "wrong-name"
        paths = (existing, symlink, directory, link_parent / "hepta-runtime",
                 wrong_name, Path("relative/hepta-runtime"), original)
        for path in paths:
            with self.subTest(path=str(path)):
                self.reject(lambda: CAPTURE.copy_completed_build(original, path, DEADLINE),
                            "destination_guard")
        self.assertEqual(physical(original), before)
        self.assertEqual(existing.read_bytes(), existing_raw)
        self.assertEqual(physical(existing), existing_identity)
        self.assertTrue(symlink.is_symlink())
        self.assertTrue(directory.is_dir())
        self.assertFalse(wrong_name.exists())
        self.assertFalse((real_parent / "hepta-runtime").exists())

    def test_09_changed_source_bytes_are_rejected(self):
        original, copied, relation = self.capture()
        with original.open("r+b") as stream:
            stream.seek(-1, os.SEEK_END)
            stream.write(b"\0")
            stream.flush()
            os.fsync(stream.fileno())
        self.assertNotEqual(original.read_bytes(), copied.read_bytes())
        self.reject(lambda: CAPTURE.recheck(relation, DEADLINE), "source_changed")
        self.note("mutated_by_test", source_now=physical(original))

    def test_10_changed_copy_bytes_are_rejected(self):
        original, copied, relation = self.capture()
        copied.chmod(0o700)
        with copied.open("r+b") as stream:
            stream.seek(-1, os.SEEK_END)
            stream.write(b"\0")
            stream.flush()
            os.fsync(stream.fileno())
        copied.chmod(0o500)
        self.assertNotEqual(original.read_bytes(), copied.read_bytes())
        self.reject(lambda: CAPTURE.recheck(relation, DEADLINE), "copy_changed")
        self.assertEqual(original.read_bytes(), elf())

    def test_11_copy_hardlink_and_mode_changes_are_rejected(self):
        original, copied, relation = self.capture("link")
        alias = copied.parent / "alias"
        os.link(copied, alias)
        self.assertEqual(copied.stat().st_nlink, 2)
        self.reject(lambda: CAPTURE.recheck(relation, DEADLINE), "copy_not_single_link")
        for mode in (0o700, 0o555):
            with self.subTest(mode=oct(mode)):
                original, copied, relation = self.capture("mode-" + oct(mode))
                copied.chmod(mode)
                self.reject(lambda: CAPTURE.recheck(relation, DEADLINE), "copy_mode_changed")
                self.assertEqual(original.read_bytes(), elf())

    def test_12_equal_bytes_replaced_source_inode_is_rejected(self):
        original, copied, relation = self.capture()
        retained = original.with_name("retained-original")
        original.rename(retained)
        replacement = self.file(str(original.relative_to(self.work)), elf())
        self.assertEqual(replacement.read_bytes(), retained.read_bytes())
        self.assertNotEqual(replacement.stat().st_ino, retained.stat().st_ino)
        self.reject(lambda: CAPTURE.recheck(relation, DEADLINE), "replaced_source_inode")
        self.assertEqual(copied.read_bytes(), elf())

    def test_13_equal_bytes_replaced_or_symlink_copy_is_rejected(self):
        for link in (False, True):
            with self.subTest(symlink=link):
                original, copied, relation = self.capture("case-" + str(link))
                retained = copied.with_name("retained-copy")
                copied.rename(retained)
                if link:
                    copied.symlink_to(retained)
                else:
                    self.file(str(copied.relative_to(self.work)), elf(), mode=0o500)
                self.reject(lambda: CAPTURE.recheck(relation, DEADLINE), "copy_identity_replaced")
                self.assertEqual(original.read_bytes(), elf())

    def test_14_source_mutation_during_real_read_is_rejected(self):
        for grow in (False, True):
            with self.subTest(grow=grow):
                original = self.file("case-" + str(grow) + "/source")
                identity = physical(original)
                copied = self.destination("case-" + str(grow) + "/out")
                original_read = os.read
                changed = []
                def observed_read(fd, count):
                    raw = original_read(fd, count)
                    info = os.fstat(fd)
                    if (info.st_dev, info.st_ino) == (identity["st_dev"], identity["st_ino"]) and not changed:
                        with original.open("r+b") as stream:
                            stream.seek(0 if grow else -1, os.SEEK_END)
                            stream.write(b"\0")
                            stream.flush()
                            os.fsync(stream.fileno())
                        changed.append(True)
                    return raw
                with mock.patch.object(CAPTURE.os, "read", observed_read):
                    self.reject(lambda: CAPTURE.copy_completed_build(original, copied, DEADLINE),
                                "source_changed_during_stream")
                self.assertEqual(changed, [True])
                self.assertFalse((copied.parent / "CARGO_EXECUTABLE_CAPTURE.json").exists())
                self.note("test_injected_real_write", grew=grow, before=identity, after=physical(original))

    def test_15_deadline_expiring_during_stream_never_yields_relation(self):
        original = self.file("source")
        before = physical(original)
        copied = self.destination("out")
        original_read = os.read
        expired = []
        def observed_read(fd, count):
            raw = original_read(fd, count)
            info = os.fstat(fd)
            if (info.st_dev, info.st_ino) == (before["st_dev"], before["st_ino"]):
                expired.append(True)
            return raw
        def clock():
            return DEADLINE if expired else REAL_CLOCK()
        with mock.patch.object(CAPTURE.os, "read", observed_read), \
             mock.patch.object(CAPTURE.time, "monotonic_ns", clock):
            self.reject(lambda: CAPTURE.copy_completed_build(original, copied, DEADLINE),
                        "deadline_after_real_header_read")
        self.assertTrue(expired)
        self.assertEqual(physical(original), before)
        self.assertFalse((copied.parent / "CARGO_EXECUTABLE_CAPTURE.json").exists())

    def test_16_forged_zero_to_three_byte_relations_are_rejected(self):
        for size in range(4):
            with self.subTest(size=size):
                left = self.file("case-" + str(size) + "/left", b"\0" * size, mode=0o500)
                right = self.file("case-" + str(size) + "/right", b"\0" * size, mode=0o500)
                relation = forged_relation(left, right)
                self.assertEqual(relation["original_before"]["sha256"], hashlib.sha256(b"\0" * size).hexdigest())
                self.assertNotEqual(left.stat().st_ino, right.stat().st_ino)
                self.reject(lambda: CAPTURE.recheck(relation, DEADLINE), "forged_short_relation")
                self.assertEqual(left.read_bytes(), b"\0" * size)
                self.assertEqual(right.read_bytes(), b"\0" * size)
                self.note("complete_forged_relation", relation=relation)

    def test_17_forged_non_elf_and_wrong_digest_relations_are_rejected(self):
        left = self.file("nonelf/left", b"JUNK", mode=0o500)
        right = self.file("nonelf/right", b"JUNK", mode=0o500)
        relation = forged_relation(left, right)
        self.reject(lambda: CAPTURE.recheck(relation, DEADLINE), "forged_nonelf")
        original, copied, relation = self.capture("wrong-digest")
        for name in ("original_before", "original_after", "ordinary_copy"):
            relation[name]["sha256"] = "0" * 64
        self.reject(lambda: CAPTURE.recheck(relation, DEADLINE), "fabricated_equal_digests")
        self.assertEqual(original.read_bytes(), copied.read_bytes())

    def test_18_relation_schema_physical_and_claim_tampering_is_rejected(self):
        original, copied, relation = self.capture()
        cases = []
        for key, value in (("schema", "hepta.audit.cargo-executable-transport.v1"),
                           ("maximum_bytes", 4 << 30), ("bytes_equal", False),
                           ("source_mode_unchanged", False),
                           ("original_permission_or_link_changes", 1)):
            changed = copy.deepcopy(relation)
            changed[key] = value
            cases.append((key, changed))
        changed = copy.deepcopy(relation)
        changed["original_before"]["native9"]["st_uid"] = True
        changed["original_after"] = copy.deepcopy(changed["original_before"])
        cases.append(("bool_native9", changed))
        changed = copy.deepcopy(relation)
        changed["ordinary_copy"]["native9"]["st_size"] += 1
        cases.append(("size_native9", changed))
        changed = copy.deepcopy(relation)
        changed["ordinary_copy"]["extra"] = "not in closed row"
        cases.append(("row_extra", changed))
        for label, changed in cases:
            with self.subTest(label=label):
                self.reject(lambda: CAPTURE.recheck(changed, DEADLINE), label)
        self.assertEqual(CAPTURE.recheck(relation, DEADLINE), relation["ordinary_copy"])
        self.assertEqual(original.read_bytes(), copied.read_bytes())

    def test_19_complete_real_zip_member_is_byte_identical(self):
        original, copied, relation = self.capture()
        archive_path = self.evidence / "COMPLETE_ARCHIVE.zip"
        info = zipfile.ZipInfo("cargo/hepta-runtime")
        info.external_attr = (stat.S_IFREG | 0o500) << 16
        with zipfile.ZipFile(archive_path, "x", compression=zipfile.ZIP_DEFLATED) as writer:
            archived = CAPTURE.archive_member(writer, info, relation, DEADLINE)
        with zipfile.ZipFile(archive_path) as reader:
            self.assertIsNone(reader.testzip())
            self.assertEqual(reader.namelist(), ["cargo/hepta-runtime"])
            raw = reader.read("cargo/hepta-runtime")
            self.assertEqual(raw, original.read_bytes())
            self.assertEqual(raw, copied.read_bytes())
            self.assertEqual(reader.getinfo("cargo/hepta-runtime").file_size, len(raw))
        self.assertEqual(archived, {**relation["ordinary_copy"], "kind": "regular"})
        self.assertEqual(CAPTURE.recheck(relation, DEADLINE), relation["ordinary_copy"])
        self.note("full_archive", returned=archived, archive=row(archive_path))

    def test_20_archive_short_write_cannot_report_success(self):
        original, copied, relation = self.capture()
        archive_path = self.evidence / "SHORT_ARCHIVE.zip"
        class ShortStream:
            def __init__(self, stream):
                self.stream = stream
            def __enter__(self):
                self.stream.__enter__()
                return self
            def __exit__(self, *args):
                return self.stream.__exit__(*args)
            def write(self, raw):
                return self.stream.write(raw[:-1])
        class ShortWriter:
            def __init__(self, writer):
                self.writer = writer
            def open(self, *args, **kwargs):
                return ShortStream(self.writer.open(*args, **kwargs))
        with zipfile.ZipFile(archive_path, "x") as writer:
            self.reject(lambda: CAPTURE.archive_member(ShortWriter(writer),
                        zipfile.ZipInfo("cargo/hepta-runtime"), relation, DEADLINE),
                        "actual_zip_short_write")
        with zipfile.ZipFile(archive_path) as reader:
            self.assertNotEqual(reader.read("cargo/hepta-runtime"), elf())
        self.assertEqual(CAPTURE.recheck(relation, DEADLINE), relation["ordinary_copy"])
        self.assertEqual(original.read_bytes(), copied.read_bytes())

    def test_21_archive_rechecks_source_and_deadline_before_member(self):
        for changed in (False, True):
            with self.subTest(source_changed=changed):
                original, copied, relation = self.capture("case-" + str(changed))
                deadline = DEADLINE
                if changed:
                    with original.open("ab") as stream:
                        stream.write(b"\0")
                else:
                    deadline = REAL_CLOCK() - 1
                archive_path = self.evidence / ("REFUSED_" + str(changed) + ".zip")
                with zipfile.ZipFile(archive_path, "x") as writer:
                    self.reject(lambda: CAPTURE.archive_member(writer,
                                zipfile.ZipInfo("cargo/hepta-runtime"), relation, deadline),
                                "archive_precondition")
                with zipfile.ZipFile(archive_path) as reader:
                    self.assertEqual(reader.namelist(), [])
                self.assertEqual(copied.read_bytes(), elf())

    def test_22_sparse_two_gib_plus_one_is_rejected_before_payload_read(self):
        size = (2 << 30) + 1
        original = self.work / "oversized"
        with original.open("xb") as stream:
            stream.write(elf(size))
            stream.truncate(size)
            stream.flush()
            os.fsync(stream.fileno())
        original.chmod(0o755)
        before = physical(original)
        self.assertEqual(before["st_size"], size)
        copied = self.destination("out")
        original_read = os.read
        payload_reads = []
        def observed_read(fd, count):
            info = os.fstat(fd)
            if (info.st_dev, info.st_ino) == (before["st_dev"], before["st_ino"]):
                payload_reads.append(count)
                raise AssertionError("oversized source payload read attempted")
            return original_read(fd, count)
        with mock.patch.object(CAPTURE.os, "read", observed_read):
            self.reject(lambda: CAPTURE.copy_completed_build(original, copied, DEADLINE),
                        "sparse_two_gib_plus_one")
        self.assertEqual(payload_reads, [])
        self.assertEqual(physical(original), before)
        initial = json.loads((copied.parent / "CARGO_EXECUTABLE_INITIAL.json").read_bytes())
        self.assertFalse(initial["predicates"]["declared_2gib_bound"])
        self.assertEqual(initial["elf_header"], "not yet read")
        self.note("early_sparse_refusal", original=before,
                  allocated_bytes=original.stat().st_blocks * 512,
                  payload_reads=payload_reads, size=size)

    def test_23_512_mib_plus_one_full_stream_uses_dedicated_profile(self):
        size = (512 << 20) + 1
        prefix = elf(size)
        original = self.work / "large-source"
        with original.open("xb") as stream:
            stream.write(prefix)
            stream.truncate(size)
            stream.flush()
            os.fsync(stream.fileno())
        original.chmod(0o755)
        before = physical(original)
        copied = self.destination("out")
        expected = hashlib.sha256(prefix)
        remaining = size - len(prefix)
        zeros = b"\0" * 65536
        while remaining:
            budget()
            chunk = zeros[:min(len(zeros), remaining)]
            expected.update(chunk)
            remaining -= len(chunk)
        expected_digest = expected.hexdigest()
        actual_read = os.read
        observed = {"calls": 0, "bytes": 0, "largest_request": 0}
        def observed_read(fd, count):
            raw = actual_read(fd, count)
            info = os.fstat(fd)
            is_original = (info.st_dev, info.st_ino) == (before["st_dev"], before["st_ino"])
            is_copy = copied.exists() and (info.st_dev, info.st_ino) == (copied.stat().st_dev, copied.stat().st_ino)
            if is_original or is_copy:
                observed["calls"] += 1
                observed["bytes"] += len(raw)
                observed["largest_request"] = max(observed["largest_request"], count)
            return raw
        with mock.patch.object(CAPTURE.os, "read", observed_read):
            relation = CAPTURE.copy_completed_build(original, copied, DEADLINE)
            self.assertEqual(CAPTURE.recheck(relation, DEADLINE), relation["ordinary_copy"])
        self.assertEqual(relation["original_before"]["bytes"], size)
        self.assertEqual(relation["ordinary_copy"]["bytes"], size)
        self.assertEqual(relation["original_before"]["sha256"], expected_digest)
        self.assertEqual(relation["ordinary_copy"]["sha256"], expected_digest)
        self.assertEqual(digest_file(copied), (size, expected_digest))
        self.assertEqual(physical(original), before)
        self.assertEqual(stat.S_IMODE(copied.stat().st_mode), 0o500)
        self.assertEqual(copied.stat().st_nlink, 1)
        self.assertNotEqual(copied.stat().st_ino, original.stat().st_ino)
        self.assertGreaterEqual(observed["bytes"], 2 * size)
        self.assertLessEqual(observed["largest_request"], 1 << 20)
        self.assertEqual(CAPTURE.FILE_LIMIT, 2 << 30)
        self.note("full_large_stream", fixture_bytes=size, fixture_prefix_sha256=hashlib.sha256(prefix).hexdigest(),
                  expected_full_sha256=expected_digest, observed_reads=observed,
                  source_before=before, source_after=physical(original), relation=relation,
                  large_fixture_files_retained=False, compiled_product_claim=False)
        save(self.evidence / "LARGE_FIXTURE_PREFIX.bin", prefix)

class RecordedResult(unittest.TextTestResult):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.started = []
        self.completed = []
        self.active = {}
    def startTest(self, test):
        key = test.id()
        if key in self.active:
            raise AssertionError("duplicate control start")
        self.active[key] = REAL_CLOCK()
        self.started.append(key)
        save(OUTPUT / "events" / ("%04d.START.json" % (len(self.started) - 1)),
             wire({"id": key, "started_ns": self.active[key]}))
        super().startTest(test)
    def stopTest(self, test):
        key = test.id()
        started = self.active.pop(key)
        event = {"id": key, "started_ns": started, "finished_ns": REAL_CLOCK()}
        self.completed.append(event)
        save(OUTPUT / "events" / ("%04d.COMPLETE.json" % (len(self.completed) - 1)), wire(event))
        super().stopTest(test)

def flatten(suite):
    for item in suite:
        if isinstance(item, unittest.TestSuite):
            yield from flatten(item)
        else:
            yield item

def main():
    global CAPTURE, OUTPUT, DEADLINE
    parser = argparse.ArgumentParser()
    parser.add_argument("--capture-module", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--deadline-ns", type=int)
    args = parser.parse_args()
    began = REAL_CLOCK()
    DEADLINE = args.deadline_ns if args.deadline_ns is not None else began + MAX_SECONDS * 1_000_000_000
    if not began < DEADLINE <= began + MAX_SECONDS * 1_000_000_000:
        raise ValueError("original180 or shorter absolute deadline required")
    OUTPUT = args.output
    if (not OUTPUT.is_absolute() or OUTPUT.parent.resolve(strict=True) != OUTPUT.parent
            or OUTPUT.exists() or OUTPUT.is_symlink()):
        raise ValueError("new canonical output directory required")
    os.umask(0o077)
    OUTPUT.mkdir(mode=0o700)
    (OUTPUT / "fixtures").mkdir(mode=0o700)
    report = {"schema": "hepta.audit.cargo-executable-capture-controls.v1", "status": "STARTED",
              "maximum_seconds": MAX_SECONDS, "deadline_ns": DEADLINE,
              "source_module_expected_bytes": MODULE_BYTES, "source_module_expected_sha256": MODULE_SHA256,
              "cargo_executions": 0, "elf_executions": 0, "compiled_product_qualified": False,
              "rust_tool_prefix_limit_changed": False, "general_held_limit_changed": False, "general_held_limit_exercised": False,
              "fixture_profile_maximum_bytes": 2 << 30, "closure": []}
    result = None
    module_raw = None
    module_identity = None
    try:
        path = args.capture_module
        if not path.is_absolute() or path.resolve(strict=True) != path:
            raise ValueError("canonical complete capture module required")
        module_identity = physical(path)
        if not stat.S_ISREG(module_identity["st_mode"]):
            raise ValueError("regular capture module required")
        module_raw = path.read_bytes()
        if len(module_raw) != MODULE_BYTES or hashlib.sha256(module_raw).hexdigest() != MODULE_SHA256:
            raise ValueError("capture R2 complete source differs")
        if physical(path) != module_identity:
            raise ValueError("capture source changed while reading")
        CAPTURE = types.ModuleType("cargo_capture_v2_under_test")
        CAPTURE.__file__ = str(path)
        exec(compile(module_raw, str(path), "exec"), CAPTURE.__dict__)
        report["module"] = {"path": str(path), "bytes": len(module_raw),
                            "sha256": hashlib.sha256(module_raw).hexdigest(), "native9": module_identity}
        loader = unittest.TestLoader()
        suite = loader.loadTestsFromTestCase(CaptureControls)
        ids = [test.id() for test in flatten(suite)]
        if loader.errors or len(ids) != 23 or len(set(ids)) != 23:
            raise AssertionError("complete natural23 capture controls required")
        report["discovery"] = save(OUTPUT / "DISCOVERY.json", wire({"methods": ids, "count": len(ids)}))
        result = unittest.TextTestRunner(stream=sys.stderr, verbosity=2,
                                        resultclass=RecordedResult).run(suite)
        tests = {"discovered": ids, "started": result.started, "completed": result.completed,
                 "tests_run": result.testsRun,
                 "failures": [(test.id(), detail) for test, detail in result.failures],
                 "errors": [(test.id(), detail) for test, detail in result.errors],
                 "skips": [(test.id(), reason) for test, reason in result.skipped],
                 "expected_failures": [(test.id(), detail) for test, detail in result.expectedFailures],
                 "unexpected_successes": [test.id() for test in result.unexpectedSuccesses]}
        report["tests"] = save(OUTPUT / "TESTS.json", wire(tests))
        if (not result.wasSuccessful() or result.skipped or result.expectedFailures
                or result.unexpectedSuccesses or result.active or result.testsRun != 23
                or result.started != ids or [r["id"] for r in result.completed] != ids):
            raise AssertionError("all23 controls must complete without skip or weakened failures")
        budget()
        report["status"] = "PASS_CARGO_EXECUTABLE_CAPTURE_CONTROLS"
    except BaseException:
        report["status"] = "FAIL_CARGO_EXECUTABLE_CAPTURE_CONTROLS"
        report["error"] = traceback.format_exc()
    finally:
        if module_raw is not None:
            try:
                if physical(args.capture_module) != module_identity or args.capture_module.read_bytes() != module_raw:
                    report["closure"].append("production module changed")
            except BaseException as error:
                report["closure"].append({"module": repr(error)})
        leftovers = sorted(str(path) for path in (OUTPUT / "fixtures").iterdir())
        if leftovers:
            report["closure"].append({"owned_fixture_cleanup_incomplete": leftovers})
        report["tests_run"] = result.testsRun if result is not None else 0
        report["elapsed_ns"] = REAL_CLOCK() - began
        if report["closure"] or REAL_CLOCK() >= DEADLINE:
            report["status"] = "FAIL_CARGO_EXECUTABLE_CAPTURE_CONTROLS"
        reference = save(OUTPUT / "REPORT.json", wire(report))
    success = report["status"] == "PASS_CARGO_EXECUTABLE_CAPTURE_CONTROLS" and REAL_CLOCK() < DEADLINE
    save(OUTPUT / "EXIT.json", wire({"success": success, "report": reference,
                                  "elapsed_ns": REAL_CLOCK() - began, "deadline_ns": DEADLINE}))
    print(json.dumps({"status": report["status"], "tests_run": report["tests_run"],
                      "report": reference, "cargo_executions": 0, "elf_executions": 0}, sort_keys=True))
    return 0 if success and REAL_CLOCK() < DEADLINE else 1

if __name__ == "__main__":
    raise SystemExit(main())
