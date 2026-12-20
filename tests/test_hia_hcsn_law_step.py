"""Prepared HCSN law-step component regressions, not a full-model qualifier.

Requires the separately integrated explicit v11 verifier and VM. A missing v11
backend fails; it is not skipped or replaced by host execution. These tests have
not run as part of the source delivery.
"""
from __future__ import annotations

from pathlib import Path
import struct
import unittest

from hepta.hia_agent_assembly import assemble_program
from hepta.hia_f64_reference import add_bits, mul_bits
from hepta.hia_program import HIAProgramRejected
from hepta.hia_program_runtime import HIAProgramTrap, _Machine, _Owner, _View
from tests.test_hia_finite_f64 import exact_value, nearest_word

SOURCE = Path(__file__).resolve().parents[1] / "examples/hia_f64/hcsn_law_step_v1.hepta"
SIGN = 1 << 63
HEADER = (int.from_bytes(b"HLQ011\0\0", "little"), 400, 8, 1)
ZERO = 0


def word(value):
    return struct.unpack("<Q", struct.pack("<d", value))[0]


def sub(a, b):
    return add_bits(a, b ^ SIGN)


def div(a, b):
    """Independent exact-rational nearest-neighbor division for test values.

    Original v10 add/mul are reused for operation-order/layout comparison.
    Division does not call the proposed v11 div_bits implementation.
    This is not an independently compiled Rust differential oracle.
    """
    av, bv = exact_value(a), exact_value(b)
    if bv == 0:
        raise ZeroDivisionError("finite fixture denominator")
    if av == 0:
        return (a ^ b) & SIGN
    return nearest_word(av / bv)


def sum_words(values):
    result = ZERO
    for value in values:
        result = add_bits(result, value)
    return result


def deposition(boundary):
    h, half, one, three, six = map(word, (0.05, 0.5, 1.0, 3.0, 6.0))
    coordinate = sub(div(sub(word(0.2), boundary), h), half)
    exact_coordinate = exact_value(coordinate)
    base = exact_coordinate.numerator // exact_coordinate.denominator
    if not 1 <= base <= 37:
        raise ValueError("fixture outside original deposition support")
    t = sub(coordinate, word(float(base)))
    t2 = mul_bits(t, t)
    t3 = mul_bits(t2, t)
    u = sub(one, t)
    w0 = div(mul_bits(mul_bits(u, u), u), six)
    w1 = div(add_bits(sub(mul_bits(three, t3), mul_bits(six, t2)), word(4.0)), six)
    w2 = div(add_bits(add_bits(add_bits(mul_bits(word(-3.0), t3),
                                       mul_bits(three, t2)),
                              mul_bits(three, t)), one), six)
    w3 = div(t3, six)
    result = [ZERO] * 40
    result[base - 1:base + 3] = (w0, w1, w2, w3)
    total = sum_words(result)
    return [div(value, total) for value in result]


def reference_step(old, velocity):
    """Literal loop/field/order translation of the fixed Rust law_step.

    All arithmetic below is word-level RNE with independent division.
    It deliberately does not collapse old bins or use a hazard approximation.
    """
    if len(old) != 400 or len(velocity) != 8:
        raise ValueError("complete fixture shape")
    next_state, events = [ZERO] * 400, [ZERO] * 8
    next_state[392:400] = old[392:400]
    dt, h, one = map(word, (0.0125, 0.05, 1.0))
    diffusion = mul_bits(mul_bits(word(0.5), word(0.25)), word(0.25))
    h2 = mul_bits(h, h)
    kill = div(mul_bits(word(2.0), diffusion), h2)
    for c in range(8):
        b_new = add_bits(old[c], mul_bits(dt, velocity[c]))
        next_state[c] = b_new
        relative = sub(word(-0.5), velocity[c])
        drift = div(relative, mul_bits(word(2.0), h))
        common = div(diffusion, h2)
        right, left = add_bits(common, drift), sub(common, drift)
        for j in range(40):
            index = 8 + 40 * c + j
            mass = old[index]
            outgoing = add_bits(right if j < 39 else kill, left if j > 0 else kill)
            stay = sub(one, mul_bits(dt, outgoing))
            next_state[index] = add_bits(next_state[index], mul_bits(mass, stay))
            if j < 39:
                next_state[index + 1] = add_bits(
                    next_state[index + 1], mul_bits(mul_bits(dt, right), mass))
            else:
                next_state[392 + c] = add_bits(
                    next_state[392 + c], mul_bits(mul_bits(dt, kill), mass))
            if j > 0:
                next_state[index - 1] = add_bits(
                    next_state[index - 1], mul_bits(mul_bits(dt, left), mass))
            else:
                events[c] = mul_bits(mul_bits(dt, kill), mass)
                next_state[328 + 8 * c + 7] = events[c]
        weights = deposition(b_new)
        for j, weight in enumerate(weights):
            index = 8 + 40 * c + j
            next_state[index] = add_bits(
                next_state[index], mul_bits(old[328 + 8 * c], weight))
        next_state[328 + 8 * c:328 + 8 * c + 7] = old[329 + 8 * c:336 + 8 * c]
    return next_state, events


