"""Author flat, relocatable ELF and executable delivery for the keyword bundle.

The HIA packer performs all image copying, ELF emission and relative-call
fixups. Python constructs only the checked-in authoring source. The executable
uses the existing bounded Linux syscall CLI contract, without a runtime linker
or Python dispatch between initializer and semantic compiler.
"""
from __future__ import annotations

import struct

LIMIT = 1 << 20
FRAME_MAGIC = int.from_bytes(b"HIAKWB01", "little")
LAYOUT_VERSION = 1
FORMAT_FLAT, FORMAT_OBJECT, FORMAT_EXECUTABLE = 0, 1, 2
SECTION_NAMES = b"\0.text\0.symtab\0.strtab\0.shstrtab\0.note.GNU-stack\0"


def executable_template():
    """The original bounded stdin/stdout CLI entry, with one bundle-call hole."""
    identity = b"\x7fELF\x02\x01\x01" + bytes(9)
    header = identity + struct.pack("<HHIQQQIHHHHHH", 2, 62, 1,
        0x4000B0, 64, 0, 0, 64, 56, 2, 0, 0, 0)
    header += struct.pack("<IIQQQQQQ", 1, 5, 0, 0x400000, 0x400000, 0, 0, 4096)
    header += struct.pack("<IIQQQQQQ", 0x6474E551, 6, 0, 0, 0, 0, 0, 16)
    code, labels, branches, holes = bytearray(header), {}, [], {}
    if len(code) != 176:
        raise ValueError("executable header layout changed")

    def emit(raw):
        code.extend(bytes.fromhex(raw))

    def word(value):
        code.extend(struct.pack("<I", value))

    def label(name):
        labels[name] = len(code)

    def branch(opcode, name):
        emit(opcode)
        branches.append((len(code), name))
        word(0)

    emit("48 83 3c 24 01")
    branch("0f 85", "usage")
    emit("b8 9d 00 00 00 bf 04 00 00 00 31 f6 31 d2 45 31 d2 45 31 c0"
         " 0f 05 48 85 c0")
    branch("0f 85", "io")
    emit("b8 9d 00 00 00 bf 03 00 00 00 0f 05 48 85 c0")
    branch("0f 85", "io")
    emit("31 ff be 00 00 30 00 ba 03 00 00 00 41 ba 22 00 00 00"
         " 49 c7 c0 ff ff ff ff 45 31 c9 b8 09 00 00 00 0f 05 48 3d 01 f0 ff ff")
    branch("0f 83", "io")
    emit("49 89 c4 45 31 ed")
    label("read")
    emit("31 c0 31 ff 4b 8d 34 2c ba 01 00 10 00 4c 29 ea 0f 05 48 83 f8 fc")
    branch("0f 84", "read")
    emit("48 85 c0")
    branch("0f 88", "io")
    branch("0f 84", "call")
    emit("49 01 c5 49 81 fd 00 00 10 00")
    branch("0f 87", "space")
    branch("e9", "read")
    label("call")
    emit("4c 89 e7 4c 89 ee 49 8d 94 24 00 00 10 00 b9 00 00 10 00"
         " 4d 8d 84 24 00 00 20 00 41 b9 00 00 10 00 e8")
    holes["bundle"] = len(code)
    word(0)
    emit("83 f8 ff")
    branch("0f 84", "invalid")
    emit("83 f8 fe")
    branch("0f 84", "space")
    emit("3d 00 00 10 00")
    branch("0f 87", "space")
    emit("41 89 c6 4d 8d bc 24 00 00 10 00")
    label("write")
    emit("4d 85 f6")
    branch("0f 84", "success")
    emit("b8 01 00 00 00 bf 01 00 00 00 4c 89 fe 4c 89 f2 0f 05 48 83 f8 fc")
    branch("0f 84", "write")
    emit("48 85 c0")
    branch("0f 8e", "io")
    emit("49 01 c7 49 29 c6")
    branch("e9", "write")
    label("success")
    emit("31 ff")
    branch("e9", "exit")
    for name, status in (("invalid", 2), ("space", 3), ("io", 4)):
        label(name)
        emit("bf")
        word(status)
        branch("e9", "exit")
    label("usage")
    emit("bf")
    word(64)
    label("exit")
    emit("b8 3c 00 00 00 0f 05 0f 0b")
    for offset, destination in branches:
        struct.pack_into("<i", code, offset, labels[destination] - offset - 4)
    return bytes(code), holes


def _literal_writer(name, data):
    lines = [f"def {name}(o:mutbuf, at:u64) -> u64:"]
    for offset in range(0, len(data), 8):
        raw = data[offset:offset + 8]
        if len(raw) == 8:
            lines.append(f"    put_word(o, at + {offset}, {int.from_bytes(raw, 'little')})")
        else:
            lines += [f"    store(o, at + {offset + index}, {value})"
                      for index, value in enumerate(raw)]
    return "\n".join(lines + ["    return 0", ""])


