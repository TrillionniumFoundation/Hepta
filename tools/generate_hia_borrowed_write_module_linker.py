"""Author the independently versioned writable borrowed-slot linker.

This internal profile accepts only HBW2 ET_REL objects. Its OS entry traps.
The HIA-resolved callable symbol, exact wrapper extent, RX interval and complete
logical-slot signature are returned in a 256-byte descriptor appended outside
the ELF image. Neither the marker nor that descriptor proves pointer ownership.
The source-tree pipeline and its separate owned-buffer test adapter bind actual
compiler/object/linker provenance and retained bytes before any test call.
"""
from __future__ import annotations
import ast
from pathlib import Path
from hepta.hia_agent_assembly import render_assembly
from tools import generate_hia_elf_linker as legacy
from tools.hia_selfhost_limits import MODULE_MAX_INSTRUCTIONS
from tools.generate_hia_selfhost import (
    compact_authoring_cfg, total_scalar_functions,
)

PROFILE = 'hia.borrowed-write-u64-linker.v2-linux-x86_64'
MAGIC = int.from_bytes(b'HIABRL02', 'little')
ABI_MAGIC = int.from_bytes(b'HIABABI2', 'little')
ELF_FLAGS = int.from_bytes(b'HBW2', 'little')
SOURCE_PATH = Path(__file__).resolve().parents[1] / 'examples/hia_bootstrap/borrowed_write_module_linker.hepta'

def _replace_once(source, before, after):
    if source.count(before) != 1:
        raise ValueError('original linker changed at a borrowed-profile boundary')
    return source.replace(before, after, 1)

PATCHES = (
    (r"""    if uint(s, 0, 8) != MAGIC or uint(s, 24, 8) != 0:
        return 4294967295""", r"""    if uint(s, 0, 8) != MAGIC:
        return 4294967295
    argc = uint(s, 24, 8)
    if argc == 0 or argc > 16:
        return 4294967295"""),
    (r"""    if count == 0 or count > 64 or name == 0 or name > 4096 or name > length(s) - 32:
        return 4294967295""", r"""    if count == 0 or count > 64 or name == 0 or name > 128 or name > length(s) - 32:
        return 4294967295
    if borrowed_entry_name(s, 32, name, argc) != 1:
        return 4294967295"""),
    (r"""    put(w, 80, name)
""", r"""    put(w, 80, name)
    put(w, 96, argc)
"""),
    (r"""    total = get(w, 64)
    if length(o) < total:
        return 4294967294""", r"""    total = get(w, 64)
    if total > 8388352 or length(o) < total + 256:
        return 4294967294"""),
    (r"""    put(w, 88, get(w, record + 16) - 4194304)
""", r"""    put(w, 88, get(w, record + 16) - 4194304)
    if get(w, 112) != get(w, 88) or get(w, 104) != 13 or get(w, 88) < 256 or get(w, 88) > get(w, 40) or get(w, 104) > get(w, 40) - get(w, 88):
        return 4294967295
"""),
    (r"""    fill_range(o, 0, total, 0)
""", r"""    fill_range(o, 0, total + 256, 0)
"""),
    (r"""    return total
""", r"""    borrowed_descriptor(o, w, total)
    return total + 256
"""),
    (r"""if uint(s, pos + 48, 4) != 0 or uint(s, pos + 52, 2)""", r"""if uint(s, pos + 48, 4) != ELF_FLAGS or uint(s, pos + 52, 2)"""),
    (r"""            if (flags & 2) != 0:
                if (kind != 1 and kind != 8)""", r"""            if (flags & 2) != 0:
                if flags != 6 or kind != 1:
                    return 0
                if (kind != 1 and kind != 8)"""),
    (r"""    put(w, sym + 16, value)
""", r"""    if n == get(w, 80) and borrowed_same(s, get(w, sym), 32, n) == 1:
        if binding != 1 or kind != 2 or defined != 1 or flags != 6 or extent != 13:
            return 0
        sec = 16384 + (get(w, record + 16) + section) * 48
        start = get(w, sec) + uint(s, at + 8, 8)
        if uint(s, start, 4) != 3850979413 or byte(s, start + 4) != 232 or uint(s, start + 9, 4) != 3284779057:
            return 0
        put(w, 104, extent)
        put(w, 112, value - 4194304)
        put(w, 120, (record - 4096) // 80)
        put(w, 128, i)
    put(w, sym + 16, value)
"""),
    (r"""    # SysV zero-argument entry, scalar result -> Linux exit status.
    write(o, 232, 264864245804337, 6)
    store(o, 238, 232)
    write(o, 239, get(w, 88) - 243, 4)
    write(o, 243, 260798122312, 8)
    write(o, 251, 185533711, 4)""", r"""    # OS execution is never the borrowed two-pointer ABI.
    # The descriptor selects a separately resolved, validated public symbol.
    write(o, 48, ELF_FLAGS, 4)
    write(o, 232, 2831, 2)"""),
    (r"""    value = uint(s, at + 8, 8)
    extent = uint(s, at + 16, 8)
""", r"""    value = uint(s, at + 8, 8)
    extent = uint(s, at + 16, 8)
    if section == 65521 or section == 65522 or (binding != 0 and kind != 2):
        return 0
"""),
)