def state_with_age(age=0, boundary=-0.25):
    state = [ZERO] * 400
    state[:8] = [word(boundary)] * 8
    for c in range(8):
        state[328 + 8 * c + age] = word(1.0)
    return state


def payload(state, velocity=None):
    velocity = [ZERO] * 8 if velocity is None else velocity
    words = (*HEADER, *state, *velocity)
    return b"".join(value.to_bytes(8, "little") for value in words)


def words(raw):
    if len(raw) % 8:
        raise ValueError("whole binary64 words")
    return [int.from_bytes(raw[i:i + 8], "little") for i in range(0, len(raw), 8)]


def invoke(raw, *, output_bytes=3264, scratch_bytes=3584, source=None):
    checked = assemble_program(SOURCE.read_bytes() if source is None else source)
    # Original borrowed VM fixture interface, no production owner or fallback.
    machine = _Machine(checked, 1_000_000, 0, None, 8)
    roots = [_Owner(-1, bytearray(raw)),
             _Owner(-2, bytearray(b"\xa5" * output_bytes)),
             _Owner(-3, bytearray(b"\xcc" * scratch_bytes))]
    args = [_View(roots[0], False), _View(roots[1], True), _View(roots[2], True)]
    try:
        result = machine.invoke(checked.as_dict()["functions"][0], args)
        status = ("returned", result[0])
    except HIAProgramTrap as error:
        status = ("trapped", error.code)
    return status, tuple(bytes(root.data) for root in roots)


