"""Source/image profile controls; these predicates grant no cold qualification."""
from pathlib import Path
import unittest
from tools.hia_selfhost_compiler_profiles import (
    LEGACY, LINE_SCAN, PROFILES, compiler_profile, check_compiler)

ROOT = Path(__file__).resolve().parents[1]


class SelfhostCompilerProfileTests(unittest.TestCase):
    def source(self):
        return (ROOT / "examples/hia_bootstrap/selfhost.hepta").read_bytes()

    def test_current_source_selects_only_its_frozen_profile(self):
        result = compiler_profile(self.source(), expected=LINE_SCAN)
        self.assertEqual(result["profile"], LINE_SCAN)
        self.assertEqual(result["image"], PROFILES[LINE_SCAN]["image"])
        self.assertFalse(result["matching_cold_qualification"])
        with self.assertRaisesRegex(ValueError, "explicit profile"):
            compiler_profile(self.source(), expected=LEGACY)

    def test_unknown_or_mutable_source_is_not_a_profile(self):
        for raw in (self.source() + b" ", self.source()[:-1], bytearray(self.source())):
            with self.subTest(type=type(raw).__name__, size=len(raw)):
                with self.assertRaises(ValueError):
                    compiler_profile(raw)
        with self.assertRaisesRegex(ValueError, "unknown explicit"):
            compiler_profile(self.source(), expected="automatic-or-unknown")

    def test_complete_image_identity_is_required(self):
        for image in (b"", b"UNQUALIFIED", bytes(PROFILES[LINE_SCAN]["image"]["bytes"]),
                      bytearray(PROFILES[LINE_SCAN]["image"]["bytes"])):
            with self.subTest(type=type(image).__name__, size=len(image)):
                with self.assertRaisesRegex(ValueError, "image differs"):
                    check_compiler(self.source(), image, expected=LINE_SCAN)

    def test_returned_record_cannot_mutate_registered_profile(self):
        first = compiler_profile(self.source())
        first["image"]["sha256"] = "0" * 64
        first["source"]["bytes"] = 0
        second = compiler_profile(self.source())
        self.assertEqual(second["image"]["sha256"],
                         "d6e24541d0c922f2de424ed400e8540971d2d76c187410b6dfcbcf6a9896c60c")
        self.assertEqual(second["source"]["bytes"], 474369)


if __name__ == "__main__":
    unittest.main()
