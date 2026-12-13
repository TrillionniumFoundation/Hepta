"""Author an independent HIA owner for the explicit zero-relocation leaf domain.

The owner parses supplied complete ELF bytes and their loader authorities. It
does not import a producer, re-emit product bytes, consume a saved receipt, or
change either existing scalar/call binder. Its second request checks every
freshly decoded leaf instruction, including unused body work and full-RAX
normalization. Semantic equivalence remains a separate native CNF obligation.
"""
from __future__ import annotations

from pathlib import Path

from hepta.hia_agent_assembly import render_assembly
from hepta.hia_safe_core_x64_decode_native import MACHINE_VALUES_REQUEST, MAX_INSTRUCTIONS, OPERATION_IDS
from tools.generate_hia_safe_core_binder import document as transport_document

SOURCE_PATH = "examples/hia_bootstrap/safe_core_leaf_binder.hepta"
PROFILE = "hia.safe-core.pure-u8-scalar-leaf.native-elf-binding.x86_64.v1"
REQUEST = int.from_bytes(b"HIALBND1", "little")
REPLY = int.from_bytes(b"HIALBNR1", "little")
POLICY_REQUEST = int.from_bytes(b"HIALPOL1", "little")
POLICY_REPLY = int.from_bytes(b"HIALPOR1", "little")
REQUEST_HEAD = 288
REPLY_HEAD = 64
WORKSPACE = 8192
MAX_ELF = 8 << 20
MAX_TEXT = 65536
OUTPUT = REPLY_HEAD + MAX_TEXT
ELF_IDENTITY = int.from_bytes(b"\x7fELF\x02\x01\x01\0", "little")
MAX_U64 = (1 << 64) - 1
OBJECT_SECTIONS = 256
FINAL_SECTIONS = 1280
SECTION_ROW = 88
SEGMENTS = 2560
SEGMENT_INPUT = 3200
MACHINE_REQUEST = MACHINE_VALUES_REQUEST
NAMES = ("", ".text", ".rela.text", ".symtab", ".strtab", ".shstrtab",
         ".note.GNU-stack", ".hash", ".gnu.hash", ".dynsym", ".dynstr",
         ".eh_frame", ".dynamic", "_DYNAMIC")
OBJECT_NAMES = (0, 1, 2, 3, 4, 5, 6)
FINAL_NAMES = (0, 7, 8, 9, 10, 1, 11, 12, 3, 4, 5)
OBJECT_TYPES = (0, 1, 4, 2, 3, 3, 1)
FINAL_TYPES = (0, 5, 0x6FFFFFF6, 11, 3, 1, 1, 6, 2, 3, 3)
OBJECT_FLAGS = (0, 6, 0, 0, 0, 0, 0)
FINAL_FLAGS = (0, 2, 2, 2, 2, 6, 2, 3, 0, 0, 0)

