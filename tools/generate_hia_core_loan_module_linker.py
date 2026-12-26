"""Additive HCL1 multi-loan/scalar module linker; original profiles unchanged."""
from __future__ import annotations
import ast
import struct
from pathlib import Path
from hepta.hia_agent_assembly import render_assembly
from tools import generate_hia_elf_linker as legacy
from tools.generate_hia_selfhost import compact_authoring_cfg, total_scalar_functions
from tools.hia_selfhost_limits import MODULE_MAX_INSTRUCTIONS
PROFILE = 'hia.core-loan-scalar-linker.v1-linux-x86_64'
MAGIC = int.from_bytes(b'HIACLLN1', 'little')
ABI_MAGIC = int.from_bytes(b'HIACLAB1', 'little')
STDIO_MAGIC = int.from_bytes(b'HIACLSN1', 'little')
STDIO_ABI_MAGIC = int.from_bytes(b'HIACLSB1', 'little')
ELF_FLAGS = int.from_bytes(b'HCL1', 'little')
PREFIX = b'.hia_core_loan_v1.'
METABASE, IDBASE, OWNERBASE = 9216, 11534336, 11796480
GRAPHBASE, MARKBASE = 11829248, 11833344
SOURCE_PATH = Path(__file__).resolve().parents[1] / 'examples/hia_bootstrap/core_loan_module_linker.hepta'
def replace_once(source, before, after):
    if source.count(before) != 1:
        raise ValueError('original linker changed at an additive profile boundary')
    return source.replace(before, after, 1)
