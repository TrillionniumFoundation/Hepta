"""Author a bounded ELF packet reader, native index arena and full writer.

Python object boxing and the generic eighteen continuation operations remain
hosted. This separate family validates and emits one complete admitted ELF.
"""
from __future__ import annotations

import argparse
import ast
from pathlib import Path

from hepta.hia_agent_assembly import render_assembly
from tools.generate_hia_selfhost import Builder, compact_authoring_cfg, total_scalar_functions

ROOT = Path(__file__).resolve().parents[1]
TARGET = ROOT / 'examples/hia_bootstrap/object_arena.hepta'
MAGIC = int.from_bytes(b'HIAELF01', 'little')
SHSTR = b'\0.text\0.rela.text\0.symtab\0.strtab\0.shstrtab\0.note.GNU-stack\0'

SOURCE = r'''
def emit_elf(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    error = check_frame(s)
    if error != 0:
        return error
    needed = 256 + 32 * load_word(s, 24) + 8 * load_word(s, 32) + 8 * load_word(s, 40)
    if length(w) < needed:
        return 4294967293
    fill_range(w, 0, needed, 0)
    initialize_indexes(s, w)
    error = check_definitions(s, w)
    if error != 0:
        return error
    error = check_spans(s, w)
    if error != 0:
        return error
    error = check_relocations(s, w)
    if error != 0:
        return error
    error = finish_names(s, w)
    if error != 0:
        return error
    total = plan_layout(s, w)
    if total > 67108864:
        return 4294967049
    if length(o) < total:
        return 4294967293
    # Sorting may change the private arena on refusal. Output starts only
    # after every record, the complete layout and capacity have passed.
    fill_range(o, 0, total, 0)
    emit_header(o, w)
    copy_bytes(s, code_base(s), o, 64, load_word(s, 16))
    emit_symbols(s, o, w)
    emit_relocations(s, o, w)
    emit_strings(s, o, w)
    section = 1
    while section < 7:
        emit_section(s, o, w, section)
        section = section + 1
    return total

def check_frame(s:readbuf) -> u64:
    if length(s) < 80 or length(s) > 201326592:
        return 4294967295
    if load_word(s, 0) != FRAME_MAGIC or load_word(s, 8) != length(s):
        return 4294967295
    if load_word(s, 64) != 0 or load_word(s, 72) != 0:
        return 4294967295
    alignment = load_word(s, 56)
    if alignment != 16 and alignment != 32 and alignment != 64:
        return 4294967041
    code = load_word(s, 16)
    names = load_word(s, 24)
    definitions = load_word(s, 32)
    relocs = load_word(s, 40)
    pool = load_word(s, 48)
    if code == 0 or code > 67108864:
        return 4294967042
    if definitions == 0 or definitions >= 65536 or relocs > code or relocs * 5 > code:
        return 4294967043
    if names == 0 or names >= 65536 or pool > names * 192:
        return 4294967295
    if code_base(s) + code != length(s):
        return 4294967295
    index = 0
    cursor = 0
    while index < names:
        at = 80 + index * 16
        size = load_word(s, at + 8)
        if load_word(s, at) != cursor or size > 192 or cursor + size > pool:
            return 4294967295
        cursor = cursor + size
        index = index + 1
    if cursor != pool:
        return 4294967295
    return 0

def defs_base(s:readbuf) -> u64:
    return 80 + load_word(s, 24) * 16

def rels_base(s:readbuf) -> u64:
    return defs_base(s) + load_word(s, 32) * 40

def pool_base(s:readbuf) -> u64:
    return rels_base(s) + load_word(s, 40) * 40

def code_base(s:readbuf) -> u64:
    return pool_base(s) + load_word(s, 48)

def array_base(s:readbuf, kind:u64) -> u64:
    if kind == 0:
        return 256
    if kind == 1:
        return 256 + load_word(s, 24) * 32
    return 256 + load_word(s, 24) * 32 + load_word(s, 32) * 8

def map_at(s:readbuf, map:u64, index:u64) -> u64:
    return 256 + (load_word(s, 24) * map + index) * 8

def initialize_indexes(s:readbuf, w:mutbuf) -> u64:
    kind = 0
    while kind < 3:
        count = load_word(s, 24 + kind * 8)
        index = 0
        base = array_base(s, kind)
        while index < count:
            store_word(w, base + index * 8, index)
            index = index + 1
        kind = kind + 1
    return 0

def valid_name(s:readbuf, name:u64) -> bool:
    if name >= load_word(s, 24):
        return False
    size = load_word(s, 88 + name * 16)
    if size == 0:
        return False
    start = pool_base(s) + load_word(s, 80 + name * 16)
    index = 0
    while index < size:
        value = byte(s, start + index)
        letter = (value >= 65 and value <= 90) or (value >= 97 and value <= 122) or value == 95
        digit = value >= 48 and value <= 57
        if letter == False and (index == 0 or digit == False):
            return False
        index = index + 1
    return True

def check_definitions(s:readbuf, w:mutbuf) -> u64:
    index = 0
    while index < load_word(s, 32):
        at = defs_base(s) + index * 40
        if load_word(s, at + 32) != 0:
            return 4294967044
        name = load_word(s, at)
        if valid_name(s, name) == False:
            return 4294967045
        offset = load_word(s, at + 8)
        size = load_word(s, at + 16)
        code = load_word(s, 16)
        if load_word(s, at + 24) > 1 or offset >= code or size == 0 or size > code - offset:
            return 4294967046
        if load_word(w, map_at(s, 1, name)) != 0:
            return 4294967046
        store_word(w, map_at(s, 1, name), index + 1)
        store_word(w, map_at(s, 2, name), 1)
        index = index + 1
    return 0

def check_spans(s:readbuf, w:mutbuf) -> u64:
    sort_indexes(s, w, 1, load_word(s, 32))
    index = 0
    previous_end = 0
    while index < load_word(s, 32):
        row = load_word(w, array_base(s, 1) + index * 8)
        at = defs_base(s) + row * 40
        begin = load_word(s, at + 8)
        if index != 0 and begin < previous_end:
            return 4294967047
        previous_end = begin + load_word(s, at + 16)
        index = index + 1
    return 0

def check_relocations(s:readbuf, w:mutbuf) -> u64:
    index = 0
    while index < load_word(s, 40):
        at = rels_base(s) + index * 40
        offset = load_word(s, at)
        if load_word(s, at + 32) != 0 or offset < 1 or offset > load_word(s, 16) - 4:
            return 4294967048
        if load_word(s, at + 16) != 4 or load_word(s, at + 24) != 18446744073709551612:
            return 4294967048
        name = load_word(s, at + 8)
        if valid_name(s, name) == False:
            return 4294967045
        code = code_base(s) + offset
        if byte(s, code - 1) != 232 or byte(s, code) != 0 or byte(s, code + 1) != 0 or byte(s, code + 2) != 0 or byte(s, code + 3) != 0:
            return 4294967050
        store_word(w, map_at(s, 2, name), 1)
        index = index + 1
    sort_indexes(s, w, 2, load_word(s, 40))
    index = 0
    previous = 0
    while index < load_word(s, 40):
        row = load_word(w, array_base(s, 2) + index * 8)
        offset = load_word(s, rels_base(s) + row * 40)
        if index != 0 and offset - previous < 5:
            return 4294967051
        previous = offset
        index = index + 1
    return 0

def compare_names(s:readbuf, left:u64, right:u64) -> u64:
    a = pool_base(s) + load_word(s, 80 + left * 16)
    b = pool_base(s) + load_word(s, 80 + right * 16)
    alen = load_word(s, 88 + left * 16)
    blen = load_word(s, 88 + right * 16)
    index = 0
    while index < alen and index < blen:
        x = byte(s, a + index)
        y = byte(s, b + index)
        if x < y:
            return 1
        if x > y:
            return 2
        index = index + 1
    if alen < blen:
        return 1
    if alen > blen:
        return 2
    return 0

def greater(s:readbuf, left:u64, right:u64, kind:u64) -> bool:
    if kind == 0:
        return compare_names(s, left, right) == 2
    base = rels_base(s)
    delta = 0
    if kind == 1:
        base = defs_base(s)
        delta = 8
    a = load_word(s, base + left * 40 + delta)
    b = load_word(s, base + right * 40 + delta)
    return a > b or (a == b and left > right)

def swap_index(w:mutbuf, base:u64, left:u64, right:u64) -> u64:
    a = load_word(w, base + left * 8)
    b = load_word(w, base + right * 8)
    store_word(w, base + left * 8, b)
    store_word(w, base + right * 8, a)
    return 0

def sift(s:readbuf, w:mutbuf, kind:u64, root:u64, limit:u64) -> u64:
    base = array_base(s, kind)
    child = root * 2 + 1
    while child < limit:
        if child + 1 < limit:
            a = load_word(w, base + child * 8)
            b = load_word(w, base + (child + 1) * 8)
            if greater(s, b, a, kind):
                child = child + 1
        a = load_word(w, base + root * 8)
        b = load_word(w, base + child * 8)
        if greater(s, b, a, kind) == False:
            return 0
        swap_index(w, base, root, child)
        root = child
        child = root * 2 + 1
    return 0

def sort_indexes(s:readbuf, w:mutbuf, kind:u64, count:u64) -> u64:
    start = count >> 1
    while start > 0:
        start = start - 1
        sift(s, w, kind, start, count)
    end = count
    while end > 1:
        end = end - 1
        swap_index(w, array_base(s, kind), 0, end)
        sift(s, w, kind, 0, end)
    return 0

def finish_names(s:readbuf, w:mutbuf) -> u64:
    names = load_word(s, 24)
    if names + 2 > 65536:
        return 4294967052
    sort_indexes(s, w, 0, names)
    index = 0
    cursor = 1
    previous = 0
    while index < names:
        name = load_word(w, 256 + index * 8)
        if load_word(w, map_at(s, 2, name)) != 1:
            return 4294967295
        if index != 0 and compare_names(s, previous, name) == 0:
            return 4294967295
        store_word(w, map_at(s, 3, name), cursor)
        cursor = cursor + load_word(s, 88 + name * 16) + 1
        previous = name
        index = index + 1
    assign_symbols(s, w)
    return 0

def assign_symbols(s:readbuf, w:mutbuf) -> u64:
    group = 0
    symbol = 2
    local = 0
    while group < 3:
        index = 0
        while index < load_word(s, 24):
            name = load_word(w, 256 + index * 8)
            definition = load_word(w, map_at(s, 1, name))
            kind = 2
            if definition != 0:
                kind = load_word(s, defs_base(s) + (definition - 1) * 40 + 24)
            if kind == group:
                store_word(w, map_at(s, 2, name), symbol)
                symbol = symbol + 1
                if kind == 0:
                    local = local + 1
            index = index + 1
        group = group + 1
    store_word(w, 0, local)
    return 0

def plan_layout(s:readbuf, w:mutbuf) -> u64:
    rela = (64 + load_word(s, 16) + 7) & 18446744073709551608
    symtab = rela + 24 * load_word(s, 40)
    strtab = symtab + 24 * (load_word(s, 24) + 2)
    strings = 1 + load_word(s, 48) + load_word(s, 24)
    shstr = strtab + strings
    stack = shstr + 60
    shoff = (stack + 7) & 18446744073709551608
    total = shoff + 448
    store_word(w, 8, rela)
    store_word(w, 16, symtab)
    store_word(w, 24, strtab)
    store_word(w, 32, shstr)
    store_word(w, 40, stack)
    store_word(w, 48, shoff)
    store_word(w, 56, total)
    store_word(w, 64, strings)
    return total

def put_le(o:mutbuf, at:u64, value:u64, width:u64) -> u64:
    index = 0
    while index < width:
        store(o, at + index, value & 255)
        value = value >> 8
        index = index + 1
    return 0

def copy_bytes(s:readbuf, begin:u64, o:mutbuf, out:u64, size:u64) -> u64:
    index = 0
    while index + 8 <= size:
        store_word(o, out + index, load_word(s, begin + index))
        index = index + 8
    while index < size:
        store(o, out + index, byte(s, begin + index))
        index = index + 1
    return 0

def emit_header(o:mutbuf, w:mutbuf) -> u64:
    store(o, 0, 127)
    store(o, 1, 69)
    store(o, 2, 76)
    store(o, 3, 70)
    store(o, 4, 2)
    store(o, 5, 1)
    store(o, 6, 1)
    put_le(o, 16, 1, 2)
    put_le(o, 18, 62, 2)
    put_le(o, 20, 1, 4)
    store_word(o, 40, load_word(w, 48))
    put_le(o, 52, 64, 2)
    put_le(o, 58, 64, 2)
    put_le(o, 60, 7, 2)
    put_le(o, 62, 5, 2)
    return 0

def symbol(o:mutbuf, at:u64, name:u64, info:u64, visibility:u64, section:u64, value:u64, size:u64) -> u64:
    put_le(o, at, name, 4)
    store(o, at + 4, info)
    store(o, at + 5, visibility)
    put_le(o, at + 6, section, 2)
    store_word(o, at + 8, value)
    store_word(o, at + 16, size)
    return 0

def emit_symbols(s:readbuf, o:mutbuf, w:mutbuf) -> u64:
    base = load_word(w, 16)
    symbol(o, base + 24, 0, 3, 0, 1, 0, 0)
    name = 0
    while name < load_word(s, 24):
        definition = load_word(w, map_at(s, 1, name))
        index = load_word(w, map_at(s, 2, name))
        offset = load_word(w, map_at(s, 3, name))
        if definition == 0:
            symbol(o, base + index * 24, offset, 16, 0, 0, 0, 0)
        else:
            at = defs_base(s) + (definition - 1) * 40
            public = load_word(s, at + 24)
            info = 2
            visibility = 2
            if public == 1:
                info = 18
                visibility = 0
            symbol(o, base + index * 24, offset, info, visibility, 1,
                load_word(s, at + 8), load_word(s, at + 16))
        name = name + 1
    return 0

def emit_relocations(s:readbuf, o:mutbuf, w:mutbuf) -> u64:
    index = 0
    while index < load_word(s, 40):
        row = load_word(w, array_base(s, 2) + index * 8)
        at = rels_base(s) + row * 40
        name = load_word(s, at + 8)
        symbol = load_word(w, map_at(s, 2, name))
        out = load_word(w, 8) + index * 24
        store_word(o, out, load_word(s, at))
        store_word(o, out + 8, (symbol << 32) | 4)
        store_word(o, out + 16, 18446744073709551612)
        index = index + 1
    return 0

def emit_strings(s:readbuf, o:mutbuf, w:mutbuf) -> u64:
    name = 0
    while name < load_word(s, 24):
        begin = pool_base(s) + load_word(s, 80 + name * 16)
        out = load_word(w, 24) + load_word(w, map_at(s, 3, name))
        copy_bytes(s, begin, o, out, load_word(s, 88 + name * 16))
        name = name + 1
    emit_section_names(o, load_word(w, 32))
    return 0

def emit_section_names(o:mutbuf, at:u64) -> u64:
    SHSTR_WRITES
    return 0

def emit_section(s:readbuf, o:mutbuf, w:mutbuf, kind:u64) -> u64:
    name = 44
    typ = 1
    flags = 0
    offset = load_word(w, 40)
    size = 0
    link = 0
    info = 0
    alignment = 1
    entry_size = 0
    if kind == 1:
        name = 1
        flags = 6
        offset = 64
        size = load_word(s, 16)
        alignment = load_word(s, 56)
    if kind == 2:
        name = 7
        typ = 4
        offset = load_word(w, 8)
        size = load_word(s, 40) * 24
        link = 3
        info = 1
        alignment = 8
        entry_size = 24
    if kind == 3:
        name = 18
        typ = 2
        offset = load_word(w, 16)
        size = (load_word(s, 24) + 2) * 24
        link = 4
        info = load_word(w, 0) + 2
        alignment = 8
        entry_size = 24
    if kind == 4:
        name = 26
        typ = 3
        offset = load_word(w, 24)
        size = load_word(w, 64)
    if kind == 5:
        name = 34
        typ = 3
        offset = load_word(w, 32)
        size = 60
    at = load_word(w, 48) + kind * 64
    put_le(o, at, name, 4)
    put_le(o, at + 4, typ, 4)
    store_word(o, at + 8, flags)
    store_word(o, at + 24, offset)
    store_word(o, at + 32, size)
    put_le(o, at + 40, link, 4)
    put_le(o, at + 44, info, 4)
    store_word(o, at + 48, alignment)
    store_word(o, at + 56, entry_size)
    return 0
'''


