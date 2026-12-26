"""Fixed-width bitwise and Boolean truth tables for the hosted HIA reference.

This finite arithmetic check exercises no native backend or host calls.
"""
from itertools import product
import unittest

from hepta.hia_program import verify_program
from hepta.hia_program_runtime import execute_program


_TYPES = tuple((sign + str(width), width, sign == "i")
               for width in (8, 16, 32, 64) for sign in ("i", "u")) + (
                   ("isize", 64, True), ("usize", 64, False))
_BIT_TABLES = {
    "not": (1, 0),
    "and": (0, 0, 0, 1),
    "or": (0, 1, 1, 1),
    "xor": (0, 1, 1, 0),
}


def _program(typ, op, arity):
    params = [{"name": name, "type": typ} for name in ("a", "b")[:arity]]
    return verify_program({
        "schema": "hepta.hia.program.v1", "module": "bit_truth_reference",
        "functions": [{"name": "calculate", "params": params,
                       "returns": [typ], "effects": [], "entry": "entry",
                       "blocks": [{"id": "entry", "params": params,
                                   "ops": [{"op": op,
                                            "args": [p["name"] for p in params],
                                            "out": [{"name": "r", "type": typ}],
                                            "attrs": {}}],
                                   "term": {"op": "ret", "values": ["r"]}}]}]})


def _decode(value, width, signed):
    modulus = 2 ** width
    return value - modulus if signed and value >= modulus // 2 else value


def _patterns(width, signed):
    modulus = 2 ** width
    alternating = sum(2 ** i for i in range(0, width, 2))
    unsigned = (0, 1, 2, modulus - 1, modulus - 2,
                modulus // 2, modulus // 2 - 1, modulus // 2 + 1,
                alternating, modulus - 1 - alternating)
    return tuple(_decode(v, width, signed) for v in unsigned)


def _oracle(width, signed, operation, args):
    """Per-digit truth tables, without Python bitwise operators."""
    residues = [a % (2 ** width) for a in args]
    table = _BIT_TABLES[operation]
    value = 0
    for i in range(width):
        place = 2 ** i
        digits = [a // place % 2 for a in residues]
        index = digits[0] if len(digits) == 1 else 2 * digits[0] + digits[1]
        value += place * table[index]
    return _decode(value, width, signed)


class ScalarBitTruthReferenceTests(unittest.TestCase):
    def test_integer_bitwise_truth_tables_at_every_width(self):
        observations = 0
        for typ, width, signed in _TYPES:
            patterns = _patterns(width, signed)
            self.assertEqual(len(set(patterns)), 10)
            for operation in _BIT_TABLES:
                arity = 1 if operation == "not" else 2
                program = _program(typ, "bit." + operation, arity)
                for args in product(patterns, repeat=arity):
                    with self.subTest(typ=typ, op=operation, args=args):
                        expected = _oracle(width, signed, operation, args)
                        actual = execute_program(program, "calculate", list(args))
                        self.assertEqual(actual["status"], "returned")
                        self.assertEqual(actual["result"], expected)
                        self.assertEqual(actual["values"], [expected])
                        self.assertIs(type(actual["result"]), int)
                        self.assertIs(type(actual["values"][0]), int)
                        observations += 1
        self.assertEqual(observations, 3100)

    def test_boolean_truth_tables(self):
        observations = 0
        for operation in ("not", "and", "or"):
            arity = 1 if operation == "not" else 2
            program = _program("bool", "bool." + operation, arity)
            for args in product((False, True), repeat=arity):
                with self.subTest(op=operation, args=args):
                    index = int(args[0]) if arity == 1 else 2 * int(args[0]) + int(args[1])
                    expected = bool(_BIT_TABLES[operation][index])
                    actual = execute_program(program, "calculate", list(args))
                    self.assertEqual(actual["status"], "returned")
                    self.assertIs(actual["result"], expected)
                    self.assertEqual(actual["values"], [expected])
                    self.assertIs(type(actual["values"][0]), bool)
                    observations += 1
        self.assertEqual(observations, 10)


if __name__ == "__main__":
    unittest.main()