PATCHES = (
    ("""    if uint(s, 0, 8) != MAGIC or uint(s, 24, 8) != 0:
        return 4294967295""", """    if uint(s, 0, 8) != MAGIC or uint(s, 24, 8) != 1:
        return 4294967295"""),
    ("""    if count == 0 or count > 64 or name == 0 or name > 4096 or name > length(s) - 32:
        return 4294967295
    fill_range(w, 0, 256, 0)""", """    if count == 0 or count > 64 or name == 0 or name > 128 or name > length(s) - 32:
        return 4294967295
    fill_range(w, 0, 1024, 0)
    fill_range(w, METABASE, 4096, 0)"""),
    ("""    put(w, 80, name)
    if objects(s, w) == 0:""", """    put(w, 80, name)
    if loan_name(s, w, 32, name) == 0:
        return 4294967295
    loan_capture(w)
    if objects(s, w) == 0:"""),
    ("""    if symbols(s, w) == 0:
        return 4294967295
    if common_storage(w) == 0:""", """    if symbols(s, w) == 0:
        return 4294967295
    if loan_objects(s, w) == 0:
        return 4294967295
    if common_storage(w) == 0:"""),
    ("""    total = get(w, 64)
    if length(o) < total:
        return 4294967294""", """    total = get(w, 64)
    if total > 8388352 or length(o) < total + 256:
        return 4294967294"""),
    ("""    put(w, 88, get(w, record + 16) - 4194304)
""", """    put(w, 88, get(w, record + 16) - 4194304)
    if get(w, 112) != get(w, 88) or get(w, 104) != 13 or get(w, 88) < 256 or get(w, 88) > get(w, 40) or get(w, 104) > get(w, 40) - get(w, 88):
        return 4294967295
"""),
    ("""    fill_range(o, 0, total, 0)
""", """    fill_range(o, 0, total + 256, 0)
"""),
    ("""    return total
""", """    loan_descriptor(o, w, total)
    return total + 256
"""),
    ("""if uint(s, pos + 48, 4) != 0 or uint(s, pos + 52, 2)""",
     """if uint(s, pos + 48, 4) != ELF_FLAGS or uint(s, pos + 52, 2)"""),
    ("""            if (flags & 2) != 0:
                if (kind != 1 and kind != 8)""", """            if (flags & 2) != 0:
                if flags != 6 or kind != 1:
                    return 0
                if (kind != 1 and kind != 8)"""),
    ("""    value = uint(s, at + 8, 8)
    extent = uint(s, at + 16, 8)
""", """    value = uint(s, at + 8, 8)
    extent = uint(s, at + 16, 8)
    if section == 65521 or section == 65522 or binding == 2 or (binding != 0 and kind != 2):
        return 0
"""),
    ("""    put(w, sym + 24, binding | (kind << 8) | (defined << 16) | (flags << 24) | (alignment << 32))
    if binding != 0 and defined != 0:""", """    put(w, sym + 24, binding | (kind << 8) | (defined << 16) | (flags << 24) | (alignment << 32))
    if binding != 0:
        if loan_symbol(s, w, record, i, sym, at) == 0:
            return 0
    if binding != 0 and defined != 0:"""),
    ("""    addend = uint(s, at + 16, 8)
    if kind != 0:""", """    addend = uint(s, at + 16, 8)
    if kind != 4 or addend != 18446744073709551612 or offset == 0:
        return 0
    if get(w, sec + 16) != 6 or within(get(w, sec + 8), offset, 4) == 0 or symbol >= get(w, record + 40):
        return 0
    if byte(s, get(w, sec) + offset - 1) != 232:
        return 0
    if (get(w, 262144 + (get(w, record + 64) + symbol) * 32 + 24) & 65535) != 513:
        return 0
    if kind != 0:"""),
    ("""    # SysV zero-argument entry, scalar result -> Linux exit status.
    write(o, 232, 264864245804337, 6)
    store(o, 238, 232)
    write(o, 239, get(w, 88) - 243, 4)
    write(o, 243, 260798122312, 8)
    write(o, 251, 185533711, 4)""", """    # OS execution cannot manufacture loan authority.
    write(o, 48, ELF_FLAGS, 4)
    write(o, 232, 2831, 2)"""),
)
LOAN_SOURCE = r"""

def loan_hex(s:readbuf, at:u64, n:u64) -> u64:
    value = 0
    i = 0
    while i < n:
        c = byte(s, at + i)
        if c >= 48 and c <= 57:
            c = c - 48
        else:
            if c >= 97 and c <= 102:
                c = c - 87
            else:
                return 18446744073709551615
        value = value * 16 + c
        i = i + 1
    return value

def loan_identifier(s:readbuf, at:u64, n:u64) -> u64:
    if n == 0 or n > 128:
        return 0
    i = 0
    while i < n:
        c = byte(s, at + i)
        valid = (c >= 65 and c <= 90) or (c >= 97 and c <= 122) or c == 95
        if i != 0:
            valid = valid or (c >= 48 and c <= 57)
        if valid == False:
            return 0
        i = i + 1
    return 1

def loan_same(s:readbuf, a:u64, b:u64, n:u64) -> u64:
    i = 0
    while i < n:
        if byte(s, a + i) != byte(s, b + i):
            return 0
        i = i + 1
    return 1

def loan_scalar(t:u64) -> u64:
    if (t >= 1 and t <= 5) or (t >= 10 and t <= 15):
        return 1
    return 0

def loan_name(s:readbuf, w:mutbuf, at:u64, n:u64) -> u64:
    if n < 39 or n > 128 or within(length(s), at, n) == 0:
        return 0
    if uint(s, at, 8) != PREFIX_0 or uint(s, at + 8, 8) != PREFIX_1 or uint(s, at + 16, 2) != PREFIX_2:
        return 0
    if byte(s, at + 18) != 109:
        return 0
    m = loan_hex(s, at + 19, 4)
    pos = 23
    if m == 0 or m > 128 or m > n - pos:
        return 0
    if loan_identifier(s, at + pos, m) == 0:
        return 0
    put(w, 176, at + pos)
    put(w, 184, m)
    pos = pos + m
    if n - pos < 5 or byte(s, at + pos) != 102:
        return 0
    f = loan_hex(s, at + pos + 1, 4)
    pos = pos + 5
    if f == 0 or f > 128 or f > n - pos:
        return 0
    if loan_identifier(s, at + pos, f) == 0:
        return 0
    pos = pos + f
    put(w, 168, pos)
    if n - pos < 9 or byte(s, at + pos) != 112:
        return 0
    count = loan_hex(s, at + pos + 1, 2)
    if count > 16 or n - pos != 9 + count * 2:
        return 0
    put(w, 144, count)
    fill_range(w, 256, 128, 0)
    pos = pos + 3
    i = 0
    while i < count:
        t = loan_hex(s, at + pos + i * 2, 2)
        if loan_scalar(t) == 0 and t != 6 and t != 7:
            return 0
        put(w, 256 + i * 8, t)
        i = i + 1
    pos = pos + count * 2
    if byte(s, at + pos) != 114 or byte(s, at + pos + 3) != 101:
        return 0
    result = loan_hex(s, at + pos + 1, 2)
    effects = loan_hex(s, at + pos + 4, 2)
    if (result != 0 and loan_scalar(result) == 0) or effects > 15:
        return 0
    put(w, 152, result)
    put(w, 160, effects)
    return get(w, 168)

def loan_capture(w:mutbuf) -> u64:
    put(w, 384, get(w, 144))
    put(w, 392, get(w, 152))
    put(w, 400, get(w, 160))
    i = 0
    while i < 16:
        put(w, 416 + i * 8, get(w, 256 + i * 8))
        i = i + 1
    return 0

def loan_identity(s:readbuf, w:mutbuf, at:u64, size:u64) -> u64:
    n = get(w, 136)
    key = get(w, 168)
    i = 0
    while i < n:
        row = IDBASE + i * 32
        if get(w, row + 8) == key:
            if loan_same(s, at, get(w, row), key) == 1:
                if get(w, row + 16) != size:
                    return 0
                return loan_same(s, at, get(w, row), size)
        i = i + 1
    if n >= 8192:
        return 0
    put(w, IDBASE + n * 32, at)
    put(w, IDBASE + n * 32 + 8, key)
    put(w, IDBASE + n * 32 + 16, size)
    put(w, 136, n + 1)
    return 1

def loan_defined(s:readbuf, w:mutbuf, record:u64, at:u64) -> u64:
    obj = (record - 4096) // 80
    meta = METABASE + obj * 64
    section = uint(s, at + 6, 2)
    sec = 16384 + (get(w, record + 16) + section) * 48
    start = get(w, sec) + uint(s, at + 8, 8)
    if uint(s, at + 16, 8) != 13 or get(w, sec + 16) != 6:
        return 0
    if uint(s, start, 4) != 3850979413 or byte(s, start + 4) != 232 or uint(s, start + 9, 4) != 3284152777:
        return 0
    delta = uint(s, start + 5, 4)
    if delta > 2147483647:
        delta = delta + 18446744069414584320
    target = start + 9 + delta
    if target < get(w, sec) or target > start or within(get(w, sec + 8), target - get(w, sec), 4) == 0:
        return 0
    if uint(s, target, 4) != 3850979413:
        return 0
    if get(w, meta + 40) == 0:
        put(w, meta, get(w, 176))
        put(w, meta + 8, get(w, 184))
        put(w, meta + 16, section)
        put(w, meta + 24, start)
        put(w, meta + 32, target)
    else:
        if get(w, meta + 8) != get(w, 184) or get(w, meta + 16) != section:
            return 0
        if loan_same(s, get(w, meta), get(w, 176), get(w, 184)) == 0:
            return 0
        if start < get(w, meta + 24):
            put(w, meta + 24, start)
        if target > get(w, meta + 32):
            put(w, meta + 32, target)
    put(w, meta + 40, get(w, meta + 40) + 1)
    return 1

def loan_symbol(s:readbuf, w:mutbuf, record:u64, index:u64, sym:u64, at:u64) -> u64:
    name = get(w, sym)
    size = get(w, sym + 8)
    if loan_name(s, w, name, size) == 0 or loan_identity(s, w, name, size) == 0:
        return 0
    store(w, OWNERBASE + (sym - 262144) // 32, (record - 4096) // 80)
    info = get(w, sym + 24)
    if ((info >> 16) & 255) == 0:
        return 1
    if ((info >> 16) & 255) != 1 or ((info >> 24) & 255) != 6:
        return 0
    if loan_defined(s, w, record, at) == 0:
        return 0
    if size == get(w, 80) and loan_same(s, name, 32, size) == 1:
        put(w, 104, 13)
        put(w, 112, get(w, sym + 16) - 4194304)
        put(w, 120, (record - 4096) // 80)
        put(w, 128, index)
    return 1

def loan_objects(s:readbuf, w:mutbuf) -> u64:
    i = 0
    while i < get(w, 0):
        meta = METABASE + i * 64
        if get(w, meta + 40) == 0 or get(w, meta + 32) >= get(w, meta + 24):
            return 0
        j = 0
        while j < i:
            other = METABASE + j * 64
            if get(w, meta + 8) == get(w, other + 8):
                if loan_same(s, get(w, meta), get(w, other), get(w, meta + 8)) == 1:
                    return 0
            j = j + 1
        i = i + 1
    if loan_graph(s, w) == 0:
        return 0
    return loan_acyclic(w)

def loan_graph(s:readbuf, w:mutbuf) -> u64:
    fill_range(w, GRAPHBASE, 4096, 0)
    obj = 0
    while obj < get(w, 0):
        record = 4096 + obj * 80
        i = 0
        while i < get(w, record + 40):
            sym = 262144 + (get(w, record + 64) + i) * 32
            info = get(w, sym + 24)
            if (info & 65535) == 513 and ((info >> 16) & 255) == 0:
                found = global_find(s, w, get(w, sym), get(w, sym + 8))
                if found == 0:
                    return 0
                selected = get(w, found + 16)
                target = byte(w, OWNERBASE + (selected - 262144) // 32)
                if target >= get(w, 0) or target == obj:
                    return 0
                store(w, GRAPHBASE + obj * 64 + target, 1)
            i = i + 1
        obj = obj + 1
    return 1

def loan_acyclic(w:mutbuf) -> u64:
    fill_range(w, MARKBASE, 512, 0)
    n = get(w, 0)
    step = 0
    while step < n:
        pending = 0
        f = 0
        while f < n:
            if get(w, MARKBASE + f * 8) == 0:
                ready = 1
                t = 0
                while t < n:
                    if byte(w, GRAPHBASE + f * 64 + t) != 0 and get(w, MARKBASE + t * 8) == 0:
                        ready = 0
                    t = t + 1
                if ready == 1:
                    put(w, MARKBASE + f * 8, 1)
            if get(w, MARKBASE + f * 8) == 0:
                pending = pending + 1
            f = f + 1
        if pending == 0:
            return 1
        step = step + 1
    return 0

def loan_descriptor(o:mutbuf, w:mutbuf, at:u64) -> u64:
    put(o, at, ABI_MAGIC)
    put(o, at + 8, 1)
    put(o, at + 16, at)
    put(o, at + 24, 232)
    put(o, at + 32, get(w, 88))
    put(o, at + 40, get(w, 104))
    put(o, at + 48, 256)
    put(o, at + 56, get(w, 40))
    put(o, at + 64, get(w, 384))
    put(o, at + 72, 16)
    put(o, at + 80, get(w, 392))
    put(o, at + 88, get(w, 400))
    i = 0
    while i < 16:
        put(o, at + 96 + i * 8, get(w, 416 + i * 8))
        i = i + 1
    put(o, at + 224, ELF_FLAGS)
    put(o, at + 232, get(w, 120))
    put(o, at + 240, 256)
    put(o, at + 248, get(w, 128))
    return 0
"""

