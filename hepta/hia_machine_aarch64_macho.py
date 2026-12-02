"""Closed arm64 Mach-O object container for directly emitted A64 text.

The reviewed object has one __TEXT,__text section, ordinary local/defined/
undefined symbols, explicit build-version metadata and only external BRANCH26
relocations. It does not generate target instructions or invoke an assembler.
Apple's linker remains responsible for the final Mach-O/app container.
"""
from __future__ import annotations

import re
import struct

MAX_TEXT_BYTES = 16 * 1024 * 1024
MAX_OBJECT_BYTES = MAX_TEXT_BYTES + (1 << 20)
IMPORTS = frozenset({"abort", "mmap", "munmap"})
PLATFORMS = {"arm64-apple-macos13.0": (1, 13 << 16),
             "arm64-apple-ios16.0": (2, 16 << 16)}
BEGIN = "__hia_arm_payload_begin"
END = "__hia_arm_payload_end"
_HEADER = 32
_COMMAND_BYTES = 152 + 24 + 24 + 80
_TEXT_OFFSET = _HEADER + _COMMAND_BYTES


class AArch64MachORejected(ValueError):
    pass


def _require(condition, message):
    if not condition:
        raise AArch64MachORejected("E_HIA_AARCH64_MACHO: " + message)


def _align(value, amount=8):
    return (value + amount - 1) & -amount


def _name(value):
    _require(type(value) is str and re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]{0,255}", value) is not None,
             "unsupported symbol spelling")
    return ("_" + value).encode("ascii")


def write_object(text, symbols, relocations, *, target):
    """Build an arm64 object; every external branch is a reviewed BL placeholder."""
    _require(type(text) is bytes and 0 < len(text) <= MAX_TEXT_BYTES and len(text) % 4 == 0,
             "text extent differs")
    _require(type(target) is str and target in PLATFORMS, "unreviewed Darwin target")
    _require(type(symbols) is tuple and type(relocations) is tuple, "immutable symbol/relocation tuples required")
    _require(0 < len(symbols) <= 8192 and len(relocations) <= 65536, "object inventory exceeds bounds")
    rows, seen = [], set()
    for row in symbols:
        _require(type(row) is tuple and len(row) == 4, "symbol record differs")
        name, offset, size, public = row
        encoded = _name(name)
        _require(name not in seen and name not in IMPORTS | {BEGIN, END}, "duplicate/reserved object symbol")
        _require(type(offset) is int and type(size) is int and type(public) is bool
                 and offset >= 0 and size > 0 and offset % 4 == size % 4 == 0
                 and offset <= len(text) and size <= len(text) - offset, "symbol text range differs")
        rows.append((encoded, offset, public)); seen.add(name)
    rows += [(_name(BEGIN), 0, True), (_name(END), len(text), True)]
    locals_ = sorted((r for r in rows if not r[2]), key=lambda r: r[0])
    public = sorted((r for r in rows if r[2]), key=lambda r: r[0])
    imports, sites = set(), set()
    for row in relocations:
        _require(type(row) is tuple and len(row) == 2, "relocation record differs")
        offset, name = row
        _require(type(offset) is int and 0 <= offset <= len(text) - 4 and offset % 4 == 0
                 and offset not in sites and type(name) is str and name in IMPORTS,
                 "unreviewed or duplicate external branch relocation")
        _require(struct.unpack_from("<I", text, offset)[0] == 0x94000000,
                 "external branch is not an exact BL #0 placeholder")
        imports.add(name); sites.add(offset)
    undefined = [(_name(name), 0, None) for name in sorted(imports)]
    ordered = locals_ + public + undefined
    strings = bytearray(b"\0"); symtab = bytearray(); indices = {}
    for index, (name, value, exported) in enumerate(ordered):
        indices[name] = index
        start = len(strings); strings.extend(name + b"\0")
        symtab.extend(struct.pack("<IBBHQ", start, 1 if exported is None else 15 if exported else 14,
                                  0 if exported is None else 1, 0, value))
    relocation_table = bytearray()
    for offset, name in sorted(relocations, reverse=True):
        # SDK mach-o/reloc.h + arm64/reloc.h: external PC-relative 32-bit BRANCH26.
        relocation_table.extend(struct.pack("<iI", offset, indices[_name(name)] | 0x2D000000))
    reloff = _align(_TEXT_OFFSET + len(text))
    symoff = _align(reloff + len(relocation_table))
    stroff = symoff + len(symtab)
    size = stroff + len(strings)
    _require(size <= MAX_OBJECT_BYTES, "Mach-O object exceeds the reviewed size bound")
    result = bytearray(size)
    # No MH_SUBSECTIONS_VIA_SYMBOLS: the complete payload remains one atom, so
    # begin/end anchors cover every emitted byte after ordinary static linking.
    struct.pack_into("<IiiIIIII", result, 0, 0xFEEDFACF, 0x0100000C, 0, 1, 4, _COMMAND_BYTES, 0, 0)
    command = _HEADER
    struct.pack_into("<II16sQQQQiiII", result, command, 0x19, 152, b"", 0, len(text),
                     _TEXT_OFFSET, len(text), 7, 7, 1, 0)
    struct.pack_into("<16s16sQQIIIIIIII", result, command + 72, b"__text", b"__TEXT",
                     0, len(text), _TEXT_OFFSET, 2, reloff, len(relocations),
                     0x80000400 | (0x200 if relocations else 0), 0, 0, 0)
    command += 152
    platform, minimum = PLATFORMS[target]
    struct.pack_into("<6I", result, command, 0x32, 24, platform, minimum, 0, 0); command += 24
    struct.pack_into("<6I", result, command, 2, 24, symoff, len(ordered), stroff, len(strings)); command += 24
    struct.pack_into("<20I", result, command, 11, 80,
                     0, len(locals_), len(locals_), len(public), len(locals_) + len(public), len(undefined),
                     *([0] * 12))
    result[_TEXT_OFFSET:_TEXT_OFFSET + len(text)] = text
    result[reloff:reloff + len(relocation_table)] = relocation_table
    result[symoff:stroff] = symtab
    result[stroff:] = strings
    return bytes(result)


