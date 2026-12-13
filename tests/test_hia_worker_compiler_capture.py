"""Observe real HIA file capture; no selected compiler is mocked or executed."""
from __future__ import annotations

import ctypes
import fcntl
from hashlib import sha256
import json
import os
from pathlib import Path
import select
import struct
import subprocess
import tempfile
import threading
import time
import unittest

from hepta.hia_compiler_producer import SelfhostProducer
from tests.test_hia_worker_compiler_selection import (
    DELIVERY, EXECUTION, MANIFEST, PIN, SHARED, SHARED_EXECUTION,
    decode, packet, wire,
)
from tools import generate_hia_worker_compiler_capture as capture
from tools import generate_hia_worker_compiler_selection as selection

ROOT = Path(__file__).resolve().parents[1]


def request(source_root, selected, *, parent=None, deadline=None, worker=bytes.fromhex("a5" * 32)):
    source = os.fsencode(source_root)
    body = selected if type(selected) is bytes else wire(selected)
    return (struct.pack("<8s4Q32s", capture.REQUEST_MAGIC,
                        os.getpid() if parent is None else parent,
                        time.monotonic_ns() + 15_000_000_000 if deadline is None else deadline,
                        len(source), len(body), worker)
            + bytes(56) + source + body)


def split_bundle(raw):
    if len(raw) < 24:
        raise AssertionError("truncated capture bundle")
    magic, admitted, framed = struct.unpack_from("<8s2Q", raw)
    if magic != capture.BUNDLE_MAGIC or admitted < 160 or framed < 104 or len(raw) != 24 + admitted + framed:
        raise AssertionError("invalid capture bundle")
    return raw[24:24 + admitted], raw[24 + admitted:]


class WorkerCompilerCaptureSourceTests(unittest.TestCase):
    def test_native_capture_and_packer_match_their_authors(self):
        self.assertEqual((ROOT / capture.SOURCE).read_text(), capture.render())
        self.assertEqual((ROOT / capture.PACKER_SOURCE).read_text(), capture.render_packer())


@unittest.skipUnless(os.environ.get("HIA_TEST_WORKER_COMPILER_CAPTURE"),
                     "requires source-bound native capture and an actual selected compiler")
class WorkerCompilerCaptureNativeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.directory = Path(os.environ["HIA_TEST_WORKER_COMPILER_CAPTURE"]).resolve(strict=True)
        parts = json.loads((cls.directory / "parts.json").read_bytes())
        cls.executable = Path(parts.get("capture_path", cls.directory / "hia-worker-compiler-capture"))
        if sha256(cls.executable.read_bytes()).hexdigest() != parts["capture_sha256"]:
            raise AssertionError("capture executable differs")
        for source in (capture.SOURCE, capture.PACKER_SOURCE, selection.SOURCE):
            if sha256((ROOT / source).read_bytes()).hexdigest() != parts["source_sha256"][source]:
                raise AssertionError("capture source differs: " + source)
        cls.compiler = (cls.directory / "hia-core-json").read_bytes()
        cls.manifest_template = json.loads((cls.directory / "compiler-manifest.json").read_bytes())
        cls.sources = {name: (ROOT / name).read_bytes() for name in selection.SOURCE_FILES}
        cls.worker_pin = bytes.fromhex("a5" * 32)

    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix="capture-", dir=self.directory)
        self.addCleanup(temporary.cleanup)
        self.folder = Path(temporary.name)
        self.source_root = self.folder / "source"
        self.source_root.mkdir(mode=0o700)
        self.source_files = []
        for name, raw in self.sources.items():
            path = self.source_root / name
            path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
            path.write_bytes(raw); path.chmod(0o400)
            self.source_files.append(path)
        self.compiler_path = self.folder / self.manifest_template["executable_path"]
        self.compiler_path.write_bytes(self.compiler); self.compiler_path.chmod(0o500)
        self.manifest_path = self.folder / "compiler-manifest.json"
        self.manifest_path.write_bytes(wire(self.manifest_template)); self.manifest_path.chmod(0o400)
        self.selected = {MANIFEST: str(self.manifest_path), PIN: sha256(self.manifest_path.read_bytes()).hexdigest()}

    def invoke(self, *, selected=None, root=None, data=None, sealed=True, arguments=()):
        if data is None:
            data = request(self.source_root if root is None else root,
                           self.selected if selected is None else selected, worker=self.worker_pin)
        descriptor = os.memfd_create("hia-capture-test-request", 2)
        try:
            at = 0
            while at < len(data):
                at += os.write(descriptor, data[at:])
            os.fchmod(descriptor, 0o400)
            if sealed:
                fcntl.fcntl(descriptor, 1033, 15)
            os.lseek(descriptor, 0, os.SEEK_SET)
            observed = subprocess.run([str(self.executable), *arguments], stdin=descriptor,
                                      stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                      env={"PATH": ""}, timeout=18)
        finally:
            os.close(descriptor)
        self.assertEqual(observed.stderr, b"")
        return observed

    def refusal(self, **kwargs):
        observed = self.invoke(**kwargs)
        self.assertIn(observed.returncode, (65, 74))
        self.assertEqual(observed.stdout, b"")
        return observed

    def test_owned_files_are_captured_and_bind_the_actual_producer(self):
        for delivery, execution in ((None, None), (SHARED, None), (SHARED, SHARED_EXECUTION)):
            with self.subTest(delivery=delivery, execution=execution):
                selected = dict(self.selected)
                if delivery is not None:
                    selected[DELIVERY] = delivery
                if execution is not None:
                    selected[EXECUTION] = execution
                observed = self.invoke(selected=selected)
                self.assertEqual(observed.returncode, 0)
                admitted, framed = split_bundle(observed.stdout)
                self.assertEqual(framed, packet(selected, self.manifest_path.read_bytes(),
                                               self.compiler, self.sources, self.worker_pin))
                value = decode(admitted)
                producer = SelfhostProducer(self.manifest_path, self.selected[PIN],
                                            delivery_profile=delivery, execution_profile=execution)
                self.assertEqual(value["producer_raw"], wire(producer.description()))
                self.assertEqual(value["backend_sha256"], producer.backend_identity(self.worker_pin.hex()))
                self.assertFalse(value["producer"]["whole_worker_self_hosted"])
        self.assertEqual(sorted(path.name for path in self.folder.iterdir()),
                         ["compiler-manifest.json", self.compiler_path.name, "source"])

    def test_utf8_owned_source_path_is_captured(self):
        target = self.folder / "真实源码"
        self.source_root.rename(target)
        observed = self.invoke(root=target)
        self.assertEqual(observed.returncode, 0)
        self.assertEqual(decode(split_bundle(observed.stdout)[0])["manifest_sha256"], self.selected[PIN])

    def test_missing_pair_unknown_field_wrong_hash_and_profiles_refuse(self):
        cases = [{}, {MANIFEST: self.selected[MANIFEST]}, {PIN: self.selected[PIN]},
                 {**self.selected, PIN: "0" * 64}, {**self.selected, PIN: "A" * 64},
                 {**self.selected, DELIVERY: "wrong"}, {**self.selected, EXECUTION: SHARED_EXECUTION},
                 {**self.selected, DELIVERY: SHARED, EXECUTION: "wrong"},
                 {**self.selected, "ignored": None}]
        for selected in cases:
            with self.subTest(selection=selected):
                self.refusal(selected=selected)

    def test_modified_manifest_executable_and_each_source_refuse(self):
        for path in (self.manifest_path, self.compiler_path, *self.source_files):
            with self.subTest(path=path.name):
                original = path.read_bytes(); mode = path.stat().st_mode & 0o777
                path.chmod(0o600); path.write_bytes(original + b" "); path.chmod(mode)
                self.refusal()
                path.chmod(0o600); path.write_bytes(original); path.chmod(mode)

    def test_writable_and_multiply_linked_files_refuse(self):
        for path in (self.manifest_path, self.compiler_path, *self.source_files):
            with self.subTest(path=path.name):
                mode = path.stat().st_mode & 0o777
                path.chmod(mode | 0o020); self.refusal(); path.chmod(mode)
                alias = self.folder / "extra-link"
                os.link(path, alias); self.refusal(); alias.unlink()

    def test_symlinks_at_file_and_parent_components_refuse(self):
        original = self.compiler_path.with_name("original-compiler")
        self.compiler_path.rename(original)
        self.compiler_path.symlink_to(original)
        self.refusal()
        self.compiler_path.unlink(); original.rename(self.compiler_path)
        alias = self.folder / "source-alias"
        alias.symlink_to(self.source_root, target_is_directory=True)
        self.refusal(root=alias)

    def test_absent_empty_oversize_and_nonregular_capture_refuse(self):
        original = self.manifest_path.read_bytes()
        self.manifest_path.unlink(); self.refusal()
        self.manifest_path.write_bytes(b""); self.refusal()
        self.manifest_path.write_bytes(b"x" * 16385); self.refusal()
        self.manifest_path.unlink(); self.manifest_path.mkdir(); self.refusal()
        self.manifest_path.rmdir(); os.mkfifo(self.manifest_path, 0o400); self.refusal()
        self.manifest_path.unlink(); self.manifest_path.write_bytes(original)

    def test_seals_parent_deadline_reserved_lengths_and_paths_are_checked(self):
        self.refusal(sealed=False)
        self.refusal(arguments=("ignored",))
        for parent, deadline in ((os.getpid() + 1, None), (None, 1)):
            self.refusal(data=request(self.source_root, self.selected, parent=parent, deadline=deadline))
        raw = request(self.source_root, self.selected)
        cases = [b"", raw[:-1], raw + b"x", b"wrong!!!" + raw[8:]]
        for at, value in ((24, 0), (24, 4096), (32, 0), (32, 16385), (72, 1)):
            changed = bytearray(raw); struct.pack_into("<Q", changed, at, value); cases.append(bytes(changed))
        for data in cases:
            self.refusal(data=data)
        for root in (b"relative", b"/tmp//source", b"/tmp/../source", b"/tmp/source/", b"/tmp/\x00source", b"/tmp/\xff"):
            self.refusal(root=root)

    def test_fresh_readback_rejects_same_bytes_with_a_replaced_file_identity(self):
        # Observe the real owner's last initial source capture. Replacing the
        # already captured compiler with identical bytes keeps every manifest
        # pin valid; only the subsequent fresh path/metadata check can refuse it.
        replacement = self.folder / "replacement"
        replacement.write_bytes(self.compiler); replacement.chmod(0o500)
        libc = ctypes.CDLL(None, use_errno=True)
        descriptor = libc.inotify_init1(os.O_CLOEXEC | os.O_NONBLOCK)
        self.assertGreaterEqual(descriptor, 0)
        self.addCleanup(os.close, descriptor)
        watch = libc.inotify_add_watch(descriptor, os.fsencode(self.source_files[-1]), 0x20)
        self.assertGreaterEqual(watch, 0)
        changed = []
        errors = []

        def replace_after_capture():
            try:
                if not select.select([descriptor], [], [], 5)[0]:
                    raise AssertionError("the native owner did not open the last source")
                events = os.read(descriptor, 4096)
                if len(events) < 16:
                    raise AssertionError("missing native open observation")
                os.replace(replacement, self.compiler_path)
                changed.append(time.monotonic_ns())
            except BaseException as error:
                errors.append(error)

        thread = threading.Thread(target=replace_after_capture)
        thread.start()
        try:
            self.refusal()
        finally:
            thread.join(timeout=6)
        self.assertFalse(thread.is_alive())
        self.assertEqual(errors, [])
        self.assertEqual(len(changed), 1)
        self.assertEqual(self.compiler_path.read_bytes(), self.compiler)
        self.assertEqual(sha256(self.manifest_path.read_bytes()).hexdigest(), self.selected[PIN])


if __name__ == "__main__":
    unittest.main()
