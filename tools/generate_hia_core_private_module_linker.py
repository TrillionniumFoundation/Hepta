"""Author a typed current-Core private-ABI ELF linker in HIA.

HIACPL01 accepts only canonical HCP1 objects. The actual HIA resolves imports
by full logical signature and applies each E8 rel32 addend exactly once.
The entry starts at the existing RDX budget guard. An appended descriptor
describes RDI slots, RSI result and RDX packed value. Linux process entry
traps; an owned adapter must initialize the budget once and retain all input,
workspace and result allocations. This source author executes no native code.
"""
from __future__ import annotations
import ast
from hashlib import sha256
import json
from pathlib import Path
import re
from tools import generate_hia_elf_linker as base
from tools import generate_hia_selfhost as compiler

PROFILE = 'hia.core-private-linker.v1-linux-x86_64'
MAGIC = int.from_bytes(b'HIACPL01', 'little')
ABI_MAGIC = int.from_bytes(b'HIACPAB1', 'little')
ELF_FLAGS = int.from_bytes(b'HCP1', 'little')
PREFIX = b'.hia_core_slots_budget_v1.'
SECTION_NAMES = b'\0.text\0.symtab\0.strtab\0.shstrtab\0.note.GNU-stack\0.rela.text\0'
DESCRIPTOR_BYTES = 256
INITIAL_BUDGET = compiler.CALL_BUDGET
SOURCE_PATH = Path(__file__).resolve().parents[1] / 'examples/hia_bootstrap/core_private_module_linker.hepta'


def _once(text, before, after):
    if text.count(before) != 1:
        raise ValueError('current ELF linker boundary changed: ' + before[:96])
    return text.replace(before, after, 1)


