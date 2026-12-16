"""Source and custody controls; these do not qualify native business dispatch."""
import inspect
import os
from pathlib import Path
import struct
import tempfile
import time
import unittest
from hashlib import sha256
from unittest.mock import patch
from tools import bind_hia_installed_worker_provider as binding
from tools import hia_worker_release_subject as subject


def deadline():
    return time.monotonic() + 10


def elf_config(parts):
    config = bytearray(104)
    config[:8] = b"HIAWEC01"
    for i, raw in enumerate(parts):
        struct.pack_into("<Q", config, 16 + 8*i, len(config))
        config.extend(struct.pack("<Q", len(raw)))
        config.extend(raw)
    struct.pack_into("<Q", config, 8, len(config))
    raw = bytearray(184)
    raw[:16] = b"\x7fELF\x02\x01\x01" + b"\0"*9
    struct.pack_into("<HHIQQQIHHHHHH", raw, 16,
                     2, 62, 1, 0x4000b0, 64, 0, 0, 64, 56, 2, 0, 0, 0)
    raw.extend(config)
    raw.extend(struct.pack("<Q", len(config)))
    struct.pack_into("<IIQQQQQQ", raw, 64,
                     1, 5, 0, 0x400000, 0x400000, len(raw), len(raw), 4096)
    struct.pack_into("<IIQQQQQQ", raw, 120,
                     0x6474e551, 6, 0, 0, 0, 0, 0, 16)
    return bytes(raw), bytes(config)


def capsule(roots):
    encoded = [os.fsencode(root) for root in roots]
    artifact = (b"HIARAC01" + b"0"*64 + struct.pack("<QQ", 2, len(roots))
                + b"{}" + b"".join(struct.pack("<Q", len(x)) + x for x in encoded))
    return struct.pack("<8s6Q", b"HIANCP01", 1, 1, 0, 0, 0, len(artifact)) + b"\0"*48 + artifact


