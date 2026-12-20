"""Exact integer reference for opt-in Core v10 finite binary64 operations.

The VM keeps logical f64 values as exact bit words. Only its four typed F64
instructions call this module; ordinary integer operations remain separate.
No Python float, decimal parsing, libm, FMA or environmental rounding is used.
"""
from __future__ import annotations

_SIGN = 1 << 63
_FRACTION = (1 << 52) - 1
_HIDDEN = 1 << 52


class F64Trap(ArithmeticError):
    def __init__(self, code: str):
        self.code = code
        super().__init__(code)


def finite_bits(value: int) -> int:
    """One exact finite word, retaining signed zero and every subnormal."""
    if type(value) is not int or not 0 <= value < 1 << 64:
        raise ValueError("an exact unsigned 64-bit word is required")
    if ((value >> 52) & 0x7ff) == 0x7ff:
        raise F64Trap("nonfinite")
    return value


def _dyadic(bits: int) -> tuple[int, int, int]:
    exponent = (bits >> 52) & 0x7ff
    mantissa = bits & _FRACTION
    if exponent:
        mantissa |= _HIDDEN
        power = exponent - 1075
    else:
        power = -1074
    return bits >> 63, mantissa, power


def _round_shift_even(value: int, shift: int) -> int:
    if shift <= 0:
        return value << -shift
    quotient, remainder = divmod(value, 1 << shift)
    half = 1 << (shift - 1)
    if remainder > half or (remainder == half and quotient & 1):
        quotient += 1
    return quotient


def _encode(integer: int, power: int, zero_sign: int) -> int:
    """Round integer*2**power once, nearest with ties to even."""
    if integer == 0:
        return zero_sign << 63
    sign = int(integer < 0)
    magnitude = abs(integer)
    bit_count = magnitude.bit_length()
    top_power = power + bit_count - 1
    if top_power < -1022:
        # Subnormal spacing is 2**-1074; a carry creates the smallest normal.
        coefficient = _round_shift_even(magnitude, -(power + 1074))
        if coefficient > _HIDDEN:
            raise RuntimeError("subnormal rounding invariant")
        return (sign << 63) | coefficient
    significand = _round_shift_even(magnitude, bit_count - 53)
    if significand == 1 << 53:
        significand >>= 1
        top_power += 1
    if top_power > 1023:
        raise F64Trap("overflow")
    if not _HIDDEN <= significand < 1 << 53 or top_power < -1022:
        raise RuntimeError("normal rounding invariant")
    return (sign << 63) | ((top_power + 1023) << 52) | (significand - _HIDDEN)


def add_bits(left: int, right: int) -> int:
    """One rounded addition; do not reassociate."""
    left, right = finite_bits(left), finite_bits(right)
    ls, lm, le = _dyadic(left)
    rs, rm, re = _dyadic(right)
    power = min(le, re)
    a = lm << (le - power)
    b = rm << (re - power)
    total = (-a if ls else a) + (-b if rs else b)
    # RNE exact cancellation is +0; only -0 + -0 is -0.
    zero_sign = int(lm == 0 and rm == 0 and ls == 1 and rs == 1)
    return finite_bits(_encode(total, power, zero_sign))


def mul_bits(left: int, right: int) -> int:
    """One rounded multiplication; never a fused multiply-add."""
    left, right = finite_bits(left), finite_bits(right)
    ls, lm, le = _dyadic(left)
    rs, rm, re = _dyadic(right)
    sign = ls ^ rs
    product = lm * rm
    return finite_bits(_encode(-product if sign else product, le + re, sign))
