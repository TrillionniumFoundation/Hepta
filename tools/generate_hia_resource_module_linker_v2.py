"""Author the separately versioned HIA resource-kernel module linker.

Only HRK2 objects enter this profile. The actual complete typed public symbol
selects a real 13-byte two-pointer wrapper. A 256-byte descriptor binds all
ordered parameters, effects, object/symbol indices and the linked RX interval.
The OS entry traps. Pointer validity and read-only/exclusive ownership remain
obligations of the external owned-buffer adapter, never ELF flag semantics.
All legacy section/symbol/relocation and size checks remain in the HIA linker.
"""
from __future__ import annotations
import ast
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from hepta.hia_agent_assembly import render_assembly
from tools import generate_hia_elf_linker as legacy
from tools.generate_hia_selfhost import (
    MAX_INSTRUCTIONS, compact_authoring_cfg, total_scalar_functions,
)

PROFILE = 'hia.resource-module-linker.v2-linux-x86_64'
MAGIC = int.from_bytes(b'HIARLK02', 'little')
ABI_MAGIC = int.from_bytes(b'HIARABI2', 'little')
ELF_FLAGS = int.from_bytes(b'HRK2', 'little')
SOURCE_PATH = Path(__file__).resolve().parents[1] / 'examples/hia_bootstrap/resource_module_linker_v2.hepta'

def _replace_once(source, before, after):
    if source.count(before) != 1:
        raise ValueError('original linker changed at a resource-profile boundary')
    return source.replace(before, after, 1)

