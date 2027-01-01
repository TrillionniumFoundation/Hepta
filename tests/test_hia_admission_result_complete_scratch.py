"""Complete retained scratch is required by both explicit result ABIs.

These are borrowed-buffer VM protocol controls, not native qualification.
The original source and protocol suites remain unchanged.
"""
import unittest

from hepta.hia_core_diagnostic_protocol import diagnostic_scratch_bytes
from tests import test_hia_core_admission_result as function_case
from tests import test_hia_program_admission_result as program_case


class CompleteRetainedScratchTests(unittest.TestCase):
    def cases(self):
        for case in (function_case, program_case):
            for padding in (b"", b" ", b"   "):
                yield case, padding + case.wire(case.VALID)

    def test_complete_retained_allocation_preserves_valid_results(self):
        for case, raw in self.cases():
            with self.subTest(module=case.__name__, size=len(raw)):
                returned, packet, arena, binding, _ = case.vm_bytes(raw)
                self.assertEqual(returned, 0)
                self.assertIsNone(case.result.decode_result(packet, arena, returned, binding).exception())

    def test_retained_diagnostic_region_cannot_be_omitted_or_truncated(self):
        for case, raw in self.cases():
            retained = diagnostic_scratch_bytes(len(raw))
            for delta in (-1, -retained, -retained - 1):
                with self.subTest(module=case.__name__, size=len(raw), state_delta=delta):
                    returned, packet, arena, binding, _ = case.vm_bytes(raw, state_delta=delta)
                    self.assertEqual(returned, case.result.ABI)
                    with self.assertRaises(case.result.ResultProtocolError):
                        case.result.decode_result(packet, arena, returned, binding)

    def test_short_arena_and_simultaneously_short_state_remain_protocol_failures(self):
        for case, raw in self.cases():
            for state_delta, arena_delta in ((0, -1), (-1, -1)):
                with self.subTest(module=case.__name__, size=len(raw), state_delta=state_delta):
                    returned, packet, arena, binding, _ = case.vm_bytes(
                        raw, state_delta=state_delta, arena_delta=arena_delta
                    )
                    self.assertEqual(returned, case.result.ABI)
                    with self.assertRaises(case.result.ResultProtocolError):
                        case.result.decode_result(packet, arena, returned, binding)


if __name__ == "__main__":
    unittest.main()
