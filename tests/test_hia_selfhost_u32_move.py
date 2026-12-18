"""Explicit instruction-range and complete independent executor controls."""
from pathlib import Path
import tempfile
import unittest

from tools.qualify_hia_selfhost_u32_move import decoder_controls, qualify


class SelfhostU32MoveTests(unittest.TestCase):
    def test_only_exact_explicit_normalization_is_decoded(self):
        result = decoder_controls()
        self.assertEqual(result["modrm_accepted"], [0xc0])
        self.assertEqual(len(result["modrm_refused"]), 255)

    def test_actual_executor_preserves_flags_other_registers_and_zero_extends(self):
        with tempfile.TemporaryDirectory(prefix="hia-u32-move-controls-") as temporary:
            result = qualify(Path(temporary) / "symbolic", native=False)
        self.assertEqual(result["status"], "PASS")
        obligations = result["symbolic"]["obligations"]
        self.assertEqual(len(obligations), 29)
        self.assertEqual(sum(row["result"] == "sat" for row in obligations), 4)
        self.assertEqual(sum(row["result"] == "unsat" for row in obligations), 25)
        self.assertFalse(result["whole_core_program_proved"])
        self.assertFalse(result["runtime_mcp_qualified"])


if __name__ == "__main__":
    unittest.main()
