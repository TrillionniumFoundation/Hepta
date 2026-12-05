"""Finite file/data controls; neutral envelope bytes are never signed or executed."""
from hashlib import sha256
import ast
import importlib.util
import os
from pathlib import Path
import stat
import struct
import tempfile
import unittest
from unittest import mock

SOURCE = Path(__file__).absolute().parents[1] / "tools/inspect_hia_ios_47441_signature_envelope.py"
spec = importlib.util.spec_from_file_location("hia_ios_envelope_under_test", SOURCE)
reader = importlib.util.module_from_spec(spec)
spec.loader.exec_module(reader)
FIXTURE = Path(__file__).absolute().parent / "fixtures/hia_ios_47441_unsigned_image.bin"


def neutral_envelope(original, signature_bytes=128):
    """Independent data fixture, not an Apple signature or a runnable image."""
    header = struct.unpack_from("<8I", original)
    cursor, linkedit = 32, None
    for _ in range(header[4]):
        kind, size = struct.unpack_from("<II", original, cursor)
        if kind == 0x19 and original[cursor + 8:cursor + 24].rstrip(b"\0") == b"__LINKEDIT":
            linkedit = cursor
        cursor += size
    assert cursor == 32 + header[5] and linkedit is not None
    dataoff = (len(original) + 15) & ~15
    image = bytearray(original)
    image.extend(b"\0" * (dataoff - len(image)))
    pattern = b"NEUTRAL-OPAQUE-DATA-NOT-CMS."
    image.extend((pattern * ((signature_bytes + len(pattern) - 1) // len(pattern)))[:signature_bytes])
    assert len(image) == dataoff + signature_bytes
    struct.pack_into("<II", image, 16, header[4] + 1, header[5] + 16)
    struct.pack_into("<4I", image, cursor, 0x1d, 16, dataoff, signature_bytes)
    fileoff = struct.unpack_from("<Q", original, linkedit + 40)[0]
    oldvm = struct.unpack_from("<Q", original, linkedit + 32)[0]
    filesz = len(image) - fileoff
    vmsz = oldvm if filesz <= oldvm else (filesz + 16383) & ~16383
    struct.pack_into("<Q", image, linkedit + 48, filesz)
    struct.pack_into("<Q", image, linkedit + 32, vmsz)
    return bytes(image)


def changed(raw, offset, value=None):
    output = bytearray(raw)
    output[offset] = output[offset] ^ 1 if value is None else value
    return bytes(output)


class FixtureBase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.original = FIXTURE.read_bytes()
        assert len(cls.original) == 170368
        assert sha256(cls.original).hexdigest() == "47be07a1852fed3037999ea3f8630aa20b689d75e5cc1fa5a201fb34501ad88c"
        cls.candidate = neutral_envelope(cls.original)
        cls.candidate_sha = sha256(cls.candidate).hexdigest()

    def check(self, value=None):
        raw = self.candidate if value is None else value
        return reader.inspect_envelope(self.original, raw, sha256(raw).hexdigest())

    def refused(self, raw):
        with self.assertRaises(ValueError):
            self.check(raw)


class EnvelopeControls(FixtureBase):
    def test_actual_original_and_neutral_envelope_have_only_file_authority(self):
        result = self.check()
        self.assertEqual(result["status"], "file-bytes-bound-signature-unverified")
        self.assertEqual(result["whole_original_file_bytes_compared"], 170368)
        self.assertEqual(result["hia_atom"]["bytes"], 40472)
        self.assertEqual(result["hia_atom"]["sha256"],
                         "f49ee0b31e2b798e8a62cd17fde611d7df53246605e7050884d5c0cd7ceb0b38")
        for name in reader.UNPROVED:
            self.assertIs(result[name], False)
        self.assertTrue(result["independent_apple_signature_validation_required"])
        self.assertTrue(result["signature_slot"]["opaque_bytes_only"])
        self.assertEqual(result["images_executed"], 0)
        self.assertEqual(result["codesign_invocations"], 0)

    def test_signature_length_and_segment_rounding_boundaries(self):
        for length in (1, 16, 9856, 9857, 16384, 4 << 20):
            with self.subTest(length=length):
                raw = neutral_envelope(self.original, length)
                result = self.check(raw)
                self.assertEqual(result["signature_slot"]["bytes"], length)
                self.assertFalse(result["code_signature_validated"])

    def test_signature_contents_are_explicitly_not_authentication(self):
        raw = changed(self.candidate, len(self.candidate) - 1)
        result = self.check(raw)
        self.assertNotEqual(result["signature_slot"]["sha256"],
                            self.check()["signature_slot"]["sha256"])
        self.assertFalse(result["code_signature_validated"])
        self.assertFalse(result["signed_ios_application"])

    def test_original_mutation_rejected_even_with_candidate_unchanged(self):
        with self.assertRaisesRegex(ValueError, "exact original"):
            reader.inspect_envelope(changed(self.original, 16384), self.candidate, self.candidate_sha)

    def test_strict_types_and_complete_candidate_pin(self):
        for value in (None, True, 1, "0" * 64, "G" * 64, "a" * 63, "A" * 64):
            with self.subTest(value=value), self.assertRaises(ValueError):
                reader.inspect_envelope(self.original, self.candidate, value)
        with self.assertRaisesRegex(ValueError, "SHA256"):
            reader.inspect_envelope(self.original, self.candidate, "f" * 64)
        for raw in (bytearray(self.candidate), memoryview(self.candidate), None):
            with self.assertRaises(ValueError):
                reader.inspect_envelope(self.original, raw, self.candidate_sha)

    def test_hia_entire_atom_and_thirteen_relocations_remain_bound(self):
        offsets = (0, 1, 148, 312, 476, 624, 2452, 2480, 2508, 2548,
                   38096, 39616, 39920, 40124, 40356, 40471)
        for offset in offsets:
            with self.subTest(offset=offset):
                self.refused(changed(self.candidate, 16384 + offset))

    def test_host_text_data_symbols_and_unchanged_padding_remain_bound(self):
        for offset in (3424, 16383, 56856, 100000, 114688, 131072, 147456, 170367):
            with self.subTest(offset=offset):
                self.refused(changed(self.candidate, offset))

    def test_all_old_load_commands_remain_bound(self):
        cursor = 32
        for _ in range(22):
            kind, size = struct.unpack_from("<II", self.original, cursor)
            # Command kind and its final byte are outside the permitted size fields.
            self.refused(changed(self.candidate, cursor))
            self.refused(changed(self.candidate, cursor + size - 1))
            cursor += size
        self.assertEqual(cursor, 3408)

    def test_machine_flags_uuid_and_stack_permissions_are_unchanged(self):
        for offset in (0, 4, 8, 12, 24, 28, 2888, 2903, 2640 + 56, 2640 + 60):
            with self.subTest(offset=offset):
                self.refused(changed(self.candidate, offset))

    def test_exact_one_added_command_and_header_counts(self):
        for offset in (16, 20, 3408, 3412):
            self.refused(changed(self.candidate, offset))
        raw = bytearray(self.candidate)
        struct.pack_into("<II", raw, 16, 24, 3376 + 32)
        struct.pack_into("<4I", raw, 3424, 0x1d, 16, 170368, 128)
        self.refused(bytes(raw))

    def test_signature_cannot_overlap_original_or_have_trailing_bytes(self):
        for offset, value in ((3416, 170367), (3416, 170384), (3420, 0),
                              (3420, 127), (3420, (4 << 20) + 1)):
            raw = bytearray(self.candidate)
            struct.pack_into("<I", raw, offset, value)
            self.refused(bytes(raw))
        self.refused(self.candidate + b"\0")
        self.refused(self.candidate[:-1])
        self.refused(self.original)

    def test_linkedit_size_is_exact_not_arbitrary_larger_mapping(self):
        for offset, value in ((2640 + 48, 22912), (2640 + 48, 23041),
                              (2640 + 32, 16384), (2640 + 32, 49152)):
            raw = bytearray(self.candidate)
            struct.pack_into("<Q", raw, offset, value)
            self.refused(bytes(raw))

    def test_no_signing_image_execution_or_network_calls_in_reader(self):
        tree = ast.parse(SOURCE.read_bytes())
        imports = {n.names[0].name.split(".")[0] for n in ast.walk(tree) if isinstance(n, ast.Import)}
        self.assertFalse(imports & {"ctypes", "subprocess", "socket", "ssl", "requests"})
        forbidden = {"exec", "eval", "compile", "system", "popen", "execve", "execv", "spawnv", "fork"}
        names = {n.func.id for n in ast.walk(tree) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)}
        attrs = {n.func.attr for n in ast.walk(tree) if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)}
        self.assertFalse((names | attrs) & forbidden)


class PhysicalFileControls(FixtureBase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="hia-ios-envelope-neutral-",
                                                dir=os.path.realpath(tempfile.gettempdir()))
        self.root = Path(self.temp.name)
        self.original_path = self.root / "original.bin"
        self.candidate_path = self.root / "candidate.bin"
        for path, raw in ((self.original_path, self.original), (self.candidate_path, self.candidate)):
            with path.open("xb") as output:
                output.write(raw)
            path.chmod(0o400)

    def tearDown(self):
        self.temp.cleanup()

    def capture(self, path=None, expected=None):
        return reader.capture_file(str(path or self.original_path),
                                   expected or reader.ORIGINAL_SHA256, reader.MAX_CANDIDATE_BYTES,
                                   reader.time.monotonic_ns() + 15_000_000_000)

    def test_actual_file_readback_is_complete_twice_and_descriptors_closed(self):
        report = reader.observe_files(str(self.original_path), str(self.candidate_path), self.candidate_sha)
        self.assertTrue(report["physical_readback"]["both_files_read_completely_twice"])
        self.assertTrue(report["physical_readback"]["all_capture_descriptors_closed"])
        self.assertFalse(report["physical_readback"]["lifetime_or_future_path_authority"])
        interval = report["read_only_interval"]
        self.assertLess(interval["end_ns"], interval["deadline_ns"])
        self.assertEqual(interval["deadline_ns"] - interval["start_ns"], 15_000_000_000)
        self.assertFalse(report["signed_ios_application"])

    def test_symlink_leaf_and_ancestor_rejected(self):
        leaf = self.root / "link.bin"
        leaf.symlink_to(self.original_path)
        with self.assertRaises((ValueError, OSError)):
            self.capture(leaf)
        parent = self.root / "linkdir"
        parent.symlink_to(self.root, target_is_directory=True)
        with self.assertRaises((ValueError, OSError)):
            self.capture(parent / "original.bin")

    def test_hard_link_and_writable_by_others_rejected(self):
        linked = self.root / "hard.bin"
        os.link(self.original_path, linked)
        with self.assertRaises(ValueError):
            self.capture()
        linked.unlink()
        self.original_path.chmod(0o666)
        with self.assertRaises(ValueError):
            self.capture()

    def test_noncanonical_path_and_typed_deadline_rejected(self):
        for path in (str(self.root) + "/./original.bin", str(self.root) + "/../original.bin",
                     str(self.root) + "//original.bin", "original.bin", str(self.root) + "\0"):
            with self.assertRaises(ValueError):
                self.capture(path)
        for deadline in (True, 1.0, None, 0):
            with self.assertRaises(ValueError):
                reader.capture_file(str(self.original_path), reader.ORIGINAL_SHA256,
                                    reader.ORIGINAL_BYTES, deadline)
        with self.assertRaises(ValueError):
            reader.capture_file(str(self.original_path), reader.ORIGINAL_SHA256, True, 1)
        with mock.patch.object(reader.time, "monotonic_ns", return_value=100):
            with self.assertRaisesRegex(ValueError, "expired"):
                reader.capture_file(str(self.original_path), reader.ORIGINAL_SHA256,
                                    reader.ORIGINAL_BYTES, 100)

    def test_content_aba_with_original_mtime_restored_is_rejected(self):
        real_read = os.read
        original_stat = os.stat(self.original_path)
        modified = False
        def read(fd, count):
            nonlocal modified
            data = real_read(fd, count)
            if not modified and os.fstat(fd).st_ino == original_stat.st_ino:
                modified = True
                self.original_path.chmod(0o600)
                with self.original_path.open("r+b") as output:
                    output.write(b"X")
                    output.seek(0)
                    output.write(self.original[:1])
                os.utime(self.original_path, ns=(original_stat.st_atime_ns, original_stat.st_mtime_ns))
                self.original_path.chmod(0o400)
            return data
        with mock.patch.object(reader.os, "read", side_effect=read):
            with self.assertRaisesRegex(ValueError, "changed"):
                self.capture()
        self.assertTrue(modified)
        self.assertEqual(self.original_path.read_bytes(), self.original)
        self.assertEqual(os.stat(self.original_path).st_mtime_ns, original_stat.st_mtime_ns)

    def test_same_bytes_replacement_during_read_is_rejected(self):
        real_read = os.read
        original_inode = os.stat(self.original_path).st_ino
        modified = False
        def read(fd, count):
            nonlocal modified
            data = real_read(fd, count)
            if not modified and os.fstat(fd).st_ino == original_inode:
                modified = True
                self.original_path.rename(self.root / "moved.bin")
                self.original_path.write_bytes(self.original)
                self.original_path.chmod(0o400)
            return data
        with mock.patch.object(reader.os, "read", side_effect=read):
            with self.assertRaisesRegex(ValueError, "changed|captured"):
                self.capture()
        self.assertTrue(modified)

    def test_candidate_mutated_after_binding_cannot_return_success(self):
        real_inspect = reader.inspect_envelope
        def inspect(*args):
            result = real_inspect(*args)
            self.candidate_path.chmod(0o600)
            self.candidate_path.write_bytes(changed(self.candidate, len(self.candidate) - 1))
            self.candidate_path.chmod(0o400)
            return result
        with mock.patch.object(reader, "inspect_envelope", side_effect=inspect):
            with self.assertRaisesRegex(ValueError, "SHA256"):
                reader.observe_files(str(self.original_path), str(self.candidate_path), self.candidate_sha)

    def test_failure_closes_every_owned_descriptor(self):
        opened = []
        real_open = os.open
        def tracked(*args, **kwargs):
            fd = real_open(*args, **kwargs)
            opened.append(fd)
            return fd
        with mock.patch.object(reader.os, "open", side_effect=tracked):
            with self.assertRaisesRegex(ValueError, "SHA256"):
                self.capture(expected="f" * 64)
        self.assertTrue(opened)
        for fd in opened:
            with self.assertRaises(OSError):
                os.fstat(fd)

    def test_cleanup_error_does_not_skip_remaining_owned_descriptor(self):
        first = os.open(self.original_path, os.O_RDONLY)
        second = os.open(self.candidate_path, os.O_RDONLY)
        real_close = os.close
        def close(fd):
            if fd == second:
                raise OSError("neutral injected close failure")
            return real_close(fd)
        try:
            with mock.patch.object(reader.os, "close", side_effect=close):
                with self.assertRaisesRegex(OSError, "neutral injected"):
                    reader._close_all([first, second])
            with self.assertRaises(OSError):
                os.fstat(first)
            self.assertEqual(os.fstat(second).st_size, len(self.candidate))
        finally:
            real_close(second)

    def test_final_observation_endpoint_cannot_cross_deadline(self):
        empty = {"scope": "neutral-isolated-boundary-only"}
        returns = [(self.original, empty), (self.candidate, empty),
                   (self.candidate, empty), (self.original, empty)]
        with mock.patch.object(reader, "capture_file", side_effect=returns), \
             mock.patch.object(reader.time, "monotonic_ns", side_effect=(100, 15_000_000_100)):
            with self.assertRaisesRegex(ValueError, "exceeded"):
                reader.observe_files("/unused-original", "/unused-candidate", self.candidate_sha)


if __name__ == "__main__":
    unittest.main(verbosity=2)
