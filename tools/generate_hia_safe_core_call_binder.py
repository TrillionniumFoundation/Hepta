"""Author the HIA canonical multi-function object/final ELF binder.

This is an independent byte parser and linker-result checker. It does not
encode product instructions, consume producer summaries or widen the old
single-function binder. Canonical section/symbol order is an explicit subset.
"""
from __future__ import annotations

from pathlib import Path
from hepta.hia_agent_assembly import render_assembly
from hepta import hia_safe_core_call_binder_native as wire
from tools.generate_hia_safe_core_binder import document as transport_document

SOURCE_PATH = "examples/hia_bootstrap/safe_core_call_binder.hepta"
FRAME_HEAD = wire.REQUEST_HEAD.size
REPLY_HEAD = wire.REPLY_HEAD.size
WORK_LIMIT, OUTPUT_LIMIT = wire.WORKSPACE, wire.OUTPUT
REQUEST, REPLY = wire.REQUEST, wire.REPLY
MAX_ELF, TEXT_LIMIT = wire.MAX_ELF, wire.MAX_TEXT
ELF_IDENTITY = int.from_bytes(b"\x7fELF\x02\x01\x01\0", "little")
OBJECT_SECTIONS, FINAL_SECTIONS = 128, 768
SEGMENTS, FUNCTIONS, RELOCATIONS, PATCH = 1792, 2048, 4096, 8192
NAMES = ("", ".text", ".rela.text", ".symtab", ".strtab", ".shstrtab",
         ".note.GNU-stack", ".plt", ".dynstr", ".dynsym", ".hash", ".gnu.hash",
         ".rela.dyn", ".got", ".dynamic", "abort", "libc.so.6", "__hia_native_fn_")
OBJECT_NAMES = (0, 1, 2, 3, 4, 5, 6)
FINAL_NAMES = (0, 1, 7, 8, 9, 10, 11, 12, 13, 14, 5)
OBJECT_TYPES = (0, 1, 4, 2, 3, 3, 1)
FINAL_TYPES = (0, 1, 1, 3, 11, 5, 0x6FFFFFF6, 4, 1, 6, 3)
OBJECT_SPECS = (
    (0, 6, 0, 0, 0, 0, 0),
    (0, 0, 3, 4, 0, 0, 0),
    (0, 0, 1, 0, 0, 0, 0),
    (0, 16, 8, 8, 1, 1, 1),
    (0, 0, 24, 24, 0, 0, 0),
)
FINAL_SPECS = (
    (0, 6, 6, 2, 2, 2, 2, 2, 3, 3, 0),
    (0, 0, 0, 0, 3, 4, 4, 4, 0, 3, 0),
    (0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0),
    (0, 16, 16, 1, 8, 4, 8, 8, 8, 8, 1),
    (0, 0, 16, 0, 24, 4, 0, 24, 8, 16, 0),
)