PATCHES = (
    ('''    if uint(s, 0, 8) != MAGIC or uint(s, 24, 8) != 0:''',
     '''    if uint(s, 0, 8) != MAGIC or uint(s, 24, 8) != 1:'''),
    ('''    if count == 0 or count > 64 or name == 0 or name > 4096 or name > length(s) - 32:''',
     '''    if count == 0 or count > 64 or name == 0 or name > 512 or name > length(s) - 32:'''),
    ('''    fill_range(w, 0, 256, 0)
    put(w, 0, count)''',
     '''    fill_range(w, 0, 1024, 0)
    if private_signature(s, w, 32, name, 1) != 1:
        return 4294967295
    put(w, 0, count)'''),
    ('''    if common_storage(w) == 0:''',
     '''    if private_imports(s, w) != 1:
        return 4294967295
    if common_storage(w) == 0:'''),
    ('''    total = get(w, 64)
    if length(o) < total:
        return 4294967294''',
     '''    total = get(w, 64)
    if total > 8388352 or length(o) < total + 256:
        return 4294967294'''),
    ('''    put(w, 88, get(w, record + 16) - 4194304)
''',
     '''    put(w, 88, get(w, record + 16) - 4194304)
    if get(w, 112) != get(w, 88) or get(w, 104) < 30 or get(w, 88) < 256 or get(w, 88) > get(w, 40) or get(w, 104) > get(w, 40) - get(w, 88):
        return 4294967295
'''),
    ('''    fill_range(o, 0, total, 0)
''',
     '''    fill_range(o, 0, total + 256, 0)
'''),
    ('''    return total
''',
     '''    private_descriptor(o, w, total)
    return total + 256
'''),
    ('''        if uint(s, pos + 48, 4) != 0 or uint(s, pos + 52, 2)''',
     '''        if uint(s, pos + 48, 4) != ELF_FLAGS or uint(s, pos + 52, 2)'''),
    ('''        table = uint(s, pos + 40, 8)
''',
     '''        if private_object(s, pos, size) != 1:
            return 0
        table = uint(s, pos + 40, 8)
'''),
    ('''            if (flags & 2) != 0:
                if (kind != 1 and kind != 8)''',
     '''            if (flags & 2) != 0:
                if flags != 6 or kind != 1:
                    return 0
                if (kind != 1 and kind != 8)'''),
    ('''    extent = uint(s, at + 16, 8)
    if (binding != 0''',
     '''    extent = uint(s, at + 16, 8)
    if i == 1:
        if name != 0 or binding != 0 or kind != 3 or byte(s, at + 5) != 0 or section != 1 or value != 0 or extent != 0:
            return 0
    if i > 1:
        if binding != 1 or kind != 2 or byte(s, at + 5) != 2 or section > 1:
            return 0
    if (binding != 0'''),
    ('''    put(w, sym, get(w, record + 48) + name)
''',
     '''    if i > 1:
        cursor = 384 + ((record - 4096) // 80) * 8
        if i == 2:
            put(w, cursor, 1)
        if name != get(w, cursor) or private_signature(s, w, get(w, record + 48) + name, n, 0) != 1:
            return 0
        put(w, cursor, name + n + 1)
        if i + 1 == get(w, record + 40) and name + n + 1 != get(w, record + 56):
            return 0
    if i == 1 and get(w, record + 40) == 2 and get(w, record + 56) != 1:
        return 0
    put(w, sym, get(w, record + 48) + name)
'''),
    ('''    put(w, sym + 16, value)
''',
     '''    if i > 1 and defined == 1:
        sec = 16384 + (get(w, record + 16) + section) * 48
        start = get(w, sec) + uint(s, at + 8, 8)
        if flags != 6 or private_prologue(s, start, extent) != 1:
            return 0
        if n == get(w, 80) and private_same(s, get(w, sym), 32, n) == 1:
            put(w, 104, extent)
            put(w, 112, value - 4194304)
    put(w, sym + 16, value)
'''),
    ('''    addend = uint(s, at + 16, 8)
    if kind != 0:''',
     '''    addend = uint(s, at + 16, 8)
    if kind != 4 or addend != 18446744073709551612 or offset == 0 or symbol < 2:
        return 0
    if get(w, sec + 16) != 6 or get(w, sec + 32) != 1 or within(get(w, sec + 8), offset, 4) == 0:
        return 0
    if byte(s, get(w, sec) + offset - 1) != 232 or uint(s, get(w, sec) + offset, 4) != 0:
        return 0
    if kind != 0:'''),
    ('''        info = get(w, sym + 24)
        address = get(w, sym + 16)''',
     '''        info = get(w, sym + 24)
        if (info & 255) != 1 or ((info >> 8) & 255) != 2 or ((info >> 16) & 255) != 0:
            return 0
        address = get(w, sym + 16)'''),
    ('''    # SysV zero-argument entry, scalar result -> Linux exit status.
    write(o, 232, 264864245804337, 6)
    store(o, 238, 232)
    write(o, 239, get(w, 88) - 243, 4)
    write(o, 243, 260798122312, 8)
    write(o, 251, 185533711, 4)''',
     '''    # Private RDI/RSI/RDX entry is available only through the descriptor.
    # A process invocation has no owner or initial budget and traps here.
    write(o, 48, ELF_FLAGS, 4)
    write(o, 232, 2831, 2)'''),
)


