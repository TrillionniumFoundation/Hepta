"""Finite hosted scalar mathematics over every legal integer shift count.

Only successful scalar operations are exercised. No native execution or
external operations are involved.
"""
import unittest

from hepta.hia_program import verify_program
from hepta.hia_program_runtime import execute_program


_WIDTHS = tuple(
    (sign + str(width), width, sign == "i")
    for width in (8, 16, 32, 64)
    for sign in ("i", "u")
) + (("isize", 64, True), ("usize", 64, False))


def _interpret(residue, width, signed):
    modulus = 2 ** width
    if signed and residue >= modulus // 2:
        return residue - modulus
    return residue


def _samples(width, signed):
    modulus = 2 ** width
    half = modulus // 2
    patterns = (0, 1, half - 1, half, modulus - 2, modulus - 1)
    return tuple(_interpret(v, width, signed) for v in patterns)


def _program(typ):
    params = [{"name": "a", "type": typ}, {"name": "count", "type": typ}]

    def function(name, opcode):
        return {
            "name": name,
            "params": params,
            "returns": [typ],
            "effects": ["trap"],
            "entry": "entry",
            "blocks": [{
                "id": "entry",
                "params": params,
                "ops": [{
                    "op": opcode,
                    "args": ["a", "count"],
                    "out": [{"name": "r", "type": typ}],
                    "attrs": {},
                }],
                "term": {"op": "ret", "values": ["r"]},
            }],
        }

    return verify_program({
        "schema": "hepta.hia.program.v1",
        "module": "shift_counts_reference",
        "functions": [
            function("left", "int.shl.checked"),
            function("right", "int.shr.checked"),
        ],
    })


class ScalarShiftCountsReferenceTests(unittest.TestCase):
    def test_every_legal_count_at_signed_and_unsigned_boundaries(self):
        observations = 0
        for typ, width, signed in _WIDTHS:
            program = _program(typ)
            samples = _samples(width, signed)
            self.assertEqual(len(set(samples)), 6)

            for count in range(width):
                factor = 2 ** count
                for value in samples:
                    left = _interpret(
                        (value * factor) % (2 ** width),
                        width,
                        signed,
                    )
                    right = value // factor

                    for fn, expected in (("left", left), ("right", right)):
                        with self.subTest(
                            typ=typ, fn=fn, count=count, value=value
                        ):
                            result = execute_program(
                                program, fn, [value, count]
                            )
                            self.assertEqual(result["status"], "returned")
                            self.assertEqual(result["result"], expected)
                            self.assertEqual(result["values"], [expected])
                            self.assertIs(type(result["result"]), int)
                            self.assertIs(type(result["values"][0]), int)
                            observations += 1

        self.assertEqual(observations, 4416)


if __name__ == "__main__":
    unittest.main()