BORROWED_METADATA = r"""
def borrowed_same(s:readbuf, a:u64, b:u64, n:u64) -> u64:
    i = 0
    while i < n:
        if byte(s, a + i) != byte(s, b + i):
            return 0
        i = i + 1
    return 1

def borrowed_entry_name(s:readbuf, at:u64, n:u64, argc:u64) -> u64:
    if argc == 0 or argc > 16 or n <= 28 + 3 or n > 28 + 67:
        return 0
    if uint(s, at + 0, 8) != 8245917604534380590:
        return 0
    if uint(s, at + 8, 8) != 3636198633951948658:
        return 0
    if uint(s, at + 16, 8) != 7304611487911734623:
        return 0
    if uint(s, at + 24, 4) != 1885300016:
        return 0
    high = 48 + (argc >> 4)
    low = argc & 15
    if low < 10:
        low = low + 48
    else:
        low = low + 87
    if byte(s, at + 28) != high or byte(s, at + 28 + 1) != low or byte(s, at + 28 + 2) != 46:
        return 0
    i = 28 + 3
    while i < n:
        c = byte(s, at + i)
        valid = (c >= 65 and c <= 90) or (c >= 97 and c <= 122) or c == 95
        if i > 28 + 3:
            valid = valid or (c >= 48 and c <= 57)
        if valid == False:
            return 0
        i = i + 1
    return 1

def borrowed_descriptor(o:mutbuf, w:mutbuf, at:u64) -> u64:
    put(o, at, ABI_MAGIC)
    put(o, at + 8, 2)
    put(o, at + 16, at)
    put(o, at + 24, 232)
    put(o, at + 32, get(w, 88))
    put(o, at + 40, get(w, 104))
    put(o, at + 48, 256)
    put(o, at + 56, get(w, 40))
    put(o, at + 64, get(w, 96))
    put(o, at + 72, 16)
    put(o, at + 80, 1)
    put(o, at + 88, 14)
    i = 0
    code = 0
    while i < 16:
        code = 0
        if i < get(w, 96):
            code = 1
            if i == 0:
                code = 7
        put(o, at + 96 + i * 8, code)
        i = i + 1
    put(o, at + 224, ELF_FLAGS)
    put(o, at + 232, get(w, 120))
    put(o, at + 240, 256)
    put(o, at + 248, get(w, 128))
    return 0
"""

def source_program():
    result = legacy.SOURCE
    for before, after in PATCHES:
        result = _replace_once(result, before, after)
    result += '\n' + BORROWED_METADATA
    for name in ('ABI_MAGIC', 'ELF_FLAGS', 'MAGIC'):
        result = result.replace(name, str(globals()[name]))
    return result


def document():
    nodes = ast.parse(source_program()).body
    names = {node.name: 'f' + str(index) for index, node in enumerate(nodes)}
    if len(names) != len(nodes) or nodes[0].name != 'link':
        raise ValueError('duplicate or incorrect borrowed linker entry')
    signatures = {node.name: ([arg.annotation.id for arg in node.args.args], node.returns.id)
                  for node in nodes}
    total = total_scalar_functions(nodes)
    functions = []
    for node in nodes:
        builder = legacy.LinkerBuilder(node, names, signatures, total)
        builder.statements(node.body)
        functions.append({
            'name': names[node.name], 'params': [builder.param(value) for value in builder.params],
            'returns': [builder.returns], 'effects': ['read', 'write', 'trap'],
            'entry': 'b0', 'blocks': builder.blocks,
        })
    result = compact_authoring_cfg({
        'schema': 'hepta.hia.program.v8', 'module': 'borrowed_write_module_linker',
        'functions': functions,
    })
    blocks = [block for fn in result['functions'] for block in fn['blocks']]
    if (len(result['functions']) > 128 or len(blocks) > 1536
            or any(len(fn['blocks']) > 256 for fn in result['functions'])
            or any(len(block['params']) > 16 for block in blocks)
            or any(len({param['name'] for block in fn['blocks']
                        for param in [*block['params'], *(v for op in block['ops'] for v in op['out'])]})
                   > 2048 for fn in result['functions'])
            or sum(len(block['ops']) for block in blocks) > MODULE_MAX_INSTRUCTIONS):
        raise ValueError('borrowed linker exceeds unchanged HIA compiler capacities')
    return result


def main():
    import sys
    if sys.argv[1:] not in ([], ['--check']):
        raise SystemExit('usage: python -m tools.generate_hia_borrowed_write_module_linker [--check]')
    raw = render_assembly(document()).encode()
    if sys.argv[1:]:
        if not SOURCE_PATH.is_file() or SOURCE_PATH.read_bytes() != raw:
            raise SystemExit('generated borrowed module linker source is stale')
    else:
        SOURCE_PATH.write_bytes(raw)
    print(SOURCE_PATH)


if __name__ == '__main__':
    main()
