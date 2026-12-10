"""Independent Core controls for the explicit borrowed compiler components.

These source and private-helper controls do not claim a native chain pass. The
separate qualifier executes the actual source-to-shared native coordinator.
"""
from hashlib import sha256
from pathlib import Path
import struct
import unittest

from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program_runtime import _Machine, _Owner, _View
from hepta.hia_selfhost_borrowed_native import BorrowedCompileRejected, request_bytes
from tests.test_hia_elf_linker import reference
from tools.generate_hia_selfhost_borrowed import document, SOURCES
from tools.hia_selfhost_borrowed_policy import HEADER, PREFIX, PRIVATE_NAME, VERSION_AT
from tools.qualify_hia_selfhost_borrowed import public_case, source

ROOT = Path(__file__).resolve().parents[1]


class BorrowedSourceControls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.projector = assemble_program((ROOT / SOURCES["projector"]).read_bytes())
        cls.adapter = assemble_program((ROOT / SOURCES["adapter"]).read_bytes())
        cls.payload = source(public_case([("read", "readbuf"), ("write", "mutbuf")]))
        cls.exports = (("entry", 32),)

    def test_complete_generated_sources_and_unchanged_compiler(self):
        for role, path in SOURCES.items():
            raw, report = document(role)
            self.assertEqual((ROOT / path).read_bytes(), raw)
            self.assertLessEqual(report["counts"]["functions"], 128)
            self.assertLessEqual(report["counts"]["blocks"], 1536)
            self.assertLessEqual(report["counts"]["instructions"], 8192)
        compiler = (ROOT / "examples/hia_bootstrap/selfhost.hepta").read_bytes()
        self.assertEqual((len(compiler), sha256(compiler).hexdigest()),
            (475486, "d128e3db025798e802847184a95f798b6d9923c5ca5deb601bb35e009e374a6b"))

    def test_actual_projector_preserves_every_original_body_byte(self):
        for version in b"6789":
            payload = bytearray(self.payload); payload[VERSION_AT] = version
            prefix = bytearray(PREFIX); prefix[VERSION_AT] = version
            wire = request_bytes(bytes(payload), self.exports)
            expected = bytes(prefix) + bytes(payload[len(HEADER):])
            size, output = reference(self.projector, wire, capacity=4096, workspace=1 << 20)
            self.assertEqual(size, len(expected))
            self.assertEqual(output, expected + b"\xa5" * (4096 - len(expected)))
            assemble_program(expected)

    def test_projector_refuses_before_first_write_on_short_output(self):
        wire = request_bytes(self.payload, self.exports)
        expected = len(PREFIX) + len(self.payload) - len(HEADER)
        self.assertEqual(reference(self.projector, wire, capacity=expected - 1, workspace=1 << 20),
            (0xfffffffe, b"\xa5" * (expected - 1)))

    def test_native_request_layout_rejects_manifest_and_padding_mutations(self):
        wire = request_bytes(self.payload, self.exports)
        values = [b"", wire[:-1], wire + b"x"]
        for offset, value in ((0, 0), (8, 2), (16, 0), (16, 129), (24, 0), (32, 0),
                              (32, (1 << 20) + 1), (40, 0), (40, 129)):
            changed = bytearray(wire); struct.pack_into("<Q", changed, offset, value); values.append(bytes(changed))
        padding = bytearray(wire); padding[48 + len("entry")] = 1; values.append(bytes(padding))
        for bad in values:
            self.assertEqual(reference(self.projector, bad, capacity=64, workspace=1 << 20),
                (0xffffffff, b"\xa5" * 64))

    def test_private_entry_is_inaccessible_even_with_matching_call_signature(self):
        payload = (HEADER + b"fn entry(v0:readbuf,v1:mutbuf,v2:mutbuf) -> (u32) effects(read,write,trap) entry(b0)\n"
            b"block b0(v0:readbuf,v1:mutbuf,v2:mutbuf)\n"
            b'  v3:u32 = call(v0,v1,v2) {"function":"' + PRIVATE_NAME + b'"}\n'
            b"  ret(v3)\nend\n")
        self.assertEqual(reference(self.projector, request_bytes(payload, self.exports), capacity=64, workspace=1 << 20),
            (0xffffffff, b"\xa5" * 64))
        # An unrelated longer identifier is not the reserved whole token.
        longer = self.payload.replace(b"fn entry(", b"fn " + PRIVATE_NAME + b"_user(", 1)
        wire = request_bytes(longer, ((PRIVATE_NAME.decode() + "_user", 32),))
        size, _ = reference(self.projector, wire, capacity=4096, workspace=1 << 20)
        self.assertEqual(size, len(PREFIX) + len(longer) - len(HEADER))

    def test_public_names_fail_closed_in_actual_HIA(self):
        for name in ("", "1bad", "slash/name", "__hia_bad", "_init", "calloc", PRIVATE_NAME.decode()):
            wire = request_bytes(self.payload, ((name, 32),))
            self.assertEqual(reference(self.projector, wire, capacity=64, workspace=1 << 20),
                (0xffffffff, b"\xa5" * 64))
        wire = request_bytes(self.payload, (("entry", 32), ("entry", 64)))
        self.assertEqual(reference(self.projector, wire, capacity=64, workspace=1 << 20),
            (0xffffffff, b"\xa5" * 64))

    def test_independent_HIA_public_signature_checks(self):
        _, metadata = document("adapter")
        name = metadata["function_names"]["public_signature"]
        function = next(fn for fn in self.adapter.as_dict()["functions"] if fn["name"] == name)
        rows = [([6], 3, 1, 1), ([6] * 8 + [3] * 8, 3, 1, 1),
                ([1, 2, 3, 4, 5, 6, 7, 10, 11, 12, 13, 14, 15], 3, 1, 1),
                ([6] * 9, 3, 1, 0), ([3, 5], 3, 1, 0), ([6, 16], 3, 1, 0),
                ([6, 8], 3, 1, 0), ([6, 9], 3, 1, 0), ([6, 0], 3, 1, 0),
                ([6], 1, 1, 0), ([6], 6, 1, 0), ([6], 3, 0, 0), ([6], 3, 2, 0)]
        for types, result, results, expected in rows:
            memory = bytearray(8192); base = 4096
            struct.pack_into("<Q", memory, base + 24, len(types)); struct.pack_into("<Q", memory, base + 32, result)
            struct.pack_into("<Q", memory, base + 184, results)
            for index, typ in enumerate(types):
                struct.pack_into("<Q", memory, base + 48 + index * 8, typ)
            owner = _Owner(-1, memory); machine = _Machine(self.adapter, 500000, 64 << 20, None, 256)
            self.assertEqual(machine.invoke(function, [_View(owner, True), base]), [expected])

    def test_wire_serialization_cannot_accept_mutable_or_coerced_records(self):
        for value in ([self.exports[0]], (("entry", True),), (("entry", -1),), (("entry", 1 << 64),),
                      (("entry", 32, "extra"),), (("非ASCII", 32),)):
            with self.assertRaises(BorrowedCompileRejected):
                request_bytes(self.payload, value)
        with self.assertRaises(BorrowedCompileRejected):
            request_bytes(bytearray(self.payload), self.exports)


if __name__ == "__main__":
    unittest.main()
