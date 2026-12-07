"""Reject incomplete, opaque, or diagnostic-only independent decoding."""
from pathlib import Path
import os
import tempfile
import sys
import unittest

from tools.qualify_hia_aarch64_literal_decode import decode_instructions, read_regular, run_bounded


class LiteralDecodeTests(unittest.TestCase):
    raw = bytes.fromhex("ff0301d1")
    output = b"\t.text\n\tsub sp, sp, #64 // encoding: [0xff,0x03,0x01,0xd1]\n\t// =0x40\n"

    def test_actual_immediate_annotation_keeps_complete_encoding(self):
        self.assertEqual(decode_instructions(self.raw, self.output), ["sub sp, sp, #64"])

    def test_missing_reordered_changed_duplicate_and_opaque_words_are_refused(self):
        for output in (b"", self.output.replace(b"0x03,0x01", b"0x01,0x03"),
                       self.output.replace(b"0xff", b"0xfe"), self.output + self.output,
                       self.output.replace(b"sub sp, sp, #64", b".word 0xd10103ff"),
                       self.output.replace(b"sub sp, sp, #64", b"<unknown>"),
                       self.output.replace(b"0xff", b"A"), self.output + b".word 0\n"):
            with self.subTest(output=output), self.assertRaises(ValueError):
                decode_instructions(self.raw, output)

    def test_decoder_zero_exit_does_not_hide_invalid_encoding_diagnostics(self):
        with self.assertRaises(ValueError):
            decode_instructions(self.raw, self.output, b"warning: invalid instruction encoding", 0)
        with self.assertRaises(ValueError):
            decode_instructions(self.raw, self.output, b"", 1)

    def test_complete_nonempty_aligned_input_is_required(self):
        for raw in (b"", self.raw[:-1], self.raw + self.raw):
            with self.assertRaises(ValueError):
                decode_instructions(raw, self.output)

    def test_regular_input_rejects_fifo_symlink_and_hardlink_before_read(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            path = root / "image"
            path.write_bytes(self.raw)
            self.assertEqual(read_regular(path, 4), self.raw)
            with self.assertRaises(ValueError):
                read_regular(path, 3)
            fifo = root / "fifo"
            os.mkfifo(fifo)
            with self.assertRaises(ValueError):
                read_regular(fifo, 4)
            symbolic = root / "symbolic"
            symbolic.symlink_to(path)
            with self.assertRaises(OSError):
                read_regular(symbolic, 4)
            linked = root / "linked"
            os.link(path, linked)
            with self.assertRaises(ValueError):
                read_regular(path, 4)

    def test_child_output_is_bounded_even_when_writer_exits_zero(self):
        with tempfile.TemporaryDirectory() as folder:
            output = Path(folder)
            result, record = run_bounded([sys.executable, "-c", "import os; os.write(1, b'x' * 8192)"],
                                         output, "large", output_limit=4096)
            self.assertEqual(result.returncode, 0)
            self.assertEqual(len(result.stdout), 4096)
            self.assertTrue(record["output_limit_reached"])
            self.assertFalse(record["timed_out"])
            self.assertEqual((output / "large.stdout").stat().st_size, 4096)

    def test_timeout_preserves_partial_regular_file_output(self):
        with tempfile.TemporaryDirectory() as folder:
            result, record = run_bounded([sys.executable, "-c",
                "import os,time; os.write(1,b'partial'); time.sleep(2)"],
                Path(folder), "timeout", timeout=0.2)
            self.assertTrue(record["timed_out"])
            self.assertIsNone(result.returncode)
            self.assertEqual(result.stdout, b"partial")


if __name__ == "__main__":
    unittest.main()