SOURCE = r'''

def bind_calls(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(w) != WORK_LIMIT or length(o) != OUTPUT_LIMIT or length(s) < FRAME_HEAD:
        return 0
    put(w, 0, 1)
    if uint(s, 0, 8) != REQUEST:
        return 0
    obj = uint(s, 8, 8)
    final = uint(s, 16, 8)
    count = uint(s, 24, 8)
    name = uint(s, 32, 8)
    if obj < 64 or obj > MAX_ELF or final < 64 or final > MAX_ELF or count < 2 or count > 8:
        return 0
    if length(s) != FRAME_HEAD + obj + final or name == 0 or name > 256:
        return 0
    if uint(s, 40, 8) != 0 or uint(s, 48, 8) != 0 or uint(s, 56, 8) != 0:
        return 0
    i = 0
    while i < 256:
        value = byte(s, 64 + i)
        if i < name:
            if value == 0 or value > 127:
                return 0
        elif value != 0:
            return 0
        i = i + 1
    if request_name_is(s, 15) != 0:
        return 0
    i = 0
    while i < count:
        if request_name_is(s, 100 + i) != 0:
            return 0
        i = i + 1
    put(w, 8, FRAME_HEAD)
    put(w, 16, obj)
    put(w, 24, FRAME_HEAD + obj)
    put(w, 32, final)
    put(w, 40, count + 1)
    put(w, 48, name)
    put(w, 0, 2)
    if image_sections(s, w, FRAME_HEAD, obj, 1) == 0:
        return 0
    put(w, 0, 3)
    if object_functions(s, w) == 0:
        return 0
    put(w, 0, 4)
    if image_sections(s, w, FRAME_HEAD + obj, final, 3) == 0:
        return 0
    put(w, 0, 5)
    if final_segments(s, w) == 0:
        return 0
    put(w, 0, 6)
    if loader(s, w) == 0:
        return 0
    put(w, 0, 7)
    if bind_relocations(s, w) == 0:
        return 0
    put(w, 0, 8)
    return emit_binding(s, o, w)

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

def sec(w:mutbuf, kind:u64, index:u64, field:u64) -> u64:
    return get(w, choose(kind == 1, OBJECT_SECTIONS, FINAL_SECTIONS) + index * 80 + field * 8)

def request_name_is(s:readbuf, code:u64) -> u64:
    count = name_length(s, code)
    if uint(s, 32, 8) != count:
        return 0
    i = 0
    while i < count:
        if byte(s, 64 + i) != name_byte(s, code, i):
            return 0
        i = i + 1
    return 1

def string_is(s:readbuf, base:u64, extent:u64, index:u64, code:u64) -> bool:
    size = name_length(s, code)
    if size > 256 or index >= extent or size >= extent - index:
        return False
    i = 0
    while i < size:
        if byte(s, base + index + i) != name_byte(s, code, i):
            return False
        i = i + 1
    return byte(s, base + index + size) == 0

def image_sections(s:readbuf, w:mutbuf, base:u64, extent:u64, kind:u64) -> u64:
    if uint(s, base, 8) != ELF_IDENTITY or uint(s, base + 8, 8) != 0:
        return 0
    if uint(s, base + 16, 2) != kind or uint(s, base + 18, 2) != 62 or uint(s, base + 20, 4) != 1:
        return 0
    if uint(s, base + 24, 8) != 0 or uint(s, base + 48, 4) != 0 or uint(s, base + 52, 2) != 64:
        return 0
    count = choose(kind == 1, 7, 11)
    names = choose(kind == 1, 5, 10)
    table = choose(kind == 1, OBJECT_SECTIONS, FINAL_SECTIONS)
    shoff = uint(s, base + 40, 8)
    if uint(s, base + 58, 2) != 64 or uint(s, base + 60, 2) != count or uint(s, base + 62, 2) != names:
        return 0
    if range_ok(shoff, count * 64, extent) == False or shoff + count * 64 != extent or (shoff & 7) != 0:
        return 0
    if shoff < choose(kind == 1, 64, 400):
        return 0
    if uint(s, base + 32, 8) != choose(kind == 1, 0, 64):
        return 0
    if uint(s, base + 54, 2) != choose(kind == 1, 0, 56) or uint(s, base + 56, 2) != choose(kind == 1, 0, 6):
        return 0
    naming = base + shoff + names * 64
    names_offset = uint(s, naming + 24, 8)
    names_size = uint(s, naming + 32, 8)
    if uint(s, naming + 4, 4) != 3 or names_size == 0 or range_ok(names_offset, names_size, shoff) == False:
        return 0
    i = 0
    while i < count:
        at = base + shoff + i * 64
        row = table + i * 80
        if i == 0 and zero(s, at, 64) == False:
            return 0
        put(w, row, uint(s, at, 4))
        put(w, row + 8, uint(s, at + 4, 4))
        put(w, row + 16, uint(s, at + 8, 8))
        put(w, row + 24, uint(s, at + 16, 8))
        put(w, row + 32, uint(s, at + 24, 8))
        put(w, row + 40, uint(s, at + 32, 8))
        put(w, row + 48, uint(s, at + 40, 4))
        put(w, row + 56, uint(s, at + 44, 4))
        put(w, row + 64, uint(s, at + 48, 8))
        put(w, row + 72, uint(s, at + 56, 8))
        if string_is(s, base + names_offset, names_size, get(w, row), section_name(kind, i)) == False:
            return 0
        if get(w, row + 8) != section_type(kind, i) or get(w, row + 16) != section_spec(kind, i, 0):
            return 0
        if get(w, row + 48) != section_spec(kind, i, 1):
            return 0
        info = section_spec(kind, i, 2)
        if kind == 1 and i == 3:
            info = get(w, 40) + 1
        if get(w, row + 56) != info or get(w, row + 64) != section_spec(kind, i, 3) or get(w, row + 72) != section_spec(kind, i, 4):
            return 0
        if range_ok(get(w, row + 32), get(w, row + 40), shoff) == False:
            return 0
        if i != 0 and get(w, row + 32) < choose(kind == 1, 64, 400):
            return 0
        if kind == 1 or i == 0 or i == 10:
            if get(w, row + 24) != 0:
                return 0
        elif get(w, row + 24) != get(w, row + 32):
            return 0
        if i != 0:
            alignment = get(w, row + 64)
            if alignment == 0 or (get(w, row + 32) & (alignment - 1)) != 0:
                return 0
            j = 1
            while j < i:
                begin = get(w, row + 32)
                size = get(w, row + 40)
                prior = table + j * 80
                other = get(w, prior + 32)
                prior_size = get(w, prior + 40)
                if size != 0 and prior_size != 0 and begin < other + prior_size and other < begin + size:
                    return 0
                j = j + 1
        i = i + 1
    if kind == 1:
        if sec(w, 1, 1, 5) == 0 or sec(w, 1, 1, 5) > TEXT_LIMIT or sec(w, 1, 6, 5) != 0:
            return 0
        if sec(w, 1, 3, 5) != (get(w, 40) + 3) * 24:
            return 0
    return 1

def symbol_shape(s:readbuf, at:u64, info:u64, section:u64) -> bool:
    return uint(s, at + 4, 2) == info and uint(s, at + 6, 2) == section

def object_functions(s:readbuf, w:mutbuf) -> u64:
    base = get(w, 8)
    symbols = base + sec(w, 1, 3, 4)
    strings = base + sec(w, 1, 4, 4)
    strings_size = sec(w, 1, 4, 5)
    if zero(s, symbols, 24) == False or string_is(s, strings, strings_size, 0, 0) == False:
        return 0
    at = symbols + 24
    if uint(s, at, 4) != 0 or symbol_shape(s, at, 3, 1) == False or zero(s, at + 8, 16) == False:
        return 0
    count = get(w, 40)
    span = sec(w, 1, 1, 5)
    cursor = 0
    i = 0
    while i < count:
        at = symbols + (i + 2) * 24
        code = choose(i + 1 == count, 200, 100 + i)
        expected = choose(i + 1 == count, 18, 514)
        if string_is(s, strings, strings_size, uint(s, at, 4), code) == False or symbol_shape(s, at, expected, 1) == False:
            return 0
        value = uint(s, at + 8, 8)
        size = uint(s, at + 16, 8)
        if value != cursor or size == 0 or size > span - cursor:
            return 0
        put(w, FUNCTIONS + i * 32, i)
        put(w, FUNCTIONS + i * 32 + 8, value)
        put(w, FUNCTIONS + i * 32 + 16, size)
        put(w, FUNCTIONS + i * 32 + 24, i + 2)
        cursor = cursor + size
        i = i + 1
    if cursor != span:
        return 0
    at = symbols + (count + 2) * 24
    if string_is(s, strings, strings_size, uint(s, at, 4), 15) == False:
        return 0
    return choose(symbol_shape(s, at, 16, 0) and zero(s, at + 8, 16), 1, 0)

def segment_check(s:readbuf, w:mutbuf, index:u64, typ:u64, flags:u64) -> u64:
    at = get(w, 24) + 64 + index * 56
    if uint(s, at, 4) != typ or uint(s, at + 4, 4) != flags:
        return 0
    offset = uint(s, at + 8, 8)
    address = uint(s, at + 16, 8)
    files = uint(s, at + 32, 8)
    memory = uint(s, at + 40, 8)
    if uint(s, at + 24, 8) != address or offset != address or files > memory or memory > MAX_ELF:
        return 0
    if range_ok(offset, files, get(w, 32)) == False:
        return 0
    row = SEGMENTS + index * 32
    put(w, row, address)
    put(w, row + 8, files)
    put(w, row + 16, memory)
    put(w, row + 24, uint(s, at + 48, 8))
    return 1

def final_segments(s:readbuf, w:mutbuf) -> u64:
    if segment_check(s, w, 0, 1, 4) == 0 or segment_check(s, w, 1, 1, 5) == 0 or segment_check(s, w, 2, 1, 6) == 0:
        return 0
    if segment_check(s, w, 3, 2, 6) == 0 or segment_check(s, w, 4, 1685382481, 6) == 0 or segment_check(s, w, 5, 1685382482, 4) == 0:
        return 0
    text = sec(w, 3, 1, 3)
    span = sec(w, 3, 1, 5)
    plt = sec(w, 3, 2, 3)
    dynamic = sec(w, 3, 9, 3)
    if text < 4096 or (text & 4095) != 0 or span != sec(w, 1, 1, 5):
        return 0
    if plt < text + span or plt - text - span >= 16 or sec(w, 3, 2, 5) != 16:
        return 0
    rx = plt + 16 - text
    if (dynamic & 4095) != 0 or dynamic < ((plt + 16 + 4095) >> 12) << 12:
        return 0
    if sec(w, 3, 9, 5) != 192 or sec(w, 3, 8, 3) != dynamic + 192 or sec(w, 3, 8, 5) != 8:
        return 0
    if get(w, SEGMENTS) != 0 or get(w, SEGMENTS + 8) != text or get(w, SEGMENTS + 16) != text or get(w, SEGMENTS + 24) != 4096:
        return 0
    if get(w, SEGMENTS + 32) != text or get(w, SEGMENTS + 40) != rx or get(w, SEGMENTS + 48) != rx or get(w, SEGMENTS + 56) != 4096:
        return 0
    if get(w, SEGMENTS + 64) != dynamic or get(w, SEGMENTS + 72) != 200 or get(w, SEGMENTS + 80) != 4096 or get(w, SEGMENTS + 88) != 4096:
        return 0
    if get(w, SEGMENTS + 96) != dynamic or get(w, SEGMENTS + 104) != 192 or get(w, SEGMENTS + 112) != 192 or get(w, SEGMENTS + 120) != 8:
        return 0
    if get(w, SEGMENTS + 128) != 0 or get(w, SEGMENTS + 136) != 0 or get(w, SEGMENTS + 144) != 0 or get(w, SEGMENTS + 152) != 16:
        return 0
    if get(w, SEGMENTS + 160) != dynamic or get(w, SEGMENTS + 168) != 200 or get(w, SEGMENTS + 176) != 4096 or get(w, SEGMENTS + 184) != 1:
        return 0
    i = 3
    while i <= 7:
        if range_ok(sec(w, 3, i, 3), sec(w, 3, i, 5), text) == False:
            return 0
        i = i + 1
    if sec(w, 3, 10, 4) < dynamic + 4096:
        return 0
    return choose(zero(s, get(w, 24) + text + span, plt - text - span), 1, 0)

def loader(s:readbuf, w:mutbuf) -> u64:
    base = get(w, 24)
    strings = base + sec(w, 3, 3, 4)
    strings_size = sec(w, 3, 3, 5)
    symbols = base + sec(w, 3, 4, 4)
    if sec(w, 3, 4, 5) != 72 or zero(s, symbols, 24) == False or string_is(s, strings, strings_size, 0, 0) == False:
        return 0
    at = symbols + 24
    if symbol_shape(s, at, 16, 0) == False or zero(s, at + 8, 16) == False or string_is(s, strings, strings_size, uint(s, at, 4), 15) == False:
        return 0
    at = symbols + 48
    export_row = FUNCTIONS + (get(w, 40) - 1) * 32
    if symbol_shape(s, at, 18, 1) == False or string_is(s, strings, strings_size, uint(s, at, 4), 200) == False:
        return 0
    if uint(s, at + 8, 8) != sec(w, 3, 1, 3) + get(w, export_row + 8) or uint(s, at + 16, 8) != get(w, export_row + 16):
        return 0
    at = base + sec(w, 3, 5, 4)
    if sec(w, 3, 5, 5) != 24 or uint(s, at, 8) != 12884901889 or uint(s, at + 8, 8) != 2 or uint(s, at + 16, 8) != 0:
        return 0
    at = base + sec(w, 3, 6, 4)
    if sec(w, 3, 6, 5) != 32 or uint(s, at, 8) != 8589934593 or uint(s, at + 8, 8) != 25769803777:
        return 0
    if uint(s, at + 16, 8) != 18446744073709551615 or uint(s, at + 24, 4) != 2 or uint(s, at + 28, 4) != (export_hash(s) | 1):
        return 0
    at = base + sec(w, 3, 7, 4)
    got = sec(w, 3, 8, 3)
    if sec(w, 3, 7, 5) != 24 or uint(s, at, 8) != got or uint(s, at + 8, 8) != 4294967302 or uint(s, at + 16, 8) != 0:
        return 0
    if zero(s, base + sec(w, 3, 8, 4), 8) == False:
        return 0
    plt = sec(w, 3, 2, 3)
    at = base + sec(w, 3, 2, 4)
    if got < plt + 6 or got - plt - 6 >= 2147483648:
        return 0
    if uint(s, at, 2) != 9727 or uint(s, at + 2, 4) != got - plt - 6 or zero(s, at + 6, 10) == False:
        return 0
    return dynamic_tags(s, w)

def export_hash(s:readbuf) -> u64:
    result = 5381
    i = 0
    while i < uint(s, 32, 8):
        result = (result * 33 + byte(s, 64 + i)) & 4294967295
        i = i + 1
    return result

def dynamic_tag(tag:u64) -> u64:
    if tag == 0:
        return 0
    if tag == 1:
        return 1
    if tag == 4:
        return 2
    if tag == 5:
        return 3
    if tag == 6:
        return 4
    if tag == 7:
        return 5
    if tag == 8:
        return 6
    if tag == 9:
        return 7
    if tag == 10:
        return 8
    if tag == 11:
        return 9
    if tag == 30:
        return 10
    if tag == 1879047925:
        return 11
    return 12

def dynamic_tags(s:readbuf, w:mutbuf) -> u64:
    base = get(w, 24)
    at = base + sec(w, 3, 9, 4)
    strings = base + sec(w, 3, 3, 4)
    extent = sec(w, 3, 3, 5)
    seen = 0
    i = 0
    while i < 12:
        tag = dynamic_tag(uint(s, at + i * 16, 8))
        value = uint(s, at + i * 16 + 8, 8)
        if tag == 12 or (seen & (1 << tag)) != 0:
            return 0
        seen = seen | (1 << tag)
        if tag == 0:
            if i != 11 or value != 0:
                return 0
        elif tag == 1:
            if string_is(s, strings, extent, value, 16) == False:
                return 0
        elif tag == 2:
            if value != sec(w, 3, 5, 3):
                return 0
        elif tag == 3:
            if value != sec(w, 3, 3, 3):
                return 0
        elif tag == 4:
            if value != sec(w, 3, 4, 3):
                return 0
        elif tag == 5:
            if value != sec(w, 3, 7, 3):
                return 0
        elif tag == 6 or tag == 7 or tag == 9:
            if value != 24:
                return 0
        elif tag == 8:
            if value != extent:
                return 0
        elif tag == 10:
            if value != 8:
                return 0
        elif value != sec(w, 3, 6, 3):
            return 0
        i = i + 1
    return choose(seen == 4095, 1, 0)

def bind_relocations(s:readbuf, w:mutbuf) -> u64:
    obj = get(w, 8)
    final = get(w, 24)
    span = sec(w, 1, 1, 5)
    source = obj + sec(w, 1, 1, 4)
    linked = final + sec(w, 3, 1, 4)
    rela = obj + sec(w, 1, 2, 4)
    size = sec(w, 1, 2, 5)
    if size == 0 or size > 3072 or size % 24 != 0:
        return 0
    count = size // 24
    put(w, 56, count)
    i = 0
    while i < span:
        store(w, PATCH + i, byte(s, source + i))
        i = i + 1
    i = 0
    while i < count:
        at = rela + i * 24
        offset = uint(s, at, 8)
        info = uint(s, at + 8, 8)
        symbol = info >> 32
        if span < 5 or offset == 0 or offset > span - 4 or (info & 4294967295) != 4 or uint(s, at + 16, 8) != 18446744073709551612:
            return 0
        if byte(s, source + offset - 1) != 232 or zero(s, source + offset, 4) == False:
            return 0
        j = 0
        while j < i:
            if get(w, RELOCATIONS + j * 24) == offset:
                return 0
            j = j + 1
        external = symbol == get(w, 40) + 2
        target_index = 0
        target = sec(w, 3, 2, 3)
        if external == False:
            if symbol < 2 or symbol >= get(w, 40) + 1:
                return 0
            target_index = symbol - 2
            target = sec(w, 3, 1, 3) + get(w, FUNCTIONS + target_index * 32 + 8)
        origin = sec(w, 3, 1, 3) + offset + 4
        if target >= origin:
            if target - origin >= 2147483648:
                return 0
        elif origin - target > 2147483648:
            return 0
        displacement = (target + 4294967296 - origin) & 4294967295
        j = 0
        while j < 4:
            store(w, PATCH + offset + j, (displacement >> (j * 8)) & 255)
            j = j + 1
        put(w, RELOCATIONS + i * 24, offset)
        put(w, RELOCATIONS + i * 24 + 8, choose(external, 1, 0))
        put(w, RELOCATIONS + i * 24 + 16, target_index)
        i = i + 1
    i = 0
    while i < span:
        if byte(w, PATCH + i) != byte(s, linked + i):
            return 0
        i = i + 1
    return 1

def emit_binding(s:readbuf, o:mutbuf, w:mutbuf) -> u64:
    functions = get(w, 40)
    relocations = get(w, 56)
    span = sec(w, 3, 1, 5)
    put(o, 0, REPLY)
    put(o, 8, sec(w, 3, 1, 4))
    put(o, 16, sec(w, 3, 1, 3))
    put(o, 24, span)
    put(o, 32, get(w, FUNCTIONS + (functions - 1) * 32 + 8))
    put(o, 40, sec(w, 3, 2, 3))
    put(o, 48, sec(w, 3, 8, 3))
    put(o, 56, get(w, SEGMENTS + 32))
    put(o, 64, get(w, SEGMENTS + 32))
    put(o, 72, get(w, SEGMENTS + 40))
    put(o, 80, functions)
    put(o, 88, relocations)
    put(o, 96, sec(w, 1, 1, 4))
    put(o, 104, 0)
    put(o, 112, 0)
    put(o, 120, 0)
    i = 0
    while i < functions * 32:
        store(o, REPLY_HEAD + i, byte(w, FUNCTIONS + i))
        i = i + 1
    at = REPLY_HEAD + functions * 32
    i = 0
    while i < relocations * 24:
        store(o, at + i, byte(w, RELOCATIONS + i))
        i = i + 1
    at = at + relocations * 24
    i = 0
    while i < span:
        store(o, at + i, byte(w, PATCH + i))
        i = i + 1
    return at + span
'''


