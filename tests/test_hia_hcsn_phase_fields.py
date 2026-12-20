"""Prepared native-phase component regressions using the original v11 VM gate.

These are meaningful domain/order/ABI tests, not a whole166 or libm qualifier.
They do not skip missing v11 and do not substitute a host result for an HIA call.
No tests have run in the source preparation.
"""
from __future__ import annotations

from fractions import Fraction
from pathlib import Path
import unittest

from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program import HIAProgramRejected
from hepta.hia_f64_reference import add_bits
from tools.hia_hcsn_phase_reference import (
    CACHE_ABSOLUTE_BOUND, BOUNDARY_ABSOLUTE_BOUND, MAGIC,
    packed, unpacked, kappa_word, cache_reference, boundary_reference,
    phase_frame, boundary_frame, certify_cache, certify_boundary,
)
from tests.test_hia_hcsn_law_step import SIGN, ZERO, invoke, word, state_with_age, sub
from tests.test_hia_hcsn_projection_subset import (
    fixture, projection_frame, reference_projection, invoke_subset,
)

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "examples/hia_f64/hcsn_phase_cache_boundary_v1.hepta"


def invoke_phase(raw, operation, **options):
    output, scratch = (736, 736) if operation == 1 else (192, 192)
    return invoke(raw, output_bytes=options.pop("output_bytes", output),
                  scratch_bytes=options.pop("scratch_bytes", scratch),
                  source=options.pop("source", SOURCE.read_bytes()), **options)


def accepted_boundary_states():
    middle = state_with_age()
    extremes = state_with_age(age=7)
    extremes[:8] = list(map(word, (-0.45,-0.425,-0.35,-0.3,-0.25,-0.15,-0.075,-0.05)))
    tolerance = state_with_age(age=3)
    lo = sub(word(-0.45), word(2e-14))
    hi = add_bits(word(-0.05), word(2e-14))
    tolerance[:8] = [lo, hi, lo, hi, word(-0.45), word(-0.05),
                     word(-0.25), word(-0.3)]
    return (middle, extremes, tolerance)


