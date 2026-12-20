"""Prepared full166 sequence word reference and exact wire codec.

This is a host reference for the declared HIA RNE/nonlinear profile. It does
not execute HIA, inherit Rust libm equivalence, qualify an original golden
fixture, or run a test at import. Original component references are reused.
"""
from __future__ import annotations

import struct
from hepta.hia_f64_reference import add_bits, mul_bits, finite_bits
from tools.hia_hcsn_finite_nonlinear_reference import word_reference
from tools.hia_hcsn_phase_reference import cache_reference, boundary_reference
from tests.test_hia_hcsn_law_step import (
    SIGN, word, sub, div, deposition, reference_step,
)
from tests.test_hia_hcsn_projection_subset import (
    normalize, reference_projection, context_bytes, reference_context,
)

INPUT_MAGIC = b"HCSF011\0"
OUTPUT_MAGIC = b"HCSO011\0"
MAX_STEPS = 16384
CHECKPOINT_BYTES = 1526
PARAMETER_OFFSET = 230
ROW_OFFSET = 1558
OUTPUT_FIXED = 3456
SCRATCH_FIXED = 16384
TRACE_BYTES = 3584
NATIVE_MAX_EXTENT = 1 << 20
PREFIX_GROUPS = (
    (0,8,3), (8,4,4), (12,4,5), (16,8,6),
    (24,4,7), (28,12,8), (40,88,9), (128,70,8),
)
ONE = word(1.0)
LOW = word(-.45)
SPAN = sub(word(-.05), LOW)


class SequenceRejected(ValueError):
    def __init__(self, status, reason):
        self.status = status
        super().__init__(reason)


def packed(values):
    result = bytearray()
    for value in values:
        if type(value) is not int or not 0 <= value < 1 << 64:
            raise ValueError("explicit complete u64 words required")
        result.extend(value.to_bytes(8, "little"))
    return bytes(result)


def words(raw):
    if type(raw) is not bytes or len(raw) % 8:
        raise ValueError("complete little-endian words required")
    return [int.from_bytes(raw[i:i+8], "little") for i in range(0,len(raw),8)]


def checkpoint_prefix():
    result = bytearray(b"HCSNQ001")
    for value in (1,1,7,166,1):
        result.extend(value.to_bytes(4,"big"))
    for value in (8,4,5,10,40,8):
        result.extend(value.to_bytes(2,"big"))
    for value in (-.5,.25,.5,1.,.2,.1,-.45,-.05,1.5,2.,.05):
        result.extend(struct.pack("<d",value))
    for rank,d0,d1,count in (
        (2,4,5,20),(1,8,1,8),(2,8,2,16),(1,24,1,24),
        (1,8,1,8),(2,8,10,80),(1,10,1,10),
    ):
        for value in (rank,d0,d1):
            result.extend(value.to_bytes(2,"big"))
        result.extend(count.to_bytes(4,"big"))
    if len(result) != 198:
        raise AssertionError("original fixed HCSNQ001 prefix")
    return bytes(result)


def checkpoint(parameter_words):
    if len(parameter_words) != 166:
        raise ValueError("complete original166 parameter vector required")
    return checkpoint_prefix() + packed(parameter_words)


def sizes(length, retain):
    if type(length) is not int or not 1 <= length <= MAX_STEPS:
        raise ValueError("original1..16384 sequence domain")
    if type(retain) is not bool:
        raise ValueError("explicit original omit/retain choice")
    trace = TRACE_BYTES * length if retain else 0
    return ROW_OFFSET+40*length, OUTPUT_FIXED+trace, SCRATCH_FIXED+trace


def native_extent_eligible(length, retain):
    return max(sizes(length,retain)) <= NATIVE_MAX_EXTENT


def frame(model_bytes, row_words, retain=False):
    if type(model_bytes) is not bytes or len(model_bytes) != CHECKPOINT_BYTES:
        raise ValueError("complete original1526-byte checkpoint")
    sizes(len(row_words),retain)
    if any(len(row) != 5 for row in row_words):
        raise ValueError("exactly five external normalized words per row")
    header = INPUT_MAGIC + packed((1,len(row_words),int(retain)))
    result = header + model_bytes + b"".join(packed(row) for row in row_words)
    if len(result) != sizes(len(row_words),retain)[0]:
        raise AssertionError("complete sequence input extent")
    return result