STDIO_PATCHES = (
    ("""    if uint(s, 0, 8) != MAGIC or uint(s, 24, 8) != 1:""", """    if (uint(s, 0, 8) != MAGIC and uint(s, 0, 8) != STDIO_MAGIC) or uint(s, 24, 8) != 1:"""),
    ("""    put(w, 40, 256)
""", """    put(w, 40, 256)
    put(w, 560, 256)
    if uint(s, 0, 8) == STDIO_MAGIC:
        put(w, 576, 1)
        put(w, 40, 1024)
        put(w, 560, 1024)
"""),
    ("""    loan_capture(w)
    if objects(s, w) == 0:""", """    loan_capture(w)
    if get(w, 576) == 1:
        if get(w, 384) != 3 or get(w, 392) != 3 or get(w, 416) != 6 or get(w, 424) != 7 or get(w, 432) != 7:
            return 4294967295
    if objects(s, w) == 0:"""),
    ("""get(w, 88) < 256""", """get(w, 88) < get(w, 560)"""),
    ("""    write(o, 232, 2831, 2)""", """    if get(w, 576) == 0:
        write(o, 232, 2831, 2)
    else:
        loan_stdio(o, w)"""),
    ("""    put(o, at, ABI_MAGIC)""", """    if get(w, 576) == 0:
        put(o, at, ABI_MAGIC)
    else:
        put(o, at, STDIO_ABI_MAGIC)"""),
    ("""    put(o, at + 48, 256)""", """    put(o, at + 48, get(w, 560))"""),
)

