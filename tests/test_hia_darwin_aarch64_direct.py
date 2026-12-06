"""Object and Apple scalar-ABI controls; actual Apple execution is separate."""
from copy import deepcopy
import struct
import unittest

from hepta.hia_machine_aarch64_direct import A64Code, A64EncodingRejected
from hepta.hia_machine_aarch64_macho import (
    write_macho_object, MachOArm64Rejected, CPU_TYPE_ARM64,
)
from hepta.hia_program import verify_program
from hepta.hia_program_aarch64_direct import emit_program_aarch64_direct
from hepta.hia_program_aarch64_darwin import (
    emit_program_aarch64_darwin, HIAProgramDarwinAArch64Rejected,
)
from hepta.object_symbols import inspect_object_symbols


def scalar_document(count=1, *, name="echo", typ="i8"):
    params = [{"name": "v" + str(i), "type": typ} for i in range(count)]
    return {"schema": "hepta.hia.program.v9", "module": "apple_abi_control",
        "exports": [name], "functions": [{"name": name, "params": params,
            "returns": [typ], "effects": [], "entry": "entry", "blocks": [{
                "id": "entry", "params": deepcopy(params), "ops": [],
                "term": {"op": "ret", "values": [params[-1]["name"]]}}]}]}


class DarwinObjectControls(unittest.TestCase):
    def test_two_apple_platforms_and_closed_symbols(self):
        checked = verify_program(scalar_document())
        mac = emit_program_aarch64_darwin(checked, target="arm64-apple-macos13")
        ios = emit_program_aarch64_darwin(checked, target="arm64-apple-ios16")
        self.assertEqual(mac.text_bytes, ios.text_bytes)
        self.assertNotEqual(mac.object_bytes, ios.object_bytes)
        for artifact, platform in ((mac, 1), (ios, 2)):
            self.assertEqual(artifact.object_bytes[:4], b"\xcf\xfa\xed\xfe")
            self.assertEqual(struct.unpack_from("<I", artifact.object_bytes, 4)[0], CPU_TYPE_ARM64)
            self.assertEqual(struct.unpack_from("<I", artifact.object_bytes, 12)[0], 1)
            self.assertEqual(inspect_object_symbols(artifact.object_bytes, "MACHO64", CPU_TYPE_ARM64),
                {"defined": frozenset({"echo"}), "undefined": frozenset({"abort"})})
            offset = 32; seen = []
            for _ in range(struct.unpack_from("<I", artifact.object_bytes, 16)[0]):
                command, size = struct.unpack_from("<II", artifact.object_bytes, offset)
                if command == 0x32:
                    seen.append(struct.unpack_from("<I", artifact.object_bytes, offset + 8)[0])
                offset += size
            self.assertEqual(seen, [platform])

    def test_apple_stack_arguments_refuse_before_instruction_emission(self):
        checked = verify_program(scalar_document(9))
        # The Linux profile genuinely accepts this Core; Apple stack packing
        # is deliberately not inferred from Linux's eight-byte stack slots.
        self.assertTrue(emit_program_aarch64_direct(checked).object_bytes.startswith(b"\x7fELF"))
        with self.assertRaisesRegex(HIAProgramDarwinAArch64Rejected, "register scalar ABI"):
            emit_program_aarch64_darwin(checked, target="arm64-apple-macos13")
        self.assertTrue(emit_program_aarch64_darwin(verify_program(scalar_document(8)),
            target="arm64-apple-macos13").object_bytes)

    def test_explicit_platform_and_application_entry_boundary(self):
        checked = verify_program(scalar_document())
        for target in ("aarch64-unknown-linux-gnu", "arm64e-apple-ios16", "arm64-apple-ios-simulator", None):
            with self.subTest(target=target), self.assertRaises(HIAProgramDarwinAArch64Rejected):
                emit_program_aarch64_darwin(checked, target=target)
        for extra in ({"machine_plan": {}}, {"foreign_buffer_exports": []}):
            with self.subTest(extra=extra), self.assertRaises(HIAProgramDarwinAArch64Rejected):
                emit_program_aarch64_darwin(checked, target="arm64-apple-macos13", **extra)
        with self.assertRaisesRegex(HIAProgramDarwinAArch64Rejected, "application entry"):
            emit_program_aarch64_darwin(verify_program(scalar_document(name="main")),
                target="arm64-apple-macos13")

    def test_platform_reserved_register_and_stack_alignment(self):
        for register in ("x18", "x19", "x28", "w18"):
            with self.subTest(register=register), self.assertRaises(A64EncodingRejected):
                A64Code().mov_imm(register, 0)
        for adjustment in (8, 24, True):
            with self.subTest(adjustment=adjustment), self.assertRaises(A64EncodingRejected):
                A64Code().alu_imm("sub", "sp", adjustment)

    def test_actual_apple_branch_relocation_bits_and_local_visibility(self):
        code = struct.pack("<III", 0x94000000, 0xd65f03c0, 0xd65f03c0)
        symbols = [{"name": "entry", "offset": 0, "size": 8, "global": True},
                   {"name": "private", "offset": 8, "size": 4, "global": False}]
        row = {"offset": 0, "symbol": "private", "kind": "branch26", "addend": 0}
        obj = write_macho_object(code, symbols, [row], platform="macos")
        relocation_at = struct.unpack_from("<I", obj, 32 + 72 + 56)[0]
        address, flags = struct.unpack_from("<II", obj, relocation_at)
        self.assertEqual((address, flags >> 24), (0, 0x2d))
        self.assertEqual(inspect_object_symbols(obj, "MACHO64", CPU_TYPE_ARM64),
            {"defined": frozenset({"entry"}), "undefined": frozenset()})
        for changed in ({**row, "offset": True}, {**row, "offset": 1},
                        {**row, "addend": True}, {**row, "addend": 4},
                        {**row, "kind": "page21"}):
            with self.subTest(changed=changed), self.assertRaises(MachOArm64Rejected):
                write_macho_object(code, symbols, [changed], platform="macos")
        with self.assertRaises(MachOArm64Rejected):
            write_macho_object(code, symbols, [row, row], platform="macos")
        with self.assertRaises(MachOArm64Rejected):
            write_macho_object(code, [{**symbols[0], "size": 12}, symbols[1]], [], platform="macos")


if __name__ == "__main__":
    unittest.main()