PATCHES = (
    (r"""    if uint(s, 0, 8) != MAGIC or uint(s, 24, 8) != 0:
        return 4294967295""", r"""    if uint(s, 0, 8) != MAGIC:
        return 4294967295
    argc = uint(s, 24, 8)
    if argc > 16:
        return 4294967295"""),
    (r"""    if count == 0 or count > 64 or name == 0 or name > 4096 or name > length(s) - 32:
        return 4294967295""", r"""    if count == 0 or count > 64 or name == 0 or name > 128 or name > length(s) - 32:
        return 4294967295
    if resource_entry_name(s, 32, name, argc) != 1:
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
""", r"""    resource_descriptor(o, w, s, total)
    return total + 256
"""),
    (r"""if uint(s, pos + 48, 4) != 0 or uint(s, pos + 52, 2)""", r"""if uint(s, pos + 48, 4) != ELF_FLAGS or uint(s, pos + 52, 2)"""),
    (r"""            if (flags & 2) != 0:
                if (kind != 1 and kind != 8)""", r"""            if (flags & 2) != 0:
                if flags != 6 or kind != 1:
                    return 0
                if (kind != 1 and kind != 8)"""),
    (r"""    put(w, sym + 16, value)
""", r"""    if n == get(w, 80) and resource_same(s, get(w, sym), 32, n) == 1:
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
    write(o, 251, 185533711, 4)""", r"""    # OS execution is never the resource two-pointer ABI.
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

RESOURCE_METADATA = r"""
def resource_same(s:readbuf, a:u64, b:u64, n:u64) -> u64:
    i = 0
    while i < n:
        if byte(s, a + i) != byte(s, b + i):
            return 0
        i = i + 1
    return 1

def resource_nibble(s:readbuf, at:u64) -> u64:
    c = byte(s, at)
    if c >= 48 and c <= 57:
        return c - 48
    if c >= 97 and c <= 102:
        return c - 87
    return 256

def resource_hexbyte(s:readbuf, at:u64) -> u64:
    high = resource_nibble(s, at)
    low = resource_nibble(s, at + 1)
    if high > 15 or low > 15:
        return 256
    return high * 16 + low

def resource_entry_name(s:readbuf, at:u64, n:u64, argc:u64) -> u64:
    if argc > 16 or n <= 33 + argc * 2 or n > 128 or n > 97 + argc * 2:
        return 0
    if uint(s, at, 8) != 8315178040991246382:
        return 0
    if uint(s, at + 8, 8) != 7954869205884630383:
        return 0
    if uint(s, at + 16, 8) != 8083453865165943412:
        return 0
    if resource_hexbyte(s, at + 24) != argc:
        return 0
    i = 0
    while i < argc:
        code = resource_hexbyte(s, at + 26 + i * 2)
        if code != 1 and code != 6 and code != 7:
            return 0
        i = i + 1
    tail = at + 26 + argc * 2
    if byte(s, tail) != 114 or byte(s, tail + 3) != 101:
        return 0
    result = resource_hexbyte(s, tail + 1)
    if result != 1 and result != 3:
        return 0
    mask = resource_hexbyte(s, tail + 4)
    if mask > 14 or (mask & 1) != 0 or byte(s, tail + 6) != 46:
        return 0
    i = 33 + argc * 2
    while i < n:
        c = byte(s, at + i)
        valid = (c >= 65 and c <= 90) or (c >= 97 and c <= 122) or c == 95
        if i > 33 + argc * 2:
            valid = valid or (c >= 48 and c <= 57)
        if valid == False:
            return 0
        i = i + 1
    return 1

def resource_descriptor(o:mutbuf, w:mutbuf, s:readbuf, at:u64) -> u64:
    put(o, at, ABI_MAGIC)
    put(o, at + 8, 2)
    put(o, at + 16, at)
    put(o, at + 24, 232)
    put(o, at + 32, get(w, 88))
    put(o, at + 40, get(w, 104))
    put(o, at + 48, 256)
    put(o, at + 56, get(w, 40))
    argc = get(w, 96)
    put(o, at + 64, argc)
    put(o, at + 72, 16)
    put(o, at + 80, resource_hexbyte(s, 59 + argc * 2))
    put(o, at + 88, resource_hexbyte(s, 62 + argc * 2))
    i = 0
    code = 0
    while i < 16:
        code = 0
        if i < argc:
            code = resource_hexbyte(s, 58 + i * 2)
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
    result += '\n' + RESOURCE_METADATA
    for name in ('ABI_MAGIC', 'ELF_FLAGS', 'MAGIC'):
        result = result.replace(name, str(globals()[name]))
    return result


def document():
    nodes = ast.parse(source_program()).body
    names = {node.name: 'f' + str(index) for index, node in enumerate(nodes)}
    if len(names) != len(nodes) or nodes[0].name != 'link':
        raise ValueError('duplicate or incorrect resource linker entry')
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
        'schema': 'hepta.hia.program.v8', 'module': 'resource_module_linker_v2',
        'functions': functions,
    })
    blocks = [block for fn in result['functions'] for block in fn['blocks']]
    if (len(result['functions']) > 128 or len(blocks) > 1536
            or any(len(fn['blocks']) > 256 for fn in result['functions'])
            or any(len(block['params']) > 16 for block in blocks)
            or any(len({param['name'] for block in fn['blocks']
                        for param in [*block['params'], *(v for op in block['ops'] for v in op['out'])]})
                   > 2048 for fn in result['functions'])
            or sum(len(block['ops']) for block in blocks) > MAX_INSTRUCTIONS):
        raise ValueError('resource linker exceeds unchanged HIA compiler capacities')
    return result


def main():
    import sys
    if sys.argv[1:] not in ([], ['--check']):
        raise SystemExit('usage: python -I -B tools/generate_hia_resource_module_linker_v2.py [--check]')
    raw = render_assembly(document()).encode()
    if sys.argv[1:]:
        if not SOURCE_PATH.is_file() or SOURCE_PATH.read_bytes() != raw:
            raise SystemExit('generated resource module linker source is stale')
    else:
        SOURCE_PATH.write_bytes(raw)
    print(SOURCE_PATH)


if __name__ == '__main__':
    main()
