"""Core graph partition, explicit export order and CLI wire selection."""
from pathlib import Path
import unittest

from hepta.cli import _admit_cli_input
from hepta.hia_agent_assembly import assemble_program, render_assembly
from hepta.hia_program import verify_program
from tools.hia_closed_units import split


def pair_source(operations):
    lines = ["hia-asm.v1 hepta.hia.program.v8 closed_pair", "exports(zeta,alpha)"]
    for prefix, op in (("alpha", "sub"), ("zeta", "add")):
        left = operations
        i = 0
        while left:
            name = prefix if not i else f"{prefix}_{i}"
            size = min(1000, left)
            left -= size
            lines.extend([f"fn {name}(a:u32,b:u32) -> (u32) effects() entry(begin)",
                          "block begin(a:u32,b:u32)"])
            arg = "a"
            for j in range(size - int(bool(left))):
                lines.append(f"  r{j}:u32 = int.{op}.wrap({arg},b)")
                arg = f"r{j}"
            if left:
                lines.append(f'  answer:u32 = call({arg},b) {{"function":"{prefix}_{i+1}"}}')
                arg = "answer"
            lines.extend([f"  ret({arg})", "end"])
            i += 1
    return "\n".join(lines) + "\n"


class ClosedUnitTests(unittest.TestCase):
    def test_wires_preserve_explicit_export_order(self):
        program = _admit_cli_input(pair_source(2).encode())
        self.assertEqual(program.as_dict()["exports"], ["zeta", "alpha"])
        import json
        self.assertEqual(_admit_cli_input(json.dumps(program.as_dict()).encode()).sha256, program.sha256)
        with self.assertRaises(ValueError):
            _admit_cli_input(b"hia-asm.v999 invalid")

    def test_components_fit_or_refuse_without_cutting_calls(self):
        p = assemble_program(pair_source(1002))
        self.assertEqual([size for size, _ in split(p)], [2004])
        parts = split(p, budget=1002)
        self.assertEqual([size for size, _ in parts], [1002, 1002])
        self.assertEqual([part.as_dict()["exports"] for _, part in parts], [["zeta"], ["alpha"]])
        with self.assertRaisesRegex(ValueError, "indivisible"):
            split(p, budget=1001)
        for invalid in (True, 0, 8577):
            with self.assertRaises(ValueError):
                split(p, budget=invalid)

    def test_more_than_8192_in_two_units(self):
        p = assemble_program(pair_source(4608))
        self.assertEqual([size for size, _ in split(p)], [4608, 4608])
