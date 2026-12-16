"""Read the versioned byte transport from the HIA whole-Core projector.

The payloads remain the exact bytes emitted by the native projector. This
module does not parse JSON, verify Core, compile, load or execute code. A
decoded value is ordinary data, not evidence that its source was admitted.
Callers retain complete original-Core and budgeted body/resource admission
and the existing object frontend's checks.

Version 1 is a 32-byte little-endian header (magic, version, module count,
public-module index), then one u64 length and complete request per module.
The complete transport, including the header and lengths, is at most 8 MiB.
The producer's larger scratch allocation does not enlarge this wire bound.
"""
from __future__ import annotations

from dataclasses import dataclass, field
import struct

MAGIC = b"HIANBP01"
VERSION = 1
MAX_MODULES = 64
MAX_WIRE_BYTES = 8 << 20
HEADER_BYTES = 32
_HEADER = struct.Struct("<8sQQQ")
_LENGTH = struct.Struct("<Q")


class NativeBudgetedProjectionWireRejected(ValueError):
    """The complete supplied byte string is outside this transport profile."""


@dataclass(frozen=True, slots=True)
class NativeBudgetedProjectionWire:
    """Untrusted immutable request bytes in the producer's module order."""

    public_module_index: int
    requests: tuple[bytes, ...] = field(repr=False)

    @property
    def module_count(self) -> int:
        return len(self.requests)

    @property
    def output_profiles(self) -> tuple[str, ...]:
        return tuple("elf" if i == self.public_module_index else "flat"
                     for i in range(self.module_count))


def decode_native_budgeted_projection_wire(raw: bytes) -> NativeBudgetedProjectionWire:
    """Consume one complete bounded transport without interpreting payloads.

    The selected native producer and upstream complete-Core admission remain
    the caller's responsibility. Neither this dataclass nor a successful
    decode grants execution permission or establishes a relation to source.
    """
    if type(raw) is not bytes or not HEADER_BYTES <= len(raw) <= MAX_WIRE_BYTES:
        raise NativeBudgetedProjectionWireRejected(
            "a complete immutable transport within the 8 MiB bound is required")
    magic, version, count, public = _HEADER.unpack_from(raw)
    if magic != MAGIC or version != VERSION:
        raise NativeBudgetedProjectionWireRejected("unsupported projector transport or version")
    if not 1 <= count <= MAX_MODULES or public >= count:
        raise NativeBudgetedProjectionWireRejected("invalid module count or public-module index")
    offset = HEADER_BYTES
    requests = []
    for _ in range(count):
        if len(raw) - offset < _LENGTH.size:
            raise NativeBudgetedProjectionWireRejected("incomplete module request length")
        size, = _LENGTH.unpack_from(raw, offset)
        offset += _LENGTH.size
        if size == 0 or size > len(raw) - offset:
            raise NativeBudgetedProjectionWireRejected("empty or incomplete module request")
        end = offset + size
        requests.append(raw[offset:end])
        offset = end
    if offset != len(raw):
        raise NativeBudgetedProjectionWireRejected("bytes remain after the declared module requests")
    return NativeBudgetedProjectionWire(public, tuple(requests))
