"""Prepared v11 component regressions; not run by this source delivery.

Uses the original assembler and borrowed VM fixture. Missing v11 fails rather
than skips. Typed host-word fixtures are not original libm or full-model claims.
"""
from __future__ import annotations

from pathlib import Path
import unittest

from hepta.hia_f64_reference import add_bits, mul_bits
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program import HIAProgramRejected
from tests.test_hia_finite_f64 import exact_value
from tests.test_hia_hcsn_law_step import (
    HEADER as LAW_HEADER, SIGN, ZERO, deposition, div, invoke, reference_step,
    sub, sum_words, word, words,
)

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "examples/hia_f64/hcsn_projection_boundary_readout_v1.hepta"
READOUT = ROOT / "examples/hia_f64/hcsn_readout_v1.hepta"
MAGIC = int.from_bytes(b"HCQX011\0", "little")
SIZES = {1:(5592,320,320), 2:(3360,3296,3296), 3:(3416,120,120),
         4:(4680,1424,1424), 5:(1424,3200,3584)}
ONE = word(1.0)
LOW, HIGH, SPAN = word(-0.45), word(-0.05), sub(word(-0.05), word(-0.45))


def packed(values):
    return b"".join(x.to_bytes(8, "little") for x in values)


def normalize(boundary):
    return sub(div(mul_bits(word(2.0), sub(boundary, LOW)), SPAN), ONE)


def frame(operation, *parts):
    raw = packed((MAGIC, operation, 1, 0)) + b"".join(parts)
    if len(raw) != SIZES[operation][0]:
        raise ValueError("complete component fixture extent")
    return raw


def invoke_subset(raw, operation, **options):
    _, out, scratch = SIZES[operation]
    return invoke(raw, output_bytes=options.pop("output_bytes", out),
                  scratch_bytes=options.pop("scratch_bytes", scratch),
                  source=options.pop("source", SOURCE.read_bytes()), **options)


def fixture():
    params = [ZERO] * 166
    for j in range(20):
        params[j] = word((j - 10) / 128.0)
    for c in range(8):
        params[20+c] = word((c - 3) / 64.0)
        params[28+2*c] = word(c / 16.0)
        params[29+2*c] = word(-c / 32.0)
        params[44+c] = word((c - 4) / 64.0)
        params[68+c] = word((c - 4) / 16.0)
    for j in range(16):
        params[52+j] = word((j - 7) / 128.0)
    for j in range(80):
        params[76+j] = word(((j % 13) - 6) / 128.0)
    for j in range(10):
        params[156+j] = word((j - 5) / 32.0)
    params[68] = SIGN  # negative zero in an otherwise unused parameter
    state = [ZERO] * 400
    for c in range(8):
        state[c] = word(-0.4 + c * 0.04)
        state[8+40*c] = word(0.125)
        state[8+40*c+39] = word(0.125)
        state[328+8*c] = word(0.125)
        state[328+8*c+5] = word(0.125)
        state[392+c] = word(0.5)
    x = list(map(word, (-0.25, 0.5, -0.75, 1.0, 0.125)))
    host = {
        "k":word(1.0), "call_scale":word(2.0),
        "call":[word((j+1)/64.0) for j in range(40)],
        "psi":[word((j+1)/128.0) for j in range(40)],
        "waiting":[word((8-j)/16.0) for j in range(8)],
        "delta":word(0.5), "missing":word(0.5),
        "gains":[word(v) for c in range(8)
                 for v in (1.0+c/16.0, 0.5+c/32.0)],
        "hit":[word((8-c)/16.0) for c in range(8)],
        "em1":[word(-0.25-c/64.0) for c in range(8)],
    }
    # These domains are valid component fixtures. The exp relations are NOT
    # asserted; full-model comparison must supply original nonlinear words.
    return params, state, x, host


def projection_frame(params, state, x, host):
    tail = (host["k"], host["call_scale"], *host["call"], *host["psi"],
            *host["waiting"], host["delta"], host["missing"],
            *host["gains"], *host["hit"], *host["em1"])
    return frame(1, packed(params), packed(state), packed(x), packed(tail))


