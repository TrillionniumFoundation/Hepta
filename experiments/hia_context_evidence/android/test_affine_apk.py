"""Synthetic ZIP layouts with a real, pinned arm64 .so. No APK is generated for delivery."""
from hashlib import sha256
from io import BytesIO
import os
from pathlib import Path
import struct
import tempfile
import unittest
import warnings
import zipfile

import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_affine_apk as gate


class Streaming(BytesIO):
    def seek(self, *args):
        raise OSError("streaming ZIP fixture")


class TestLayout(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.aar = Path(os.environ.get("HIA_AFFINE_AAR", Path(__file__).with_name("hia-affine.aar")))
        with zipfile.ZipFile(cls.aar) as archive:
            cls.so = archive.read("jni/arm64-v8a/libhia_affine.so")
        assert sha256(cls.so).hexdigest() == gate.LIB_SHA256

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name) / "layout-fixture.zip"

    def layout(self, *, so=None, method=0, alignment=16384, extra=None, streaming=False):
        # Header markers only. These fixtures contain no Android program or manifest tree.
        stream = Streaming() if streaming else BytesIO()
        with warnings.catch_warnings(), zipfile.ZipFile(stream, "w") as archive:
            warnings.simplefilter("ignore", UserWarning)
            archive.writestr("AndroidManifest.xml", bytes.fromhex("0300080008000000"), zipfile.ZIP_DEFLATED)
            archive.writestr("classes.dex", b"dex\n035\0", zipfile.ZIP_DEFLATED)
            lib = zipfile.ZipInfo(gate.LIB)
            padding = -(stream.tell() + 30 + len(gate.LIB)) % alignment
            if padding < 4:
                padding += alignment
            lib.extra = struct.pack("<HH", 0xbeef, padding - 4) + bytes(padding - 4)
            archive.writestr(lib, self.so if so is None else so, method)
            if extra:
                archive.writestr(extra, b"fixture", zipfile.ZIP_DEFLATED)
        return bytearray(stream.getvalue())

    def check(self, raw):
        self.path.write_bytes(raw)
        return gate.check(self.path)

    def test_stored_and_streaming_descriptors(self):
        for streaming in (False, True):
            with self.subTest(streaming=streaming):
                raw = self.layout(streaming=streaming)
                report = self.check(raw)
                self.assertEqual(report["library_offset"], 16384)
                self.assertEqual(report["apk_sha256"], sha256(raw).hexdigest())
                self.assertTrue(report["zip_layout_checked"])
                for field in ("android_execution", "signature_checked", "manifest_semantics_checked",
                              "dex_semantics_checked"):
                    self.assertFalse(report[field])

    def test_wrong_payload_with_valid_crc(self):
        with self.assertRaisesRegex(ValueError, "different HIA"):
            self.check(self.layout(so=self.so[:-1] + bytes([self.so[-1] ^ 1])))

    def test_library_storage_and_data_alignment(self):
        with self.assertRaisesRegex(ValueError, "must be stored"):
            self.check(self.layout(method=zipfile.ZIP_DEFLATED))
        with self.assertRaisesRegex(ValueError, "16384-byte"):
            self.check(self.layout(alignment=4096))

    def test_duplicate_names_and_unexpected_abi(self):
        for name, reason in ((gate.LIB, "duplicate"), ("classes.dex", "duplicate"),
                             ("lib/x86_64/libhia_affine.so", "unexpected native"),
                             ("lib/arm64-v8a/other.so", "unexpected native"),
                             ("assets/../classes.dex", "noncanonical")):
            with self.subTest(name=name), self.assertRaisesRegex(ValueError, reason):
                self.check(self.layout(extra=name))

    def test_wrong_directory_and_local_metadata(self):
        for mode, reason in (("offset", "header"), ("local name", "filename"),
                             ("overlap", "overlap"), ("crc", "CRC"), ("size", "sizes"),
                             ("flags", "flags"), ("end", "directory bounds")):
            raw = self.layout()
            with zipfile.ZipFile(BytesIO(raw)) as archive:
                local = archive.getinfo(gate.LIB).header_offset
            central = raw.rindex(b"PK\x01\x02")
            if mode == "offset":
                struct.pack_into("<I", raw, central + 42, local + 1)
            elif mode == "local name":
                raw[local + 30] ^= 1
            elif mode == "overlap":
                struct.pack_into("<H", raw, local + 28, 65535)
            elif mode == "crc":
                raw[16384] ^= 1
            elif mode == "size":
                raw[local + 22] ^= 1
            elif mode == "flags":
                raw[central + 8] ^= 1
            else:
                raw.extend(b"trailing")
            with self.subTest(mode=mode), self.assertRaisesRegex(ValueError, reason):
                self.check(raw)

    def test_bad_streaming_descriptor(self):
        raw = self.layout(streaming=True)
        raw[raw.rindex(b"PK\x07\x08") + 4] ^= 1
        with self.assertRaisesRegex(ValueError, "data descriptor"):
            self.check(raw)

    def test_aar_is_not_an_apk(self):
        with self.assertRaisesRegex(ValueError, "missing"):
            gate.check(self.aar)


if __name__ == "__main__":
    unittest.main()
