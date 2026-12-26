"""Finite pure reference comparison tests over signed and unsigned boundaries.

No native compiler or runtime selection is exercised.
"""
from itertools import product
import operator
import unittest

from hepta.hia_program import verify_program
from hepta.hia_program_runtime import execute_program


_WIDTHS = tuple((sign + str(width), width, sign == "i")
                for width in (8, 16, 32, 64) for sign in ("i", "u")) + (
                    ("isize", 64, True), ("usize", 64, False))
_OPERATORS = (("eq", operator.eq), ("ne", operator.ne),
              ("lt", operator.lt), ("le", operator.le),
              ("gt", operator.gt), ("ge", operator.ge))


def _program(typ, comparison):
    params = [{"name": "a", "type": typ}, {"name": "b", "type": typ}]
    return verify_program({
        "schema": "hepta.hia.program.v1", "module": "comparison_reference",
        "functions": [{"name": "compare", "params": params,
                       "returns": ["bool"], "effects": [], "entry": "entry",
                       "blocks": [{"id": "entry", "params": params,
                                   "ops": [{"op": "compare." + comparison,
                                            "args": ["a", "b"],
                                            "out": [{"name": "r", "type": "bool"}],
                                            "attrs": {}}],
                                   "term": {"op": "ret", "values": ["r"]}}]}]})


def _boundary_values(width, signed):
    magnitude = 1 << (width - 1)
    if signed:
        return (-magnitude, -magnitude + 1, -1, 0, 1,
                magnitude - 2, magnitude - 1)
    return (0, 1, magnitude - 1, magnitude, 2 * magnitude - 2,
            2 * magnitude - 1)


class ScalarComparisonReferenceTests(unittest.TestCase):
    def test_order_and_equality_at_every_integer_width(self):
        observations = 0
        for typ, width, signed in _WIDTHS:
            values = _boundary_values(width, signed)
            for spelling, oracle in _OPERATORS:
                checked = _program(typ, spelling)
                for left, right in product(values, repeat=2):
                    with self.subTest(typ=typ, operation=spelling,
                                      left=left, right=right):
                        expected = oracle(left, right)
                        result = execute_program(checked, "compare", [left, right])
                        self.assertEqual(result["status"], "returned")
                        self.assertIs(result["result"], expected)
                        self.assertEqual(result["values"], [expected])
                        self.assertIs(type(result["values"][0]), bool)
                        observations += 1
        self.assertEqual(observations, 2550)

    def test_boolean_equality_truth_table(self):
        observations = 0
        for spelling, oracle in _OPERATORS[:2]:
            checked = _program("bool", spelling)
            for left, right in product((False, True), repeat=2):
                with self.subTest(operation=spelling, left=left, right=right):
                    expected = oracle(left, right)
                    result = execute_program(checked, "compare", [left, right])
                    self.assertEqual(result["status"], "returned")
                    self.assertIs(result["result"], expected)
                    self.assertEqual(result["values"], [expected])
                    self.assertIs(type(result["values"][0]), bool)
                    observations += 1
        self.assertEqual(observations, 8)


if __name__ == "__main__":
    unittest.main()