def reference_projection(params, state, x, host):
    norm = [normalize(b) for b in state[:8]]
    args, observations, drives = [], [], []
    k, scale = host["k"], host["call_scale"]
    for c in range(8):
        boundary = state[c]
        gap = sub(word(0.2), boundary)
        args.append(mul_bits(k ^ SIGN, gap))
        psi_reset = mul_bits(host["hit"][c], sub(word(2.0), host["hit"][c]))
        amplitude = div(host["missing"], sub(ONE, mul_bits(host["delta"], psi_reset)))
        intervention = mul_bits(
            div(word(1.0), word(0.5)),
            add_bits(boundary,
                     div(mul_bits(mul_bits(word(0.25), word(0.25)), k),
                         mul_bits(word(2.0), word(0.5)))))
        reset_value = add_bits(
            intervention,
            mul_bits(div(word(1.0), mul_bits(word(0.5), k)),
                     add_bits(mul_bits(k, gap), host["em1"][c])))
        call, risk_active = ZERO, ZERO
        for j in range(40):
            mass = state[8+40*c+j]
            call = add_bits(call, mul_bits(mass, host["call"][j]))
            risk_active = add_bits(risk_active, mul_bits(mass, host["psi"][j]))
        risk = mul_bits(amplitude, risk_active)
        for j in range(8):
            age, wait = state[328+8*c+j], host["waiting"][j]
            call = add_bits(call, div(mul_bits(
                age, sub(mul_bits(wait, reset_value), intervention)), scale))
            risk = add_bits(risk, mul_bits(
                mul_bits(age, wait), mul_bits(amplitude, psi_reset)))
        observations.extend((call, risk))
        value = params[20+c]
        if c < 4:
            for j in range(5):
                value = add_bits(value, mul_bits(x[j], params[5*c+j]))
        feedback = add_bits(mul_bits(host["gains"][2*c] ^ SIGN, call),
                            mul_bits(host["gains"][2*c+1], risk))
        value = add_bits(value, feedback)
        value = add_bits(value, mul_bits(params[44+c], norm[c]))
        if c >= 4:
            for j in range(4):
                value = add_bits(value, mul_bits(norm[j], params[52+4*(c-4)+j]))
        drives.append(value)
    return args + norm + observations + drives


def context_bytes(count=0, accumulated=None, events=None,
                  maximum=ZERO, minimum=ONE):
    accumulated = [ZERO]*4 if accumulated is None else accumulated
    events = [ZERO]*8 if events is None else events
    return packed((count, *accumulated, *events, maximum, minimum))


def reference_context(previous, state, events):
    result = words(previous)
    result[0] += 1
    for c in range(8):
        result[5+c] = add_bits(result[5+c], events[c])
        mass = add_bits(add_bits(
            sum_words(state[8+40*c:48+40*c]),
            sum_words(state[328+8*c:336+8*c])), state[392+c])
        error = sub(mass, ONE) & (SIGN - 1)
        if exact_value(result[13]) < exact_value(error):
            result[13] = error
        for value in (state[8+40*c:48+40*c] + state[328+8*c:336+8*c]):
            if exact_value(value) < exact_value(result[14]):
                result[14] = value
    for j in range(4):
        result[1+j] = add_bits(result[1+j], normalize(state[4+j]))
    return packed(result)


