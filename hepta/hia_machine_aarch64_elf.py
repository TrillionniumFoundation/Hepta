"""Deterministic ELF64 ET_EXEC writer for the closed direct AArch64 profile.

The file has separate read-only headers and read/execute text, an explicit
nonexecuting stack, no interpreter, no dynamic linkage, and a complete static
function-symbol inventory. It contains no generated C or assembler input.
"""
from __future__ import annotations

import re
import struct

BASE_ADDRESS = 0x400000
TEXT_OFFSET = 4096
TEXT_ADDRESS = BASE_ADDRESS + TEXT_OFFSET
MAX_TEXT_BYTES = 16 * 1024 * 1024
_NAME = re.compile(r"[A-Za-z_][A-Za-z_0-9]{0,191}\Z")


def write_executable(text, symbols):
    if type(text) is not bytes or not text or len(text) % 4 or len(text) > MAX_TEXT_BYTES:
        raise ValueError("bounded aligned immutable AArch64 text is required")
    if type(symbols) is not tuple or not 1 <= len(symbols) <= 4096:
        raise ValueError("invalid direct AArch64 symbol inventory")
    seen = set()
    checked = []
    for row in symbols:
        if type(row) is not tuple or len(row) != 4:
            raise ValueError("invalid direct AArch64 symbol record")
        name, offset, size, public = row
        if (type(name) is not str or _NAME.fullmatch(name) is None or name in seen
                or type(offset) is not int or type(size) is not int
                or offset < 0 or size <= 0 or offset % 4 or size % 4
                or offset + size > len(text) or type(public) is not bool):
            raise ValueError("invalid direct AArch64 function extent")
        seen.add(name)
        checked.append(row)
    spans = sorted((r[1], r[1] + r[2]) for r in checked)
    if any(b[0] < a[1] for a, b in zip(spans, spans[1:])):
        raise ValueError("overlapping direct AArch64 functions")
    start = [r for r in checked if r[0] == "_start" and r[3]]
    if len(start) != 1:
        raise ValueError("one public _start is required")
    local = sorted((r for r in checked if not r[3]), key=lambda r: r[0])
    public = sorted((r for r in checked if r[3]), key=lambda r: r[0])
    names = bytearray(b"\0")
    offsets = {}
    for name in sorted(seen):
        offsets[name] = len(names)
        names.extend(name.encode("ascii") + b"\0")
    symtab = bytearray(24)
    for name, offset, size, exported in local + public:
        symtab.extend(struct.pack("<IBBHQQ", offsets[name], 0x12 if exported else 2,
                                  0 if exported else 2, 1, TEXT_ADDRESS + offset, size))
    shnames = b"\0.text\0.symtab\0.strtab\0.shstrtab\0"
    image = bytearray(TEXT_OFFSET)
    image.extend(text)
    image.extend(b"\0" * (-len(image) % 8))
    symoff = len(image)
    image.extend(symtab)
    stroff = len(image)
    image.extend(names)
    shstroff = len(image)
    image.extend(shnames)
    image.extend(b"\0" * (-len(image) % 8))
    shoff = len(image)
    image.extend(bytes(64))
    image.extend(struct.pack("<IIQQQQIIQQ", 1, 1, 6, TEXT_ADDRESS, TEXT_OFFSET,
                             len(text), 0, 0, 16, 0))
    image.extend(struct.pack("<IIQQQQIIQQ", 7, 2, 0, 0, symoff, len(symtab),
                             3, 1 + len(local), 8, 24))
    image.extend(struct.pack("<IIQQQQIIQQ", 15, 3, 0, 0, stroff, len(names),
                             0, 0, 1, 0))
    image.extend(struct.pack("<IIQQQQIIQQ", 23, 3, 0, 0, shstroff, len(shnames),
                             0, 0, 1, 0))
    ident = b"\x7fELF" + bytes((2, 1, 1, 0)) + bytes(8)
    image[:64] = struct.pack("<16sHHIQQQIHHHHHH", ident, 2, 183, 1,
                             TEXT_ADDRESS + start[0][1], 64, shoff, 0,
                             64, 56, 3, 64, 5, 4)
    image[64:120] = struct.pack("<IIQQQQQQ", 1, 4, 0, BASE_ADDRESS, BASE_ADDRESS,
                                TEXT_OFFSET, TEXT_OFFSET, 4096)
    image[120:176] = struct.pack("<IIQQQQQQ", 1, 5, TEXT_OFFSET, TEXT_ADDRESS,
                                 TEXT_ADDRESS, len(text), len(text), 4096)
    image[176:232] = struct.pack("<IIQQQQQQ", 0x6474e551, 6, 0, 0, 0, 0, 0, 16)
    return bytes(image)
