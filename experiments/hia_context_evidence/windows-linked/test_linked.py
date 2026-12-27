"""Structural controls for the two-section DLL. No altered file is mapped."""
import json
from pathlib import Path
import struct
import sys
import unittest
from tempfile import TemporaryDirectory
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check as pe


class LinkedControls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        (cls.raw, cls.mapped, cls.entry, cls.lines), cls.rows, cls.record = pe.build()

    def changed(self, at, value, reason):
        image = bytearray(self.raw)
        image[at:at+len(value)] = value
        with self.assertRaisesRegex(ValueError, reason):
            pe.inspect_pe(bytes(image))

    def test_record_and_exact_mapping(self):
        self.assertEqual(json.loads(json.dumps(self.record)),
                         json.loads((pe.HERE / "linked.json").read_bytes()))
        self.assertEqual(len(self.rows), 4139)
        self.assertEqual(self.mapped[self.entry:self.entry+23], self.raw[512:535])
        self.assertEqual(self.mapped[8192:8264], self.raw[1024:1096])
        self.assertEqual(self.mapped[535:4096], bytes(4096-535))

    def test_source_and_receipt_refused_before_linking(self):
        with TemporaryDirectory() as d:
            root = Path(d)
            for item in ("weighted.hepta", "six.json"):
                (root / item).write_bytes((pe.INPUT / item).read_bytes())
            with patch.object(pe, "INPUT", root):
                (root / "weighted.hepta").write_bytes(b"other source")
                with self.assertRaisesRegex(ValueError, "source"):
                    pe.read_subject()
                (root / "six.json").write_bytes(b"{}")
                with self.assertRaisesRegex(ValueError, "record"):
                    pe.read_subject()
        with self.assertRaisesRegex(ValueError, "COFF"):
            pe.link(b"unreviewed")

    def test_bad_headers_or_size(self):
        self.changed(0x7c, b"\x4c\x01", "AMD64")
        self.changed(0xa0, struct.pack("<I", 0x1000), "entry point")
        self.changed(0xd6, b"\x00\x00", "characteristics")
        for image in (self.raw[:-1], self.raw+b"suffix"):
            with self.assertRaisesRegex(ValueError, "length"):
                pe.inspect_pe(image)

    def test_imports_tls_relocation_or_certificate(self):
        for index in (1,4,5,9,12,13):
            with self.subTest(directory=index):
                self.changed(0x100+index*8, struct.pack("<II", 8192, 8), "directory")

    def test_writable_executable_or_overlapping_section(self):
        self.changed(0x1a4, struct.pack("<I", 0xe0000020), "permissions")
        self.changed(0x1cc, struct.pack("<I", 0x60000040), "permissions")
        self.changed(0x1b4, struct.pack("<I", 4096), "section extent")
        self.changed(0x1bc, struct.pack("<I", 512), "section extent")

    def test_text_and_padding_must_match(self):
        self.changed(0x200, b"\0", "text mismatch")
        self.changed(0x217, b"\0", "padding")
        self.changed(0x448, b"\x01", "padding")
        self.changed(0x70, b"\0", "other PE bytes")

    def test_wrong_export_ordinal_or_forwarder(self):
        self.changed(0x414, struct.pack("<I", 2), "inventory")
        self.changed(0x428, b"X", "DLL name")
        self.changed(0x43f, b"X", "export name")
        self.changed(0x43d, b"\x01", "ordinal")
        for bad in (4097, 0x203f):
            self.changed(0x435, struct.pack("<I", bad), "beginning of .text")

    def test_abi_operand_swap(self):
        lines = self.lines.copy()
        lines[3] = (10, "add r10,r9")
        lines[5] = (16, "sub r11,r8")
        with self.assertRaisesRegex(ValueError, "ABI mismatch"):
            pe.formula(lines)


if __name__ == "__main__":
    unittest.main()