SOURCE = r'''

def leaf_owner(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(w) != WORKSPACE or length(o) != OUTPUT or length(s) < 8:
        return 0
    magic = uint(s, 0, 8)
    if magic == REQUEST:
        return bind_leaf(s, o, w)
    if magic == POLICY_REQUEST:
        return leaf_policy(s, o)
    return 0

def bind_leaf(s:readbuf, o:mutbuf, w:mutbuf) -> u64:
    if length(s) < REQUEST_HEAD:
        return 0
    obj = uint(s, 8, 8)
    final = uint(s, 16, 8)
    name = uint(s, 24, 8)
    if obj < 64 or obj > MAX_ELF or final < 64 or final > MAX_ELF:
        return 0
    if name == 0 or name > 256 or length(s) != REQUEST_HEAD + obj + final:
        return 0
    i = 0
    while i < 256:
        value = byte(s, 32 + i)
        if i < name:
            letter = value >= 65 and value <= 90 or value >= 97 and value <= 122
            digit = value >= 48 and value <= 57
            if letter == False and value != 95 and (i == 0 or digit == False):
                return 0
        elif value != 0:
            return 0
        i = i + 1
    put(w, 0, REQUEST_HEAD)
    put(w, 8, obj)
    put(w, 16, REQUEST_HEAD + obj)
    put(w, 24, final)
    put(w, 32, name)
    if image_sections(s, w, REQUEST_HEAD, obj, 1) == 0:
        return 0
    if image_sections(s, w, REQUEST_HEAD + obj, final, 3) == 0:
        return 0
    if text_and_symbols(s, w) == 0:
        return 0
    if segments(s, w) == 0 or loader_geometry(w) == 0:
        return 0
    if dynamic_tags(s, w) == 0 or lookup_tables(s, w) == 0:
        return 0
    size = sec(w, 3, 5, 5)
    at = get(w, 16) + sec(w, 3, 5, 4)
    put(o, 0, REPLY)
    put(o, 8, sec(w, 3, 5, 4))
    put(o, 16, sec(w, 3, 5, 3))
    put(o, 24, size)
    put(o, 32, 0)
    put(o, 40, get(w, 48))
    put(o, 48, get(w, 56))
    put(o, 56, 0)
    i = 0
    while i < size:
        store(o, REPLY_HEAD + i, byte(s, at + i))
        i = i + 1
    return REPLY_HEAD + size

def range_ok(offset:u64, size:u64, extent:u64) -> bool:
    if size > extent:
        return False
    return offset <= extent - size

def zero(s:readbuf, at:u64, size:u64) -> bool:
    i = 0
    while i < size:
        if byte(s, at + i) != 0:
            return False
        i = i + 1
    return True

def sec(w:mutbuf, kind:u64, role:u64, field:u64) -> u64:
    return get(w, choose(kind == 1, OBJECT_SECTIONS, FINAL_SECTIONS) + role * SECTION_ROW + field * 8)

def string_is(s:readbuf, base:u64, extent:u64, index:u64, code:u64) -> bool:
    size = name_length(s, code)
    if index >= extent or size >= extent - index:
        return False
    i = 0
    while i < size:
        if byte(s, base + index + i) != name_byte(s, code, i):
            return False
        i = i + 1
    return byte(s, base + index + size) == 0

def section_role(s:readbuf, base:u64, extent:u64, index:u64, kind:u64) -> u64:
    count = choose(kind == 1, 7, 11)
    i = 0
    while i < count:
        if string_is(s, base, extent, index, section_name(kind, i)):
            return i
        i = i + 1
    return 16

def image_sections(s:readbuf, w:mutbuf, base:u64, extent:u64, kind:u64) -> u64:
    if uint(s, base, 8) != ELF_IDENTITY or uint(s, base + 8, 8) != 0:
        return 0
    if uint(s, base + 16, 2) != kind or uint(s, base + 18, 2) != 62 or uint(s, base + 20, 4) != 1:
        return 0
    if uint(s, base + 24, 8) != 0 or uint(s, base + 48, 4) != 0:
        return 0
    if uint(s, base + 52, 2) != 64 or uint(s, base + 58, 2) != 64:
        return 0
    count = choose(kind == 1, 7, 11)
    shoff = uint(s, base + 40, 8)
    names = uint(s, base + 62, 2)
    if uint(s, base + 60, 2) != count or names == 0 or names >= count:
        return 0
    if range_ok(shoff, count * 64, extent) == False:
        return 0
    phoff = uint(s, base + 32, 8)
    if kind == 1:
        if phoff != 0 or uint(s, base + 54, 2) != 0 or uint(s, base + 56, 2) != 0:
            return 0
    elif uint(s, base + 54, 2) != 56 or uint(s, base + 56, 2) != 7 or range_ok(phoff, 392, extent) == False:
        return 0
    naming = base + shoff + names * 64
    names_offset = uint(s, naming + 24, 8)
    names_size = uint(s, naming + 32, 8)
    if uint(s, naming + 4, 4) != 3 or names_size == 0 or range_ok(names_offset, names_size, extent) == False:
        return 0
    put(w, 64, shoff)
    put(w, 72, names_offset)
    put(w, 80, names_size)
    put(w, 88, names)
    if section_rows(s, w, base, extent, kind) == 0:
        return 0
    return disjoint_sections(w, kind)

def section_rows(s:readbuf, w:mutbuf, base:u64, extent:u64, kind:u64) -> u64:
    count = choose(kind == 1, 7, 11)
    seen = 0
    i = 0
    while i < count:
        at = base + get(w, 64) + i * 64
        role = section_role(s, base + get(w, 72), get(w, 80), uint(s, at, 4), kind)
        if role == 16 or (seen & (1 << role)) != 0:
            return 0
        seen = seen | (1 << role)
        row = choose(kind == 1, OBJECT_SECTIONS, FINAL_SECTIONS) + role * SECTION_ROW
        if role == 0 and zero(s, at, 64) == False:
            return 0
        put(w, row, i)
        put(w, row + 8, uint(s, at + 4, 4))
        put(w, row + 16, uint(s, at + 8, 8))
        put(w, row + 24, uint(s, at + 16, 8))
        put(w, row + 32, uint(s, at + 24, 8))
        put(w, row + 40, uint(s, at + 32, 8))
        put(w, row + 48, uint(s, at + 40, 4))
        put(w, row + 56, uint(s, at + 44, 4))
        put(w, row + 64, uint(s, at + 48, 8))
        put(w, row + 72, uint(s, at + 56, 8))
        put(w, row + 80, uint(s, at, 4))
        if get(w, row + 8) != section_type(kind, role) or get(w, row + 16) != section_flags(kind, role):
            return 0
        if range_ok(get(w, row + 32), get(w, row + 40), extent) == False:
            return 0
        if get(w, row + 24) > MAX_U64 - get(w, row + 40):
            return 0
        i = i + 1
    return choose(seen == (1 << count) - 1 and sec(w, kind, choose(kind == 1, 5, 10), 0) == get(w, 88), 1, 0)

def disjoint_sections(w:mutbuf, kind:u64) -> u64:
    count = choose(kind == 1, 7, 11)
    i = 0
    while i < count:
        first = sec(w, kind, i, 4)
        size = sec(w, kind, i, 5)
        j = 0
        while j < i:
            other = sec(w, kind, j, 4)
            prior_size = sec(w, kind, j, 5)
            if size != 0 and prior_size != 0 and first < other + prior_size and other < first + size:
                return 0
            j = j + 1
        i = i + 1
    return 1

def symbol(s:readbuf, at:u64, strings:u64, extent:u64, code:u64, info:u64, section:u64, value:u64, size:u64) -> bool:
    if string_is(s, strings, extent, uint(s, at, 4), code) == False:
        return False
    return uint(s, at + 4, 2) == info and uint(s, at + 6, 2) == section and uint(s, at + 8, 8) == value and uint(s, at + 16, 8) == size

def text_and_symbols(s:readbuf, w:mutbuf) -> u64:
    obj = get(w, 0)
    final = get(w, 16)
    size = sec(w, 1, 1, 5)
    if sec(w, 1, 1, 3) != 0 or size == 0 or size > MAX_TEXT or size != sec(w, 3, 5, 5):
        return 0
    if sec(w, 1, 1, 8) != 16 or sec(w, 3, 5, 8) != 16:
        return 0
    if sec(w, 1, 1, 6) != 0 or sec(w, 1, 1, 7) != 0 or sec(w, 3, 5, 6) != 0 or sec(w, 3, 5, 7) != 0:
        return 0
    if sec(w, 1, 6, 5) != 0 or sec(w, 3, 6, 5) != 0:
        return 0
    if sec(w, 1, 2, 5) != 0 or sec(w, 1, 2, 9) != 24:
        return 0
    if sec(w, 1, 2, 7) != sec(w, 1, 1, 0) or sec(w, 1, 2, 6) != sec(w, 1, 3, 0):
        return 0
    if sec(w, 1, 3, 5) != 72 or sec(w, 1, 3, 9) != 24 or sec(w, 1, 3, 7) != 2 or sec(w, 1, 3, 6) != sec(w, 1, 4, 0):
        return 0
    if sec(w, 3, 8, 5) != 72 or sec(w, 3, 8, 9) != 24 or sec(w, 3, 8, 7) != 2 or sec(w, 3, 8, 6) != sec(w, 3, 9, 0):
        return 0
    if sec(w, 3, 3, 5) != 48 or sec(w, 3, 3, 9) != 24 or sec(w, 3, 3, 7) != 1 or sec(w, 3, 3, 6) != sec(w, 3, 4, 0):
        return 0
    if sec(w, 3, 7, 6) != sec(w, 3, 4, 0) or sec(w, 3, 7, 9) != 16:
        return 0
    if sec(w, 3, 1, 6) != sec(w, 3, 3, 0) or sec(w, 3, 2, 6) != sec(w, 3, 3, 0):
        return 0
    source = obj + sec(w, 1, 1, 4)
    linked = final + sec(w, 3, 5, 4)
    i = 0
    while i < size:
        if byte(s, source + i) != byte(s, linked + i):
            return 0
        i = i + 1
    strings = obj + sec(w, 1, 4, 4)
    extent = sec(w, 1, 4, 5)
    at = obj + sec(w, 1, 3, 4)
    if zero(s, at, 24) == False:
        return 0
    if symbol(s, at + 24, strings, extent, 0, 3, sec(w, 1, 1, 0), 0, 0) == False:
        return 0
    if symbol(s, at + 48, strings, extent, 14, 18, sec(w, 1, 1, 0), 0, size) == False:
        return 0
    strings = final + sec(w, 3, 9, 4)
    extent = sec(w, 3, 9, 5)
    at = final + sec(w, 3, 8, 4)
    if zero(s, at, 24) == False:
        return 0
    if symbol(s, at + 24, strings, extent, 13, 1, sec(w, 3, 7, 0), sec(w, 3, 7, 3), 0) == False:
        return 0
    if symbol(s, at + 48, strings, extent, 14, 18, sec(w, 3, 5, 0), sec(w, 3, 5, 3), size) == False:
        return 0
    strings = final + sec(w, 3, 4, 4)
    extent = sec(w, 3, 4, 5)
    at = final + sec(w, 3, 3, 4)
    if extent != get(w, 32) + 2 or byte(s, strings) != 0 or string_is(s, strings, extent, 1, 14) == False:
        return 0
    if zero(s, at, 24) == False:
        return 0
    if symbol(s, at + 24, strings, extent, 14, 18, sec(w, 3, 5, 0), sec(w, 3, 5, 3), size) == False:
        return 0
    return 1

def seg(w:mutbuf, role:u64, field:u64) -> u64:
    return get(w, SEGMENTS + role * 64 + field * 8)

def read_segment(s:readbuf, w:mutbuf, at:u64) -> u64:
    kind = uint(s, at, 4)
    flags = uint(s, at + 4, 4)
    offset = uint(s, at + 8, 8)
    address = uint(s, at + 16, 8)
    files = uint(s, at + 32, 8)
    memory = uint(s, at + 40, 8)
    align = uint(s, at + 48, 8)
    if uint(s, at + 24, 8) != address or files > memory or memory > MAX_ELF:
        return 0
    if address > MAX_U64 - memory or range_ok(offset, files, get(w, 24)) == False:
        return 0
    put(w, SEGMENT_INPUT, kind)
    put(w, SEGMENT_INPUT + 8, flags)
    put(w, SEGMENT_INPUT + 16, offset)
    put(w, SEGMENT_INPUT + 24, address)
    put(w, SEGMENT_INPUT + 32, files)
    put(w, SEGMENT_INPUT + 40, memory)
    put(w, SEGMENT_INPUT + 48, align)
    return 1

def segments(s:readbuf, w:mutbuf) -> u64:
    loads = 0
    seen = 0
    last_address = 0
    previous_end = 0
    i = 0
    while i < 7:
        base = get(w, 16)
        if read_segment(s, w, base + uint(s, base + 32, 8) + i * 56) == 0:
            return 0
        kind = get(w, SEGMENT_INPUT)
        flags = get(w, SEGMENT_INPUT + 8)
        address = get(w, SEGMENT_INPUT + 24)
        memory = get(w, SEGMENT_INPUT + 40)
        role = 7
        if kind == 1:
            if loads == 4 or get(w, SEGMENT_INPUT + 48) != 4096 or (get(w, SEGMENT_INPUT + 16) & 4095) != (address & 4095) or get(w, SEGMENT_INPUT + 32) != memory:
                return 0
            role = loads
            if flags != choose(role == 1, 5, choose(role == 3, 6, 4)):
                return 0
            if loads != 0 and address < last_address:
                return 0
            last_address = address
            if memory != 0:
                first_page = address >> 12
                end = address + memory
                end_page = (end >> 12) + choose((end & 4095) != 0, 1, 0)
                if first_page < previous_end:
                    return 0
                previous_end = end_page
            loads = loads + 1
        elif kind == 2:
            role = 4
            if flags != 6:
                return 0
        elif kind == 1685382481:
            role = 5
            if flags != 6:
                return 0
        elif kind == 1685382482:
            role = 6
            if flags != 4:
                return 0
        if role == 7 or (seen & (1 << role)) != 0:
            return 0
        seen = seen | (1 << role)
        row = SEGMENTS + role * 64
        j = 0
        while j < 7:
            put(w, row + j * 8, get(w, SEGMENT_INPUT + j * 8))
            j = j + 1
        put(w, row + 56, i)
        i = i + 1
    return choose(loads == 4 and seen == 127, 1, 0)

def load_binding(w:mutbuf, role:u64, flags:u64) -> u64:
    address = sec(w, 3, role, 3)
    size = sec(w, 3, role, 5)
    offset = sec(w, 3, role, 4)
    matched = 0
    result = 0
    i = 0
    while i < 4:
        begin = seg(w, i, 3)
        extent = seg(w, i, 4)
        if address >= begin and address + size <= begin + extent:
            if seg(w, i, 1) != flags or offset < seg(w, i, 2) or offset - seg(w, i, 2) != address - begin:
                return 0
            matched = matched + 1
            result = i + 1
        i = i + 1
    return choose(matched == 1, result, 0)

def loader_geometry(w:mutbuf) -> u64:
    if seg(w, 0, 2) != 0 or seg(w, 0, 3) != 0:
        return 0
    end = 0
    role = 1
    while role <= 4:
        if load_binding(w, role, 4) != 1:
            return 0
        current = sec(w, 3, role, 3) + sec(w, 3, role, 5)
        if current > end:
            end = current
        role = role + 1
    if seg(w, 0, 4) != end or load_binding(w, 5, 5) != 2:
        return 0
    if seg(w, 1, 2) != sec(w, 3, 5, 4) or seg(w, 1, 3) != sec(w, 3, 5, 3) or seg(w, 1, 4) != sec(w, 3, 5, 5):
        return 0
    if seg(w, 2, 4) != 0 or seg(w, 2, 5) != 0 or seg(w, 2, 2) != sec(w, 3, 6, 4) or seg(w, 2, 3) != sec(w, 3, 6, 3):
        return 0
    offset = sec(w, 3, 7, 4)
    address = sec(w, 3, 7, 3)
    size = sec(w, 3, 7, 5)
    if load_binding(w, 7, 6) != 4 or seg(w, 3, 2) != offset or seg(w, 3, 3) != address or seg(w, 3, 4) != size:
        return 0
    if seg(w, 4, 2) != offset or seg(w, 4, 3) != address or seg(w, 4, 4) != size or seg(w, 4, 5) != size or seg(w, 4, 6) != 8:
        return 0
    if seg(w, 5, 2) != 0 or seg(w, 5, 3) != 0 or seg(w, 5, 4) != 0 or seg(w, 5, 5) != 0 or seg(w, 5, 6) != 16:
        return 0
    if seg(w, 6, 2) != offset or seg(w, 6, 3) != address or seg(w, 6, 4) != size or seg(w, 6, 5) != size or seg(w, 6, 6) != 1:
        return 0
    protected_start = (address >> 12) << 12
    protected_end = ((address + size) >> 12) << 12
    if protected_start >= protected_end or address + size > protected_end:
        return 0
    rx_first = seg(w, 1, 3) >> 12
    rx_end = seg(w, 1, 3) + seg(w, 1, 5)
    rx_last = (rx_end >> 12) + choose((rx_end & 4095) != 0, 1, 0)
    if (protected_end >> 12) > rx_first and (protected_start >> 12) < rx_last:
        return 0
    put(w, 48, protected_start)
    put(w, 56, protected_end)
    return 1

def dynamic_role(tag:u64) -> u64:
    if tag == 4:
        return 0
    if tag == 1879047925:
        return 1
    if tag == 5:
        return 2
    if tag == 6:
        return 3
    if tag == 10:
        return 4
    if tag == 11:
        return 5
    if tag == 30:
        return 6
    if tag == 1879048187:
        return 7
    return 8

def dynamic_tags(s:readbuf, w:mutbuf) -> u64:
    size = sec(w, 3, 7, 5)
    if size == 0 or size > 4096 or size % 16 != 0:
        return 0
    at = get(w, 16) + sec(w, 3, 7, 4)
    seen = 0
    i = 0
    while i < size:
        tag = uint(s, at + i, 8)
        value = uint(s, at + i + 8, 8)
        if tag == 0:
            return choose(seen == 255 and zero(s, at + i, size - i), 1, 0)
        role = dynamic_role(tag)
        if role == 8 or (seen & (1 << role)) != 0:
            return 0
        seen = seen | (1 << role)
        expected = 0
        if role == 0:
            expected = sec(w, 3, 1, 3)
        elif role == 1:
            expected = sec(w, 3, 2, 3)
        elif role == 2:
            expected = sec(w, 3, 4, 3)
        elif role == 3:
            expected = sec(w, 3, 3, 3)
        elif role == 4:
            expected = sec(w, 3, 4, 5)
        elif role == 5:
            expected = 24
        elif role == 6:
            expected = 8
        else:
            expected = 1
        if value != expected:
            return 0
        i = i + 16
    return 0

def elf_hash(s:readbuf) -> u64:
    value = 0
    i = 0
    while i < uint(s, 24, 8):
        value = (value << 4) + byte(s, 32 + i)
        high = value & 4026531840
        if high != 0:
            value = value ^ (high >> 24)
        value = value & (4294967295 ^ high)
        i = i + 1
    return value

def gnu_hash(s:readbuf) -> u64:
    value = 5381
    i = 0
    while i < uint(s, 24, 8):
        value = (value * 33 + byte(s, 32 + i)) & 4294967295
        i = i + 1
    return value

def lookup_tables(s:readbuf, w:mutbuf) -> u64:
    at = get(w, 16) + sec(w, 3, 1, 4)
    size = sec(w, 3, 1, 5)
    if size < 8:
        return 0
    buckets = uint(s, at, 4)
    chains = uint(s, at + 4, 4)
    if buckets == 0 or buckets > 64 or chains != 2 or size != 8 + 4 * (buckets + chains):
        return 0
    selected = elf_hash(s) % buckets
    i = 0
    while i < buckets + 2:
        if uint(s, at + 8 + i * 4, 4) != choose(i == selected, 1, 0):
            return 0
        i = i + 1
    at = get(w, 16) + sec(w, 3, 2, 4)
    size = sec(w, 3, 2, 5)
    if size < 16:
        return 0
    buckets = uint(s, at, 4)
    first = uint(s, at + 4, 4)
    bloom = uint(s, at + 8, 4)
    shift = uint(s, at + 12, 4)
    if buckets == 0 or buckets > 64 or first != 1 or shift >= 32:
        return 0
    if bloom != 1 and bloom != 2 and bloom != 4 and bloom != 8:
        return 0
    if size != 16 + bloom * 8 + buckets * 4 + 4:
        return 0
    value = gnu_hash(s)
    selected = (value // 64) % bloom
    mask = (1 << (value % 64)) | (1 << ((value >> shift) % 64))
    i = 0
    while i < bloom:
        if uint(s, at + 16 + i * 8, 8) != choose(i == selected, mask, 0):
            return 0
        i = i + 1
    selected = value % buckets
    i = 0
    while i < buckets:
        if uint(s, at + 16 + bloom * 8 + i * 4, 4) != choose(i == selected, 1, 0):
            return 0
        i = i + 1
    return choose(uint(s, at + size - 4, 4) == (value | 1), 1, 0)

def leaf_register(register:u64, source:bool) -> bool:
    if register >= 16:
        return False
    mask = choose(source, 903, 775)
    return ((mask >> register) & 1) != 0

def leaf_policy(s:readbuf, o:mutbuf) -> u64:
    if length(s) < 32:
        return 0
    size = uint(s, 8, 8)
    framed = uint(s, 16, 8)
    policy = uint(s, 24, 8)
    if size == 0 or size > MAX_TEXT or framed < 32 or policy > 1:
        return 0
    if framed > 32 + MAX_INSTRUCTIONS * 48 or length(s) != 32 + size + framed:
        return 0
    frame = 32 + size
    if uint(s, frame, 8) != MACHINE_REQUEST or uint(s, frame + 8, 8) != 0 or uint(s, frame + 16, 8) != 1:
        return 0
    count = uint(s, frame + 24, 8)
    if count < 3 or count > MAX_INSTRUCTIONS or framed != 32 + count * 48:
        return 0
    pc = 0
    i = 0
    while i < count:
        row = frame + 32 + i * 48
        at = uint(s, row, 8)
        op = uint(s, row + 8, 8)
        step = uint(s, row + 16, 8)
        a = uint(s, row + 24, 8)
        b = uint(s, row + 32, 8)
        c = uint(s, row + 40, 8)
        if at != pc or step == 0 or step > size - pc:
            return 0
        if i + 1 == count:
            if op != OP_RET or a != 0 or b != 0 or c != 0:
                return 0
        elif i + 2 == count:
            if op != OP_IMMEDIATE_ALU or a != 4 or b != 0 or c != 255:
                return 0
        elif op == OP_IMMEDIATE_ALU:
            if policy != 1 or leaf_register(b, False) == False or c > 255:
                return 0
            if a != 0 and a != 1 and a != 4 and a != 5 and a != 6:
                return 0
        else:
            if op != OP_MOV and op != OP_IMM and op != OP_ADD and op != OP_SUB and op != OP_IMUL and op != OP_AND and op != OP_OR and op != OP_XOR and op != OP_NOT:
                return 0
            if leaf_register(a, False) == False or c != 0:
                return 0
            if op == OP_IMM:
                prefix = byte(s, 32 + pc)
                if prefix != 72 and prefix != 73:
                    return 0
            elif op == OP_NOT:
                if b != 0:
                    return 0
            elif leaf_register(b, True) == False:
                return 0
        pc = pc + step
        i = i + 1
    if pc != size:
        return 0
    put(o, 0, POLICY_REPLY)
    put(o, 8, count)
    put(o, 16, size)
    put(o, 24, policy)
    put(o, 32, 0)
    put(o, 40, 0)
    put(o, 48, 0)
    put(o, 56, 0)
    return REPLY_HEAD
'''