def stdio_template():
    # Authoring only. The generated HIA linker publishes these fixed bytes.
    code = bytearray(); labels = {}; branches = []
    def emit(hexadecimal): code.extend(bytes.fromhex(hexadecimal))
    def word(value): code.extend(struct.pack('<I', value))
    def label(name): labels[name] = len(code)
    def branch(op, name):
        emit(op); branches.append((len(code), name)); word(0)
    emit('48 83 3c 24 01'); branch('0f85', 'usage')
    emit('31ff be00003000 ba03000000 41ba22000000 49c7c0ffffffff 4531c9 b809000000 0f05 483d01f0ffff')
    branch('0f83', 'io')
    emit('4989c4 4531ed')
    label('read')
    emit('31c0 31ff 4b8d342c ba01001000 4c29ea 0f05 4883f8fc')
    branch('0f84', 'read')
    emit('4885c0'); branch('0f88', 'io'); branch('0f84', 'invoke')
    emit('4901c5 4981fd00001000'); branch('0f87', 'capacity'); branch('e9', 'read')
    label('invoke')
    # Kernel _start stack is 16-byte aligned. The 64-byte area holds three
    # complete pointer/length slots and an independent result slot.
    emit('4883ec40 4c892424 4c896c2408')
    emit('498d842400001000 4889442410 48c744241800001000')
    emit('498d842400002000 4889442420 48c744242800001000')
    emit('48c744243000000000 488d3c24 488d742430 e8')
    call_hole = len(code); word(0)
    emit('8b442430 4883c440 83f8ff'); branch('0f84', 'invalid')
    emit('83f8fe'); branch('0f84', 'capacity')
    emit('3d00001000'); branch('0f87', 'capacity')
    emit('4189c6 4d8dbc2400001000')
    label('write')
    emit('4d85f6'); branch('0f84', 'success')
    emit('b801000000 bf01000000 4c89fe 4c89f2 0f05 4883f8fc')
    branch('0f84', 'write')
    emit('4885c0'); branch('0f8e', 'io')
    emit('4901c7 4929c6'); branch('e9', 'write')
    for name, status in (('success',0),('invalid',2),('capacity',3),('io',4),('usage',64)):
        label(name); emit('bf'); word(status); branch('e9', 'exit')
    label('exit'); emit('b83c000000 0f05 0f0b')
    for offset, target in branches:
        struct.pack_into('<i', code, offset, labels[target] - offset - 4)
    if 232 + len(code) > 1024:
        raise ValueError('stdio entry overlaps the first object')
    return bytes(code), call_hole

