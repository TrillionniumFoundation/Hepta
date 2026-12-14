"""Authoring helpers for explicit owned-buffer object/executable output.

Only object output carries the two closed allocator imports. Independent Linux
x86-64 executable buffers use anonymous mmap/munmap syscalls. Flat output and
executable chains remain refused before the first output write. These
are restricted HIA authoring functions, consumed by native successors after
B0; neither a Python object writer nor a loader rewrite creates their output.
The default borrowed entry remains the same six pointer/length arguments.
"""
from __future__ import annotations


SOURCE = r'''
def owned_read_outputs(s:readbuf, w:mutbuf) -> u64:
    put(w, 288, 0)
    put(w, RESULT_OUTPUTS, 2048)
    put(w, RESULT_OUTPUTS + 8, 0)
    if get(w, 8) == 95 and instruction_ahead(s, w) == 2:
        next_token(s, w)
        return 0
    count = 0
    v = 0
    t = 0
    while get(w, 8) != 61 and get(w, 40) == 0:
        if count >= MAX_RESULTS:
            return fail(w, 66)
        v = expect(s, w, 256)
        put(w, RESULT_NAMES + count * 16, get(w, 456))
        put(w, RESULT_NAMES + count * 16 + 8, get(w, 464))
        expect(s, w, 58)
        t = read_type(s, w)
        put(w, RESULT_OUTPUTS + count * 16, v)
        put(w, RESULT_OUTPUTS + 8 + count * 16, t)
        count = count + 1
        if get(w, 8) != 61:
            expect(s, w, 44)
            if get(w, 8) == 61:
                return fail(w, 66)
    put(w, 288, count)
    if count == 0:
        return fail(w, 66)
    return 0

def owned_define_outputs(w:mutbuf) -> u64:
    i = 0
    v = 0
    t = 0
    if get(w, 40) != 0:
        return 0
    while i < get(w, 288):
        v = get(w, RESULT_OUTPUTS + i * 16)
        t = get(w, RESULT_OUTPUTS + 8 + i * 16)
        define(w, v, t)
        if get(w, 40) != 0:
            return 0
        if t == 8 or t == 9:
            owner_produce(w, v)
        i = i + 1
    return 0

def owned_branch(o:mutbuf, w:mutbuf, condition:u64) -> u64:
    if condition == 0:
        emit(o, w, 233)
    else:
        emit(o, w, 15)
        emit(o, w, condition)
    at = get(w, 56)
    emit4(o, w, 0)
    return at

def owned_patch(o:mutbuf, w:mutbuf, at:u64) -> u64:
    if get(w, 48) == 2:
        write4(o, at, get(w, 56) - at - 4)
    return 0

def owned_immediate(o:mutbuf, w:mutbuf, value:u64, out:u64, word:u64) -> u64:
    emit_bytes(o, w, 47176, 2)
    emit8(o, w, value)
    store_var(o, w, out, word)
    return 0

def owned_import(o:mutbuf, w:mutbuf, symbol:u64) -> u64:
    if get(w, 232) != 1 or symbol > 1:
        return fail(w, 64)
    put(w, 344, get(w, 344) + 1)
    emit(o, w, 232)
    relocation(o, w, 3, symbol)
    return 0

def owned_allocate_libc(o:mutbuf, w:mutbuf, size:u64, out:u64, ok:u64, trapping:u64) -> u64:
    load_var(o, w, 6, size, 0)
    emit_bytes(o, w, 16155976, 3)
    empty = owned_branch(o, w, 132)
    oversize = owned_branch(o, w, 136)
    # The historic helper name is retained for the object-profile coverage;
    # output mode alone chooses the emitted allocator, never a host fallback.
    if get(w, 232) == 2:
        # mmap(NULL,size,RW,PRIVATE|ANONYMOUS,-1,0), then unsigned errno range.
        # HIA values reside in frame slots, not syscall-clobbered RCX/R11.
        emit_bytes(o, w, 4683743612527902513, 8)
        emit_bytes(o, w, 13891151839996420794, 8)
        emit_bytes(o, w, 13315227950015053823, 8)
        emit_bytes(o, w, 4415784996619419657, 8)
        emit4(o, w, 4294963201)
        failed = owned_branch(o, w, 131)
    else:
        emit_bytes(o, w, 48968, 2)
        emit8(o, w, 1)
        owned_import(o, w, 0)
        emit_bytes(o, w, 12617032, 3)
        failed = owned_branch(o, w, 132)
    store_var(o, w, out, 0)
    load_var(o, w, 0, size, 0)
    store_var(o, w, out, 1)
    if trapping == 0:
        owned_immediate(o, w, 1, ok, 0)
    done = owned_branch(o, w, 0)
    owned_patch(o, w, empty)
    owned_immediate(o, w, 0, out, 0)
    owned_immediate(o, w, 0, out, 1)
    if trapping == 0:
        owned_immediate(o, w, 1, ok, 0)
    empty_done = owned_branch(o, w, 0)
    owned_patch(o, w, oversize)
    owned_patch(o, w, failed)
    if trapping == 1:
        emit_bytes(o, w, 2831, 2)
    else:
        owned_immediate(o, w, 0, out, 0)
        owned_immediate(o, w, 0, out, 1)
        owned_immediate(o, w, 0, ok, 0)
    owned_patch(o, w, done)
    owned_patch(o, w, empty_done)
    return 0

def owned_drop_libc(o:mutbuf, w:mutbuf, source:u64) -> u64:
    load_var(o, w, 7, source, 0)
    if get(w, 232) == 2:
        # munmap uses the exact original base/length; the kernel rounds pages.
        # Length distinguishes an empty owner without assuming a nonzero base.
        load_var(o, w, 6, source, 1)
        emit_bytes(o, w, 16155976, 3)
        empty = owned_branch(o, w, 132)
        # xor eax,eax; mov al,11; syscall; test eax,eax; jz +2; ud2.
        # munmap returns zero or a negative errno; the fixed jump skips UD2.
        emit_bytes(o, w, 13872499789363462193, 8)
        emit4(o, w, 185533044)
    else:
        emit_bytes(o, w, 16745800, 3)
        empty = owned_branch(o, w, 132)
        owned_import(o, w, 1)
    owned_patch(o, w, empty)
    return 0

def owned_move_buffer(o:mutbuf, w:mutbuf, source:u64, out:u64) -> u64:
    load_var(o, w, 0, source, 0)
    store_var(o, w, out, 0)
    load_var(o, w, 0, source, 1)
    store_var(o, w, out, 1)
    return 0

def owned_instruction(o:mutbuf, w:mutbuf, op:u64, n:u64, a:u64, at:u64) -> u64:
    mode = get(w, 232)
    if (mode != 1 and mode != 2) or (mode != 1 and op >= @chain.empty@):
        return fail(w, 64)
    if op >= @chain.empty@:
        return chain_instruction(o, w, op, n, a, at)
    count = get(w, 288)
    out = get(w, RESULT_OUTPUTS)
    t = get(w, RESULT_OUTPUTS + 8)
    if n != 1:
        return fail(w, 63)
    if op == @owner.move@ or op == @owner.drop@:
        if at != 8 and at != 9:
            return fail(w, 63)
        owner_free(w, a)
        if get(w, 40) != 0:
            return 0
        if op == @owner.move@:
            if count != 1 or t != at:
                return fail(w, 63)
            owned_move_buffer(o, w, a, out)
        else:
            if count != 0:
                return fail(w, 63)
            require_effects(w, 1)
            if at == 9:
                chain_drop_call(o, w, a)
            else:
                owned_drop_libc(o, w, a)
        owner_consume(w, a)
        return 0
    if at != 2 or t != 8:
        return fail(w, 63)
    require_effects(w, 1)
    trapping = 0
    ok = get(w, RESULT_OUTPUTS + 16)
    if op == @buffer.new@:
        if count != 1:
            return fail(w, 63)
        trapping = 1
    else:
        if op != @buffer.try_new@ or count != 2 or get(w, RESULT_OUTPUTS + 24) != 5:
            return fail(w, 63)
    owned_allocate_libc(o, w, a, out, ok, trapping)
    return 0

def owned_elf_relocations(o:mutbuf, w:mutbuf) -> u64:
    i = 0
    symbol_base = 3
    if get(w, 640) == 1:
        symbol_base = get(w, 648) + 2
    if get(w, 48) == 1:
        while i < get(w, 344):
            emit8(o, w, 0)
            emit8(o, w, 0)
            emit8(o, w, 0)
            i = i + 1
    else:
        while i < get(w, 224):
            if get(w, FIXBASE + i * 24 + 8) == 3:
                emit8(o, w, get(w, FIXBASE + i * 24) - 64)
                emit8(o, w, ((get(w, FIXBASE + i * 24 + 16) + symbol_base) << 32) | 4)
                emit8(o, w, 18446744073709551612)
            i = i + 1
    return 0

def owned_elf_finish(o:mutbuf, w:mutbuf) -> u64:
    text = get(w, 56) - 64
    align8(o, w)
    symbols = get(w, 56)
    emit8(o, w, 0)
    emit8(o, w, 0)
    emit8(o, w, 0)
    emit8(o, w, 281487861612544)
    emit8(o, w, 0)
    emit8(o, w, 0)
    emit8(o, w, 281552286121985)
    emit8(o, w, 0)
    emit8(o, w, get(w, 240) - 64)
    emit8(o, w, 77309411332)
    emit8(o, w, 0)
    emit8(o, w, 0)
    emit8(o, w, 77309411339)
    emit8(o, w, 0)
    emit8(o, w, 0)
    strings = get(w, 56)
    OWNED_SYMBOL_STRINGS
    names = get(w, 56)
    OWNED_SECTION_STRINGS
    align8(o, w)
    relocs = get(w, 56)
    owned_elf_relocations(o, w)
    headers = get(w, 56)
    if get(w, 48) == 2:
        put(o, 40, headers)
        write4(o, 60, 262151)
    elf_section(o, w, 0, 0, 0, 0, 0, 0, 0)
    elf_section(o, w, 4294967297, 6, 64, text, 0, 16, 0)
    elf_section(o, w, 8589934599, 0, symbols, 120, 8589934595, 8, 24)
    elf_section(o, w, 12884901903, 0, strings, 16, 0, 1, 0)
    elf_section(o, w, 12884901911, 0, names, 60, 0, 1, 0)
    elf_section(o, w, 4294967329, 0, names + 60, 0, 0, 1, 0)
    elf_section(o, w, 17179869233, 0, relocs, get(w, 344) * 24, 4294967298, 8, 24)
    return 0
'''