def descriptors():
    lines = []
    for function, tables in (
        ("section_name", (OBJECT_NAMES, FINAL_NAMES)),
        ("section_type", (OBJECT_TYPES, FINAL_TYPES)),
        ("section_flags", (OBJECT_FLAGS, FINAL_FLAGS)),
    ):
        lines.extend((f"def {function}(kind:u64, role:u64) -> u64:", "    if kind == 1:"))
        for index, value in enumerate(tables[0]):
            lines.extend((f"        if role == {index}:", f"            return {value}"))
        lines.append("    else:")
        for index, value in enumerate(tables[1]):
            lines.extend((f"        if role == {index}:", f"            return {value}"))
        lines.extend(("    return 18446744073709551615", ""))
    lines.extend(("def name_length(s:readbuf, code:u64) -> u64:",
                  "    if code == 14:", "        return uint(s, 24, 8)"))
    for index, name in enumerate(NAMES):
        lines.extend((f"    if code == {index}:", f"        return {len(name)}"))
    lines.extend(("    return 512", "", "def name_byte(s:readbuf, code:u64, index:u64) -> u64:",
                  "    if code == 14:", "        return byte(s, 32 + index)"))
    for index, name in enumerate(NAMES):
        lines.append(f"    if code == {index}:")
        for start in range(0, len(name), 8):
            raw = name.encode("ascii")[start:start + 8]
            lines.extend((f"        if index < {start + len(raw)}:",
                          f"            return ({int.from_bytes(raw, 'little')} >> ((index - {start}) * 8)) & 255"))
        lines.append("        return 0")
    lines.extend(("    return 0", ""))
    return "\n".join(lines)


def document():
    constants = {name: value for name, value in globals().items()
                 if name.isupper() and type(value) is int}
    constants.update(("OP_" + name.upper(), value) for name, value in OPERATION_IDS.items())
    return transport_document(SOURCE + descriptors(), module="safe_core_leaf_binder", extra=constants)


if __name__ == "__main__":
    path = Path(__file__).resolve().parents[1] / SOURCE_PATH
    path.write_text(render_assembly(document()))