def stdio_source():
    code, call_hole = stdio_template()
    lines = ['def loan_stdio(o:mutbuf, w:mutbuf) -> u64:']
    for offset in range(0, len(code), 8):
        chunk = code[offset:offset+8]
        lines.append('    write(o, '+str(232+offset)+', '+str(int.from_bytes(chunk,'little'))+', '+str(len(chunk))+')')
    patch = 232 + call_hole
    lines.append('    write(o, '+str(patch)+', get(w, 88) - '+str(patch+4)+', 4)')
    lines.append('    return 0')
    return '\n'.join(lines) + '\n'

def source_program():
    source = legacy.SOURCE
    for before, after in PATCHES:
        source = replace_once(source, before, after)
    source += '\n' + LOAN_SOURCE
    for before, after in STDIO_PATCHES:
        source = replace_once(source, before, after)
    source += '\n' + stdio_source()
    for name in ('STDIO_ABI_MAGIC', 'ABI_MAGIC', 'STDIO_MAGIC', 'ELF_FLAGS', 'METABASE', 'IDBASE', 'OWNERBASE', 'GRAPHBASE', 'MARKBASE', 'MAGIC'):
        source = source.replace(name, str(globals()[name]))
    for i in range(3):
        source = source.replace('PREFIX_' + str(i), str(int.from_bytes(PREFIX[i * 8:i * 8 + 8], 'little')))
    return source