OWN = r'''
def private_imports(s:readbuf, w:mutbuf) -> u64:
    obj = 0
    while obj < get(w, 0):
        record = 4096 + obj * 80
        i = 2
        while i < get(w, record + 40):
            sym = 262144 + (get(w, record + 64) + i) * 32
            info = get(w, sym + 24)
            if ((info >> 16) & 255) == 0:
                found = global_find(s, w, get(w, sym), get(w, sym + 8))
                if found == 0:
                    return 0
                target = get(w, get(w, found + 16) + 24)
                if (target & 255) != 1 or ((target >> 8) & 255) != 2 or ((target >> 16) & 255) != 1 or (target >> 24) != 6:
                    return 0
            i = i + 1
        obj = obj + 1
    return 1

def private_same(s:readbuf, a:u64, b:u64, count:u64) -> u64:
    i = 0
    while i < count:
        if byte(s, a + i) != byte(s, b + i):
            return 0
        i = i + 1
    return 1

def private_hex(s:readbuf, at:u64, count:u64) -> u64:
    value = 0
    i = 0
    c = 0
    while i < count:
        c = byte(s, at + i)
        if c >= 48 and c <= 57:
            c = c - 48
        else:
            if c < 97 or c > 102:
                return 18446744073709551615
            c = c - 87
        value = (value << 4) | c
        i = i + 1
    return value

def private_identifier(s:readbuf, at:u64, count:u64) -> u64:
    if count == 0 or count > 128:
        return 0
    i = 0
    c = 0
    good = False
    while i < count:
        c = byte(s, at + i)
        good = (c >= 65 and c <= 90) or (c >= 97 and c <= 122) or c == 95
        if i != 0:
            good = good or (c >= 48 and c <= 57)
        if good == False:
            return 0
        i = i + 1
    return 1

def private_signature(s:readbuf, w:mutbuf, at:u64, size:u64, save:u64) -> u64:
    if size < PREFIX_SIZE + 23 or size > 512 or within(length(s), at, size) != 1:
        return 0
    PREFIX_CHECK
    pos = PREFIX_SIZE
    if byte(s, at + pos) != 109:
        return 0
    module_size = private_hex(s, at + pos + 1, 4)
    pos = pos + 5
    if module_size == 0 or module_size > 128 or module_size > size - pos:
        return 0
    if private_identifier(s, at + pos, module_size) != 1:
        return 0
    pos = pos + module_size
    if size - pos < 5 or byte(s, at + pos) != 102:
        return 0
    symbol_size = private_hex(s, at + pos + 1, 4)
    pos = pos + 5
    if symbol_size == 0 or symbol_size > 128 or symbol_size > size - pos:
        return 0
    if private_identifier(s, at + pos, symbol_size) != 1:
        return 0
    pos = pos + symbol_size
    if size - pos < 3 or byte(s, at + pos) != 112:
        return 0
    count = private_hex(s, at + pos + 1, 2)
    pos = pos + 3
    if count == 0 or count > 16 or size - pos != count * 2 + 6:
        return 0
    i = 0
    t = 0
    while i < count:
        t = private_hex(s, at + pos + i * 2, 2)
        if t != 1 and t != 5 and t != 6 and t != 7:
            return 0
        if save == 1:
            put(w, 256 + i * 8, t)
        i = i + 1
    pos = pos + count * 2
    if byte(s, at + pos) != 114 or byte(s, at + pos + 3) != 101:
        return 0
    result = private_hex(s, at + pos + 1, 2)
    effects = private_hex(s, at + pos + 4, 2)
    if (result != 1 and result != 3) or effects != 14:
        return 0
    if save == 1:
        put(w, 96, count)
        put(w, 120, result)
    return 1

def private_prologue(s:readbuf, at:u64, size:u64) -> u64:
    if size < 30 or within(length(s), at, size) != 1:
        return 0
    if uint(s, at, 8) != 681169443673326327 or uint(s, at + 8, 3) != 16417096:
        return 0
    if uint(s, at + 15, 4) != 185533043 or uint(s, at + 19, 3) != 15368520 or uint(s, at + 26, 4) != 3850979413:
        return 0
    cost = uint(s, at + 11, 4)
    if cost != uint(s, at + 22, 4) or (cost & 511) != 1:
        return 0
    # Current frame is (max interned SSA index + 2)*16 + 640.
    stack = cost >> 9
    if stack < 688 or stack > 33440 or (stack & 15) != 0:
        return 0
    return 1

def private_object(s:readbuf, at:u64, size:u64) -> u64:
    if uint(s, at, 8) != 282584257676671 or uint(s, at + 8, 8) != 0 or uint(s, at + 54, 2) != 0:
        return 0
    table = uint(s, at + 40, 8)
    if uint(s, at + 60, 2) != 7 or uint(s, at + 62, 2) != 4:
        return 0
    if table < 64 or within(size, table, 448) != 1 or table + 448 != size:
        return 0
    i = 0
    while i < 7:
        if private_section(s, at + table + i * 64, i) != 1:
            return 0
        i = i + 1
    text = at + table + 64
    sym = text + 64
    strings = sym + 64
    names = strings + 64
    stack = names + 64
    reloc = stack + 64
    text_size = uint(s, text + 32, 8)
    sym_size = uint(s, sym + 32, 8)
    str_size = uint(s, strings + 32, 8)
    rel_size = uint(s, reloc + 32, 8)
    if text_size == 0 or text_size > size - 64 or sym_size < 48 or sym_size > 3120 or sym_size % 24 != 0 or rel_size % 24 != 0:
        return 0
    sym_at = aligned(64 + text_size, 8)
    if uint(s, text + 24, 8) != 64 or uint(s, sym + 24, 8) != sym_at or within(size, sym_at, sym_size) != 1:
        return 0
    str_at = sym_at + sym_size
    if uint(s, strings + 24, 8) != str_at or str_size == 0 or within(size, str_at, str_size) != 1:
        return 0
    names_at = str_at + str_size
    if uint(s, names + 24, 8) != names_at or uint(s, names + 32, 8) != 60 or within(size, names_at, 60) != 1:
        return 0
    SECTION_NAMES_CHECK
    rel_at = aligned(names_at + 60, 8)
    if uint(s, stack + 24, 8) != names_at + 60 or uint(s, stack + 32, 8) != 0:
        return 0
    if uint(s, reloc + 24, 8) != rel_at or within(size, rel_at, rel_size) != 1 or rel_at + rel_size != table:
        return 0
    i = 64 + text_size
    while i < sym_at:
        if byte(s, at + i) != 0:
            return 0
        i = i + 1
    i = names_at + 60
    while i < rel_at:
        if byte(s, at + i) != 0:
            return 0
        i = i + 1
    return 1

def private_section(s:readbuf, at:u64, index:u64) -> u64:
    name = 0
    kind = 0
    flags = 0
    link_info = 0
    align = 0
    entsize = 0
    if index == 1:
        name = 1
        kind = 1
        flags = 6
        align = 16
    if index == 2:
        name = 7
        kind = 2
        link_info = 8589934595
        align = 8
        entsize = 24
    if index == 3:
        name = 15
        kind = 3
        align = 1
    if index == 4:
        name = 23
        kind = 3
        align = 1
    if index == 5:
        name = 33
        kind = 1
        align = 1
    if index == 6:
        name = 49
        kind = 4
        link_info = 4294967298
        align = 8
        entsize = 24
    if uint(s, at, 4) != name or uint(s, at + 4, 4) != kind or uint(s, at + 8, 8) != flags or uint(s, at + 16, 8) != 0:
        return 0
    if uint(s, at + 40, 8) != link_info or uint(s, at + 48, 8) != align or uint(s, at + 56, 8) != entsize:
        return 0
    if index == 0 and (uint(s, at + 24, 8) != 0 or uint(s, at + 32, 8) != 0):
        return 0
    return 1

def private_descriptor(o:mutbuf, w:mutbuf, at:u64) -> u64:
    put(o, at, ABI_MAGIC)
    put(o, at + 8, 1)
    put(o, at + 16, at)
    put(o, at + 24, 232)
    put(o, at + 32, get(w, 88))
    put(o, at + 40, get(w, 104))
    put(o, at + 48, 256)
    put(o, at + 56, get(w, 40))
    put(o, at + 64, get(w, 96))
    put(o, at + 72, 16)
    put(o, at + 80, get(w, 120))
    put(o, at + 88, 14)
    i = 0
    while i < 16:
        put(o, at + 96 + i * 8, get(w, 256 + i * 8))
        i = i + 1
    put(o, at + 224, ELF_FLAGS)
    put(o, at + 232, INITIAL_BUDGET)
    put(o, at + 240, 256)
    # ABI 1: RDI slots, RSI result area, RDX packed value; RAX unspecified.
    put(o, at + 248, 1)
    return 0
'''


