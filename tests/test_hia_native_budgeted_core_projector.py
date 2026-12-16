"""Byte-adapter controls; the synthetic entry never maps or executes code."""
import ctypes
from dataclasses import replace
import struct
import unittest

from hepta.hia_native_budgeted_core_projector import (
    MAX_INPUT_BYTES,
    OUTPUT_INITIAL_BYTE,
    OUTPUT_SCRATCH_BYTES,
    WORKSPACE_BYTES,
    NativeBudgetedCoreProjectionRejected,
    NativeBudgetedCoreProjector,
)


class NativeBudgetedCoreProjectorTests(unittest.TestCase):
    def test_single_call_preserves_complete_buffers_and_opaque_payloads(self):
        raw = b'{"request":"opaque bytes at this boundary"}'
        requests = (b'{"module":"first"}', b'{"module":"second"}')
        packet = struct.pack('<8sQQQ', b'HIANBP01', 1, 2, 1)
        packet += b''.join(struct.pack('<Q', len(value)) + value for value in requests)
        calls = []

        def entry(source, size, output, output_size, workspace, workspace_size):
            calls.append((size, output_size, workspace_size))
            self.assertEqual(source.raw, raw)
            self.assertEqual(output.raw, bytes([OUTPUT_INITIAL_BYTE]) * OUTPUT_SCRATCH_BYTES)
            self.assertEqual(workspace.raw, bytes(WORKSPACE_BYTES))
            ctypes.memmove(output, packet, len(packet))
            # Both scratch tails are observable, not silently thrown away.
            output[OUTPUT_SCRATCH_BYTES - 1] = b'\x7f'
            workspace[WORKSPACE_BYTES - 1] = b'\x42'
            return len(packet)

        owner = object.__new__(NativeBudgetedCoreProjector)
        owner._entry = entry
        capture = owner.capture(raw)
        self.assertEqual(calls, [(len(raw), 16 << 20, 75874440)])
        self.assertEqual(capture.source_before, raw)
        self.assertEqual(capture.source_after, raw)
        self.assertEqual(len(capture.output_after), OUTPUT_SCRATCH_BYTES)
        self.assertEqual(len(capture.workspace_after), WORKSPACE_BYTES)
        self.assertEqual(capture.output_after[-1], 0x7f)
        self.assertEqual(capture.workspace_after[-1], 0x42)
        self.assertEqual(capture.packet_bytes(), packet)
        decoded = capture.decode()
        self.assertEqual(decoded.requests, requests)
        self.assertEqual(decoded.output_profiles, ('flat', 'elf'))

        for status in (0, 31, (8 << 20) + 1, 4294967291, True):
            with self.subTest(status=status):
                refused = replace(capture, status=status)
                with self.assertRaises(NativeBudgetedCoreProjectionRejected) as caught:
                    refused.packet_bytes()
                self.assertEqual(caught.exception.status, status)
                self.assertIs(refused.output_after, capture.output_after)
                self.assertIs(refused.workspace_after, capture.workspace_after)
        for change in ({'source_after': b'x' + raw[1:]},
                       {'output_after': b''},
                       {'workspace_after': b''},
                       {'source_before': bytearray(raw)}):
            with self.subTest(fields=tuple(change)):
                with self.assertRaises(NativeBudgetedCoreProjectionRejected):
                    replace(capture, **change).packet_bytes()

    def test_input_refusal_precedes_any_entry(self):
        owner = object.__new__(NativeBudgetedCoreProjector)
        calls = []
        owner._entry = lambda *args: calls.append(args)
        for value in (b'', bytearray(b'x'), 'x', None, bytes(MAX_INPUT_BYTES + 1)):
            with self.subTest(type=type(value).__name__):
                with self.assertRaises(ValueError):
                    owner.capture(value)
        self.assertEqual(calls, [])


if __name__ == '__main__':
    unittest.main()