def document():
    nodes = ast.parse(source_program()).body
    names = {node.name: 'f' + str(i) for i, node in enumerate(nodes)}
    if len(names) != len(nodes) or nodes[0].name != 'link':
        raise ValueError('incorrect linker definition inventory')
    signatures = {node.name: ([a.annotation.id for a in node.args.args], node.returns.id) for node in nodes}
    total = total_scalar_functions(nodes)
    functions = []
    for node in nodes:
        builder = legacy.LinkerBuilder(node, names, signatures, total)
        builder.statements(node.body)
        functions.append({'name': names[node.name], 'params': [builder.param(x) for x in builder.params],
            'returns': [builder.returns], 'effects': ['read','write','trap'],
            'entry': 'b0', 'blocks': builder.blocks})
    result = compact_authoring_cfg({'schema': 'hepta.hia.program.v8',
        'module': 'core_loan_module_linker', 'functions': functions})
    blocks = [b for f in result['functions'] for b in f['blocks']]
    if (len(functions) > 128 or len(blocks) > 1536 or
        sum(len(b['ops']) for b in blocks) > MODULE_MAX_INSTRUCTIONS or
        any(len(f['blocks']) > 256 for f in result['functions']) or
        any(len(b['params']) > 16 for b in blocks) or
        any(len({p['name'] for b in f['blocks'] for p in
             [*b['params'], *(v for op in b['ops'] for v in op['out'])]}) > 2048
            for f in result['functions'])):
        raise ValueError('linker exceeds unchanged compiler capacities')
    return result

def main():
    import sys
    if sys.argv[1:] not in ([], ['--check']):
        raise SystemExit('usage: python -m tools.generate_hia_core_loan_module_linker [--check]')
    raw = render_assembly(document()).encode()
    if sys.argv[1:]:
        if not SOURCE_PATH.is_file() or SOURCE_PATH.read_bytes() != raw:
            raise SystemExit('generated Core loan module linker is stale')
    else:
        SOURCE_PATH.write_bytes(raw)
    print(SOURCE_PATH)

if __name__ == '__main__':
    main()
