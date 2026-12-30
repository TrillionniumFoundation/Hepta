# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Author a private-function ET_REL writer for the fixed HIA region assembler ABI."""
import sys

PROGRAM = r'''
def make(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    if length(o) != 4194304 or length(w) < 8192 or length(w) > 1048576:
        return INVALID
    end = load_word(w,96)
    if end < 8208 or end > length(w) or (end & 3) != 0:
        return INVALID
    if load_word(w,0) != 0x10102464c457f or load_word(w,24) != 0x4000f0:
        return INVALID
    if load_word(w,104) != end or load_word(w,128) != length(w):
        return INVALID
    text_end = end-8192+64
    syms = (text_end+7) & 18446744073709551608
    locals_count = 1
    p = 8192
    while p+8 <= end:
        v = load_word(w,p)
        if v == 0x910003fda9bf7bfd:
            if locals_count > 192:
                return INVALID
            store_word(o,syms+24*locals_count+8,p-8192)
            locals_count = locals_count+1
        if (p & 7) == 0:
            store_word(o,p-8192+64,v)
        p = p + 4
    if (end & 7) != 0:
        while p < end:
            store(o,p-8192+64,byte(w,p))
            p = p+1
    if locals_count < 2 or load_word(o,syms+32) != 0:
        return INVALID
    size = locals_count*24
    strings = syms+size
    cursor = strings+1
    p = 0
    index = 1
    while p+8 <= length(s):
        if (load_word(s,p) & 4294967295) == 0x206e660a:
            if index >= locals_count:
                return INVALID
            entry = syms+24*index
            store_word(o,entry,(cursor-strings) | (2 << 32) | (1 << 48))
            bound = end-8192
            if index+1 < locals_count:
                bound = load_word(o,entry+32)
            store_word(o,entry+16,bound-load_word(o,entry+8))
            first = p+4
            p = first
            while p < length(s) and byte(s,p) != 40:
                if p-first >= 64 or byte(s,p) <= 32:
                    return INVALID
                store(o,cursor,byte(s,p))
                cursor = cursor+1
                p = p+1
            if p == first or p == length(s):
                return INVALID
            cursor = cursor+1
            index = index+1
        p = p+1
    if index != locals_count:
        return INVALID
    section_names(o, cursor)
    table = (cursor + 33 + 7) & 18446744073709551608
    store_word(o, 0, 0x10102464c457f)
    store_word(o, 16, 0x100b70001)
    store_word(o, 40, table)
    store_word(o, 48, 64 << 32)
    store_word(o, 56, 0x0004000500400000)
    section(o, table+64, 1, 1, 6, 64, text_end-64, 4)
    section(o, table+128, 7, 2, 0, syms, size, 8)
    store_word(o, table+168, 3 | (locals_count << 32))
    store_word(o, table+184, 24)
    section(o, table+192, 15, 3, 0, strings, cursor-strings, 1)
    section(o, table+256, 23, 3, 0, cursor, 33, 1)
    return table+320

def section(o:mutbuf, p:u64, name:u64, typ:u64, flags:u64, off:u64, size:u64, align:u64) -> u64:
    store_word(o, p, name | (typ << 32))
    store_word(o, p+8, flags)
    store_word(o, p+24, off)
    store_word(o, p+32, size)
    store_word(o, p+48, align)
    return 1
'''

def source(root):
    sys.path.insert(0,str(root/"experiments/hia_a64_self"))
    from author import source as render
    names = b"\0.text\0.symtab\0.strtab\0.shstrtab\0"
    if len(names) != 33:
        raise ValueError("section names")
    code = PROGRAM + "\ndef section_names(o:mutbuf,p:u64) -> u64:\n"
    for i in range(0,len(names),8):
        code += f"    store_word(o,p+{i},{int.from_bytes(names[i:i+8],'little')})\n"
    code += "    return 0\n"
    return render(text=code,module="selfhost_exec")
