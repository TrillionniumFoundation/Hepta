"""Independent decoding and refinement controls for the finite comparison profile."""
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path[:0] = [str(HERE), str(ROOT)]

from hepta.hia_agent_assembly import assemble_program
from pair12_model import compare, decode

MINIMUM = bytes.fromhex("1f00016b0030811ac0035fd6")


class ArmPairModelTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = (ROOT / "benchmarks/hia_checked_plan/minimum.hepta").read_bytes()
        cls.core = assemble_program(cls.source)

    def test_extra_bytes_registers_and_other_instructions_refused(self):
        for raw in (MINIMUM[:-1], MINIMUM + bytes(4), bytearray(MINIMUM), bytes(12),
                    bytes.fromhex("1f0001eb0030811ac0035fd6"),  # CMP X0,X1
                    bytes.fromhex("1f00016b0030819ac0035fd6"),  # CSEL X0,X0,X1,LO
                    bytes.fromhex("1f00016b00b0811ac0035fd6"),  # signed LT
                    bytes.fromhex("1f00016b0030801ac0035fd6"),  # twice W0
                    bytes.fromhex("1f00016b0130811ac0035fd6"),  # destination W1
                    bytes.fromhex("1f00016b0030811a00005fd6")):  # RET X0
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                decode(raw)

    def test_source_rewrite_and_wrong_direction(self):
        self.assertIsNone(compare(self.core, MINIMUM))
        self.assertIsNone(compare(assemble_program(self.source.replace(b"compare.lt", b"compare.le")),
                                  MINIMUM))
        witness = compare(self.core, bytes.fromhex("1f00016b2030801ac0035fd6"))
        self.assertIsNotNone(witness)
        self.assertNotEqual(witness[0] & 0xffffffff, witness[1] & 0xffffffff)

    def test_comparison_must_consume_the_original_arguments(self):
        other = assemble_program(self.source.replace(b"compare.lt(x,y)", b"compare.lt(y,x)"))
        with self.assertRaisesRegex(ValueError, "unsupported original graph"):
            compare(other, MINIMUM)


if __name__ == "__main__":
    unittest.main()
