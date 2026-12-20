"""Word-exact oracle and independent real enclosures for HCSN native phase v1.

Prepared source only. The word oracle is not a native result. No Rust libm,
NumPy, model, encoder, policy, optimizer or external data is invoked.
"""
from __future__ import annotations

from fractions import Fraction
from math import isqrt

from hepta.hia_f64_reference import (
    add_bits, mul_bits, div_bits, sqrt_bits, finite_bits,
)
from tools.hia_expm1_negative2_reference import (
    word_reference, check_observed, as_fraction,
)

SIGN = 1 << 63
ZERO = 0
ONE = 0x3ff0000000000000
TWO = 0x4000000000000000
HALF = 0x3fe0000000000000
MU = 0xbfe0000000000000
SIGMA = 0x3fd0000000000000
RATE = HALF
Q = ONE
RESET = 0x3fc999999999999a
TAU = 0x3fb999999999999a
LENGTH = TWO
SPACING = 0x3fa999999999999a
DT = 0x3f8999999999999a
U = Fraction(1, 1 << 53)
CACHE_ABSOLUTE_BOUND = Fraction(1, 1 << 40)
BOUNDARY_ABSOLUTE_BOUND = Fraction(1, 1 << 45)
MAGIC = int.from_bytes(b"HCNP011\0", "little")
SIZES = {1: (32, 736, 736), 2: (3240, 192, 192)}


def packed(words):
    return b"".join(finite_bits(x).to_bytes(8, "little") for x in words)


def unpacked(raw):
    if len(raw) % 8:
        raise ValueError("complete F64 words required")
    return [finite_bits(int.from_bytes(raw[p:p+8], "little"))
            for p in range(0, len(raw), 8)]


def sub(a, b):
    return add_bits(a, b ^ SIGN)


def kappa_word():
    radicand = add_bits(mul_bits(MU, MU),
                       mul_bits(mul_bits(mul_bits(TWO, RATE), SIGMA), SIGMA))
    return div_bits(add_bits(sqrt_bits(radicand), MU), mul_bits(SIGMA, SIGMA))


def _expm1(word, calls):
    result = word_reference(word)
    calls.append({"input_word": word, "output_word": result["word"]})
    return result["word"]


def cache_reference():
    """Exact declared RNE order, including original left-association."""
    calls = []
    k = kappa_word()
    factor = div_bits(Q, mul_bits(RATE, k))
    scale = mul_bits(factor, add_bits(
        mul_bits(k, LENGTH), _expm1(mul_bits(k ^ SIGN, LENGTH), calls)))
    call, psi, waiting = [], [], []
    half_index = HALF
    for _ in range(40):
        y = mul_bits(half_index, SPACING)
        em = _expm1(mul_bits(k ^ SIGN, y), calls)
        exponential = add_bits(ONE, em)
        call.append(div_bits(mul_bits(factor, add_bits(mul_bits(k, y), em)), scale))
        psi.append(mul_bits(exponential, sub(TWO, exponential)))
        half_index = add_bits(half_index, ONE)
    half_index = HALF
    for _ in range(8):
        arg = mul_bits(mul_bits(RATE ^ SIGN, half_index), DT)
        waiting.append(add_bits(ONE, _expm1(arg, calls)))
        half_index = add_bits(half_index, ONE)
    em = _expm1(mul_bits(RATE ^ SIGN, TAU), calls)
    result = [k, scale, *call, *psi, *waiting, add_bits(ONE, em), em ^ SIGN]
    if len(result) != 92 or len(calls) != 50:
        raise AssertionError("fixed phase output/scalar inventory")
    return result, calls


def boundary_reference(state):
    """Full state admission is performed by the unchanged HIA State helper."""
    if len(state) != 400:
        raise ValueError("State400 required")
    for value in state:
        finite_bits(value)
    k, calls = kappa_word(), []
    args, hit, em1 = [], [], []
    for boundary in state[:8]:
        arg = mul_bits(k ^ SIGN, sub(RESET, boundary))
        em = _expm1(arg, calls)
        args.append(arg)
        hit.append(add_bits(ONE, em))
        em1.append(em)
    if len(calls) != 8:
        raise AssertionError("eight boundary scalar evaluations")
    return args + hit + em1, calls


def phase_frame():
    return b"".join(x.to_bytes(8, "little") for x in (MAGIC, 1, 1, 0))


def boundary_frame(state, k=None):
    if len(state) != 400:
        raise ValueError("State400 required")
    header = b"".join(x.to_bytes(8, "little") for x in (MAGIC, 2, 1, 0))
    return header + packed(state) + packed([kappa_word() if k is None else k])


# Independent rational enclosures of exact-real formulas, not the word oracle.
# These formulas interpret the original stored binary64 constants as real values.
# k is enclosed independently, rather than substituting the rounded kappa word.
def point(x):
    x = Fraction(x)
    return x, x


GRID = 1 << 256


