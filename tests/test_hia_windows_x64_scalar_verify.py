"""Actual-byte translation validation controls, including corrupted candidates."""
import os
import struct
import unittest
from unittest.mock import patch

from hepta.hia_machine_x64_coff import write_scalar_coff
from hepta.hia_program import verify_program
from hepta.hia_windows_x64_scalar import emit_windows_x64_scalar_object
from hepta.hia_windows_x64_scalar_verify import (
    SCHEMA, MAX_SYMBOLIC_NODES, _Expressions, WindowsX64VerificationRejected,
    verify_windows_x64_scalar_object,
)
from tools.qualify_hia_macos_arm64_scalar import _document, _operation
from tools.qualify_hia_windows_x64_scalar import fixtures


def sum_program(typ="u64"):
    return verify_program(_document("winverify_sum", typ, 2,
        [_operation("sum", typ, "int.add.wrap", ("p0", "p1"))], "sum"))


class WindowsX64TranslationValidationTests(unittest.TestCase):
    def setUp(self):
        environment = patch.dict(os.environ, {k: v for k, v in os.environ.items()
            if not (k.startswith("HEPTA_HIA_") and k.endswith("_MANIFEST"))}, clear=True)
        environment.start()
        self.addCleanup(environment.stop)

    def candidate(self, program, text):
        image = emit_windows_x64_scalar_object(program)
        return write_scalar_coff(text, image.exports[0], image.frame_bytes)

    def test_every_current_native_fixture_is_independently_checked(self):
        for row in fixtures():
            with self.subTest(name=row["name"]):
                program = verify_program(row["document"])
                image = emit_windows_x64_scalar_object(program)
                receipt = verify_windows_x64_scalar_object(program, image.object_bytes)
                self.assertEqual((receipt.schema, receipt.core_sha256, receipt.input_sha256,
                                  receipt.object_sha256, receipt.frame_bytes),
                                 (SCHEMA, program.sha256, program.input_sha256, image.sha256, image.frame_bytes))
                self.assertLessEqual(receipt.instructions, 1024)
                self.assertLessEqual(receipt.symbolic_nodes, 8192)
                self.assertFalse(receipt.backend_refinement_proved)
                self.assertFalse(receipt.whole_native_delivery_qualified)
                self.assertEqual(receipt, verify_windows_x64_scalar_object(program, image.object_bytes))
                self.assertEqual(receipt, image.verification)

    def test_checker_does_not_reinvoke_emitter_or_machine_encoder(self):
        program = sum_program()
        image = emit_windows_x64_scalar_object(program)
        with patch("hepta.hia_windows_x64_scalar.emit_windows_x64_scalar_object",
                   side_effect=AssertionError("emitter invoked")), \
             patch("hepta.hia_machine_x64.Code", side_effect=AssertionError("encoder invoked")), \
             patch("hepta.hia_machine_x64_coff.write_scalar_coff", side_effect=AssertionError("writer invoked")):
            self.assertEqual(verify_windows_x64_scalar_object(program, image.object_bytes).object_sha256, image.sha256)

    def test_wrong_input_register_and_changed_arithmetic_are_refused(self):
        program = sum_program()
        image = emit_windows_x64_scalar_object(program)
        for before, after in ((b"\x48\x89\xc8", b"\x48\x89\xd0"),
                              (b"\x4c\x01\xd0", b"\x4c\x29\xd0")):
            self.assertIn(before, image.text_bytes)
            text = image.text_bytes.replace(before, after, 1)
            with self.assertRaisesRegex(WindowsX64VerificationRejected, "machine result differs"):
                verify_windows_x64_scalar_object(program, self.candidate(program, text))

    def test_wrong_constant_and_nonvolatile_write_are_refused(self):
        row = fixtures()[10]
        program = verify_program(row["document"])
        image = emit_windows_x64_scalar_object(program)
        position = image.text_bytes.index(b"\x48\xb8")
        changed = bytearray(image.text_bytes)
        changed[position + 2] ^= 1
        with self.assertRaisesRegex(WindowsX64VerificationRejected, "machine result differs"):
            verify_windows_x64_scalar_object(program, self.candidate(program, bytes(changed)))
        changed = image.text_bytes[:position + 1] + b"\xbb" + image.text_bytes[position + 2:]
        with self.assertRaisesRegex(WindowsX64VerificationRejected, "only RAX/R10"):
            verify_windows_x64_scalar_object(program, self.candidate(program, changed))

    def test_all_stack_accesses_exclude_shadow_space_return_address_and_uninitialized_slots(self):
        program = sum_program()
        image = emit_windows_x64_scalar_object(program)
        store = b"\x48\x89\x84\x24" + struct.pack("<i", 0)
        load = b"\x48\x8b\x84\x24" + struct.pack("<i", 0)
        self.assertIn(store, image.text_bytes)
        self.assertIn(load, image.text_bytes)
        for displacement in (-8, image.frame_bytes, image.frame_bytes + 8):
            text = image.text_bytes.replace(store, store[:4] + struct.pack("<i", displacement), 1)
            with self.subTest(write=displacement), self.assertRaisesRegex(WindowsX64VerificationRejected, "stack write"):
                verify_windows_x64_scalar_object(program, self.candidate(program, text))
        for displacement in (-8, image.frame_bytes - 8, image.frame_bytes, image.frame_bytes + 8,
                             image.frame_bytes + 40, image.frame_bytes + 48):
            text = image.text_bytes.replace(load, load[:4] + struct.pack("<i", displacement), 1)
            with self.subTest(read=displacement), self.assertRaisesRegex(WindowsX64VerificationRejected, "stack read"):
                verify_windows_x64_scalar_object(program, self.candidate(program, text))

    def test_only_declared_fifth_and_sixth_parameters_are_readable(self):
        for row in (fixtures()[9], next(x for x in fixtures() if x["name"] == "hia_windows_u64_p5")):
            program = verify_program(row["document"])
            image = emit_windows_x64_scalar_object(program)
            fifth = b"\x48\x8b\x84\x24" + struct.pack("<i", image.frame_bytes + 40)
            self.assertIn(fifth, image.text_bytes)
            forbidden = (image.frame_bytes + 32, image.frame_bytes + 56)
            if len(row["document"]["functions"][0]["params"]) == 5:
                forbidden += (image.frame_bytes + 48,)
            for displacement in forbidden:
                text = image.text_bytes.replace(fifth, fifth[:4] + struct.pack("<i", displacement), 1)
                with self.subTest(name=row["name"], displacement=displacement), self.assertRaisesRegex(
                        WindowsX64VerificationRejected, "stack read"):
                    verify_windows_x64_scalar_object(program, self.candidate(program, text))

    def test_wrong_result_width_is_not_hidden_by_equal_instruction_shapes(self):
        program = sum_program("u8")
        image = emit_windows_x64_scalar_object(program)
        byte_mask = b"\x48\xc1\xe0\x38\x48\xc1\xe8\x38"
        word_mask = b"\x48\xc1\xe0\x20\x48\xc1\xe8\x20"
        self.assertGreaterEqual(image.text_bytes.count(byte_mask), 4)
        text = image.text_bytes.replace(byte_mask, word_mask)
        with self.assertRaisesRegex(WindowsX64VerificationRejected, "machine result differs"):
            verify_windows_x64_scalar_object(program, self.candidate(program, text))

    def test_modularly_equivalent_earlier_normalization_removal_is_checked_from_actual_bytes(self):
        program = sum_program("u8")
        image = emit_windows_x64_scalar_object(program)
        normalize = b"\x48\xc1\xe0\x38\x48\xc1\xe8\x38"
        text = image.text_bytes.replace(normalize, b"", 2)
        obj = self.candidate(program, text)
        self.assertNotEqual(obj, image.object_bytes)
        receipt = verify_windows_x64_scalar_object(program, obj)
        self.assertEqual(receipt.instructions, verify_windows_x64_scalar_object(program, image.object_bytes).instructions - 4)
        self.assertNotEqual(receipt.object_sha256, image.sha256)

    def test_reused_dag_normalization_is_bounded_and_keeps_wrong_results_refused(self):
        # This is a real supplied COFF, with 64 reused expressions and only the
        # final normalization. Without memoization, a shared DAG becomes an
        # exponential traversal despite having far fewer than 8192 nodes.
        original_mask = _Expressions.mask
        for typ, shift in (("u8", 56), ("u32", 32)):
            operations, previous = [], "p0"
            for index in range(64):
                output = "v" + str(index)
                operations.append(_operation(output, typ, "int.mul.wrap", (previous, previous)))
                previous = output
            program = verify_program(_document("winverify_reused_dag", typ, 1, operations, previous))
            image = emit_windows_x64_scalar_object(program)
            normalize = b"\x48\xc1\xe0" + bytes([shift]) + b"\x48\xc1\xe8" + bytes([shift])
            self.assertEqual(image.text_bytes.count(normalize), 66)
            text = image.text_bytes.replace(normalize, b"", 65)
            good = write_scalar_coff(text, image.exports[0], image.frame_bytes)
            # A final a*a changed to a-a has a real counterexample at p0=1.
            multiply = b"\x49\x0f\xaf\xc2"
            position = text.rfind(multiply)
            self.assertGreater(position, 0)
            bad_text = text[:position] + b"\x4c\x29\xd0" + text[position + len(multiply):]
            bad = write_scalar_coff(bad_text, image.exports[0], image.frame_bytes)
            calls = 0

            def bounded_mask(expressions, width, value):
                nonlocal calls
                calls += 1
                # A deterministic work guard avoids hanging an old verifier or
                # making this regression depend on wall-clock runner speed.
                self.assertLessEqual(calls, 8 * MAX_SYMBOLIC_NODES)
                return original_mask(expressions, width, value)

            with self.subTest(typ=typ), patch.object(_Expressions, "mask", bounded_mask):
                for candidate in (good, bad, good):
                    if candidate == bad:
                        with self.assertRaisesRegex(WindowsX64VerificationRejected, "machine result differs"):
                            verify_windows_x64_scalar_object(program, candidate)
                    else:
                        receipt = verify_windows_x64_scalar_object(program, candidate)
                        self.assertLess(receipt.symbolic_nodes, MAX_SYMBOLIC_NODES)
                        self.assertFalse(receipt.backend_refinement_proved)
            self.assertLess(calls, 8 * MAX_SYMBOLIC_NODES)

    def test_call_branch_syscall_xmm_write_and_early_return_are_refused(self):
        program = sum_program()
        image = emit_windows_x64_scalar_object(program)
        for inserted in (b"\xe8\0\0\0\0", b"\xe9\0\0\0\0", b"\x0f\x05",
                         b"\x66\x0f\xef\xf6", b"\xc3", b"\x48\x81\xec\x10\0\0\0"):
            text = image.text_bytes[:7] + inserted + image.text_bytes[7:]
            with self.subTest(instruction=inserted.hex()), self.assertRaises(WindowsX64VerificationRejected):
                verify_windows_x64_scalar_object(program, self.candidate(program, text))

    def test_non_rsp_memory_base_is_not_interpreted_as_a_local_slot(self):
        program = sum_program()
        image = emit_windows_x64_scalar_object(program)
        load = b"\x48\x8b\x84\x24"
        self.assertIn(load, image.text_bytes)
        text = image.text_bytes.replace(load, b"\x49\x8b\x84\x24", 1)
        with self.assertRaisesRegex(WindowsX64VerificationRejected, "RSP-relative"):
            verify_windows_x64_scalar_object(program, self.candidate(program, text))

    def test_frame_unwind_relocation_and_export_corruption_are_refused(self):
        program = sum_program()
        image = emit_windows_x64_scalar_object(program)
        obj = image.object_bytes
        text = struct.unpack_from("<I", obj, 40)[0]
        unwind = struct.unpack_from("<I", obj, 80)[0]
        relocations = struct.unpack_from("<I", obj, 124)[0]
        for offset, changed in ((text + 3, struct.pack("<I", image.frame_bytes + 16)),
                                (unwind + 5, b"\x02"), (relocations + 8, b"\x01\x00")):
            mutated = bytearray(obj)
            mutated[offset:offset + len(changed)] = changed
            with self.subTest(offset=offset), self.assertRaises(WindowsX64VerificationRejected):
                verify_windows_x64_scalar_object(program, bytes(mutated))
        with self.assertRaisesRegex(WindowsX64VerificationRejected, "public export"):
            verify_windows_x64_scalar_object(program, write_scalar_coff(image.text_bytes, "other_export", image.frame_bytes))

    def test_unbounded_candidate_and_mutable_object_are_refused(self):
        program = sum_program()
        image = emit_windows_x64_scalar_object(program)
        text = image.text_bytes[:-8] + b"\x48\x01\xc0" * 1024 + image.text_bytes[-8:]
        with self.assertRaisesRegex(WindowsX64VerificationRejected, "bounded instruction count"):
            verify_windows_x64_scalar_object(program, self.candidate(program, text))
        with self.assertRaises(WindowsX64VerificationRejected):
            verify_windows_x64_scalar_object(program, bytearray(image.object_bytes))


if __name__ == "__main__":
    unittest.main()
