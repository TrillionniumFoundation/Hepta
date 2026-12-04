"""Bounded direct arm64 Mach-O object construction for Apple platforms.

The text is a single linker atom: MH_SUBSECTIONS_VIA_SYMBOLS is deliberately
absent. Calls to definitions in that same atom are fixed directly. Remaining
BL sites use zero-addend ARM64_RELOC_BRANCH26 external relocations. No assembler
or object conversion tool participates in these bytes.
"""
from __future__ import annotations

import re
import struct

CPU_TYPE_ARM64 = 0x0100000c
MAX_OBJECT_BYTES = 64 * 1024 * 1024
MAX_TEXT_BYTES = 16 * 1024 * 1024
MAX_SYMBOLS = 65536
PLATFORMS = {
    "aarch64-apple-darwin": (1, 11 << 16),
    "aarch64-apple-ios": (2, 15 << 16),
}
_NAME = re.compile(r"[A-Za-z_][A-Za-z_0-9]{0,191}\Z")


class AppleMachineObjectRejected(ValueError):
    """The exact object description is outside this finite Mach-O profile."""


def _name(value):
    if type(value) is not str or _NAME.fullmatch(value) is None:
        raise AppleMachineObjectRejected("invalid Mach-O C symbol name")
    return value


def _integer(value, low, high):
    return type(value) is int and low <= value < high