class HcsnLawStepTests(unittest.TestCase):
    def test_full_state_euler_fifo_escape_match_fixed_operation_order(self):
        old = [ZERO] * 400
        old[:8] = [word(-0.25)] * 8
        for c in range(8):
            old[8 + 40 * c] = word(0.25)
            old[8 + 40 * c + 39] = word(0.25)
            old[328 + 8 * c] = word(0.125)
            old[328 + 8 * c + 3] = word(0.125)
            old[392 + c] = word(0.25)
        velocity = list(map(word, (-0.6, -0.4, -0.2, 0.0, 0.1, 0.2, 0.4, 0.6)))
        raw = payload(old, velocity)
        expected_state, expected_events = reference_step(old, velocity)
        status, (unchanged_input, actual, _) = invoke(raw)
        self.assertEqual(status, ("returned", 0))
        self.assertEqual(unchanged_input, raw)
        self.assertEqual(words(actual), expected_state + expected_events)
        for c in range(8):
            mass = sum(exact_value(x) for x in
                       expected_state[8 + 40 * c:48 + 40 * c] +
                       expected_state[328 + 8 * c:336 + 8 * c] +
                       [expected_state[392 + c]])
            self.assertLessEqual(abs(mass - 1), exact_value(word(1e-9)))

    def test_release_uses_new_boundary_not_old_reset_coordinates(self):
        old = state_with_age()
        velocity = [word(0.4)] + [ZERO] * 7
        status, (_, output, _) = invoke(payload(old, velocity))
        self.assertEqual(status, ("returned", 0))
        actual = words(output)
        new_boundary = add_bits(old[0], mul_bits(word(0.0125), velocity[0]))
        expected = deposition(new_boundary)
        self.assertEqual(actual[8:48], expected)
        self.assertNotEqual(expected, deposition(old[0]))
        self.assertEqual(actual[328:336], [ZERO] * 8)
        self.assertEqual(actual[400:408], [ZERO] * 8)

    def test_b3_support_and_partition_at_original_boundary_extremes(self):
        old = state_with_age()
        old[:8] = list(map(word, (-0.45, -0.425, -0.35, -0.3, -0.25, -0.15, -0.075, -0.05)))
        status, (_, output, _) = invoke(payload(old))
        self.assertEqual(status, ("returned", 0))
        actual = words(output)
        for c in range(8):
            observed = actual[8 + 40 * c:48 + 40 * c]
            self.assertEqual(observed, deposition(old[c]))
            self.assertLessEqual(sum(exact_value(x) != 0 for x in observed), 4)
            self.assertTrue(all(exact_value(x) >= 0 for x in observed))
            self.assertLessEqual(abs(sum(exact_value(x) for x in observed) - 1),
                                 exact_value(word(1e-9)))

    def test_exact_eight_step_fifo_does_not_release_new_event_early(self):
        state = state_with_age(age=7)
        for elapsed in range(1, 9):
            status, (_, output, _) = invoke(payload(state))
            self.assertEqual(status, ("returned", 0))
            state = words(output)[:400]
            if elapsed < 8:
                for c in range(8):
                    self.assertEqual(state[8 + 40 * c:48 + 40 * c], [ZERO] * 40)
                    age = state[328 + 8 * c:336 + 8 * c]
                    self.assertEqual(age[7 - elapsed], word(1.0))
                    self.assertEqual(sum(exact_value(x) for x in age), 1)
            else:
                for c in range(8):
                    self.assertEqual(state[8 + 40 * c:48 + 40 * c], deposition(state[c]))
                    self.assertEqual(state[328 + 8 * c:336 + 8 * c], [ZERO] * 8)

    def test_rejections_do_not_publish_even_after_earlier_cells_changed_scratch(self):
        original = state_with_age()
        bad_boundary = original.copy()
        bad_boundary[7] = word(-0.46)
        bad_mass = original.copy()
        bad_mass[328 + 7 * 8] = word(0.9)
        bad_velocity = [ZERO] * 7 + [word(0.61)]
        outward = original.copy()
        outward[7] = word(-0.45)
        outward_velocity = [ZERO] * 7 + [word(-0.1)]
        raw = payload(original)
        cases = [
            (raw[:-1], {}, 1),
            (raw, {"scratch_bytes":3583}, 1),
            (bytes(8) + raw[8:], {}, 2),
            (payload(bad_boundary), {}, 3),
            (payload(bad_mass), {}, 4),
            (payload(original, bad_velocity), {}, 5),
            (payload(outward, outward_velocity), {}, 6),
        ]
        for incoming, options, code in cases:
            with self.subTest(code=code, options=options):
                status, (after_input, output, _) = invoke(incoming, **options)
                self.assertEqual(status, ("returned", code))
                self.assertEqual(after_input, incoming)
                self.assertEqual(output, b"\xa5" * 3264)

    def test_nonfinite_old_state_or_late_velocity_traps_before_output(self):
        old = state_with_age()
        changed = old.copy()
        changed[8 + 7 * 40] = 0x7ff8000000000001
        velocity = [ZERO] * 7 + [0x7ff0000000000000]
        for raw in (payload(changed), payload(old, velocity)):
            with self.subTest(last64=raw[-64:].hex()):
                status, (after_input, output, _) = invoke(raw)
                self.assertEqual(status[0], "trapped")
                self.assertEqual(after_input, raw)
                self.assertEqual(output, b"\xa5" * 3264)

    def test_v10_cannot_admit_the_explicit_division_program(self):
        source = SOURCE.read_bytes()
        changed = source.replace(b"hepta.hia.program.v11", b"hepta.hia.program.v10", 1)
        self.assertNotEqual(source, changed)
        with self.assertRaises(HIAProgramRejected):
            assemble_program(changed)


if __name__ == "__main__":
    unittest.main()