for _token, _data in {
    "OWNED_SYMBOL_STRINGS": b"\0f0\0calloc\0free\0",
    "OWNED_SECTION_STRINGS": b"\0.text\0.symtab\0.strtab\0.shstrtab\0.note.GNU-stack\0.rela.text\0",
}.items():
    _lines = []
    for _index in range(0, len(_data), 8):
        _chunk = _data[_index:_index + 8]
        _lines.append(f"emit_bytes(o, w, {int.from_bytes(_chunk, 'little')}, {len(_chunk)})")
    SOURCE = SOURCE.replace(_token, "\n    ".join(_lines))


_OBJECT_ONLY_V95_FUNCTIONS = (('owned_allocate_libc', '751f16eca9d7761be69bcbd8648bd90ccf8d9016c3f8cbb09d4a9c901636200d', 'def owned_allocate_libc(o:mutbuf, w:mutbuf, size:u64, out:u64, ok:u64, trapping:u64) -> u64:\n    load_var(o, w, 6, size, 0)\n    emit_bytes(o, w, 16155976, 3)\n    empty = owned_branch(o, w, 132)\n    oversize = owned_branch(o, w, 136)\n    emit_bytes(o, w, 48968, 2)\n    emit8(o, w, 1)\n    owned_import(o, w, 0)\n    emit_bytes(o, w, 12617032, 3)\n    failed = owned_branch(o, w, 132)\n    store_var(o, w, out, 0)\n    load_var(o, w, 0, size, 0)\n    store_var(o, w, out, 1)\n    if trapping == 0:\n        owned_immediate(o, w, 1, ok, 0)\n    done = owned_branch(o, w, 0)\n    owned_patch(o, w, empty)\n    owned_immediate(o, w, 0, out, 0)\n    owned_immediate(o, w, 0, out, 1)\n    if trapping == 0:\n        owned_immediate(o, w, 1, ok, 0)\n    empty_done = owned_branch(o, w, 0)\n    owned_patch(o, w, oversize)\n    owned_patch(o, w, failed)\n    if trapping == 1:\n        emit_bytes(o, w, 2831, 2)\n    else:\n        owned_immediate(o, w, 0, out, 0)\n        owned_immediate(o, w, 0, out, 1)\n        owned_immediate(o, w, 0, ok, 0)\n    owned_patch(o, w, done)\n    owned_patch(o, w, empty_done)\n    return 0\n\n'), ('owned_drop_libc', '83ed0c8749d943b38156b4be7de8d71e9d0f125c5f80324e22cec49e84854c5b', 'def owned_drop_libc(o:mutbuf, w:mutbuf, source:u64) -> u64:\n    load_var(o, w, 7, source, 0)\n    emit_bytes(o, w, 16745800, 3)\n    empty = owned_branch(o, w, 132)\n    owned_import(o, w, 1)\n    owned_patch(o, w, empty)\n    return 0\n\n'), ('owned_instruction', 'f60e5bd089773fc5d8c054c50d78c4899901c42b6ed5f5563d3c9239ef4cd19c', 'def owned_instruction(o:mutbuf, w:mutbuf, op:u64, n:u64, a:u64, at:u64) -> u64:\n    if get(w, 232) != 1:\n        return fail(w, 64)\n    if op >= @chain.empty@:\n        return chain_instruction(o, w, op, n, a, at)\n    count = get(w, 288)\n    out = get(w, RESULT_OUTPUTS)\n    t = get(w, RESULT_OUTPUTS + 8)\n    if n != 1:\n        return fail(w, 63)\n    if op == @owner.move@ or op == @owner.drop@:\n        if at != 8 and at != 9:\n            return fail(w, 63)\n        owner_free(w, a)\n        if get(w, 40) != 0:\n            return 0\n        if op == @owner.move@:\n            if count != 1 or t != at:\n                return fail(w, 63)\n            owned_move_buffer(o, w, a, out)\n        else:\n            if count != 0:\n                return fail(w, 63)\n            require_effects(w, 1)\n            if at == 9:\n                chain_drop_call(o, w, a)\n            else:\n                owned_drop_libc(o, w, a)\n        owner_consume(w, a)\n        return 0\n    if at != 2 or t != 8:\n        return fail(w, 63)\n    require_effects(w, 1)\n    trapping = 0\n    ok = get(w, RESULT_OUTPUTS + 16)\n    if op == @buffer.new@:\n        if count != 1:\n            return fail(w, 63)\n        trapping = 1\n    else:\n        if op != @buffer.try_new@ or count != 2 or get(w, RESULT_OUTPUTS + 24) != 5:\n            return fail(w, 63)\n    owned_allocate_libc(o, w, a, out, ok, trapping)\n    return 0\n\n'))
_OBJECT_ONLY_V95_SOURCE_SHA256 = '278c00fe05a83c3d87172bd1b025db90704f6c088a6d7dd9c5fb8a66f4b5a8f6'

def object_only_source_v95():
    """Keep the explicit A64 v95 author profile byte-identical; no current fallback."""
    from hashlib import sha256
    import re
    result = SOURCE
    for name, expected, retained in _OBJECT_ONLY_V95_FUNCTIONS:
        pattern = r"(?ms)^def " + re.escape(name) + r"\([^\n]*\n.*?(?=^def |\Z)"
        matches = list(re.finditer(pattern, result))
        if len(matches) != 1 or sha256(matches[0].group().encode()).hexdigest() != expected:
            raise ValueError("current owned author boundary differs: " + name)
        match = matches[0]
        result = result[:match.start()] + retained + result[match.end():]
    if sha256(result.encode()).hexdigest() != _OBJECT_ONLY_V95_SOURCE_SHA256:
        raise ValueError("complete retained object author differs")
    return result