def decode_frame(raw):
    if type(raw) is not bytes or len(raw) < 32:
        raise SequenceRejected(1,"short sequence header")
    version,length,retain = words(raw[8:32])
    if (raw[:8] != INPUT_MAGIC or version != 1 or
            not 1 <= length <= MAX_STEPS or retain not in (0,1)):
        raise SequenceRejected(2,"closed sequence header")
    if len(raw) != ROW_OFFSET + 40*length:
        raise SequenceRejected(1,"exact sequence input extent")
    prefix = checkpoint_prefix()
    for offset,size,status in PREFIX_GROUPS:
        if raw[32+offset:32+offset+size] != prefix[offset:offset+size]:
            raise SequenceRejected(status,"original checkpoint field")
    parameter_words = words(raw[PARAMETER_OFFSET:ROW_OFFSET])
    if any(value & 0x7ff0000000000000 == 0x7ff0000000000000
           for value in parameter_words):
        raise SequenceRejected(10,"nonfinite original parameter")
    rows = [words(raw[ROW_OFFSET+40*i:ROW_OFFSET+40*(i+1)])
            for i in range(length)]
    return parameter_words, rows, bool(retain)


def reference_sequence(raw):
    """Same literal word order, using pre-existing independent component code.

    This may be expensive for long sequences. No budget or native observation
    is manufactured here; the caller must retain its own actual resource data.
    """
    parameters,rows,retain = decode_frame(raw)
    gains = [word_reference(3,value)["word"] for value in parameters[28:44]]
    if any(value & (SIGN-1) == 0 or value & SIGN for value in gains):
        raise SequenceRejected(11,"unchanged positive finite gain gate")
    cache,phase_calls = cache_reference()
    state = [0]*400
    for cell in range(8):
        sigmoid = word_reference(4,parameters[68+cell])["word"]
        state[cell] = add_bits(LOW,mul_bits(SPAN,sigmoid))
        state[8+40*cell:48+40*cell] = deposition(state[cell])
    context = context_bytes()
    trace_parts = []
    for row in rows:
        if any(value & 0x7ff0000000000000 == 0x7ff0000000000000
               for value in row):
            raise SequenceRejected(12,"nonfinite original sequence input")
        pairs,_ = boundary_reference(state)
        fields = {
            "k":cache[0], "call_scale":cache[1],
            "call":cache[2:42], "psi":cache[42:82],
            "waiting":cache[82:90], "delta":cache[90], "missing":cache[91],
            "gains":gains, "hit":pairs[8:16], "em1":pairs[16:24],
        }
        projected = reference_projection(parameters,state,row,fields)
        if projected[:8] != pairs[:8]:
            raise AssertionError("same old-boundary phase arguments")
        drive = projected[32:40]
        sigmoid = [word_reference(4,value)["word"] for value in drive]
        target = [add_bits(LOW,mul_bits(SPAN,value)) for value in sigmoid]
        velocity = [mul_bits(word(1.5),sub(target[c],state[c]))
                    for c in range(8)]
        next_state,events = reference_step(state,velocity)
        context = reference_context(context,next_state,events)
        if retain:
            trace_parts.append(packed(
                next_state + projected[16:32] + drive + target + velocity + events))
        state = next_state
    stats = words(context)
    if stats[0] != len(rows):
        raise AssertionError("all original rows accumulated exactly once")
    features = [div(value,word(float(len(rows)))) for value in stats[1:5]]
    features += [normalize(state[4+j]) for j in range(4)]
    logits = []
    for out in range(10):
        value = parameters[156+out]
        for feature in range(8):
            value = add_bits(value,mul_bits(features[feature],
                                           parameters[76+10*feature+out]))
        finite_bits(value)
        logits.append(value)
    result = (OUTPUT_MAGIC + packed((1,len(rows),int(retain))) +
              packed(state+features+logits+stats[5:13]+stats[13:15]) +
              b"".join(trace_parts))
    if len(result) != sizes(len(rows),retain)[1]:
        raise AssertionError("complete final State/features/logits/trace output")
    return {
        "output":result,"state_words":state,"feature_words":features,
        "logit_words":logits,"event_words":stats[5:13],
        "maximum_mass_error_word":stats[13],"minimum_probability_word":stats[14],
        "trace_records":len(trace_parts),
        "phase_profile_expm1_calls":len(phase_calls)+8*len(rows),
        "full_finite_profile_calls":24+8*len(rows),
        "profile":"declared-v11-word-reference-host",
        "native_execution":False,"Rust_libm_bit_equivalence":False,
        "original_golden_or_trained_qualification":False,
    }


def integration_fixture(length=3):
    """Reuse original component regression parameters and input, explicitly.

    This is an integration regression fixture, not an author/training dataset.
    Original full goldens and trained thresholds remain separate gates.
    """
    from tests.test_hia_hcsn_projection_subset import fixture
    parameters,_,row,_ = fixture()
    rows = [list(row) for _ in range(length)]
    return checkpoint(parameters),rows
