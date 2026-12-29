"""Structure, version, calling-convention and workload limits without executing target code."""
from __future__ import annotations

from pathlib import Path
import struct
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from hepta.hia_program import verify_program
from hepta.object_symbols import inspect_object_symbols
from tools.qualify_hia_macos_arm64_scalar import _document, _operation, fixtures

if __package__:
    from .scalar_coff import AMD64, WindowsScalarRejected, emit_windows_scalar
    from .qualify import check_pe
else:
    from scalar_coff import AMD64, WindowsScalarRejected, emit_windows_scalar
    from qualify import check_pe


class WindowsScalarTests(unittest.TestCase):
    def test_fixtures_have_one_rx_export_and_no_imports(self):
        for row in fixtures():
            with self.subTest(name=row["name"]):
                verified = verify_program(row["document"])
                leaf = emit_windows_scalar(verified)
                self.assertEqual(emit_windows_scalar(verified), leaf)
                self.assertEqual(leaf.core_sha256, verified.sha256)
                obj, text = leaf.object_bytes, leaf.text_bytes
                self.assertEqual(struct.unpack_from("<HHIIIHH", obj),
                                 (AMD64, 1, 0, 60 + len(text), 1, 0, 0))
                self.assertEqual(struct.unpack_from("<8sIIIIIIHHI", obj, 20),
                                 (b".text\0\0\0", 0, 0, len(text), 60, 0, 0, 0, 0, 0x60500020))
                self.assertEqual(obj[60:60 + len(text)], text)
                self.assertEqual(text[-1], 0xc3)
                inventory = inspect_object_symbols(obj, "COFF", AMD64)
                self.assertEqual(inventory["defined"], {row["name"]})
                self.assertFalse(inventory["undefined"])

    def test_register_stack_and_small_symbol_spelling(self):
        expected = ["4889c8", "4889d0", "4c89c0", "4c89c8", "488b442428", "488b442430"]
        for index, prefix in enumerate(expected):
            program = _document("tiny", "u8", 6, [], "p" + str(index))
            leaf = emit_windows_scalar(verify_program(program))
            self.assertEqual(leaf.text_bytes.hex(), prefix + "0fb6c0c3")
            self.assertEqual(leaf.object_bytes[60 + len(leaf.text_bytes):][:8], b"tiny\0\0\0\0")

    def test_four_home_slots_and_one_too_many(self):
        for n in (4, 5):
            ops = [_operation("n" + str(i), "u64", "const", value=i) for i in range(n)]
            total = "n0"
            for i in range(1, n):
                name = "s" + str(i)
                ops.append(_operation(name, "u64", "int.add.wrap", (total, "n" + str(i))))
                total = name
            checked = verify_program(_document("reduce", "u64", 0, ops, total))
            if n == 4:
                self.assertIn(bytes.fromhex("4889442420"), emit_windows_scalar(checked).text_bytes)
            else:
                with self.assertRaisesRegex(WindowsScalarRejected, "more than four"):
                    emit_windows_scalar(checked)

    def test_other_targets_schemas_and_unchecked_documents_are_rejected(self):
        document = fixtures()[0]["document"]
        checked = verify_program(document)
        for target in ("x86_64-unknown-linux-gnu", "aarch64-pc-windows-msvc", "x86_64-w64-mingw32"):
            with self.subTest(target=target), self.assertRaises(WindowsScalarRejected):
                emit_windows_scalar(checked, target=target)
        with self.assertRaises(WindowsScalarRejected):
            emit_windows_scalar(document)
        with self.assertRaises(WindowsScalarRejected):
            emit_windows_scalar(verify_program({**document, "schema": "hepta.hia.program.v9"}))

    def test_coff_object_never_satisfies_pe_executable_check(self):
        leaf = emit_windows_scalar(verify_program(fixtures()[0]["document"]))
        with self.assertRaisesRegex(ValueError, "DOS header"):
            check_pe(leaf.object_bytes, "", [leaf])


if __name__ == "__main__":
    unittest.main()
