"""Hosted ordinary arithmetic for representable results only.

No invalid inputs, native execution, external calls, or failure paths
are exercised.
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

_BINARY = (("add", operator.add), ("sub", operator.sub), ("mul", operator.mul))


def _population(width, signed):
    half = 2 ** (width - 1)
    if signed:
        return (-half, -half + 1, -3, -2, -1, 0, 1, 2, 3, half - 2, half - 1)
    return (0, 1, 2, 3, half - 1, half, half + 1, 2 * half - 2, 2 * half - 1)


def _function(typ, name, arity):
    params = [{"name": n, "type": typ} for n in ("a", "b")[:arity]]
    return {
        "name": name,
        "params": params,
        "returns": [typ],
        "effects": ["trap"],
        "entry": "entry",
        "blocks": [{
            "id": "entry", "params": params,
            "ops": [{
                "op": "int." + name + ".checked",
                "args": [p["name"] for p in params],
                "out": [{"name": "r", "type": typ}],
                "attrs": {},
            }],
            "term": {"op": "ret", "values": ["r"]},
        }],
    }


class ScalarCheckedArithmeticReferenceTests(unittest.TestCase):
    def test_representable_results(self):
        counts = dict.fromkeys(("add", "sub", "mul", "neg"), 0)
        for typ, width, signed in _WIDTHS:
            half = 2 ** (width - 1)
            low, high = (-half, half - 1) if signed else (0, 2 * half - 1)
            values = _population(width, signed)
            self.assertEqual(len(set(values)), 11 if signed else 9)
            program = verify_program({
                "schema": "hepta.hia.program.v1",
                "module": "checked_arithmetic_reference",
                "functions": [_function(typ, name, 2) for name, _ in _BINARY]
                + [_function(typ, "neg", 1)],
            })
            for name, oracle in _BINARY + (("neg", operator.neg),):
                arity = 1 if name == "neg" else 2
                for args in product(values, repeat=arity):
                    expected = oracle(*args)
                    if not low <= expected <= high:
                        continue
                    with self.subTest(typ=typ, action=name, args=args):
                        observation = execute_program(program, name, list(args))
                        self.assertEqual(observation["status"], "returned")
                        self.assertEqual(observation["result"], expected)
                        self.assertEqual(observation["values"], [expected])
                        self.assertIs(type(observation["result"]), int)
                        self.assertIs(type(observation["values"][0]), int)
                        counts[name] += 1

        self.assertEqual(counts, {"add": 710, "sub": 690, "mul": 545, "neg": 55})


if __name__ == "__main__":
    unittest.main()
