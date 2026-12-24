"""Closed Q32-support arithmetic semantics for a NEW optional proof profile.

These are formulas, not execution/proof receipts. The old decoder does not
admit the new machine forms unless its separate explicit option is selected.
"""
from dataclasses import dataclass


class DualArithmeticRejected(ValueError):
    """The explicit unsigned-64 model cannot represent these arguments."""


def _word(z, ctx, value):
    if not (z.is_bv(value) and value.size() == 64 and value.ctx is ctx):
        raise DualArithmeticRejected("a 64-bit word in the same context is required")
    return value


def _flag(z, ctx, value):
    if not (z.is_bool(value) and value.ctx is ctx):
        raise DualArithmeticRejected("a Boolean flag in the same context is required")
    return value


@dataclass(frozen=True)
class CheckedUnsigned:
    value: object
    abort: object


@dataclass(frozen=True)
class UnsignedMultiply:
    rax: object
    rdx: object
    cf: object
    zf: object


@dataclass(frozen=True)
class LogicalShift:
    value: object
    cf: object
    zf: object


def checked_mul_u64(z, ctx, left, right):
    """Source unsigned checked multiplication, including its abort predicate."""
    _word(z, ctx, left)
    _word(z, ctx, right)
    full = z.ZeroExt(64, left) * z.ZeroExt(64, right)
    return CheckedUnsigned(z.Extract(63, 0, full), z.Extract(127, 64, full) != 0)


def checked_shr_u64(z, ctx, value, count):
    """Source checked shift; the value is irrelevant on the abort branch."""
    _word(z, ctx, value)
    _word(z, ctx, count)
    return CheckedUnsigned(z.LShR(value, count), z.UGE(count, z.BitVecVal(64, 64, ctx=ctx)))


def machine_mul_u64(z, ctx, old_rax, old_source):
    """x86 MUL r64: read both old operands before assigning RDX:RAX.

    ZF is fresh and unconstrained. It belongs in the adversarial violation
    query; there is no caller argument that can select a convenient ZF.
    OF equals CF, but the existing closed condition-code model never uses OF.
    """
    _word(z, ctx, old_rax)
    _word(z, ctx, old_source)
    full = z.ZeroExt(64, old_rax) * z.ZeroExt(64, old_source)
    high = z.Extract(127, 64, full)
    return UnsignedMultiply(z.Extract(63, 0, full), high, high != 0,
                            z.FreshBool("dual_mul_undefined_zf", ctx=ctx))


def machine_shr_u64_cl(z, ctx, old_value, old_rcx, old_cf, old_zf):
    """x86 SHR r64,CL with the actual six-bit mask and zero-count flag rule."""
    _word(z, ctx, old_value)
    _word(z, ctx, old_rcx)
    _flag(z, ctx, old_cf)
    _flag(z, ctx, old_zf)
    count = old_rcx & z.BitVecVal(63, 64, ctx=ctx)
    zero = count == 0
    shifted = z.LShR(old_value, count)
    carry = z.Extract(0, 0, z.LShR(old_value, count - 1)) == 1
    return LogicalShift(shifted, z.If(zero, old_cf, carry),
                        z.If(zero, old_zf, shifted == 0))