class HcsnProjectionSubsetTests(unittest.TestCase):
    def test_projection_observation_and_drive_match_word_order(self):
        params, state, x, host = fixture()
        raw = projection_frame(params, state, x, host)
        status, (after, output, _) = invoke_subset(raw, 1)
        self.assertEqual(status, ("returned", 0))
        self.assertEqual(after, raw)
        self.assertEqual(words(output), reference_projection(params, state, x, host))

    def test_lower_projection_uses_all_old_boundaries(self):
        params, state, x, host = fixture()
        raw = projection_frame(params, state, x, host)
        status, (after, output, _) = invoke_subset(raw, 1)
        self.assertEqual(status, ("returned", 0))
        self.assertEqual(after[1360:4560], packed(state))
        self.assertEqual(words(output)[8:16], [normalize(b) for b in state[:8]])
        self.assertEqual(words(output)[32:40],
                         reference_projection(params, state, x, host)[32:40])

    def test_velocity_frame_is_original_law_abi_and_state_step_matches(self):
        params, state, x, host = fixture()
        projection = reference_projection(params, state, x, host)
        sigmoid = list(map(word, (0.125,0.25,0.375,0.5,0.625,0.75,0.875,1.0)))
        raw = frame(2, packed(state), packed(projection[32:40]), packed(sigmoid))
        status, (after, law_input, _) = invoke_subset(raw, 2)
        self.assertEqual(status, ("returned", 0))
        self.assertEqual(after, raw)
        velocity = [mul_bits(word(1.5),
                             sub(add_bits(LOW, mul_bits(SPAN, p)), state[c]))
                    for c, p in enumerate(sigmoid)]
        self.assertEqual(words(law_input), [*LAW_HEADER, *state, *velocity])
        law_status, (_, law_output, _) = invoke(law_input)
        self.assertEqual(law_status, ("returned", 0))
        expected_state, expected_events = reference_step(state, velocity)
        self.assertEqual(words(law_output), expected_state + expected_events)

    def test_initial_boundaries_and_b3_use_existing_helper(self):
        params, _, _, _ = fixture()
        sigmoid = list(map(word, (0.0,0.125,0.25,0.375,0.5,0.75,0.875,1.0)))
        raw = frame(5, packed(params), packed(sigmoid))
        status, (after, output, _) = invoke_subset(raw, 5)
        self.assertEqual(status, ("returned", 0))
        self.assertEqual(after, raw)
        actual = words(output)
        for c, p in enumerate(sigmoid):
            boundary = add_bits(LOW, mul_bits(SPAN, p))
            self.assertEqual(actual[c], boundary)
            self.assertEqual(actual[8+40*c:48+40*c], deposition(boundary))
            self.assertEqual(actual[328+8*c:336+8*c], [ZERO]*8)
            self.assertEqual(actual[392+c], ZERO)

    def test_context_consumes_full_poststep_state_and_events(self):
        _, state, _, _ = fixture()
        new_state, events = reference_step(state, [ZERO]*8)
        previous = context_bytes()
        raw = frame(3, previous, packed(new_state + events))
        status, (after, output, _) = invoke_subset(raw, 3)
        self.assertEqual(status, ("returned", 0))
        self.assertEqual(after, raw)
        self.assertEqual(output, reference_context(previous, new_state, events))
        next_state, next_events = reference_step(new_state, [ZERO]*8)
        raw2 = frame(3, output, packed(next_state + next_events))
        status2, (_, output2, _) = invoke_subset(raw2, 3)
        self.assertEqual(status2, ("returned", 0))
        self.assertEqual(output2, reference_context(output, next_state, next_events))

    def test_mean_final_features_feed_original_readout(self):
        params, state, _, _ = fixture()
        accumulated = list(map(word, (0.125,-0.25,0.375,-0.5)))
        for count in (1, 3, 16384):
            ctx = context_bytes(count, accumulated=accumulated)
            raw = frame(4, packed(params), ctx, packed(state))
            status, (after, readout_input, _) = invoke_subset(raw, 4)
            self.assertEqual(status, ("returned", 0))
            self.assertEqual(after, raw)
            features = [div(value, word(float(count))) for value in accumulated]
            features += [normalize(b) for b in state[4:8]]
            self.assertEqual(words(readout_input),
                             [808535624,166,8,10,*params,*features])
            self.assertEqual(readout_input[32:1360], packed(params))
            ro_status, (_, actual, _) = invoke(
                readout_input, output_bytes=80, scratch_bytes=0,
                source=READOUT.read_bytes())
            self.assertEqual(ro_status, ("returned", 0))
            expected = []
            for out in range(10):
                value = params[156+out]
                for j in range(8):
                    value = add_bits(value, mul_bits(features[j], params[76+10*j+out]))
                expected.append(value)
            self.assertEqual(words(actual), expected)

    def test_late_domain_failure_does_not_publish_output(self):
        params, state, x, host = fixture()
        bad = {k:list(v) if isinstance(v, list) else v for k,v in host.items()}
        bad["delta"] = ONE
        bad["hit"][7] = ONE
        # First seven cells write scratch; cell7 denominator is zero.
        status, (_, output, _) = invoke_subset(projection_frame(params, state, x, bad), 1)
        self.assertEqual(status, ("returned", 11))
        self.assertEqual(output, b"\xa5"*320)
        raw = frame(2, packed(state), packed([ZERO]*8),
                    packed([word(0.5)]*7 + [word(1.125)]))
        status, (after, output, _) = invoke_subset(raw, 2)
        self.assertEqual(status, ("returned", 10))
        self.assertEqual(after, raw)
        self.assertEqual(output, b"\xa5"*3296)

    def test_exact_frame_header_extents_and_context_boundaries(self):
        params, state, x, host = fixture()
        good = projection_frame(params, state, x, host)
        cases = [(good[:-1], {}, 1),
                 (good, {"scratch_bytes":319}, 1),
                 (bytes(8)+good[8:], {}, 2),
                 (good[:8]+packed((6,))+good[16:], {}, 2)]
        for raw, options, code in cases:
            with self.subTest(code=code, options=options):
                status, (_, output, _) = invoke_subset(raw, 1, **options)
                self.assertEqual(status, ("returned", code))
                self.assertEqual(output, b"\xa5"*320)
        law = packed(state + [ZERO]*8)
        for ctx in (context_bytes(16384), context_bytes(minimum=ZERO),
                    context_bytes(accumulated=[SIGN,ZERO,ZERO,ZERO])):
            status, (_, output, _) = invoke_subset(frame(3, ctx, law), 3)
            self.assertEqual(status, ("returned", 12))
            self.assertEqual(output, b"\xa5"*120)
        status, (_, output, _) = invoke_subset(
            frame(4, packed(params), context_bytes(), packed(state)), 4)
        self.assertEqual(status, ("returned", 12))
        self.assertEqual(output, b"\xa5"*1424)

    def test_finite_scan_includes_unused_raw_parameters(self):
        params, state, x, host = fixture()
        params[165] = 0x7ff8000000000001
        raw = projection_frame(params, state, x, host)
        status, (after, output, _) = invoke_subset(raw, 1)
        self.assertEqual(status[0], "trapped")
        self.assertEqual(after, raw)
        self.assertEqual(output, b"\xa5"*320)

    def test_no_v10_division_or_host_fallback(self):
        source = SOURCE.read_bytes()
        changed = source.replace(b"hepta.hia.program.v11",
                                 b"hepta.hia.program.v10", 1)
        self.assertNotEqual(changed, source)
        with self.assertRaises(HIAProgramRejected):
            assemble_program(changed)


if __name__ == "__main__":
    unittest.main()