class WorkerReleaseSubjectSourceTests(unittest.TestCase):
    def test_duplicate_and_nonfinite_json_are_closed(self):
        self.assertEqual(subject._json(b'{"n":1,"text":"\xc3\xa9"}'), {"n": 1, "text": "\u00e9"})
        for raw in (b'{"n":1,"n":2}', b'{"n":NaN}', b'{"n":Infinity}',
                    b'{"n":-Infinity}', b'[]', b'{}{}', b'', b'{"x":"\xff"}'):
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                subject._json(raw)
        self.assertEqual(subject.encoded({"z": "\u00e9", "a": {"z": 1, "a": 2}}),
                         b'{"a":{"a":2,"z":1},"z":"\xc3\xa9"}\n')

    def test_relative_and_absolute_paths_reject_aliases(self):
        self.assertEqual(subject._relative("store/abc/image"), "store/abc/image")
        self.assertEqual(subject._absolute("/tmp/owned/image"), "/tmp/owned/image")
        for value in ("", "/", "/x", ".", "..", "x//y", "x/../y", "x/./y", "x\0y"):
            with self.subTest(relative=value), self.assertRaises(ValueError):
                subject._relative(value)
        for value in ("", "/", "x", "/x/", "/x//y", "/x/../y", "/x/./y", "/x\0y"):
            with self.subTest(absolute=value), self.assertRaises(ValueError):
                subject._absolute(value)

    def test_complete_inventory_preserves_modes_directories_and_empty_files(self):
        with tempfile.TemporaryDirectory(prefix="hia-subject-") as temporary:
            root = Path(temporary)
            (root/"d").mkdir(mode=0o700)
            (root/"empty").write_bytes(b"")
            (root/"d"/"data").write_bytes(b"original read-only bytes")
            (root/"empty").chmod(0o400)
            (root/"d"/"data").chmod(0o500)
            with subject.directory(str(root)) as fd:
                actual = subject.inventory(fd, deadline())
            self.assertEqual(actual["directories"], [{"path": "", "mode": 0o700},
                                                      {"path": "d", "mode": 0o700}])
            self.assertEqual(actual["files"], [
                {"path": "d/data", "mode": 0o500, "bytes": 24,
                 "sha256": sha256(b"original read-only bytes").hexdigest()},
                {"path": "empty", "mode": 0o400, "bytes": 0,
                 "sha256": sha256(b"").hexdigest()}])

    def test_inventory_rejects_symlink_special_file_and_writable_member(self):
        with tempfile.TemporaryDirectory(prefix="hia-subject-") as temporary:
            root = Path(temporary)
            (root/"owned").write_bytes(b"ordinary")
            (root/"alias").symlink_to("owned")
            with subject.directory(str(root)) as fd, self.assertRaises(ValueError):
                subject.inventory(fd, deadline())
            (root/"alias").unlink()
            os.mkfifo(root/"pipe", 0o600)
            with subject.directory(str(root)) as fd, self.assertRaises(ValueError):
                subject.inventory(fd, deadline())
            (root/"pipe").unlink()
            (root/"owned").chmod(0o666)
            with subject.directory(str(root)) as fd, self.assertRaises(ValueError):
                subject.inventory(fd, deadline())

    def test_inventory_uses_the_native_worker_capacity_bound(self):
        with tempfile.TemporaryDirectory(prefix="hia-subject-") as temporary:
            root = Path(temporary)
            for i in range(769):
                (root/str(i)).touch(mode=0o400)
            with subject.directory(str(root)) as fd, self.assertRaises(ValueError):
                subject.inventory(fd, deadline())

    def test_descriptor_capture_rejects_same_size_modification(self):
        with tempfile.TemporaryDirectory(prefix="hia-subject-") as temporary:
            root = Path(temporary)
            path = root/"input"
            path.write_bytes(b"original")
            real = os.pread
            changed = False
            def read_then_change(fd, size, offset):
                nonlocal changed
                result = real(fd, size, offset)
                if not changed:
                    changed = True
                    path.write_bytes(b"modified")
                return result
            with subject.directory(str(root)) as root_fd:
                with subject.ordinary(root_fd, "input") as fd:
                    with patch.object(subject.os, "pread", side_effect=read_then_change):
                        with self.assertRaises(ValueError):
                            subject._read(fd, 8, deadline())
            self.assertTrue(changed)

    def test_capsule_roots_preserve_order_and_reject_trailing_or_relative_bytes(self):
        roots = ["/owned/a", "/owned/b"]
        raw = capsule(roots)
        self.assertEqual(subject._capsule_roots(raw), roots)
        self.assertEqual(subject._capsule_roots(capsule([])), [])
        for invalid in (raw+b"x", raw[:-1], capsule(["relative"]),
                        capsule(["/owned/../b"]), capsule(["/owned/a"]*33)):
            with self.subTest(size=len(invalid)), self.assertRaises(ValueError):
                subject._capsule_roots(invalid)

    def test_entry_configuration_binds_complete_rx_extent_and_all_sections(self):
        parts = [bytes([i])*i for i in range(11)]
        raw, config = elf_config(parts)
        self.assertEqual(subject.entry_configuration(raw), (config, parts))
        bad_extent = bytearray(raw)
        struct.pack_into("<Q", bad_extent, 64+32, len(raw)-1)
        hole = bytearray(raw)
        struct.pack_into("<Q", hole, 184+16, 105)
        trailer = bytearray(raw)
        trailer[-8:] = struct.pack("<Q", len(config)-1)
        for invalid in (bytes(bad_extent), bytes(hole), bytes(trailer), raw+b"x"):
            with self.subTest(size=len(invalid)), self.assertRaises(ValueError):
                subject.entry_configuration(invalid)

    def test_original_receipt_requires_complete_fields_and_false_activation(self):
        receipt = {
            "schema": "hepta.hia.native-worker-install.v1",
            "installed": True, "source_attested": True, "production_activated": False,
            "package_sha256": "0"*64,
            "native_helpers_manifest": "/owned/worker.json",
            "native_helpers_sha256": "1"*64,
            "python_executable": "/owned/hia-agent-worker",
            "native_worker_executable_sha256": "2"*64,
            "hia_controller_manifest": "/owned/controller.json",
            "hia_controller_sha256": "3"*64,
        }
        for kind in ("read", "readonly", "native", "evaluate_replay", "evaluate_intake", "evaluate_full"):
            receipt["native_"+kind+"_worker_manifest"] = "/owned/"+kind+".json"
            receipt["native_"+kind+"_worker_sha256"] = "4"*64
        self.assertEqual(subject._receipt(subject.encoded(receipt)), receipt)
        for key, value in (("production_activated", True), ("installed", False),
                           ("source_attested", False), ("package_sha256", "a"*63),
                           ("unexpected", True)):
            bad = {**receipt, key: value}
            with self.subTest(key=key), self.assertRaises(ValueError):
                subject._receipt(subject.encoded(bad))
        bad = dict(receipt)
        del bad["native_evaluate_full_worker_sha256"]
        with self.assertRaises(ValueError):
            subject._receipt(subject.encoded(bad))

    def test_invalid_deadline_and_paired_receipt_stop_before_native_observation(self):
        with patch.object(subject, "_read_only_call", side_effect=AssertionError("native call")):
            for value in (0, -1, 121, True, float("nan"), float("inf")):
                with self.subTest(deadline=value), self.assertRaises(ValueError):
                    subject.prepare("/owned", b"{}", "/package", "/receipt",
                                    install_receipt_sha256="0"*64, deadline_seconds=value)
            with self.assertRaises(ValueError):
                subject.prepare("/owned", b"{}", "/package", "/receipt",
                                install_receipt_sha256="not-a-pin")

    def test_new_publisher_requires_all_explicit_original_inputs(self):
        with tempfile.TemporaryDirectory(prefix="hia-subject-") as temporary:
            root = Path(temporary)
            source = root/"config.json"
            source.write_text('{"hosts":{"x":{}},"hia_worker":{"host":"x"}}')
            with patch.object(subject, "prepare", side_effect=ValueError("original receipt refused")):
                with self.assertRaisesRegex(ValueError, "original receipt refused"):
                    binding.bind_release_subject(
                        root/"installed", source, root/"output.json", root/"subject.json",
                        root/"package", root/"receipt", "0"*64)
            self.assertFalse((root/"output.json").exists())
            self.assertFalse((root/"subject.json").exists())

    def test_selected_native_entry_rejects_other_producer_argv_before_capture(self):
        with patch.object(subject, "directory", side_effect=AssertionError("capture reached")):
            for key in ("selfhost_compiler_manifest", "selfhost_delivery_profile",
                        "selfhost_execution_profile", "hosted_scalar_object_profile",
                        "hosted_scalar_object_owner_profile", "hosted_scalar_object_proof_profile"):
                config = {"hia_worker": {key: "explicit-other-selection"}}
                with self.subTest(key=key), self.assertRaisesRegex(ValueError, "another producer"):
                    subject.prepare("/owned", subject.encoded(config), "/package", "/receipt",
                                    install_receipt_sha256="0"*64)
                config["hia_worker"][key] = None
                with self.subTest(null=key), self.assertRaisesRegex(AssertionError, "capture reached"):
                    subject.prepare("/owned", subject.encoded(config), "/package", "/receipt",
                                    install_receipt_sha256="0"*64)

    def test_original_default_binding_functions_keep_exact_source(self):
        expected = {
            "read_runtime": "2a0ff124af69e4c7b087e89ad6aa48e942d8e47a7be95761f832697684821e19",
            "artifact_roots": "9f953559661d8a6074f0dbdb6b0d389c8393755a20f95b812e392452efd19d22",
            "bind": "6d2f335900f7e7c43e5fce2897f7a11cc658cd8b0e0c425f63dc70fbc4814f62",
        }
        for name, value in expected.items():
            self.assertEqual(sha256(inspect.getsource(getattr(binding, name)).encode()).hexdigest(), value)


if __name__ == "__main__":
    unittest.main()
