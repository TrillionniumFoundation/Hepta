"""Adversarial packet and semantic controls for the new isolated proof component."""
import itertools
from pathlib import Path
import struct
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tools.hia_resolution_kernel_reference import (
    InvalidCertificate, MAX_VARIABLES, Resolution, check,
    encode_certificate, encode_formula, parse_formula,
)


def model(clause, bits):
    # Independent truth-table semantics; no verifier helper is used here.
    return any(bool(bits[(literal // 2) - 1]) != bool(literal % 2)
               for literal in clause)


class ResolutionKernelControls(unittest.TestCase):
    def example(self):
        raw = encode_formula(2, ((2, 4), (3, 4), (2, 5), (3, 5)))
        formula = parse_formula(raw)
        proof = encode_certificate(formula, (
            Resolution(0, 1, 1, (4,)), Resolution(2, 3, 1, (5,)),
            Resolution(4, 5, 2, ()),
        ), 6)
        return raw, proof

    def test_real_three_resolution_refutation(self):
        raw, proof = self.example()
        result = check(raw, proof)
        self.assertEqual(result.initial_clauses, 4)
        self.assertEqual(result.checked_resolutions, 3)
        self.assertEqual(result.final_clause, 6)
        for assignment in itertools.product((False, True), repeat=2):
            self.assertFalse(all(model(c, assignment) for c in parse_formula(raw).clauses))

    def test_exact_initial_bytes_include_order_and_duplicates(self):
        raw, proof = self.example()
        for changed in (encode_formula(2, ((3, 4), (2, 4), (2, 5), (3, 5))),
                        encode_formula(2, ((2, 2, 4), (3, 4), (2, 5), (3, 5))),
                        encode_formula(2, ((2, 4), (2, 4), (2, 5), (3, 5)))):
            with self.assertRaisesRegex(InvalidCertificate, "identity differs"):
                check(changed, proof)

    def test_empty_initial_clause_and_empty_formula_are_distinct(self):
        raw = encode_formula(0, ((),))
        check(raw, encode_certificate(parse_formula(raw), (), 0))
        empty = encode_formula(0, ())
        with self.assertRaisesRegex(InvalidCertificate, "final clause"):
            check(empty, encode_certificate(parse_formula(empty), (), 0))

    def test_every_truncation_and_trailing_byte_is_refused(self):
        raw, proof = self.example()
        for end in range(len(proof)):
            with self.subTest(end=end), self.assertRaises(InvalidCertificate):
                check(raw, proof[:end])
        for changed in (proof + b"\0", proof[:56] + struct.pack("<Q", 1) + proof[64:],
                        proof[:40] + struct.pack("<Q", 4) + proof[48:]):
            with self.assertRaises(InvalidCertificate):
                check(raw, changed)
        for end in range(len(raw)):
            with self.subTest(formula_end=end), self.assertRaises(InvalidCertificate):
                check(raw[:end], proof)

    def test_current_future_and_missing_parents_are_refused(self):
        raw, proof = self.example()
        for parent in (4, 5, 6, (1 << 64) - 1):
            for at in (64, 72):
                altered = proof[:at] + struct.pack("<Q", parent) + proof[at + 8:]
                with self.subTest(parent=parent, at=at), self.assertRaisesRegex(
                        InvalidCertificate, "parent"):
                    check(raw, altered)

    def test_unused_bad_steps_cannot_hide_after_initial_contradiction(self):
        raw = encode_formula(1, ((), (2,), (3,)))
        proof = encode_certificate(parse_formula(raw), (Resolution(1, 2, 1, (2,)),), 0)
        with self.assertRaisesRegex(InvalidCertificate, "resolvent differs"):
            check(raw, proof)

    def test_duplicate_removal_and_order_change_preserve_resolution(self):
        raw = encode_formula(2, ((2, 4, 4), (3, 4), (5,)))
        for claim in ((4,), (4, 4), (4, 4, 4)):
            proof = encode_certificate(parse_formula(raw), (
                Resolution(0, 1, 1, claim), Resolution(3, 2, 2, ()),
            ), 4)
            check(raw, proof)
        malformed = encode_certificate(parse_formula(raw), (
            Resolution(0, 1, 1, ()),
        ), 3)
        with self.assertRaisesRegex(InvalidCertificate, "resolvent differs"):
            check(raw, malformed)

    def test_literal_bounds_and_immutable_wire_inputs(self):
        raw = encode_formula(MAX_VARIABLES, (((MAX_VARIABLES << 1),),
                                             ((MAX_VARIABLES << 1) | 1,)))
        proof = encode_certificate(parse_formula(raw),
                                   (Resolution(0, 1, MAX_VARIABLES, ()),), 2)
        check(raw, proof)
        for value in (True, -1, MAX_VARIABLES + 1):
            with self.assertRaises(InvalidCertificate):
                encode_formula(value, ())
        for value in (0, 1, 4, True, -1):
            with self.assertRaises(InvalidCertificate):
                encode_formula(1, ((value,),))
        for a, b in ((bytearray(raw), proof), (raw, bytearray(proof))):
            with self.assertRaises(InvalidCertificate):
                check(a, b)

    def test_all_three_variable_parent_pairs_reject_false_empty_claims(self):
        literals = tuple(range(2, 8))
        clauses = tuple(tuple(lit for bit, lit in enumerate(literals) if mask & (1 << bit))
                        for mask in range(1 << len(literals)))
        accepted = 0
        for left, right in itertools.product(clauses, repeat=2):
            raw = encode_formula(3, (left, right))
            formula = parse_formula(raw)
            for pivot in (1, 2, 3):
                proof = encode_certificate(formula, (Resolution(0, 1, pivot, ()),), 2)
                try:
                    check(raw, proof)
                except InvalidCertificate:
                    continue
                accepted += 1
                # Exhaust every valuation using only the independent semantics.
                for bits in itertools.product((False, True), repeat=3):
                    self.assertFalse(model(left, bits) and model(right, bits),
                                     (left, right, pivot, bits))
        self.assertEqual(accepted, 3)


if __name__ == "__main__":
    unittest.main(verbosity=2)