def _literal_checks(data, address):
    rows = []
    for offset in range(0, len(data), 8):
        chunk = data[offset:offset + 8]
        rows.append(f'uint(s, {address} + {offset}, {len(chunk)}) != {int.from_bytes(chunk, "little")}')
    return 'if ' + ' or '.join(rows) + ':\n        return 0'


def source_program():
    source = base.SOURCE
    for before, after in PATCHES:
        source = _once(source, before, after)
    own = OWN.replace('PREFIX_CHECK', _literal_checks(PREFIX, 'at'))
    own = own.replace('SECTION_NAMES_CHECK', _literal_checks(SECTION_NAMES, 'at + names_at'))
    source += '\n' + own
    constants = {'MAGIC': MAGIC, 'ABI_MAGIC': ABI_MAGIC, 'ELF_FLAGS': ELF_FLAGS,
                 'PREFIX_SIZE': len(PREFIX), 'INITIAL_BUDGET': INITIAL_BUDGET}
    for name, value in constants.items():
        source = re.sub(r'\b' + name + r'\b', str(value), source)
    return source


def document():
    nodes = ast.parse(source_program()).body
    compiler.fold_authoring_literals(nodes)
    names = {node.name: 'f' + str(index) for index, node in enumerate(nodes)}
    if len(names) != len(nodes) or nodes[0].name != 'link':
        raise ValueError('duplicate or incorrect private linker entry')
    signatures = {node.name: ([arg.annotation.id for arg in node.args.args], node.returns.id)
                  for node in nodes}
    total = compiler.total_scalar_functions(nodes)
    functions = []
    for node in nodes:
        builder = base.LinkerBuilder(node, names, signatures, total)
        builder.statements(node.body)
        functions.append({'name': names[node.name], 'params': [builder.param(value) for value in builder.params],
                          'returns': [builder.returns], 'effects': ['read', 'write', 'trap'],
                          'entry': 'b0', 'blocks': builder.blocks})
    doc = {'schema': 'hepta.hia.program.v9', 'module': 'core_private_module_linker', 'functions': functions}
    doc = compiler.fold_single_use_authoring_casts(doc)
    doc = compiler.compact_authoring_cfg(doc)
    blocks = [block for fn in doc['functions'] for block in fn['blocks']]
    counts = {'functions': len(functions), 'blocks': len(blocks),
              'operations': sum(len(block['ops']) for block in blocks)}
    if (counts['functions'] > 128 or counts['blocks'] > 1536 or counts['operations'] > 8192
            or any(len(fn['blocks']) > 256 for fn in doc['functions'])
            or any(len(block['params']) > 16 for block in blocks)):
        raise ValueError('private linker exceeds unchanged compiler capacities: ' + str(counts))
    return doc, names, counts


def main():
    import argparse
    from hepta.hia_agent_assembly import render_assembly
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    doc, _, counts = document()
    raw = render_assembly(doc).encode()
    if args.check:
        if SOURCE_PATH.read_bytes() != raw:
            raise SystemExit('generated private linker source is stale')
    else:
        SOURCE_PATH.parent.mkdir(parents=True, exist_ok=True)
        SOURCE_PATH.write_bytes(raw)
    print(json.dumps({'profile': PROFILE, **counts, 'bytes': len(raw),
                      'sha256': sha256(raw).hexdigest(), 'native_executed': False}))


if __name__ == '__main__':
    main()

