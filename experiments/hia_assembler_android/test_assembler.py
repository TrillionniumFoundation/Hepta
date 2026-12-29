"""Portable source, layout, entry and refusal checks. No target code is executed."""
from pathlib import Path
import struct
import sys
from types import SimpleNamespace
import unittest
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from experiments.hia_assembler_android import build as asm


class AndroidAssemblerTests(unittest.TestCase):
    def test_hia_packer_and_independent_product_identity(self):
        _, packer, frontend, core, *_ = asm.inputs()
        self.assertEqual(asm.caller.assembly(asm.driver.cold), packer)
        a, b = (asm.driver.reference(src)[0][2] for src in (frontend, core))
        product = asm.caller.oracle(asm.driver.layout, a, b)
        self.assertEqual(asm.pin(product), asm.PRODUCT)
        self.assertEqual(len(product), 720896)
        self.assertEqual(product[8192:8192 + len(a + b)], a + b)
        self.assertEqual(struct.unpack_from("<HHIQ", product, 16), (2, 183, 1, 0x4000f0))
        self.assertEqual(struct.unpack_from("<H", product, 56)[0], 3)
        segments = [struct.unpack_from("<II6Q", product, 64 + i * 56) for i in range(3)]
        self.assertEqual([x[:2] for x in segments], [(1, 5), (1, 6), (0x6474e551, 6)])
        self.assertEqual(segments[0][5], 8192 + len(a + b))
        self.assertEqual(segments[0][7], 65536)
        self.assertLessEqual(segments[0][3] + segments[0][6], segments[1][3])
        self.assertGreaterEqual(segments[1][3] + segments[1][6], asm.caller.CORE_WORK + asm.caller.CAP)
        with self.assertRaises(ValueError):
            asm.caller.oracle(asm.driver.layout, a[:-8], a[-8:] + b)

    def test_stage_and_workspace_separation(self):
        c = asm.caller
        ranges = [(c.SOURCE, c.CAP + 1), (c.EXPANDED, c.CAP), (c.OUTPUT, c.CAP),
                  (c.FRONT_WORK, 128), (c.CORE_WORK, c.CAP)]
        for (address, length), (next_address, _) in zip(ranges, ranges[1:]):
            self.assertLessEqual(address + length, next_address)
        self.assertEqual([d for op, d, _, _ in c.program() if op == "blr"], [9, 9])
        self.assertEqual((c.FRONT + c.CORE) % 8, 0)

    def test_wrong_machine_output_never_passes(self):
        def bad(raw, args):
            return SimpleNamespace(returncode=0, stdout=b"wrong", stderr=b"")
        with TemporaryDirectory() as directory:
            with self.assertRaisesRegex(ValueError, "wrong x86 bytes"):
                asm.check_cli(bad, Path(directory))
            self.assertFalse(list(Path(directory).iterdir()))

    def test_standalone_cases_cover_the_original_refusals(self):
        cases = list(asm.test_cases())
        self.assertEqual(len(cases), 14)
        self.assertEqual({k for k, _, _, rc in cases if not rc}, set(asm.EXPECTED))
        self.assertEqual([rc for _, _, _, rc in cases if rc], [64, 2, 2, 2, 2, 2, 2, 3])
        self.assertEqual(len(cases[-1][1]), (1 << 20) + 1)


if __name__ == "__main__":
    unittest.main()
