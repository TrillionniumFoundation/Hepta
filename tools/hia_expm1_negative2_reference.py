"""Integer/Fraction oracle for the additive HIA expm1[-2,0] profile.

Source preparation only. This module does not invoke a model, Rust libm, a
native image or the HIA evaluator. Its word simulation is an independent
comparison target for a future observed native call, not native evidence.
"""
from __future__ import annotations

from fractions import Fraction

from hepta.hia_f64_reference import add_bits, mul_bits, finite_bits

SIGN = 1 << 63
MASK = SIGN - 1
ONE = 0x3ff0000000000000
TWO = 0x4000000000000000
HALF = 0x3fe0000000000000
EIGHTH = 0x3fc0000000000000
TINY = 0x3c90000000000000
NEGATIVE_ONE = SIGN | ONE
COEFFICIENTS = (
    0x3ff0000000000000,  # 1/1
    0x3fe0000000000000,  # 1/2
    0x3fc5555555555555,  # 1/6
    0x3fa5555555555555,  # 1/24
    0x3f81111111111111,  # 1/120
    0x3f56c16c16c16c17,  # 1/720
    0x3f2a01a01a01a01a,  # 1/5040
    0x3efa01a01a01a01a,  # 1/40320
    0x3ec71de3a556c734,  # 1/362880
    0x3e927e4fb7789f5c,  # 1/3628800
    0x3e5ae64567f544e4,  # 1/39916800
    0x3e21eed8eff8d898,  # 1/479001600
)
U = Fraction(1, 1 << 53)
GAMMA24 = 24 * U / (1 - 24 * U)
LOCAL_DOUBLING = 2 * U + U * U
GLOBAL_ABSOLUTE_BOUND = Fraction(1, 1 << 46)


def admitted(word: int) -> bool:
    return (type(word) is int and 0 <= word < 1 << 64
            and word & MASK <= TWO
            and (bool(word & SIGN) or word & MASK == 0))


def _clip(word: int) -> int:
    finite_bits(word)
    if word & SIGN == 0:
        return 0
    return NEGATIVE_ONE if word & MASK > ONE else word


def word_reference(word: int) -> dict:
    """Same declared order, using the repository's exact integer RNE primitives."""
    if not admitted(word):
        raise ValueError("finite x in [-2,0], including either signed zero, required")
    if word & MASK <= TINY:
        return {"word": word, "halvings": 0, "tiny": True,
                "rounded_arithmetic_calls": 0}
    r = finite_bits(word)
    k = 0
    while r & MASK > EIGHTH:
        r = mul_bits(r, HALF)
        k += 1
    if not 0 <= k <= 4:
        raise AssertionError("fixed-domain halving proof contradicted")
    p = COEFFICIENTS[-1]
    for c in reversed(COEFFICIENTS[:-1]):
        p = add_bits(c, mul_bits(r, p))
    t = _clip(mul_bits(r, p))
    for _ in range(k):
        t = _clip(mul_bits(t, add_bits(TWO, t)))
    return {"word": t, "halvings": k, "tiny": False,
            "rounded_arithmetic_calls": 23 + 3 * k}


def as_fraction(word: int) -> Fraction:
    finite_bits(word)
    exponent = (word >> 52) & 0x7ff
    fraction = word & ((1 << 52) - 1)
    if exponent:
        integer, power = fraction | (1 << 52), exponent - 1075
    else:
        integer, power = fraction, -1074
    if word & SIGN:
        integer = -integer
    return (Fraction(integer << power) if power >= 0
            else Fraction(integer, 1 << -power))


def independent_interval(word: int) -> tuple[Fraction, Fraction]:
    """Alternating Taylor enclosure of REAL exp(x)-1; no floating exp."""
    if not admitted(word):
        raise ValueError("oracle domain")
    x = as_fraction(word)
    if word & MASK <= TINY:
        return x, x + x * x / 2
    r, k = x, 0
    while -r > Fraction(1, 8):
        r /= 2
        k += 1
    # On [-1/8,0], every next magnitude decreases. Even partial sum is
    # an upper bound and the next odd partial sum is a lower bound.
    term, partial = Fraction(1), Fraction(0)
    upper = None
    for n in range(1, 34):
        term *= r / n
        partial += term
        if n == 32:
            upper = partial
    lower = partial
    if upper is None or not -1 <= lower <= upper <= 0:
        raise AssertionError("independent alternating enclosure")
    for _ in range(k):
        lower = lower * (2 + lower)
        upper = upper * (2 + upper)
    return lower, upper


def analytic_bound(word: int) -> Fraction:
    if not admitted(word):
        raise ValueError("bound domain")
    x = as_fraction(word)
    if word & MASK <= TINY:
        return x * x / 2
    r, k = x, 0
    while -r > Fraction(1, 8):
        r /= 2
        k += 1
    factorial13 = 6227020800
    magnitude = -r
    initial = GAMMA24 * magnitude / (1 - magnitude)
    initial += magnitude ** 13 / factorial13
    return (1 << k) * initial + ((1 << k) - 1) * LOCAL_DOUBLING


def rational_record(x: Fraction) -> dict:
    return {"numerator_hex": hex(x.numerator), "denominator_hex": hex(x.denominator)}


def check_observed(word: int, returned_word: int) -> dict:
    """Reject any word mismatch or contradiction of the real error enclosure."""
    expected = word_reference(word)
    if returned_word != expected["word"]:
        raise AssertionError("native word differs from declared separate-RNE order")
    value = as_fraction(returned_word)
    lo, hi = independent_interval(word)
    bound = analytic_bound(word)
    upper = max(abs(value - lo), abs(value - hi))
    if upper > bound or bound > GLOBAL_ABSOLUTE_BOUND:
        raise AssertionError("real expm1 error certificate contradicted")
    if not -1 <= value <= 0:
        raise AssertionError("projected range")
    return {
        "input_word_hex": format(word, "016x"),
        "output_word_hex": format(returned_word, "016x"),
        "expected_word_hex": format(expected["word"], "016x"),
        "halvings": expected["halvings"], "tiny": expected["tiny"],
        "rounded_arithmetic_calls": expected["rounded_arithmetic_calls"],
        "real_oracle_lower": rational_record(lo),
        "real_oracle_upper": rational_record(hi),
        "real_error_upper": rational_record(upper),
        "analytic_error_bound": rational_record(bound),
        "correctly_rounded_real_expm1_claim": expected["tiny"],
        "native_libm_bit_equality_claim": False,
    }


def boundary_words() -> tuple[int, ...]:
    # Deterministic representational boundaries of THIS kernel; no sample
    # search, fitted cases, new model data or random fixture.
    magnitudes = {0, 1, 0x000fffffffffffff, 0x0010000000000000}
    for center in (TINY, EIGHTH, 0x3fd0000000000000, HALF, ONE, TWO):
        magnitudes.update(w for w in (center - 1, center, center + 1)
                          if 0 <= w <= TWO)
    return (0,) + tuple(SIGN | w for w in sorted(magnitudes))


def rejected_words() -> tuple[int, ...]:
    return (1, ONE, TWO, SIGN | (TWO + 1), 0x7fefffffffffffff,
            0xffefffffffffffff, 0x7ff0000000000000, 0xfff0000000000000,
            0x7ff8000000000001, 0xfff8000000000001,
            0x7ff0000000000001, 0xfff0000000000001)
