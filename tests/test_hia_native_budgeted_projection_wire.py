"""Finite data-only boundaries for the HIA projector's byte transport."""
import struct
import unittest

from hepta.hia_native_budgeted_projection_wire import (
    MAX_MODULES, MAX_WIRE_BYTES, NativeBudgetedProjectionWireRejected,
    decode_native_budgeted_projection_wire,
)


def transport(requests, public=0, version=1, magic=b"HIANBP01"):
    return struct.pack("<8sQQQ", magic, version, len(requests), public) + b"".join(
        struct.pack("<Q", len(request)) + request for request in requests)


class NativeBudgetedProjectionWireTests(unittest.TestCase):
    def reject(self, raw):
        with self.assertRaises(NativeBudgetedProjectionWireRejected):
            decode_native_budgeted_projection_wire(raw)

    def test_payload_bytes_and_public_module_order(self):
        # This is a transport test; no semantic admission is inferred.
        requests = (b'{"core":{}}\n', b' {"imports":[]} ')
        decoded = decode_native_budgeted_projection_wire(transport(requests, public=1))
        self.assertEqual(decoded.requests, requests)
        self.assertEqual(decoded.module_count, 2)
        self.assertEqual(decoded.public_module_index, 1)
        self.assertEqual(decoded.output_profiles, ("flat", "elf"))

    def test_complete_immutable_input_required(self):
        raw = transport((b"{}",))
        for value in (None, bytearray(raw), memoryview(raw), "HIANBP01", b"", raw[:31]):
            with self.subTest(type=type(value).__name__):
                self.reject(value)

    def test_version_and_module_inventory(self):
        for raw in (transport((b"{}",), version=0), transport((b"{}",), version=2),
                    transport((b"{}",), magic=b"HIAMODC1"), transport(()),
                    transport((b"{}",), public=1), transport((b"{}",), public=(1 << 64) - 1),
                    transport((b"{}",) * (MAX_MODULES + 1))):
            with self.subTest(header=raw[:32]):
                self.reject(raw)
        maximum = decode_native_budgeted_projection_wire(
            transport((b"{}",) * MAX_MODULES, public=MAX_MODULES - 1))
        self.assertEqual(maximum.module_count, MAX_MODULES)
        self.assertEqual(maximum.output_profiles, ("flat",) * (MAX_MODULES - 1) + ("elf",))

    def test_lengths_are_complete_and_exhaustive(self):
        raw = transport((b"{}", b"[]"))
        for value in (raw[:32], raw[:39], raw[:-1], raw + b"\0",
                      transport((b"",)), raw[:32] + struct.pack("<Q", (1 << 64) - 1) + raw[40:]):
            with self.subTest(size=len(value)):
                self.reject(value)

    def test_total_wire_boundary_includes_header_and_lengths(self):
        body = b"x" * (MAX_WIRE_BYTES - 40)
        raw = transport((body,))
        self.assertEqual(len(raw), MAX_WIRE_BYTES)
        self.assertEqual(decode_native_budgeted_projection_wire(raw).requests, (body,))
        self.reject(transport((body + b"x",)))


if __name__ == "__main__":
    unittest.main()