def inspect_object(data, *, target):
    """Parse the complete closed object before a platform linker consumes it."""
    _require(type(data) is bytes and _TEXT_OFFSET < len(data) <= MAX_OBJECT_BYTES,
             "invalid object bytes")
    _require(target in PLATFORMS, "unreviewed target")
    _require(struct.unpack_from("<IiiIIIII", data) ==
             (0xFEEDFACF, 0x0100000C, 0, 1, 4, _COMMAND_BYTES, 0, 0), "Mach-O header differs")
    segment = struct.unpack_from("<II16sQQQQiiII", data, 32)
    section = struct.unpack_from("<16s16sQQIIIIIIII", data, 104)
    text_bytes, reloff, nreloc = section[3], section[6], section[7]
    _require(type(text_bytes) is int and 0 < text_bytes <= MAX_TEXT_BYTES and text_bytes % 4 == 0,
             "text size differs")
    _require(segment == (0x19, 152, b"\0" * 16, 0, text_bytes, _TEXT_OFFSET, text_bytes, 7, 7, 1, 0),
             "segment differs")
    _require(section[:6] == (b"__text\0\0\0\0\0\0\0\0\0\0", b"__TEXT\0\0\0\0\0\0\0\0\0\0",
                             0, text_bytes, _TEXT_OFFSET, 2)
             and section[8:] == (0x80000400 | (0x200 if nreloc else 0), 0, 0, 0)
             and nreloc <= 65536 and reloff == _align(_TEXT_OFFSET + text_bytes),
             "section metadata differs")
    _require(struct.unpack_from("<6I", data, 184) == (0x32, 24, *PLATFORMS[target], 0, 0),
             "platform version differs")
    sym = struct.unpack_from("<6I", data, 208)
    _require(sym[:2] == (2, 24), "symbol command differs")
    symoff, count, stroff, strsize = sym[2:]
    _require(0 < count <= 8197 and symoff == _align(reloff + nreloc * 8)
             and stroff == symoff + count * 16 and stroff <= len(data)
             and strsize > 0 and strsize == len(data) - stroff, "symbol/string bounds differ")
    _require(data[_TEXT_OFFSET + text_bytes:reloff] == b"\0" * (reloff - _TEXT_OFFSET - text_bytes)
             and data[reloff + nreloc * 8:symoff] == b"\0" * (symoff - reloff - nreloc * 8),
             "nonzero object padding")
    strings, rows, names, position = data[stroff:], [], set(), 1
    _require(strings[0] == 0, "string prefix differs")
    for index in range(count):
        start, typ, sect, desc, value = struct.unpack_from("<IBBHQ", data, symoff + index * 16)
        _require(start == position and start < len(strings), "string index/order differs")
        stop = strings.find(b"\0", start)
        _require(stop > start, "unterminated symbol spelling")
        raw = strings[start:stop]
        try: name = raw.decode("ascii")
        except UnicodeDecodeError: raise AArch64MachORejected("non-ASCII symbol") from None
        _require(name.startswith("_") and _name(name[1:]) == raw and name not in names and desc == 0,
                 "symbol spelling/flags differ")
        _require((typ, sect) in {(14, 1), (15, 1), (1, 0)}, "unreviewed symbol binding")
        _require(value == 0 if sect == 0 else value <= text_bytes and value % 4 == 0,
                 "symbol range differs")
        if sect == 0: _require(name[1:] in IMPORTS, "foreign undefined symbol")
        rows.append((name, typ, sect, value)); names.add(name); position = stop + 1
    _require(position == len(strings), "unused trailing string bytes")
    local = [r for r in rows if r[1] == 14]
    public = [r for r in rows if r[1] == 15]
    undefined = [r for r in rows if r[1] == 1]
    _require(rows == sorted(local) + sorted(public) + sorted(undefined), "symbol group/order differs")
    _require(struct.unpack_from("<20I", data, 232) ==
             (11, 80, 0, len(local), len(local), len(public), len(local) + len(public), len(undefined),
              *([0] * 12)), "dynamic symbol inventory differs")
    _require(("_" + BEGIN, 15, 1, 0) in rows and ("_" + END, 15, 1, text_bytes) in rows,
             "complete payload anchors differ")
    relocations, sites, used = [], [], set()
    for index in range(nreloc):
        offset, info = struct.unpack_from("<iI", data, reloff + index * 8)
        symbol = info & 0xFFFFFF
        _require(info & 0xFF000000 == 0x2D000000 and symbol < count and rows[symbol][1:3] == (1, 0)
                 and 0 <= offset <= text_bytes - 4 and offset % 4 == 0
                 and struct.unpack_from("<I", data, _TEXT_OFFSET + offset)[0] == 0x94000000,
                 "external relocation differs")
        relocations.append((offset, rows[symbol][0][1:])); sites.append(offset); used.add(rows[symbol][0])
    _require(sites == sorted(set(sites), reverse=True) and used == {r[0] for r in undefined},
             "relocation sites/import inventory differs")
    return {"machine": "arm64", "platform": PLATFORMS[target][0], "minimum_os": PLATFORMS[target][1],
            "text_offset": _TEXT_OFFSET, "text_bytes": text_bytes, "symbols": tuple(rows),
            "relocations": tuple(relocations), "imports": tuple(sorted(name[1:] for name in used))}
