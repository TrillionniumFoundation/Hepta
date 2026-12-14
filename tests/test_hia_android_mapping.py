"""Observer controls, not phone execution or HIA backend qualification."""
from __future__ import annotations

import ctypes
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

from tools.hia_android_mapping import validate_rx_records


class AndroidMappingRecordTests(unittest.TestCase):
    def setUp(self):
        self.linked = [{"address": 0x410120, "length": 0x40, "file_offset": 0x10120}]
        self.middle = "text 0 before c0035fd6\ncase original unchanged\ntext 0 after c0035fd6\n"
        self.before = "map 0 before 0000000000410120 0000000000000040 0000000000410000 0000000000420000 0000000000010000 r-xp\n"
        self.after = self.before.replace(" before ", " after ")
        self.output = self.before + self.middle + self.after

    def test_exact_ranges_return_original_abi_records_and_finite_scope(self):
        middle, result = validate_rx_records(self.output, self.linked)
        self.assertEqual(middle, self.middle)
        self.assertTrue(result["loaded_mapping_permissions_observed"])
        self.assertEqual(result["mapping_observation_count"], 2)
        self.assertFalse(result["mapping_permissions_continuously_proved"])
        self.assertEqual(result["mapping_records"][0]["address"], 0x410120)

    def test_missing_duplicate_reordered_and_noncanonical_records_refused(self):
        for output in (self.middle + self.after, self.before + self.middle,
                       self.output + self.after, self.before + self.before + self.middle + self.after,
                       self.after + self.middle + self.before, self.output.rstrip("\n"),
                       self.output.replace("map 0 ", "map 00 "),
                       self.output.replace("map 0 ", "map 1 "),
                       self.output.replace(" 0000000000410120 ", " 410120 "),
                       self.output.replace(" 0000000000410120 ", " 000000000041012A "),
                       self.output.replace(" r-xp", "  r-xp")):
            with self.subTest(output=output), self.assertRaises(ValueError):
                validate_rx_records(output, self.linked)

    def test_writable_shared_unreadable_or_unexecutable_mapping_refused(self):
        for permissions in ("rwxp", "rw-p", "r-xs", "--xp", "---p", "r--p"):
            with self.subTest(permissions=permissions), self.assertRaises(ValueError):
                validate_rx_records(self.output.replace("r-xp", permissions), self.linked)

    def test_function_range_and_file_offset_must_match_actual_linked_elf(self):
        replacements = (("0000000000410120", "0000000000410130"),
                        ("0000000000000040", "0000000000000030"),
                        ("0000000000410000", "0000000000410140"),
                        ("0000000000420000", "0000000000410140"),
                        ("0000000000010000", "0000000000010001"))
        for old, new in replacements:
            with self.subTest(old=old), self.assertRaises(ValueError):
                validate_rx_records(self.output.replace(old, new), self.linked)
        changed_after = self.after.replace("0000000000420000", "0000000000430000")
        with self.assertRaises(ValueError):
            validate_rx_records(self.before + self.middle + changed_after, self.linked)

    def test_linked_identity_is_exact_integer_finite_input(self):
        for linked in ([], self.linked * 12, ({"address": 0},),
                       [{**self.linked[0], "extra": 0}], None):
            with self.subTest(linked=linked), self.assertRaises(ValueError):
                validate_rx_records(self.output, linked)
        for key, value in (("address", True), ("length", 0), ("length", 65537),
                           ("address", 2**64 - 32), ("file_offset", -1), ("file_offset", 2**64)):
            with self.subTest(key=key, value=value), self.assertRaises(ValueError):
                validate_rx_records(self.output, [{**self.linked[0], key: value}])


class AndroidMapsCParserTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        compiler = shutil.which("cc")
        if compiler is None:
            raise unittest.SkipTest("host C compiler unavailable; no parser qualification")
        cls.temporary = tempfile.TemporaryDirectory(prefix="hia-own-maps-controls-")
        cls.addClassCleanup(cls.temporary.cleanup)
        root = Path(cls.temporary.name)
        header = Path(__file__).resolve().parents[1] / "tools/android_arm64_scalar_maps.h"
        (root / "maps.h").write_bytes(header.read_bytes())
        (root / "test.c").write_text(
            '#include <stdint.h>\n#include <stddef.h>\n#include "maps.h"\n'
            'int select_maps(const char *data, size_t bytes, uint64_t address, uint64_t length, uint64_t *out) {\n'
            ' struct hia_map_target target = {address, length};\n'
            ' struct hia_map_row row;\n'
            ' int result = hia_maps_select(data, bytes, &target, 1, &row);\n'
            ' if (result) { out[0] = row.start; out[1] = row.end; out[2] = row.offset; }\n'
            ' return result;\n}\n')
        subprocess.run([compiler, "-std=c11", "-O2", "-Wall", "-Wextra", "-Werror",
                        "-fPIC", "-shared", str(root / "test.c"), "-o", str(root / "maps.so")],
                       check=True, capture_output=True, timeout=20)
        cls.library = ctypes.CDLL(str(root / "maps.so"))
        cls.select = cls.library.select_maps
        cls.select.argtypes = [ctypes.c_char_p, ctypes.c_size_t, ctypes.c_uint64,
                              ctypes.c_uint64, ctypes.POINTER(ctypes.c_uint64)]
        cls.select.restype = ctypes.c_int

    def selected(self, data, address=0x410120, length=0x40):
        output = (ctypes.c_uint64 * 3)()
        result = self.select(data, len(data), address, length, output)
        return result, tuple(output)

    def test_actual_c_parser_selects_whole_private_rx_and_file_offset(self):
        data = (b"00400000-00410000 r--p 00000000 103:05 123 /own observer\n"
                b"00410000-00420000 r-xp 00010000 103:05 123 /own observer\n"
                b"00420000-00430000 rw-p 00020000 103:05 123 /own observer\n"
                b"ffff0000-ffff1000 rw-p 00000000 00:00 0 [stack]\n")
        self.assertEqual(self.selected(data), (1, (0x410000, 0x420000, 0x10000)))
        self.assertEqual(self.selected(data, 0x41ffc0, 0x40)[0], 1)

    def test_actual_c_parser_rejects_unsafe_missing_partial_and_overflow_ranges(self):
        line = b"00410000-00420000 r-xp 00010000 103:05 123 /own observer\n"
        invalid = [b"", line[:-1], line + b"unfinished", line.replace(b"r-xp", b"rwxp"),
                   line.replace(b"r-xp", b"r-xs"), line.replace(b"r-xp", b"--xp"),
                   line.replace(b"r-xp", b"r--p"), line.replace(b"00420000", b"00410140"),
                   line.replace(b"00410000", b"00410140"), line + line,
                   line.replace(b"00410000", b"10000000000000000"),
                   line.replace(b"00010000", b"ffffffffffffffff"),
                   line.replace(b"123 /", b"123x /"), line.replace(b"103:05", b"103x05"),
                   line.replace(b"own", b"o\x00n"), line.replace(b"123 /", b"18446744073709551616 /"),
                   line + b"00400000-00401000 r--p 00000000 00:00 0\n"]
        for data in invalid:
            with self.subTest(data=data):
                self.assertEqual(self.selected(data)[0], 0)
        for address, length in ((0x400000, 4), (0x410120, 0), (0x410120, 65537),
                                (2**64 - 2, 4), (0x41fff0, 0x40)):
            with self.subTest(address=address, length=length):
                self.assertEqual(self.selected(line, address, length)[0], 0)

    def test_actual_c_parser_refuses_truncated_snapshot_at_every_non_line_boundary(self):
        line = b"00410000-00420000 r-xp 00010000 103:05 123 /own observer\n"
        for size in range(len(line)):
            with self.subTest(size=size):
                self.assertEqual(self.selected(line[:size])[0], 0)
        self.assertEqual(self.selected(line + b" " * 65536)[0], 0)


if __name__ == "__main__":
    unittest.main()