def source_program():
    assert len(SHSTR) == 60
    writes = []
    for at in range(0, len(SHSTR), 8):
        part = SHSTR[at:at + 8]
        writes.append('put_le(o, at + %d, %d, %d)' %
                      (at, int.from_bytes(part, 'little'), len(part)))
    return SOURCE.replace('FRAME_MAGIC', str(MAGIC)).replace('SHSTR_WRITES', '\n    '.join(writes))


def document():
    nodes = ast.parse(source_program()).body
    names = {node.name: 'f' + str(index) for index, node in enumerate(nodes)}
    signatures = {node.name: ([arg.annotation.id for arg in node.args.args], node.returns.id)
                  for node in nodes}
    total = total_scalar_functions(nodes)
    functions = []
    for node in nodes:
        builder = Builder(node, names, signatures, total)
        builder.statements(node.body)
        functions.append({'name': names[node.name],
            'params': [builder.param(value) for value in builder.params],
            'returns': [builder.returns], 'effects': ['read', 'write', 'trap'],
            'entry': 'b0', 'blocks': builder.blocks})
    return compact_authoring_cfg({'schema': 'hepta.hia.program.v9',
        'module': 'object_arena', 'functions': functions})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    arguments = parser.parse_args()
    raw = render_assembly(document()).encode()
    if arguments.check:
        if TARGET.read_bytes() != raw:
            raise SystemExit('committed native ELF arena source differs')
    else:
        TARGET.write_bytes(raw)
    print(TARGET.name, len(raw))


if __name__ == '__main__':
    main()
