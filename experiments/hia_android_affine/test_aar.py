"""Optional integration controls. Run from the repository root with unittest."""
from io import BytesIO
import os
from pathlib import Path
import struct
import tempfile
import unittest
from unittest.mock import patch
from xml.etree import ElementTree
import zipfile

from experiments.hia_android_affine import aar
from hepta.hia_android_arm64_scalar import emit_android_arm64_scalar_object


class AarControls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.root = Path(temp.name).resolve()
        cls.output = cls.root / "hia-affine.aar"
        cls.lld = os.environ.get("PORTABLE_SCALAR_LLD", "lld")
        cls.report = aar.qualify(cls.output, cls.lld)
        cls.payload = cls.output.read_bytes()
        with zipfile.ZipFile(cls.output) as package:
            cls.library = package.read(aar.SO_PATH)
        cls.elf = aar.ELFFile(BytesIO(cls.library))
        cls.text_offset = cls.elf.get_section_by_name(".text")["sh_offset"]
        checked = aar.assemble_program(aar.SOURCE.read_bytes())
        cls.body = emit_android_arm64_scalar_object(checked).text_bytes

    def test_archive_and_reviewed_boundary(self):
        with zipfile.ZipFile(self.output) as package:
            self.assertEqual(sorted(package.namelist()),
                             ["AndroidManifest.xml", "classes.jar", aar.SO_PATH, "proguard.txt"])
            manifest = ElementTree.fromstring(package.read("AndroidManifest.xml"))
            self.assertEqual(manifest.get("package"), "org.hepta.scalar")
            self.assertEqual(manifest.findall("uses-permission"), [])
            jar = package.read("classes.jar")
            with zipfile.ZipFile(BytesIO(jar)) as classes:
                self.assertEqual(classes.namelist(), [aar.CLASS])
                self.assertEqual(classes.read(aar.CLASS)[:8], bytes.fromhex("cafebabe00000034"))
        self.assertEqual(self.report["jar_sha256"], aar.digest(jar))
        self.assertEqual(self.report["android_elf_sha256"], aar.digest(self.library))
        self.assertEqual(self.report["android_body_sha256"], aar.digest(self.body))
        self.assertEqual(self.report["aar"]["sha256"], aar.digest(self.payload))
        self.assertEqual(self.report["checks"]["cases"], 41)
        self.assertEqual(self.report["checks"]["smoke_cases"], 4)
        self.assertTrue(self.report["checks"]["jvm_linux_x86_64"])
        self.assertFalse(self.report["android_app_built"])
        self.assertFalse(self.report["android_execution"])
        self.assertFalse(self.report["lan_transport"])

    def test_reproducible_and_no_overwrite(self):
        other = self.root / "again.aar"
        self.assertEqual(aar.qualify(other, self.lld), self.report)
        self.assertEqual(other.read_bytes(), self.payload)
        with self.assertRaisesRegex(ValueError, "new .aar"):
            aar.qualify(self.output, self.lld)
        self.assertEqual(self.output.read_bytes(), self.payload)

    def test_different_source_refused(self):
        changed = self.root / "other.hepta"
        changed.write_bytes(aar.SOURCE.read_bytes().replace(b"const 1", b"const 2"))
        target = self.root / "wrong.aar"
        with patch.object(aar, "SOURCE", changed), self.assertRaisesRegex(ValueError, "fixed portable"):
            aar.qualify(target, self.lld)
        self.assertFalse(target.exists())

    def test_bridge_call_and_body_tamper(self):
        for offset in (8, 20, len(aar.ARM)):
            with self.subTest(offset=offset):
                changed = bytearray(self.library)
                changed[self.text_offset + offset] ^= 1
                with self.assertRaisesRegex(ValueError, "linked JNI"):
                    aar.inspect_mobile(bytes(changed), self.body)

    def test_dynamic_symbol_and_page_tamper(self):
        table = self.elf.get_section_by_name(".dynstr")
        altered = bytearray(self.library)
        altered[table["sh_offset"] + table.data().index(aar.JNI.encode())] ^= 1
        with self.assertRaisesRegex(ValueError, "JNI export"):
            aar.inspect_mobile(bytes(altered), self.body)
        index = next(i for i, p in enumerate(self.elf.iter_segments()) if p["p_type"] == "PT_LOAD")
        altered = bytearray(self.library)
        at = self.elf["e_phoff"] + index * self.elf["e_phentsize"]
        struct.pack_into("<Q", altered, at + 48, 4096)
        with self.assertRaisesRegex(ValueError, "pages"):
            aar.inspect_mobile(bytes(altered), self.body)

    def test_jvm_mismatch_stops_publication(self):
        output = self.root / "bad-vectors.aar"
        original_run = aar.run

        def wrong_result(work, *command):
            if command[:2] == ("java", "-Xcheck:jni"):
                return b"0\n" * 41
            return original_run(work, *command)

        with patch.object(aar, "run", wrong_result), self.assertRaisesRegex(ValueError, "reference"):
            aar.qualify(output, self.lld)
        self.assertFalse(output.exists())


if __name__ == "__main__":
    unittest.main()
