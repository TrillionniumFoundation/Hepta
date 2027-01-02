"""Actual native retained-read capsule authentication component controls.

Protocol input records below exercise the authentication ABI. No role payload
is executed, no Worker installation is produced and no lifecycle is qualified.
"""
from __future__ import annotations
import ctypes
from hashlib import sha256
from pathlib import Path
import struct
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from hepta.hia_agent_assembly import render_assembly
from hepta.hia_json_preflight_native import NativeHiaJsonImage
from tools import generate_hia_read_capsule as author
from tools import build_hia_read_capsule_launcher as builder

ROOT = Path(__file__).resolve().parents[1]


def manifest():
    at = author.DOSSIER_OFFSET
    catalog, actual, selected = b"{}", b"{}", b"{}"
    raw = bytearray(at + author.DOSSIER_HEADER + len(catalog + actual + selected))
    struct.pack_into("<5Q", raw, 0, int.from_bytes(author.MANIFEST_MAGIC, "little"),
                     1, len(author.ROLES), len(raw) - at, 0)
    for index in range(len(author.ROLES)):
        struct.pack_into("<2Q", raw, author.HEADER_BYTES + index * author.ROW_BYTES, index + 1, 64)
    struct.pack_into("<7Q", raw, at, int.from_bytes(author.DOSSIER_MAGIC, "little"),
                     0, 0, len(catalog), len(actual), len(selected), 0)
    raw[at + author.DOSSIER_HEADER:] = catalog + actual + selected
    return bytes(raw)


class CapsuleSourceControls(unittest.TestCase):
    def test_current_source_author_matches_the_checked_native_body(self):
        self.assertEqual((ROOT / author.SOURCE).read_text(),
                         render_assembly(author.document(author.source_program(), "worker_read_capsule")))
        self.assertEqual(len(author.ROLES), 19)
        self.assertEqual(len(set(author.ROLES)), len(author.ROLES))

    def test_failed_cold_admission_creates_no_output_or_native_call(self):
        with tempfile.TemporaryDirectory(prefix="hia-read-capsule-cold-refusal-") as temp:
            root = Path(temp)
            compiler, cold, output = root / "compiler.bin", root / "cold.json", root / "output"
            compiler.write_bytes(b"unqualified")
            cold.write_text('{"status":"FAIL"}')
            with patch.object(builder, "compile_stage", side_effect=AssertionError("must not compile")):
                with self.assertRaisesRegex(ValueError, "completed matching native cold"):
                    builder.build(output, compiler, cold)
            self.assertFalse(output.exists())


