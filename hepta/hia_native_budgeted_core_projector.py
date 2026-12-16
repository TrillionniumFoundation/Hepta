"""Explicit native byte adapter for the bounded whole-Core module projector.

The selected HIA image decodes the complete request and owns partition,
interface and serialization decisions. This adapter allocates three private
buffers and retains their complete returned bytes. It does not decode JSON,
partition Core, admit function bodies, select a default image or install one.
Callers retain the original whole-Core and budgeted body/resource admission.

The inherited image owner provides the existing Linux x86-64 six-argument
ABI and immutable RW-to-RX mapping. This module adds no image lifecycle API.
"""
from __future__ import annotations

import ctypes
from dataclasses import dataclass, field

from .hia_json_preflight_native import NativeHiaJsonImage
from .hia_native_budgeted_projection_wire import (
    HEADER_BYTES,
    MAX_WIRE_BYTES,
    NativeBudgetedProjectionWire,
    decode_native_budgeted_projection_wire,
)

MAX_INPUT_BYTES = 8 << 20
OUTPUT_SCRATCH_BYTES = 16 << 20
WORKSPACE_BYTES = 75874440
OUTPUT_INITIAL_BYTE = 0xA5


class NativeBudgetedCoreProjectionRejected(ValueError):
    """A returned capture cannot supply a complete projector transport."""

    def __init__(self, message: str, status: int):
        self.status = status
        super().__init__(message)


@dataclass(frozen=True, slots=True)
class NativeBudgetedCoreProjectionCapture:
    """Complete ordinary return data, including rejection and scratch bytes.

    The initial output is entirely ``OUTPUT_INITIAL_BYTE``; the initial
    workspace is entirely zero. The decoder may use the output after the
    returned packet as private key-table scratch, so that tail is retained
    without an unchanged-sentinel assertion. A capture is data, not evidence
    that Core admission or native-image source qualification has occurred.
    """

    status: int
    source_before: bytes = field(repr=False)
    source_after: bytes = field(repr=False)
    output_after: bytes = field(repr=False)
    workspace_after: bytes = field(repr=False)

    def packet_bytes(self) -> bytes:
        """Return only the complete, bounded packet selected by the status."""
        if (type(self.source_before) is not bytes
                or not 0 < len(self.source_before) <= MAX_INPUT_BYTES
                or type(self.source_after) is not bytes
                or type(self.output_after) is not bytes
                or len(self.output_after) != OUTPUT_SCRATCH_BYTES
                or type(self.workspace_after) is not bytes
                or len(self.workspace_after) != WORKSPACE_BYTES):
            raise NativeBudgetedCoreProjectionRejected(
                "incomplete native projector buffer capture", self.status)
        if self.source_after != self.source_before:
            raise NativeBudgetedCoreProjectionRejected(
                "native projector modified its captured input", self.status)
        if type(self.status) is not int or not HEADER_BYTES <= self.status <= MAX_WIRE_BYTES:
            raise NativeBudgetedCoreProjectionRejected(
                "native projector refused or returned an invalid packet length", self.status)
        return self.output_after[:self.status]

    def decode(self) -> NativeBudgetedProjectionWire:
        """Check the frozen byte frame while leaving request JSON opaque."""
        return decode_native_budgeted_projection_wire(self.packet_bytes())


class NativeBudgetedCoreProjector(NativeHiaJsonImage):
    """An explicitly supplied image with private buffers for each call."""

    def capture(self, raw: bytes) -> NativeBudgetedCoreProjectionCapture:
        """Call once and preserve every returned byte before interpretation.

        The 16 MiB output allocation includes decoder scratch. The returned
        packet keeps its separate 8 MiB limit. The workspace is the existing
        projector allocation; this adapter does not raise compiler limits.
        A process owner remains responsible for native execution and timeout.
        """
        if type(raw) is not bytes or not 0 < len(raw) <= MAX_INPUT_BYTES:
            raise ValueError("a nonempty immutable request within 8 MiB is required")
        source = ctypes.create_string_buffer(raw, len(raw))
        output = ctypes.create_string_buffer(OUTPUT_SCRATCH_BYTES)
        ctypes.memset(output, OUTPUT_INITIAL_BYTE, OUTPUT_SCRATCH_BYTES)
        workspace = ctypes.create_string_buffer(WORKSPACE_BYTES)
        status = self._entry(source, len(raw), output, OUTPUT_SCRATCH_BYTES,
                             workspace, WORKSPACE_BYTES)
        return NativeBudgetedCoreProjectionCapture(
            status, raw, source.raw, output.raw, workspace.raw)
