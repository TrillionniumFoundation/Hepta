"""Finite pure scalar cast conformance over every integer type pair.

Only mathematically valid scalar inputs and successful checked casts
are exercised. No native backend or external operations are involved.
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


def _bounds(width, signed):
    if signed:
        magnitude = 2 ** (width - 1)
        return -magnitude, magnitude - 1
    return 0, 2 ** width - 1


def _program(source, destination, mode):
    params = [{"name": "a", "type": source}]
    return verify_program({
        "schema": "hepta.hia.program.v1",
        "module": "cast_matrix_reference",
        "functions": [{
            "name": "convert",
            "params": params,
            "returns": [destination],
            "effects": ["trap"] if mode == "checked" else [],
            "entry": "entry",
            "blocks": [{
                "id": "entry",
                "params": params,
                "ops": [{
                    "op": "int.cast",
                    "args": ["a"],
                    "out": [{"name": "r", "type": destination}],
                    "attrs": {"mode": mode},
                }],
                "term": {"op": "ret", "values": ["r"]},
            }],
        }],
    })


def _source_samples(width, signed):
    magnitude = 2 ** (width - 1)
    if signed:
        return {
            -magnitude, -magnitude + 1, -1, 0, 1,
            magnitude - 2, magnitude - 1,
        }
    return {
        0, 1, magnitude - 1, magnitude, magnitude + 1,
        2 * magnitude - 2, 2 * magnitude - 1,
    }


def _wrap_oracle(value, width, signed):
    modulus = 2 ** width
    residue = value % modulus
    if signed and residue >= modulus // 2:
        return residue - modulus
    return residue


class ScalarCastMatrixReferenceTests(unittest.TestCase):
    def _assert_result(self, program, value, expected):
        result = execute_program(program, "convert", [value])
        self.assertEqual(result["status"], "returned")
        self.assertEqual(result["result"], expected)
        self.assertIs(type(result["result"]), int)
        self.assertEqual(result["values"], [expected])
        self.assertIs(type(result["values"][0]), int)

    def test_wrapping_casts_at_integer_boundaries(self):
        pairs = observations = 0
        for source, destination in product(_WIDTHS, repeat=2):
            src, sw, ss = source
            dst, dw, ds = destination
            source_low, source_high = _bounds(sw, ss)
            destination_low, destination_high = _bounds(dw, ds)
            samples = _source_samples(sw, ss)
            for value in (destination_low - 1, destination_high + 1):
                if source_low <= value <= source_high:
                    samples.add(value)

            program = _program(src, dst, "wrap")
            pairs += 1
            for value in sorted(samples):
                with self.subTest(source=src, destination=dst, value=value):
                    self._assert_result(
                        program, value, _wrap_oracle(value, dw, ds)
                    )
                    observations += 1

        self.assertEqual(pairs, 100)
        self.assertEqual(observations, 745)

    def test_checked_casts_within_shared_integer_domain(self):
        pairs = observations = 0
        for source, destination in product(_WIDTHS, repeat=2):
            src, sw, ss = source
            dst, dw, ds = destination
            source_low, source_high = _bounds(sw, ss)
            destination_low, destination_high = _bounds(dw, ds)
            low = max(source_low, destination_low)
            high = min(source_high, destination_high)
            samples = {0, 1, high // 2, high - 1, high}
            if low < 0:
                samples.update((low, low + 1, -1))

            program = _program(src, dst, "checked")
            pairs += 1
            for value in sorted(samples):
                with self.subTest(source=src, destination=dst, value=value):
                    self.assertLessEqual(low, value)
                    self.assertLessEqual(value, high)
                    self._assert_result(program, value, value)
                    observations += 1

        self.assertEqual(pairs, 100)
        self.assertEqual(observations, 575)


if __name__ == "__main__":
    unittest.main()
