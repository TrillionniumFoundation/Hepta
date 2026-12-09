"""HIA source for a separate Apple ARM64 Mach-O object target.

These functions are compiled into the actual HIA compiler. They write Mach-O
headers, symbols and relocations themselves. Python is an authoring tool only.
The original A64 instruction emitter and all Core semantic admission remain.
"""
from __future__ import annotations

PLATFORMS = {
    "ios": {"platform": 2, "minimum_os": 17 << 16, "sdk": (27 << 16) | (2 << 8)},
    "macos": {"platform": 1, "minimum_os": 13 << 16, "sdk": 0},
}
TEXT_OFFSET = 320

SOURCE = r'''
def elf_begin(o:mutbuf, w:mutbuf) -> u64:
    i = 0
    while i < 40:
        emit8(o, w, 0)
        i = i + 1
    return 0

def export_wrapper(o:mutbuf, w:mutbuf, record:u64) -> u64:
    f = get(w, record + 24)
    fb = FBASE + f * FSTRIDE
    count = get(w, fb + 24)
    frame_size = (count + 4) * 16
    put(w, record + 32, get(w, 56))
    emit4(o, w, 2847898621)
    emit4(o, w, 2432697341)
    emit4(o, w, 3506439167 | (frame_size << 10))
    i = 0
    stack = 0
    t = 0
    size = 0
    opcode = 0
    while i < count:
        t = get(w, fb + 48 + i * 8)
        if i < 8:
            emit4(o, w, 2852127712 | (i << 16) | 9)
        else:
            size = integer_width(t) >> 3
            if t == 5:
                size = 1
            if size != 1 and size != 2 and size != 4 and size != 8:
                return fail(w, 69)
            stack = (stack + size - 1) & (0 - size)
            mem(o, w, 141, 0, 5, 16 + stack)
            opcode = 4181721088
            if size == 1:
                opcode = 960495616
            if size == 2:
                opcode = 2034237440
            if size == 4:
                opcode = 3107979264
            emit4(o, w, opcode | (9 << 5) | 9)
            stack = stack + size
        normalize(o, w, t)
        mem(o, w, 137, 0, 5, 0 - frame_size + i * 16)
        i = i + 1
    mem(o, w, 141, 7, 5, 0 - frame_size)
    mem(o, w, 141, 6, 5, 0 - 64)
    a64_constant(o, w, 2, CALL_BUDGET)
    relocation(o, w, 1, f)
    if get(w, fb + 184) == 0:
        emit4(o, w, 3531603977)
    else:
        mem(o, w, 139, 0, 5, 0 - 64)
        normalize(o, w, get(w, fb + 32))
    emit4(o, w, 2852127712 | (9 << 16))
    emit4(o, w, 2432697279)
    emit4(o, w, 2831252477)
    emit4(o, w, 3596551104)
    put(w, record + 40, get(w, 56) - get(w, record + 32))
    return 0

def owned_elf_relocations(o:mutbuf, w:mutbuf) -> u64:
    i = 0
    symbol_base = 1
    if get(w, 640) == 1:
        symbol_base = get(w, 648)
    if get(w, 48) == 1:
        while i < get(w, 344):
            emit8(o, w, 0)
            i = i + 1
    else:
        i = get(w, 224)
        while i > 0:
            i = i - 1
            if get(w, FIXBASE + i * 24 + 8) == 3:
                at = get(w, FIXBASE + i * 24)
                symbol = get(w, FIXBASE + i * 24 + 16)
                if at < 320 or (at & 3) != 0 or symbol > 1:
                    return fail(w, 69)
                emit4(o, w, at - 320)
                emit4(o, w, 754974720 | (symbol_base + symbol))
    return 0

def exports_finish(s:readbuf, o:mutbuf, w:mutbuf) -> u64:
    if get(w, 48) == 0:
        return 0
    count = 1
    i = 0
    record = 0
    if get(w, 640) == 1:
        count = get(w, 648)
        while i < count:
            export_wrapper(o, w, 1010448 + i * 48)
            i = i + 1
    text = get(w, 56) - 320
    align8(o, w)
    symbols = get(w, 56)
    string_size = 1
    i = 0
    while i < count:
        emit8(o, w, 1163936137216 | string_size)
        if get(w, 640) == 1:
            record = 1010448 + i * 48
            emit8(o, w, get(w, record + 32) - 320)
            string_size = string_size + get(w, record + 8) + 2
        else:
            emit8(o, w, 0)
            string_size = 5
        i = i + 1
    undefined = 0
    if get(w, 344) != 0:
        undefined = 2
        emit8(o, w, 4294967296 | string_size)
        emit8(o, w, 0)
        emit8(o, w, 4294967296 | (string_size + 8))
        emit8(o, w, 0)
    strings = get(w, 56)
    emit(o, w, 0)
    i = 0
    j = 0
    while i < count:
        emit(o, w, 95)
        if get(w, 640) == 1:
            record = 1010448 + i * 48
            j = 0
            while j < get(w, record + 8):
                emit(o, w, byte(s, get(w, record) + j))
                j = j + 1
        else:
            emit(o, w, 102)
            emit(o, w, 48)
        emit(o, w, 0)
        i = i + 1
    if undefined == 2:
        emit_bytes(o, w, @SYMBOL_CALLOC@, 8)
        emit_bytes(o, w, @SYMBOL_FREE@, 6)
        string_size = string_size + 14
    align8(o, w)
    relocs = get(w, 56)
    owned_elf_relocations(o, w)
    if get(w, 48) == 2:
        write4(o, 0, 4277009103)
        write4(o, 4, 16777228)
        write4(o, 8, 0)
        write4(o, 12, 1)
        write4(o, 16, 4)
        write4(o, 20, 280)
        write4(o, 24, 0)
        write4(o, 28, 0)
        write4(o, 32, 25)
        write4(o, 36, 152)
        put(o, 56, 0)
        put(o, 64, text)
        put(o, 72, 320)
        put(o, 80, text)
        write4(o, 88, 7)
        write4(o, 92, 7)
        write4(o, 96, 1)
        put(o, 104, @SECTION_TEXT@)
        put(o, 120, @SEGMENT_TEXT@)
        put(o, 136, 0)
        put(o, 144, text)
        write4(o, 152, 320)
        write4(o, 156, 2)
        write4(o, 160, relocs)
        write4(o, 164, get(w, 344))
        write4(o, 168, 2147484672)
        write4(o, 184, 2)
        write4(o, 188, 24)
        write4(o, 192, symbols)
        write4(o, 196, count + undefined)
        write4(o, 200, strings)
        write4(o, 204, string_size)
        write4(o, 208, 11)
        write4(o, 212, 80)
        write4(o, 224, 0)
        write4(o, 228, count)
        write4(o, 232, count)
        write4(o, 236, undefined)
        write4(o, 288, 50)
        write4(o, 292, 24)
        write4(o, 296, @APPLE_PLATFORM@)
        write4(o, 300, @APPLE_MINIMUM@)
        write4(o, 304, @APPLE_SDK@)
    return 0
'''


def source_program(platform):
    if type(platform) is not str or platform not in PLATFORMS:
        raise ValueError("explicit iOS or macOS Mach-O profile required")
    selected = PLATFORMS[platform]
    text = SOURCE
    for token, field in (("APPLE_PLATFORM", "platform"), ("APPLE_MINIMUM", "minimum_os"), ("APPLE_SDK", "sdk")):
        text = text.replace("@" + token + "@", str(selected[field]))
    for token, value in (("SYMBOL_CALLOC", b"_calloc\0"), ("SYMBOL_FREE", b"_free\0"),
                         ("SECTION_TEXT", b"__text\0\0"), ("SEGMENT_TEXT", b"__TEXT\0\0")):
        text = text.replace("@" + token + "@", str(int.from_bytes(value, "little")))
    return text