def outward(lo, hi):
    """Exact directed 2^-256 enclosure; prevents rational denominator growth."""
    lo, hi = Fraction(lo), Fraction(hi)
    if lo > hi:
        raise ValueError("ordered interval required")
    lower = (lo.numerator*GRID) // lo.denominator
    upper = -((-hi.numerator*GRID) // hi.denominator)
    if not (lower*lo.denominator <= lo.numerator*GRID
            < (lower+1)*lo.denominator
            and (upper-1)*hi.denominator < hi.numerator*GRID
            <= upper*hi.denominator):
        raise AssertionError("directed interval endpoints")
    return Fraction(lower,GRID), Fraction(upper,GRID)


def iadd(a, b):
    return outward(a[0] + b[0], a[1] + b[1])


def ineg(a):
    return -a[1], -a[0]


def isub(a, b):
    return iadd(a, ineg(b))


def imul(a, b):
    choices = (a[0]*b[0], a[0]*b[1], a[1]*b[0], a[1]*b[1])
    return outward(min(choices), max(choices))


def idiv(a, b):
    if not b[0] > 0:
        raise ValueError("positive interval denominator required")
    return imul(a, outward(1/b[1], 1/b[0]))


def sqrt_interval(x, fractional_bits=256):
    if x < 0 or type(fractional_bits) is not int or fractional_bits != 256:
        raise ValueError("fixed positive rational sqrt enclosure")
    grid = 1 << fractional_bits
    n, d = x.numerator * grid * grid, x.denominator
    floor = isqrt(n // d)
    if not floor*floor*d <= n < (floor+1)*(floor+1)*d:
        raise AssertionError("integer sqrt endpoints")
    lo = Fraction(floor, grid)
    hi = lo if floor*floor*d == n else Fraction(floor+1, grid)
    return lo, hi


def kappa_interval():
    mu, sigma, rate = map(as_fraction, (MU, SIGMA, RATE))
    radicand = mu*mu + 2*rate*sigma*sigma
    return idiv(iadd(sqrt_interval(radicand), point(mu)), point(sigma*sigma))


def _real_expm1_interval(x):
    if not -2 <= x <= 0:
        raise ValueError("same original negative-two scalar domain")
    r, halvings = x, 0
    while -r > Fraction(1, 8):
        r /= 2
        halvings += 1
    if halvings > 4:
        raise AssertionError("fixed interval restoration bound")
    term, total = Fraction(1), Fraction(0)
    upper = None
    for n in range(1, 34):
        term *= r/n
        total += term
        if n == 32:
            upper = total
    lo, hi = total, upper
    if hi is None or not -1 <= lo <= hi <= 0:
        raise AssertionError("alternating expm1 enclosure")
    lo, hi = outward(lo, hi)
    for _ in range(halvings):
        lo, hi = outward(lo*(2+lo), hi*(2+hi))
    return lo, hi


def expm1_interval(argument):
    # expm1 is monotone; each endpoint evaluation is separately enclosed.
    return (_real_expm1_interval(argument[0])[0],
            _real_expm1_interval(argument[1])[1])


def exp_interval(argument):
    return iadd(point(1), expm1_interval(argument))


def cache_real_intervals():
    k, one, two = kappa_interval(), point(1), point(2)
    rate, q, length, spacing, dt, tau = [
        point(as_fraction(w)) for w in (RATE, Q, LENGTH, SPACING, DT, TAU)]
    factor = idiv(q, imul(rate, k))
    scale = imul(factor, iadd(imul(k, length), expm1_interval(ineg(imul(k, length)))))
    call, psi, waiting = [], [], []
    for j in range(40):
        y = imul(point(Fraction(2*j+1, 2)), spacing)
        em = expm1_interval(ineg(imul(k, y)))
        e = iadd(one, em)
        call.append(idiv(imul(factor, iadd(imul(k, y), em)), scale))
        psi.append(imul(e, isub(two, e)))
    for j in range(8):
        argument = imul(imul(ineg(rate), point(Fraction(2*j+1, 2))), dt)
        waiting.append(exp_interval(argument))
    em = expm1_interval(ineg(imul(rate, tau)))
    return [k, scale, *call, *psi, *waiting, iadd(one, em), ineg(em)]


def boundary_real_intervals(state):
    if len(state) != 400:
        raise ValueError("State400 required")
    k, reset = kappa_interval(), point(as_fraction(RESET))
    args, hit, em1 = [], [], []
    for b in state[:8]:
        argument = ineg(imul(k, isub(reset, point(as_fraction(b)))))
        em = expm1_interval(argument)
        args.append(argument)
        hit.append(iadd(point(1), em))
        em1.append(em)
    return args + hit + em1


def rational_record(value):
    return {"numerator_hex": hex(value.numerator), "denominator_hex": hex(value.denominator)}


def certify_words(actual, expected, intervals, bound, calls):
    if list(actual) != list(expected) or len(expected) != len(intervals):
        raise AssertionError("complete declared RNE word result differs")
    rows = []
    for j, (word, interval) in enumerate(zip(actual, intervals)):
        value = as_fraction(word)
        lo, hi = interval
        error = max(abs(value-lo), abs(value-hi))
        if error > bound:
            raise AssertionError(("derived component error bound", j))
        rows.append({"index": j, "word_hex": format(word, "016x"),
                     "real_lower": rational_record(lo), "real_upper": rational_record(hi),
                     "absolute_error_upper": rational_record(error)})
    scalar_proofs = [check_observed(c["input_word"], c["output_word"]) for c in calls]
    return {"words": rows, "local_scalar_proofs": scalar_proofs,
            "component_absolute_bound": rational_record(bound),
            "original_libm_bit_equivalence": False, "full_HCSN_forward": False}


def certify_cache(actual):
    expected, calls = cache_reference()
    return certify_words(actual, expected, cache_real_intervals(),
                         CACHE_ABSOLUTE_BOUND, calls)


def certify_boundary(state, actual):
    expected, calls = boundary_reference(state)
    return certify_words(actual, expected, boundary_real_intervals(state),
                         BOUNDARY_ABSOLUTE_BOUND, calls)