class HcsnNativePhaseTests(unittest.TestCase):
    def test_full_92_word_cache_matches_independent_word_order(self):
        raw = phase_frame()
        status, (after, output, _) = invoke_phase(raw, 1)
        self.assertEqual(status, ("returned", 0))
        self.assertEqual(after, raw)
        expected, calls = cache_reference()
        self.assertEqual(len(calls), 50)
        self.assertEqual(unpacked(output), expected)
        self.assertEqual(len(output), 736)

    def test_cache_scalar_and_exact_real_component_certificates(self):
        status, (_, output, _) = invoke_phase(phase_frame(), 1)
        self.assertEqual(status, ("returned", 0))
        proof = certify_cache(unpacked(output))
        self.assertEqual(len(proof["words"]), 92)
        self.assertEqual(len(proof["local_scalar_proofs"]), 50)
        self.assertEqual(CACHE_ABSOLUTE_BOUND, Fraction(1, 1 << 40))
        self.assertFalse(proof["original_libm_bit_equivalence"])
        self.assertFalse(proof["full_HCSN_forward"])

    def test_boundary_pairs_full_state_extremes_and_tolerances(self):
        for state in accepted_boundary_states():
            with self.subTest(boundaries=state[:8]):
                raw = boundary_frame(state)
                status, (after, output, _) = invoke_phase(raw, 2)
                self.assertEqual(status, ("returned", 0))
                self.assertEqual(after, raw)
                expected, calls = boundary_reference(state)
                self.assertEqual(len(calls), 8)
                self.assertEqual(unpacked(output), expected)
                proof = certify_boundary(state, unpacked(output))
                self.assertEqual(len(proof["words"]), 24)
                self.assertEqual(BOUNDARY_ABSOLUTE_BOUND, Fraction(1, 1 << 45))

    def test_one_native_cache_reuses_original_projection_abi(self):
        params, state, x, host = fixture()
        status, (_, cache_raw, _) = invoke_phase(phase_frame(), 1)
        self.assertEqual(status, ("returned", 0))
        cache = unpacked(cache_raw)
        bound_raw = boundary_frame(state, k=cache[0])
        b_status, (b_after, pair_raw, _) = invoke_phase(bound_raw, 2)
        self.assertEqual(b_status, ("returned", 0))
        self.assertEqual(b_after, bound_raw)
        pairs = unpacked(pair_raw)
        native_fields = {
            "k":cache[0], "call_scale":cache[1], "call":cache[2:42],
            "psi":cache[42:82], "waiting":cache[82:90],
            "delta":cache[90], "missing":cache[91],
            "gains":host["gains"],  # explicitly still hosted component fixture
            "hit":pairs[8:16], "em1":pairs[16:24],
        }
        raw = projection_frame(params, state, x, native_fields)
        projected, (p_after, result, _) = invoke_subset(raw, 1)
        self.assertEqual(projected, ("returned", 0))
        self.assertEqual(p_after, raw)
        self.assertEqual(unpacked(result), reference_projection(params, state, x, native_fields))
        self.assertEqual(unpacked(result)[:8], pairs[:8])
        self.assertEqual(raw[32:1360], packed(params))
        self.assertEqual(raw[1360:4560], packed(state))
        self.assertEqual(raw[5336:5464], packed(host["gains"]))
        self.assertEqual(raw[4600:5336], cache_raw)

    def test_cache_k_cannot_be_replaced_by_another_positive_finite_word(self):
        state = state_with_age()
        for k in (kappa_word()-1, kappa_word()+1, word(0.5), ZERO, SIGN):
            with self.subTest(k=hex(k)):
                raw = boundary_frame(state, k=k)
                status, (after, output, _) = invoke_phase(raw, 2)
                self.assertEqual(status, ("returned", 10))
                self.assertEqual(after, raw)
                self.assertEqual(output, b"\xa5"*192)

    def test_full_original_state_guard_is_not_replaced_by_boundary_only_check(self):
        invalid_boundary = state_with_age()
        invalid_boundary[7] = word(-0.46)
        invalid_mass = state_with_age()
        invalid_mass[328+7*8] = word(0.9)
        invalid_active = state_with_age()
        invalid_active[8+7*40+39] = word(-1e-8)
        for state, code in ((invalid_boundary,3), (invalid_mass,4), (invalid_active,4)):
            with self.subTest(code=code):
                raw = boundary_frame(state)
                status, (after, output, _) = invoke_phase(raw, 2)
                self.assertEqual(status, ("returned", code))
                self.assertEqual(after, raw)
                self.assertEqual(output, b"\xa5"*192)

    def test_nonfinite_state_or_cache_k_traps_without_output_publication(self):
        original = boundary_frame(state_with_age())
        for offset in (32+8*(8+7*40+39), 32+8*(392+7), 3232):
            raw = bytearray(original)
            raw[offset:offset+8] = (0x7ff8000000000001).to_bytes(8,"little")
            status, (after, output, _) = invoke_phase(bytes(raw), 2)
            self.assertEqual(status[0], "trapped")
            self.assertEqual(after, bytes(raw))
            self.assertEqual(output, b"\xa5"*192)

    def test_exact_extents_are_checked_before_computation(self):
        for operation, incoming, size in ((1,phase_frame(),736),
                                          (2,boundary_frame(state_with_age()),192)):
            cases = [(incoming[:-1], {}), (incoming+b"\0", {}),
                     (incoming, {"output_bytes":size-1}),
                     (incoming, {"scratch_bytes":size-1})]
            for raw, options in cases:
                with self.subTest(operation=operation, options=options):
                    status, (after, output, _) = invoke_phase(raw, operation, **options)
                    self.assertEqual(status, ("returned", 1))
                    self.assertEqual(after, raw)
                    self.assertEqual(output, b"\xa5"*len(output))

    def test_header_versions_reserved_word_and_mode_are_closed(self):
        original = phase_frame()
        for offset, replacement in ((0,0), (8,3), (16,2), (24,1)):
            raw = bytearray(original)
            raw[offset:offset+8] = replacement.to_bytes(8,"little")
            status, (after, output, _) = invoke_phase(bytes(raw), 1)
            self.assertEqual(status, ("returned", 2))
            self.assertEqual(after, bytes(raw))
            self.assertEqual(output, b"\xa5"*736)

    def test_no_v10_relabel_or_missing_v11_fallback(self):
        source = SOURCE.read_bytes()
        changed = source.replace(b"hepta.hia.program.v11", b"hepta.hia.program.v10", 1)
        self.assertNotEqual(changed, source)
        with self.assertRaises(HIAProgramRejected):
            assemble_program(changed)


if __name__ == "__main__":
    unittest.main()