class CapsuleNativeControls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from tools.qualify_hia_selfhost import build_seed, compile_stage
        cls.temp = tempfile.TemporaryDirectory(prefix="hia-read-capsule-native-")
        cls.root = Path(cls.temp.name)
        seed, _ = build_seed(cls.root)
        source = (ROOT / "examples/hia_bootstrap/selfhost.hepta").read_bytes()
        first, _ = compile_stage(cls.root, "B1", seed, source, image_format="seed-shared")
        second, _ = compile_stage(cls.root, "B2", first, source)
        if first.read_bytes() != second.read_bytes():
            raise AssertionError("native compiler generations differ")
        image, cls.receipt = compile_stage(cls.root, "capsule", second, (ROOT / author.SOURCE).read_bytes())
        raw = image.read_bytes()
        cls.image = NativeHiaJsonImage(raw, sha256(raw).hexdigest())
        cls.authority = raw
        packer, cls.packer_receipt = compile_stage(cls.root, "capsule-packer", second, (ROOT / builder.PACKER).read_bytes())
        packer_raw = packer.read_bytes()
        cls.packer = NativeHiaJsonImage(packer_raw, sha256(packer_raw).hexdigest())
        packed, cls.packing_receipt = compile_stage(
            cls.root, "capsule-launcher", packer, builder.MAGIC + raw, output_extension=".elf")
        cls.executable = packed.read_bytes()
        builder.verify_native_launcher(cls.executable, raw)
        cls.launcher = cls.root / "hia-agent-read-launcher"
        builder.write_new(cls.launcher, cls.executable, 0o500)

    @classmethod
    def tearDownClass(cls):
        del cls.image
        del cls.packer
        cls.temp.cleanup()

    def test_actual_native_launcher_rejects_missing_capabilities_without_side_effects(self):
        with tempfile.TemporaryDirectory(prefix="hia-read-launcher-empty-") as temp:
            process = subprocess.run([str(self.launcher)], input=b"", stdout=subprocess.PIPE,
                                     stderr=subprocess.PIPE, cwd=temp, env={"PATH": ""}, timeout=5)
            self.assertGreater(process.returncode, 0)
            self.assertLess(process.returncode, 126)
            self.assertEqual(process.stdout, b"")
            self.assertLessEqual(len(process.stderr), 4096)
            self.assertEqual(list(Path(temp).iterdir()), [])
        self.assertEqual(self.packing_receipt["forbidden_compiler_modules_loaded"], [])

    def test_native_packer_refusals_preserve_input_and_output_canaries(self):
        for raw, capacity, expected in ((b"", 32, 0xffffffff),
                                        (b"notmagic" + self.authority, len(self.executable), 0xffffffff),
                                        (builder.MAGIC + self.authority, len(self.executable) - 1, 0xfffffffe)):
            source = ctypes.create_string_buffer(raw, max(1, len(raw)))
            output = ctypes.create_string_buffer(b"\xa5" * (capacity + 8), capacity + 8)
            status = self.packer._entry(source, len(raw), output, capacity, None, 0)
            self.assertEqual(status, expected)
            self.assertEqual(source.raw, raw or b"\0")
            self.assertEqual(output.raw, b"\xa5" * (capacity + 8))

    def test_launcher_binding_rejects_changed_envelope_platform_or_authority(self):
        for offset in (0, 96, builder.HEADER_SIZE, builder.HEADER_SIZE + builder.PLATFORM_SIZE):
            changed = bytearray(self.executable);changed[offset] ^= 1
            with self.subTest(offset=offset):
                with self.assertRaisesRegex(ValueError, "fixed transport or compiled authority"):
                    builder.verify_native_launcher(bytes(changed), self.authority)
        with self.assertRaisesRegex(ValueError, "fixed transport or compiled authority"):
            builder.verify_native_launcher(self.executable + b"x", self.authority)

    def call(self, raw, operation, role, expected=None, *, capacity=88, workspace=1088, extent=None):
        output = bytearray(b"\xa5" * (capacity + 8))
        if capacity == 88:
            output[32:64] = sha256(raw).digest() if expected is None else expected
            struct.pack_into("<3Q", output, 64, operation, role, len(raw) if extent is None else extent)
        before = bytes(output)
        source = ctypes.create_string_buffer(raw, max(1, len(raw)))
        result = ctypes.create_string_buffer(before, len(before))
        work = ctypes.create_string_buffer(b"\x5a" * (workspace + 8), workspace + 8)
        code = self.image._entry(source, len(raw), result, capacity, work, workspace)
        self.assertEqual(source.raw, raw or b"\0")
        self.assertEqual(result.raw[capacity:], before[capacity:])
        if capacity == 88:
            self.assertEqual(result.raw[32:88], before[32:88])
        self.assertEqual(work.raw[workspace:], b"\x5a" * 8)
        return code, result.raw[:capacity]

    def test_native_manifest_authentication_computes_complete_sha256(self):
        raw = manifest()
        code, out = self.call(raw, 1, 0)
        self.assertEqual(code, 1)
        self.assertEqual(out[:32], sha256(raw).digest())
        self.assertEqual(self.receipt["forbidden_compiler_modules_loaded"], [])

    def test_changed_manifest_digest_or_any_role_position_is_rejected(self):
        raw = manifest()
        bad = bytearray(sha256(raw).digest());bad[7] ^= 1
        self.assertEqual(self.call(raw, 1, 0, bytes(bad))[0], 0)
        for index in range(len(author.ROLES)):
            changed = bytearray(raw)
            struct.pack_into("<Q", changed, author.HEADER_BYTES + index * author.ROW_BYTES, 0)
            with self.subTest(role=index):
                self.assertEqual(self.call(bytes(changed), 1, 0)[0], 0)
        for offset, value in ((8, 2), (16, len(author.ROLES) - 1), (24, 1), (32, 1),
                              (author.DOSSIER_OFFSET + 16, 2),
                              (author.DOSSIER_OFFSET + 24, len(raw)),
                              (author.DOSSIER_OFFSET + 48, 1)):
            changed = bytearray(raw);struct.pack_into("<Q", changed, offset, value)
            with self.subTest(offset=offset):
                self.assertEqual(self.call(bytes(changed), 1, 0)[0], 0)

    def test_native_role_authentication_requires_bound_id_digest_and_x86_64_envelope(self):
        raw = bytearray(64);raw[:6] = b"\x7fELF\x02\x01";raw[18] = 62
        for role in (1, len(author.ROLES)):
            code, out = self.call(bytes(raw), 2, role)
            self.assertEqual((code, out[:32]), (1, sha256(raw).digest()))
        for role in (0, len(author.ROLES) + 1, (1 << 64) - 1):
            self.assertEqual(self.call(bytes(raw), 2, role)[0], 0)
        for offset, value in ((0, 0), (4, 1), (5, 2), (18, 183), (19, 1)):
            changed = bytearray(raw);changed[offset] = value
            with self.subTest(offset=offset):
                self.assertEqual(self.call(bytes(changed), 2, 1)[0], 0)
        self.assertEqual(self.call(bytes(raw), 2, 1, b"\0" * 32)[0], 0)

    def test_native_bounds_and_operation_refusals_preserve_canaries(self):
        raw = manifest()
        for operation, role in ((0, 0), (3, 0), (1, 1)):
            self.assertEqual(self.call(raw, operation, role)[0], 0)
        for options in ({"capacity": 87}, {"capacity": 89}, {"workspace": 1087},
                        {"extent": len(raw) - 1}, {"extent": author.MAX_ROLE_BYTES + 1}):
            with self.subTest(options=options):
                self.assertEqual(self.call(raw, 1, 0, **options)[0], 0)
        for value in (b"", b"x", raw[:-1]):
            self.assertEqual(self.call(value, 1, 0)[0], 0)


if __name__ == "__main__":
    unittest.main()
