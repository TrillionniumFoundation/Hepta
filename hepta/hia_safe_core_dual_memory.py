"""Independent byte-memory foundation for a NEW dual-borrow proof profile.

This module builds formulas only. It does not register an Agent profile, prove
an artifact, execute code, or change the existing single-borrow checker.
The two caller ranges share one arbitrary byte array; alias rejection is proved
as a wrapper outcome, never assumed before the wrapper is checked.
"""
from dataclasses import dataclass


MAX_EXTENT = 1 << 20
STACK_BYTES = 16384


class DualMemoryRejected(ValueError):
    """The proposed dual-range model cannot represent the supplied contract."""


def require(condition, message):
    if not condition:
        raise DualMemoryRejected(message)


@dataclass(frozen=True)
class BorrowedRange:
    pointer: object
    length: object
    mutable: bool


@dataclass(frozen=True)
class AbiRejection:
    status: int
    condition: object


@dataclass(frozen=True)
class AbiPartition:
    accepted: object
    rejections: tuple


class DualBorrowedMemory:
    """Exact readbuf, mutbuf order, including rejected overlapping raw ranges.

    Foreign memory access is permitted only after every numeric ABI guard.
    Live allocations and a conforming stack remain caller premises; this class
    cannot establish OS mappings, liveness, execution or authority.
    """

    def __init__(self, z, ctx, ranges, *, extent):
        require(type(extent) is int and 1 <= extent <= MAX_EXTENT,
                "extent must be an exact bounded integer")
        require(type(ranges) is tuple and len(ranges) == 2
                and all(type(item) is BorrowedRange for item in ranges),
                "exactly two immutable borrowed-range descriptors required")
        require(type(ranges[0].mutable) is bool and ranges[0].mutable is False
                and type(ranges[1].mutable) is bool and ranges[1].mutable is True,
                "the explicit ABI is readbuf followed by mutbuf")
        self.z, self.ctx, self.ranges, self.extent = z, ctx, ranges, extent
        for item in ranges:
            self._word(item.pointer)
            self._word(item.length)
        self.partition = self._partition()

    def _word(self, value):
        require(self.z.is_bv(value) and value.size() == 64 and value.ctx is self.ctx,
                "a 64-bit word in the same solver context is required")
        return value

    def _memory(self, value):
        require(self.z.is_array(value) and value.ctx is self.ctx
                and value.domain() == self.z.BitVecSort(64, self.ctx)
                and value.range() == self.z.BitVecSort(8, self.ctx),
                "one shared 64-bit-address / 8-bit-byte array is required")
        return value

    def _size(self, size):
        require(type(size) is int and size in (1, 8),
                "the explicit access widths are one or eight bytes")
        return size

    def _bv(self, value):
        return self.z.BitVecVal(value, 64, ctx=self.ctx)

    def _partition(self):
        z = self.z
        active = z.BoolVal(True, ctx=self.ctx)
        rejected = []
        for item in self.ranges:
            p, n = item.pointer, item.length
            for status, bad in (
                (1, z.UGT(n, self._bv(self.extent))),
                (2, z.And(n != 0, p == 0)),
                (3, z.And(n != 0, z.ULT(p + n, p))),
            ):
                rejected.append(AbiRejection(status, z.And(active, bad)))
                active = z.And(active, z.Not(bad))
        left, right = self.ranges
        separated = z.Or(left.length == 0, right.length == 0,
                         z.ULE(left.pointer + left.length, right.pointer),
                         z.ULE(right.pointer + right.length, left.pointer))
        rejected.append(AbiRejection(4, z.And(active, z.Not(separated))))
        active = z.And(active, separated)
        return AbiPartition(active, tuple(rejected))

    def guard_status_word(self):
        """Guard return word only: zero denotes entry into Core, not its result."""
        value = self._bv(0)
        for row in reversed(self.partition.rejections):
            value = self.z.If(row.condition, self._bv(row.status << 32), value)
        return value

    def _contains(self, item, address, size):
        z = self.z
        end = item.pointer + item.length
        return z.And(z.UGE(item.length, self._bv(size)),
                     z.UGE(end, item.pointer), z.UGE(address, item.pointer),
                     z.ULE(address, end), z.UGE(end - address, self._bv(size)))

    def access_allowed(self, address, size, *, write):
        """An entire access must belong to ONE range, with the right permission."""
        self._word(address)
        self._size(size)
        require(type(write) is bool, "write permission must be an exact boolean")
        allowed = [self._contains(item, address, size) for item in self.ranges
                   if not write or item.mutable]
        return self.z.And(self.partition.accepted, self.z.Or(*allowed))

    def load(self, memory, address, size):
        """Return (allowed, little-endian value); callers must handle denial."""
        self._memory(memory)
        allowed = self.access_allowed(address, size, write=False)
        parts = [self.z.Select(memory, address + self._bv(index))
                 for index in range(size)]
        value = self.z.Concat(*reversed(parts)) if size == 8 else parts[0]
        return allowed, value

    def store(self, memory, address, size, value):
        """Return (allowed, memory); denied accesses preserve the ENTIRE array."""
        self._memory(memory)
        allowed = self.access_allowed(address, size, write=True)
        require(self.z.is_bv(value) and value.size() == size * 8
                and value.ctx is self.ctx, "store value width or context differs")
        changed = memory
        for index in range(size):
            changed = self.z.Store(changed, address + self._bv(index),
                                   self.z.Extract(index * 8 + 7, index * 8, value))
        return allowed, self.z.If(allowed, changed, memory)

    def stack_disjoint_assumptions(self, stack_pointer):
        """Conditional caller premises; they deliberately DO NOT assume no alias.

        The caller also binds the existing nonwrapping, aligned 16 KiB stack
        premise. Rejected ABI states remain in the raw argument domain.
        """
        self._word(stack_pointer)
        z = self.z
        result = []
        for item in self.ranges:
            p, n = item.pointer, item.length
            basic = z.And(z.ULE(n, self._bv(self.extent)),
                          z.Or(n == 0, z.And(p != 0, z.UGE(p + n, p))))
            separate = z.Or(n == 0, z.ULE(p + n, stack_pointer - self._bv(STACK_BYTES)),
                            z.UGE(p, stack_pointer + self._bv(8)))
            result.append(z.Implies(basic, separate))
        return tuple(result)
