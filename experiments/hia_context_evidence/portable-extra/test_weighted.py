"""Refusal and binding tests. Changed ELF copies never reach Unicorn."""
from pathlib import Path
import json
import struct
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_weighted as w


class WeightedTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.obj, cls.code, cls.rows = w.subject()
        cls.raw = w.link(cls.obj)
        cls.elf = w.inspect(cls.raw)

    def test_pins_and_vector_identity(self):
        self.assertEqual(w.link(self.obj), self.raw)
        self.assertEqual(self.elf.get_section_by_name(".text").data(), self.code)
        rows = b"".join(struct.pack("<5Q",x,g,b,c,(x*g+b-c) & w.MASK) for x,g,b,c in self.rows)
        self.assertEqual(w.digest(rows), w.ROWS)
        receipt = json.loads((w.HERE/"mapped.json").read_bytes())
        self.assertEqual(receipt["shared_sha256"], w.digest(self.raw))
        self.assertEqual(receipt["matched_total"], 8278)
        for key in ("jni","ndk_used","bionic_loader_checked","native_execution","android_app_delivery"):
            self.assertFalse(receipt[key])

    def test_changed_object_or_receipt(self):
        with patch.object(w, "SIX", "0"*64), self.assertRaisesRegex(ValueError, "retained"):
            w.subject()
        with patch.object(w.subprocess, "run", side_effect=AssertionError("link attempted")), \
                self.assertRaisesRegex(ValueError, "reviewed"):
            w.link(self.obj[:-1])

    def reject(self, offset, new, reason):
        changed = self.raw[:offset]+new+self.raw[offset+len(new):]
        with patch.object(w.uc, "Uc", side_effect=AssertionError("emulator reached")), \
                self.assertRaisesRegex(ValueError, reason):
            w.replay(changed, self.rows, 4096)

    def test_wrong_architecture_or_instruction(self):
        self.reject(18, struct.pack("<H",62), "AArch64")
        self.reject(self.elf.get_section_by_name(".text")["sh_offset"], b"\0", "linked code")

    def test_noncongruent_or_writable_code(self):
        for i, seg in enumerate(self.elf.iter_segments()):
            if seg["p_type"] == "PT_LOAD" and seg["p_flags"] == 5:
                row = self.elf["e_phoff"] + i * self.elf["e_phentsize"]
                self.reject(row+48, struct.pack("<Q",4096), "page")
                self.reject(row+16, struct.pack("<Q",seg["p_vaddr"]+4), "page")
                self.reject(row+4, struct.pack("<I",7), "permissions")
                return
        self.fail("missing executable segment")

    def test_wrong_export_or_soname(self):
        table = self.elf.get_section_by_name(".dynstr")
        self.reject(table["sh_offset"]+table.data().index(b"weighted\0"), b"X", "named export")
        self.reject(table["sh_offset"]+table.data().index(b"libhia"), b"X", "SONAME")

    def test_initialization_or_import(self):
        at = self.elf.get_section_by_name(".dynamic")["sh_offset"] + 16
        for tag in (1,12,25):
            self.reject(at, struct.pack("<Q",tag), "dependency")


if __name__ == "__main__":
    unittest.main()
