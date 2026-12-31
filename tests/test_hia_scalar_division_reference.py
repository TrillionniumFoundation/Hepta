"""Finite hosted integer division and remainder mathematical references.

Only nonzero divisors and representable quotient/remainder results are
exercised. No native execution or external operations are involved.
"""
from itertools import product
import unittest

from hepta.hia_program import verify_program
from hepta.hia_program_runtime import execute_program


_WIDTHS = tuple(
    (sign + str(width), width, sign == "i")
    for width in (8, 16, 32, 64)
    for sign in ("i", "u")
) + (("isize", 64, True), ("usize", 64, False))


def _samples(width, signed):
    half = 2 ** (width - 1)
    if signed:
        return (
            -half, -half + 1, -7, -3, -2, -1,
            0, 1, 2, 3, 7, half - 1,
        )
    return (
        0, 1, 2, 3, 7, half - 1,
        half, half + 1, 2 * half - 2, 2 * half - 1,
    )


def _program(typ):
    params = [{"name": "a", "type": typ}, {"name": "b", "type": typ}]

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
                    "args": ["a", "b"],
                    "out": [{"name": "r", "type": typ}],
                    "attrs": {},
                }],
                "term": {"op": "ret", "values": ["r"]},
            }],
        }

    return verify_program({
        "schema": "hepta.hia.program.v1",
        "module": "division_reference",
        "functions": [
            function("quotient", "int.div.checked"),
            function("remainder", "int.rem.checked"),
        ],
    })


class ScalarDivisionReferenceTests(unittest.TestCase):
    def test_representable_division_and_remainder(self):
        pairs = observations = 0
        for typ, width, signed in _WIDTHS:
            low = -(2 ** (width - 1)) if signed else 0
            high = 2 ** (width - int(signed)) - 1
            values = _samples(width, signed)
            self.assertEqual(len(set(values)), 12 if signed else 10)
            program = _program(typ)

            for a, b in product(values, repeat=2):
                if b == 0:
                    continue

                magnitude, _ = divmod(abs(a), abs(b))
                quotient = -magnitude if (a < 0) != (b < 0) else magnitude
                remainder = a - quotient * b

                if not low <= quotient <= high:
                    continue

                self.assertLessEqual(low, remainder)
                self.assertLessEqual(remainder, high)
                pairs += 1

                for fn, expected in (
                    ("quotient", quotient), ("remainder", remainder)
                ):
                    with self.subTest(typ=typ, fn=fn, a=a, b=b):
                        result = execute_program(program, fn, [a, b])
                        self.assertEqual(result["status"], "returned")
                        self.assertEqual(result["result"], expected)
                        self.assertEqual(result["values"], [expected])
                        self.assertIs(type(result["result"]), int)
                        self.assertIs(type(result["values"][0]), int)
                        observations += 1

        self.assertEqual(pairs, 1105)
        self.assertEqual(observations, 2210)


if __name__ == "__main__":
    unittest.main()
