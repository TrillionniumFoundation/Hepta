"""Finite hosted modular arithmetic over all integer scalar widths.

Only successful ordinary mathematical scalar operations are exercised.
"""
from itertools import product
import operator
import unittest

from hepta.hia_program import verify_program
from hepta.hia_program_runtime import execute_program


_WIDTHS = tuple(
    (sign + str(width), width, sign == "i")
    for width in (8, 16, 32, 64)
    for sign in ("i", "u")
) + (("isize", 64, True), ("usize", 64, False))

_OPERATIONS = (
    ("add", operator.add),
    ("sub", operator.sub),
    ("mul", operator.mul),
)


def _samples(width, signed):
    half = 2 ** (width - 1)
    if signed:
        return (-half, -half + 1, -1, 0, 1, half - 2, half - 1)
    return (0, 1, half - 1, half, half + 1, 2 * half - 2, 2 * half - 1)


def _mathematical_wrap(value, width, signed):
    modulus = 2 ** width
    low = -(modulus // 2) if signed else 0
    return low + (value - low) % modulus


def _program(typ):
    params = [{"name": "a", "type": typ}, {"name": "b", "type": typ}]
    functions = []
    for action, _ in _OPERATIONS:
        functions.append({
            "name": action,
            "params": params,
            "returns": [typ],
            "effects": [],
            "entry": "entry",
            "blocks": [{
                "id": "entry",
                "params": params,
                "ops": [{
                    "op": "int." + action + ".wrap",
                    "args": ["a", "b"],
                    "out": [{"name": "r", "type": typ}],
                    "attrs": {},
                }],
                "term": {"op": "ret", "values": ["r"]},
            }],
        })
    return verify_program({
        "schema": "hepta.hia.program.v1",
        "module": "wrap_arithmetic_reference",
        "functions": functions,
    })


class ScalarWrapArithmeticReferenceTests(unittest.TestCase):
    def test_boundary_cross_product(self):
        observations = 0
        for typ, width, signed in _WIDTHS:
            program = _program(typ)
            samples = _samples(width, signed)
            self.assertEqual(len(set(samples)), 7)

            for a, b in product(samples, repeat=2):
                for action, oracle in _OPERATIONS:
                    with self.subTest(typ=typ, action=action, a=a, b=b):
                        expected = _mathematical_wrap(
                            oracle(a, b), width, signed
                        )
                        result = execute_program(program, action, [a, b])
                        self.assertEqual(result["status"], "returned")
                        self.assertEqual(result["result"], expected)
                        self.assertEqual(result["values"], [expected])
                        self.assertIs(type(result["result"]), int)
                        self.assertIs(type(result["values"][0]), int)
                        observations += 1

        self.assertEqual(observations, 1470)


if __name__ == "__main__":
    unittest.main()
