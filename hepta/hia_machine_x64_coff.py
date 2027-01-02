"""Direct, bounded Win64 COFF writer for one framed scalar function.

This is an object encoder, not a linker, loader, machine-code verifier or ABI
proof. The only relocations are three IMAGE_REL_AMD64_ADDR32NB records for one
RUNTIME_FUNCTION. The input text has one fixed allocation prolog/epilog and no
code relocations. Microsoft PE/COFF and x64 exception-handling specifications
define the on-disk records; production emission invokes no external tools.
"""
from __future__ import annotations

import re
import struct

AMD64 = 0x8664
MAX_FRAME_BYTES = 568
MAX_TEXT_BYTES = 32768
_NAME = re.compile(r"[A-Za-z_][A-Za-z_0-9]{0,127}\Z")


class WindowsScalarObjectRejected(ValueError):
    """An object writer request is outside the fixed Win64 scalar profile."""


def _require(condition, message):
    if not condition:
        raise WindowsScalarObjectRejected("E_HIA_WINDOWS_SCALAR_COFF: " + message)


def scalar_unwind_info(frame_bytes):
    """Encode the sole seven-byte SUB RSP,imm32 prolog's stack allocation."""
    _require(type(frame_bytes) is int and 8 <= frame_bytes <= MAX_FRAME_BYTES
             and frame_bytes % 16 == 8, "bounded aligned scalar frame required")
    if frame_bytes <= 128:
        # Version=1, no handler/frame register; one code plus alignment padding.
        return bytes((1, 7, 1, 0, 7, ((frame_bytes // 8 - 1) << 4) | 2, 0, 0))
    # UWOP_ALLOC_LARGE, OpInfo=0; its second slot is the allocation divided by 8.
    return bytes((1, 7, 2, 0, 7, 1)) + struct.pack("<H", frame_bytes // 8)


def write_scalar_coff(text, symbol, frame_bytes):
    """Write one public function, three sections and complete unwind records."""
    _require(type(text) is bytes and 15 < len(text) <= MAX_TEXT_BYTES,
             "immutable bounded instruction bytes required")
    _require(type(symbol) is str and _NAME.fullmatch(symbol) is not None,
             "ordinary bounded function symbol required")
    unwind = scalar_unwind_info(frame_bytes)
    allocation = struct.pack("<I", frame_bytes)
    _require(text.startswith(b"\x48\x81\xec" + allocation)
             and text.endswith(b"\x48\x81\xc4" + allocation + b"\xc3"),
             "text must match the fixed stack-allocation prolog and epilog")

    names = (b".text", b".xdata", b".pdata")
    payloads = (text, unwind, struct.pack("<III", 0, len(text), 0))
    characteristics = (0x60500020, 0x40300040, 0x40300040)
    image = bytearray(20 + 3 * 40)
    headers = []
    for index, (name, payload, flags) in enumerate(zip(names, payloads, characteristics)):
        image.extend(b"\0" * ((-len(image)) % (16 if index == 0 else 4)))
        pointer = len(image)
        image.extend(payload)
        headers.append([name, 0, 0, len(payload), pointer, 0, 0, 0, 0, flags])

    # Each static section symbol below occupies two slots (symbol + aux).
    image.extend(b"\0" * ((-len(image)) % 4))
    headers[2][5] = len(image)
    headers[2][7] = 3
    for offset, symbol_index in ((0, 0), (4, 0), (8, 2)):
        image.extend(struct.pack("<IIH", offset, symbol_index, 3))
    image.extend(b"\0" * ((-len(image)) % 4))
    symbol_pointer = len(image)
    for index, (name, payload) in enumerate(zip(names, payloads)):
        image.extend(struct.pack("<8sIhHBB", name, 0, index + 1, 0, 3, 1))
        image.extend(struct.pack("<IHHIhBBH", len(payload), 3 if index == 2 else 0,
                                 0, 0, 0, 0, 0, 0))
    encoded_name = symbol.encode("ascii")
    strings = b"" if len(encoded_name) <= 8 else encoded_name + b"\0"
    name_field = encoded_name if not strings else struct.pack("<II", 0, 4)
    image.extend(struct.pack("<8sIhHBB", name_field, 0, 1, 0x20, 2, 0))
    image.extend(struct.pack("<I", 4 + len(strings)) + strings)
    struct.pack_into("<HHIIIHH", image, 0, AMD64, 3, 0, symbol_pointer, 7, 0, 0)
    for index, header in enumerate(headers):
        struct.pack_into("<8sIIIIIIHHI", image, 20 + index * 40, *header)
    return bytes(image)
