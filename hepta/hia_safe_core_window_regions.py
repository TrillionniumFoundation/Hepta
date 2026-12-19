"""Explicit three-region caller-byte model for a future window validator.

This module is not a Core/ELF admission profile, loader, transaction or proof
receipt. The existing Safe Core entry points do not select it. The roles are
fixed: plan is read-only; window and receipt are mutable. Caller allocation
provenance, liveness and exclusive synchronous use remain assumptions.
"""
from __future__ import annotations

from dataclasses import dataclass


MAX_EXTENT = 1 << 20
STACK_BYTES = 16384
ROLE_PERMISSIONS = (("plan", False), ("window", True), ("receipt", True))


class WindowRegionRejected(ValueError):
    pass


def require(condition, message):
    if not condition:
        raise WindowRegionRejected("E_HIA_WINDOW_REGIONS: " + message)


@dataclass(frozen=True)
class WindowRegions:
    """Six immutable ABI words with a fixed permission inventory.

    words is (plan_ptr, plan_len, window_ptr, window_len, receipt_ptr,
    receipt_len). The only selectable bound is the existing numeric foreign
    extent, at most 1 MiB; it does not establish a live host allocation.
    """

    z: object
    ctx: object
    words: tuple
    extent: int = MAX_EXTENT

    def __post_init__(self):
        require(type(self.words) is tuple and len(self.words) == 6,
                "exactly six immutable pointer/length ABI words are required")
        require(type(self.extent) is int and 1 <= self.extent <= MAX_EXTENT,
                "foreign extent must be an exact integer in 1..1 MiB")
        for word in self.words:
            self._word(word, "ABI word")

    def _word(self, value, label):
        require(self.z.is_bv(value) and value.size() == 64 and value.ctx == self.ctx,
                label + " must be a 64-bit bitvector in the original context")

    def bv(self, value):
        return self.z.BitVecVal(value, 64, ctx=self.ctx)

    def regions(self):
        return tuple((name, self.words[2 * index], self.words[2 * index + 1], mutable)
                     for index, (name, mutable) in enumerate(ROLE_PERMISSIONS))

    def bind_words(self, theory, words):
        """Bind the model to the actual machine ABI; retain no mutable list."""
        require(self.z is theory.z and self.ctx == theory.ctx,
                "region model and machine theory identities differ")
        require(type(words) in (tuple, list) and len(words) == 6,
                "machine ABI must contain exactly the six retained words")
        captured = tuple(words)
        for actual, expected in zip(captured, self.words):
            self._word(actual, "machine ABI word")
            require(self.z.eq(actual, expected),
                    "machine ABI word differs from its retained region descriptor")
        return self.words

    def range_admitted(self, pointer, length):
        """Per-range numeric guards, without pairwise alias or stack premises."""
        self._word(pointer, "range pointer")
        self._word(length, "range length")
        z = self.z
        return z.And(z.ULE(length, self.bv(self.extent)),
                     z.Or(length == 0, z.And(pointer != 0,
                                            z.UGE(pointer + length, pointer))))

    def abi_checks(self):
        """Match wrapper order: each range's three guards, then all pairs.

        The codes are the original extent=1, null=2, address=3 and alias=4.
        Stack separation is a caller premise, never an invented fifth code.
        """
        z = self.z
        regions, checks = self.regions(), []
        for name, pointer, length, _mutable in regions:
            checks.extend((
                (name + "_extent", 1, z.UGT(length, self.bv(self.extent))),
                (name + "_null", 2, z.And(length != 0, pointer == 0)),
                (name + "_address", 3,
                 z.And(length != 0, z.ULT(pointer + length, pointer))),
            ))
        for index, (name, pointer, length, mutable) in enumerate(regions):
            for other, other_pointer, other_length, other_mutable in regions[index + 1:]:
                if mutable or other_mutable:
                    separate = z.Or(length == 0, other_length == 0,
                                    z.ULE(pointer + length, other_pointer),
                                    z.ULE(other_pointer + other_length, pointer))
                    checks.append((name + "_" + other + "_alias", 4, z.Not(separate)))
        return tuple(checks)

    def abi_status(self):
        """Unshifted numeric refusal status, or zero for numerical admission."""
        status = self.bv(0)
        for _name, code, bad in reversed(self.abi_checks()):
            status = self.z.If(bad, self.bv(code), status)
        return status

    def admitted(self):
        return self.abi_status() == 0

    def abi_rejection_word(self):
        """High-32-bit refusal only; zero does not supply a successful Core result."""
        return self.abi_status() << 32

    def caller_assumptions(self, stack_pointer):
        """Original stack envelope, plus each numerically admitted range.

        Use per-range admission here. An unrelated invalid descriptor must
        not erase the stack separation premise for another valid range.
        These expressions are premises, not machine-proved allocation facts.
        """
        self._word(stack_pointer, "stack pointer")
        z = self.z
        result = [
            z.UGE(stack_pointer, self.bv(STACK_BYTES)),
            z.ULE(stack_pointer, self.bv((1 << 64) - 16)),
            stack_pointer & self.bv(15) == self.bv(8),
        ]
        for _name, pointer, length, _mutable in self.regions():
            separate = z.Or(length == 0,
                            z.ULE(pointer + length, stack_pointer - self.bv(STACK_BYTES)),
                            z.UGE(pointer, stack_pointer + self.bv(8)))
            result.append(z.Implies(self.range_admitted(pointer, length), separate))
        return tuple(result)

    def access_allowed(self, address, size, *, write=False):
        """Full nonwrapping interval inside one permitted region.

        Cross-region accesses are refused even for adjacent regions. Numeric
        ABI refusal closes every caller-byte access, including otherwise valid
        regions. Stack accesses are handled by the unchanged Executor path.
        """
        self._word(address, "access address")
        require(type(size) is int and size in (1, 8), "only byte or word accesses are modeled")
        require(type(write) is bool, "exact read/write selection required")
        z, permitted = self.z, []
        amount = self.bv(size)
        for _name, pointer, length, mutable in self.regions():
            if write and not mutable:
                continue
            end = pointer + length
            permitted.append(z.And(
                z.UGE(length, amount), z.UGE(end, pointer),
                z.UGE(address, pointer), z.ULE(address, end),
                z.UGE(end - address, amount),
            ))
        return z.And(self.admitted(), z.Or(*permitted))