WORD_HELPERS = """
def read_word(s:readbuf, at:u64) -> u64:
    value = 0
    i = 0
    while i < 8:
        value = value | (byte(s, at + i) << (i * 8))
        i = i + 1
    return value

def put_word(o:mutbuf, at:u64, value:u64) -> u64:
    i = 0
    while i < 8:
        store(o, at + i, value & 255)
        value = value >> 8
        i = i + 1
    return 0

def put_four(o:mutbuf, at:u64, value:u64) -> u64:
    i = 0
    while i < 4:
        store(o, at + i, value & 255)
        value = value >> 8
        i = i + 1
    return 0

def object_section(o:mutbuf, at:u64, kind:u64, flags:u64, offset:u64, size:u64, links:u64, alignment:u64, item_size:u64) -> u64:
    put_word(o, at, kind)
    put_word(o, at + 8, flags)
    put_word(o, at + 16, 0)
    put_word(o, at + 24, offset)
    put_word(o, at + 32, size)
    put_word(o, at + 40, links)
    put_word(o, at + 48, alignment)
    put_word(o, at + 56, item_size)
    return 0
"""


def delivery_packer_source(prefix: bytes, holes: dict) -> str:
    """Return complete HIA authoring source for the three explicit profiles.

    Frame words: magic, initializer length, semantic length, control.
    Control low 32 bits are version 1; high 32 bits select flat/ET_REL/ET_EXEC.
    Unknown versions/formats and insufficient output reject before any writes.
    All three profiles embed exactly the same fixed init-then-semantic bundle.
    """
    if (type(prefix) is not bytes or not prefix or type(holes) is not dict
            or set(holes) != {"initializer", "semantic"}):
        raise ValueError("explicit fixed keyword adapter and both call holes required")
    offsets = tuple(holes.values())
    if (any(type(offset) is not int or not 1 <= offset <= len(prefix) - 4
            or prefix[offset - 1] != 0xE8 or prefix[offset:offset + 4] != bytes(4)
            for offset in offsets) or abs(offsets[0] - offsets[1]) < 5):
        raise ValueError("keyword adapter call holes differ from the fixed template")
    executable, executable_holes = executable_template()
    identity = b"\x7fELF\x02\x01\x01" + bytes(9)
    object_header = identity + struct.pack("<HHIQQQIHHHHHH",
        1, 62, 1, 0, 0, 0, 0, 64, 0, 0, 64, 6, 4)
    source = f"""def pack(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(s) < 32 or length(s) > {LIMIT}:
        return 4294967295
    if read_word(s, 0) != {FRAME_MAGIC}:
        return 4294967295
    control = read_word(s, 24)
    profile = control >> 32
    if (control & 4294967295) != {LAYOUT_VERSION} or profile > 2:
        return 4294967295
    initializer = read_word(s, 8)
    semantic = read_word(s, 16)
    if initializer == 0 or semantic == 0 or initializer > {LIMIT} or semantic > {LIMIT}:
        return 4294967295
    if length(s) != 32 + initializer + semantic:
        return 4294967295
    text = {len(prefix)} + initializer + semantic
    offset = 0
    symbols = 0
    strings = 0
    names = 0
    headers = 0
    if profile == 1:
        offset = 64
    if profile == 2:
        offset = {len(executable)}
    size = offset + text
    if profile == 1:
        symbols = (size + 7) & 18446744073709551608
        strings = symbols + 72
        names = strings + 4
        headers = (names + 49 + 7) & 18446744073709551608
        size = headers + 384
    if text > {LIMIT} or size > {LIMIT} or length(o) < size:
        return 4294967294
    i = 0
    while i < size:
        store(o, i, 0)
        i = i + 1
    write_adapter(o, offset)
    put_four(o, offset + {holes['initializer']}, {len(prefix) - holes['initializer'] - 4})
    put_four(o, offset + {holes['semantic']}, {len(prefix) - holes['semantic'] - 4} + initializer)
    i = 32
    while i < length(s):
        store(o, offset + {len(prefix)} + i - 32, byte(s, i))
        i = i + 1
    if profile == 1:
        write_object(o, text, symbols, strings, names, headers)
    if profile == 2:
        write_executable(o, 0)
        put_word(o, 96, size)
        put_word(o, 104, size)
        put_four(o, {executable_holes['bundle']}, {len(executable) - executable_holes['bundle'] - 4})
    return size

def write_object(o:mutbuf, text:u64, symbols:u64, strings:u64, names:u64, headers:u64) -> u64:
    write_object_header(o, 0)
    put_word(o, 40, headers)
    put_word(o, symbols + 24, 281487861612544)
    put_word(o, symbols + 48, 281552286121985)
    put_word(o, symbols + 64, {len(prefix)})
    put_four(o, strings, 3171840)
    write_section_names(o, names)
    object_section(o, headers + 64, 4294967297, 6, 64, text, 0, 16, 0)
    object_section(o, headers + 128, 8589934599, 0, symbols, 72, 8589934595, 8, 24)
    object_section(o, headers + 192, 12884901903, 0, strings, 4, 0, 1, 0)
    object_section(o, headers + 256, 12884901911, 0, names, 49, 0, 1, 0)
    object_section(o, headers + 320, 4294967329, 0, names + 49, 0, 0, 1, 0)
    return 0

"""
    source += _literal_writer("write_adapter", prefix)
    source += _literal_writer("write_executable", executable)
    source += _literal_writer("write_object_header", object_header)
    source += _literal_writer("write_section_names", SECTION_NAMES)
    return source + WORD_HELPERS