def packed(values, width):
    value = sum(item << (index * width) for index, item in enumerate(values))
    if any(not 0 <= item < 1 << width for item in values) or value >= 1 << 64:
        raise ValueError("closed descriptor table does not fit its declared word")
    return value


def descriptors():
    lines = [
        "def section_name(kind:u64, index:u64) -> u64:",
        f"    value = choose(kind == 1, {packed(OBJECT_NAMES, 4)}, {packed(FINAL_NAMES, 4)})",
        "    return (value >> (index * 4)) & 15",
        "",
        "def section_type(kind:u64, index:u64) -> u64:",
        "    if kind == 1:",
    ]
    for index, value in enumerate(OBJECT_TYPES):
        lines.extend((f"        if index == {index}:", f"            return {value}"))
    lines.append("    else:")
    for index, value in enumerate(FINAL_TYPES):
        lines.extend((f"        if index == {index}:", f"            return {value}"))
    lines.extend(("    return 18446744073709551615", "", "def section_spec(kind:u64, index:u64, field:u64) -> u64:"))
    for field, (left, right, width) in enumerate(zip(OBJECT_SPECS, FINAL_SPECS, (3, 4, 4, 5, 6), strict=True)):
        lines.extend((f"    if field == {field}:",
                      f"        value = choose(kind == 1, {packed(left, width)}, {packed(right, width)})",
                      f"        return (value >> (index * {width})) & {(1 << width) - 1}"))
    lines.extend(("    return 18446744073709551615", "", "def name_length(s:readbuf, code:u64) -> u64:",
                  "    if code == 200:", "        return uint(s, 32, 8)",
                  "    if code >= 100 and code < 108:", "        return 17"))
    for code, name in enumerate(NAMES):
        lines.extend((f"    if code == {code}:", f"        return {len(name)}"))
    lines.extend(("    return 512", "", "def name_byte(s:readbuf, code:u64, index:u64) -> u64:",
                  "    if code == 200:", "        return byte(s, 64 + index)",
                  "    if code >= 100 and code < 108:", "        if index == 16:",
                  "            return 48 + code - 100", "        code = 17"))
    for code, name in enumerate(NAMES):
        lines.append(f"    if code == {code}:")
        for start in range(0, len(name), 8):
            raw = name.encode()[start:start + 8]
            lines.extend((f"        if index < {start + len(raw)}:",
                          f"            return ({int.from_bytes(raw, 'little')} >> ((index - {start}) * 8)) & 255"))
        lines.append("        return 0")
    lines.extend(("    return 0", ""))
    return "\n".join(lines)


def document():
    constants = {name: value for name, value in globals().items() if name.isupper() and type(value) is int}
    return transport_document(SOURCE + descriptors(), module="safe_core_call_binder", extra=constants)


if __name__ == "__main__":
    (Path(__file__).resolve().parents[1] / SOURCE_PATH).write_text(render_assembly(document()))
