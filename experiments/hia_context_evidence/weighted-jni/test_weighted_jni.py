"""Static refusal controls on a freshly reproduced archive. No native execution."""
from io import BytesIO
import json
from pathlib import Path
import struct
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from xml.etree import ElementTree
from zipfile import ZipFile

sys.path.insert(0,str(Path(__file__).resolve().parent))
import weighted_jni as w


class WeightedJniControls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.aar = PATH.read_bytes()
        cls.raw = w.packaged(cls.aar)
        cls.elf, _ = w.inspect_mobile(cls.raw)
        cls.text = cls.elf.get_section_by_name(".text")["sh_offset"]

    def test_only_reviewed_class_and_abi(self):
        with ZipFile(BytesIO(self.aar)) as archive:
            self.assertIsNone(archive.testzip())
            manifest = ElementTree.fromstring(archive.read("AndroidManifest.xml"))
            self.assertEqual(manifest.get("package"),"org.hepta.weighted")
            self.assertEqual(manifest.findall("uses-permission"),[])
            with ZipFile(BytesIO(archive.read("classes.jar"))) as jar:
                self.assertEqual(jar.namelist(),[w.CLASS])
                data = jar.read(w.CLASS)
                self.assertIn(b"(JJJJ)J",data)
                self.assertIn(b"hia_weighted_jni",data)
        observed = json.loads((w.HERE/"observed.json").read_bytes())
        self.assertEqual(observed["aar_sha256"],w.digest(self.aar))
        self.assertEqual([r["packed_sha256"] for r in observed["arm64_emulation"]],
                         [observed["jvm"]["packed_sha256"]]*2)
        self.assertFalse(observed["android_execution"])

    def test_omitting_handle_shift_or_truncating_long(self):
        for word in (0xaa0003e0, 0x2a0203e0):
            at = self.text+8
            changed = self.raw[:at]+struct.pack("<I",word)+self.raw[at+4:]
            with self.assertRaisesRegex(ValueError,"register moves"):
                w.inspect_mobile(changed)

    def test_call_padding_and_body(self):
        for offset, error in ((24,"call"),(36,"padding"),(48,"HIA body")):
            at = self.text+offset
            changed = self.raw[:at]+bytes([self.raw[at]^1])+self.raw[at+1:]
            with self.assertRaisesRegex(ValueError,error):
                w.inspect_mobile(changed)

    def test_changed_symbol_and_executable_write(self):
        strings = self.elf.get_section_by_name(".dynstr")
        at = strings["sh_offset"]+strings.data().index(w.JNI.encode("ascii"))
        with self.assertRaisesRegex(ValueError,"JNI name"):
            w.inspect_mobile(self.raw[:at]+b"X"+self.raw[at+1:])
        index = next(i for i,s in enumerate(self.elf.iter_segments())
                     if s["p_type"]=="PT_LOAD" and s["p_flags"]==5)
        at = self.elf["e_phoff"]+index*self.elf["e_phentsize"]+4
        with self.assertRaisesRegex(ValueError,"permissions"):
            w.inspect_mobile(self.raw[:at]+struct.pack("<I",7)+self.raw[at+4:])

    def test_incorrect_archive_refused_before_emulation(self):
        with patch.object(w.uc,"Uc",side_effect=AssertionError("emulation attempted")), \
                self.assertRaisesRegex(ValueError,"AAR identity"):
            w.mapped(self.aar[:-1],[],4096)

    def test_unreviewed_desktop_image_refused(self):
        with TemporaryDirectory() as temp:
            path = Path(temp)
            (path/w.LIB).write_bytes(b"unexpected")
            with patch.object(w,"command",side_effect=AssertionError("JVM launched")), \
                    self.assertRaisesRegex(ValueError,"JVM input"):
                w.java_control(path,[])

    def test_wrong_order_rejected_by_integer_oracle(self):
        with self.assertRaisesRegex(ValueError,"integer"):
            w.check_rows([(7,6,9,2)],[35])


if __name__ == "__main__":
    PATH = Path(sys.argv.pop(1))
    unittest.main()