def write_macho_object(code, symbols, relocations, *, target, text_alignment=16):
    """Return (resolved text, object) for one ordinary arm64 Apple object.

    Function descriptions have name/offset/size/global fields. Call descriptions
    have offset/symbol/type=2/addend=0 fields. No arm64e, variadic, aggregate,
    TLS, initializer, data-section or authenticated-pointer object is inferred.
    """
    if type(target) is not str or target not in PLATFORMS:
        raise AppleMachineObjectRejected("unreviewed Apple target")
    if type(text_alignment) is not int or text_alignment not in {16, 32, 64}:
        raise AppleMachineObjectRejected("unreviewed text alignment")
    if type(code) is not bytes or not code or len(code) % 4 or len(code) > MAX_TEXT_BYTES:
        raise AppleMachineObjectRejected("nonempty immutable aligned machine bytes required")
    if (type(symbols) is not list or not 1 <= len(symbols) < MAX_SYMBOLS
            or type(relocations) is not list or len(relocations) > len(code) // 4):
        raise AppleMachineObjectRejected("invalid symbol/relocation inventory")
    definitions = {}
    for row in symbols:
        if type(row) is not dict or set(row) != {"name", "offset", "size", "global"}:
            raise AppleMachineObjectRejected("invalid function description")
        name = _name(row["name"])
        if (name in definitions or type(row["global"]) is not bool
                or not _integer(row["offset"], 0, len(code))
                or not _integer(row["size"], 1, len(code) + 1)
                or row["offset"] + row["size"] > len(code)
                or row["offset"] % 4 or row["size"] % 4):
            raise AppleMachineObjectRejected("duplicate, unaligned or unbounded function")
        definitions[name] = dict(row)
    spans = sorted((r["offset"], r["offset"] + r["size"]) for r in definitions.values())
    if any(b[0] < a[1] for a, b in zip(spans, spans[1:])):
        raise AppleMachineObjectRejected("overlapping functions")
    ordered = []
    for row in relocations:
        if (type(row) is not dict or set(row) != {"offset", "symbol", "type", "addend"}
                or not _integer(row["offset"], 0, len(code) - 3) or row["offset"] % 4
                or type(row["type"]) is not int or row["type"] != 2
                or type(row["addend"]) is not int or row["addend"] != 0):
            raise AppleMachineObjectRejected("only zero-addend aligned BRANCH26 calls are admitted")
        _name(row["symbol"])
        if code[row["offset"]:row["offset"] + 4] != b"\0\0\0\x94":
            raise AppleMachineObjectRejected("relocation does not name a BL placeholder")
        ordered.append(dict(row))
    ordered.sort(key=lambda r: r["offset"])
    previous, span_index = -4, 0
    text, external = bytearray(code), []
    for row in ordered:
        offset = row["offset"]
        if offset - previous < 4:
            raise AppleMachineObjectRejected("overlapping call relocations")
        previous = offset
        while span_index < len(spans) and spans[span_index][1] <= offset:
            span_index += 1
        if (span_index == len(spans) or offset < spans[span_index][0]
                or offset + 4 > spans[span_index][1]):
            raise AppleMachineObjectRejected("call lies outside a declared function")
        if row["symbol"] in definitions:
            delta = definitions[row["symbol"]]["offset"] - offset
            if delta % 4 or not -(1 << 27) <= delta < (1 << 27):
                raise AppleMachineObjectRejected("internal BL exceeds its signed range")
            struct.pack_into("<I", text, offset, 0x94000000 | ((delta >> 2) & 0x3ffffff))
        else:
            external.append(row)
    undefined = sorted({r["symbol"] for r in external})
    local = sorted((r for r in definitions.values() if not r["global"]), key=lambda r: r["name"])
    public = sorted((r for r in definitions.values() if r["global"]), key=lambda r: r["name"])
    if len(definitions) + len(undefined) > MAX_SYMBOLS:
        raise AppleMachineObjectRejected("symbol inventory exceeds bound")
    strings, offsets = bytearray(b"\0"), {}
    for name in sorted(set(definitions) | set(undefined)):
        offsets[name] = len(strings)
        strings.extend(("_" + name).encode("ascii") + b"\0")
    symtab, indexes = bytearray(), {}
    for row in local + public:
        indexes[row["name"]] = len(symtab) // 16
        symtab.extend(struct.pack("<IBBHQ", offsets[row["name"]],
                                  0x0f if row["global"] else 0x0e, 1, 0, row["offset"]))
    for name in undefined:
        indexes[name] = len(symtab) // 16
        symtab.extend(struct.pack("<IBBHQ", offsets[name], 0x01, 0, 0, 0))
    reltab = bytearray()
    # Mach-O relocation tables are ordered by decreasing section address.
    for row in reversed(external):
        attributes = indexes[row["symbol"]] | (1 << 24) | (2 << 25) | (1 << 27) | (2 << 28)
        reltab.extend(struct.pack("<II", row["offset"], attributes))
    command_bytes = 152 + 24 + 80 + 24
    text_at = (32 + command_bytes + text_alignment - 1) & -text_alignment
    image = bytearray(b"\0" * text_at)
    image.extend(text)
    image.extend(b"\0" * (-len(image) % 8))
    reloc_at = len(image)
    image.extend(reltab)
    sym_at = len(image)
    image.extend(symtab)
    str_at = len(image)
    image.extend(strings)
    if len(image) > MAX_OBJECT_BYTES:
        raise AppleMachineObjectRejected("Mach-O object exceeds byte budget")
    segment = struct.pack("<II16sQQQQiiII", 0x19, 152, b"", 0, len(text),
                          text_at, len(text), 5, 5, 1, 0)
    section = struct.pack("<16s16sQQIIIIIIII", b"__text", b"__TEXT", 0, len(text),
                          text_at, text_alignment.bit_length() - 1,
                          reloc_at if external else 0, len(external), 0x80000400, 0, 0, 0)
    symbols_command = struct.pack("<IIIIII", 2, 24, sym_at, len(indexes), str_at, len(strings))
    dynamic_symbols = struct.pack("<20I", 0x0b, 80, 0, len(local), len(local), len(public),
                                  len(local) + len(public), len(undefined), *([0] * 12))
    platform, minimum = PLATFORMS[target]
    build_version = struct.pack("<6I", 0x32, 24, platform, minimum, 0, 0)
    commands = segment + section + symbols_command + dynamic_symbols + build_version
    if len(commands) != command_bytes:
        raise AppleMachineObjectRejected("internal load-command size disagreement")
    # Ordinary ARM64_ALL, MH_OBJECT, no executable-stack/subsections/init flags.
    image[:32] = struct.pack("<8I", 0xfeedfacf, CPU_TYPE_ARM64, 0, 1, 4, command_bytes, 0, 0)
    image[32:32 + command_bytes] = commands
    return bytes(text), bytes(image)


from .hia_loaded_source import register_loaded_module as _register_loaded_source
_register_loaded_source(__name__)

