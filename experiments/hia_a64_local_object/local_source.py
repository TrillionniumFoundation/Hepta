"""Private, local-only ARM64 ET_REL files for Core units without a public entry."""
from __future__ import annotations

import ast
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0]=[str(HERE), str(HERE.parent/"hia_a64_export")]
from export_source import src, bind, bulk, named, need, eat, must, container, helpers

# Tag 42 is reserved for the independent bool.not candidate.
EXTRA = {43:"int.add.checked",44:"int.sub.checked",45:"int.mul.checked",46:"bit.not"}

# The private caller passes x0 = address of disjoint 16-byte argument
# slots, x16 = remaining non-tail call budget. This is the compiler's
# internal convention, even for the first function in a local object.
# The hosted gate verifies Core, effect declarations and type widths.
LOCAL = f"""
def local_integer(arena:mutbuf, o:mutbuf, id:u64) -> u64:
    kind = load_word(o, 858112 + 8 * id)
    if {eat("-")}:
        value = decimal(arena)
        if kind != 66 or value == 0 or value > 9223372036854775808:
            fail(arena)
        return 0 - value
    value = decimal(arena)
    if kind == 66 and value > 9223372036854775807:
        fail(arena)
    return value

def local_tag(arena:mutbuf, o:mutbuf, tag:u64, start:u64, count:u64, d:u64) -> u64:
    if count == 0 or load_word(arena, 1048552) != 0:
        return tag
    first = load_word(o, start + 40)
    if load_word(o, 858112 + 8 * first) != 66:
        return tag
    if tag >= 25 and tag <= 30:
        return tag + 22
    if tag >= 43 and tag <= 45:
        if load_word(o, 858112 + 8 * d) != 66:
            fail(arena)
        return tag + 10
    if tag == 7 or tag == 13:
        return tag
    fail(arena)
    return tag

def local_valid(arena:mutbuf, tag:u64, width:u64, imm:u64, count:u64, functions:u64) -> u64:
    if tag == 13 and imm == 0 and count <= 64 and load_word(arena, 1048560) == 1:
        return choose(width == 1 or width == 8 or width == 32 or width == 64, 1, 0)
    return valid(tag, width, imm, count, functions)

def local_request(arena:mutbuf) -> u64:
    store_word(arena, 1048544, 0)
    store_word(arena, 1048552, 0)
    if {eat("hia-asm.v1 hepta.hia.program.v")}:
        if {eat("8 ")}:
            if {eat("selfhost_exec"+chr(10))}:
                return 0
        else:
            if {eat("9 selfhost_exec"+chr(10))}:
                return 0
    return 1

def local_effects(arena:mutbuf) -> u64:
    if {eat(") effects()")}:
        return 0
    if {eat(") effects(read,trap)")}:
        return 0
    if {eat(") effects(write,trap)")}:
        return 0
    if {eat(") effects(trap)")}:
        return 0
    {must(") effects(read,write,trap)")}
    return 0

def local_less(o:mutbuf, left:u64, right:u64) -> u64:
    a = load_word(o, left)
    b = load_word(o, right)
    j = 0
    while j < a and j < b:
        p = byte(o, left + 8 + j)
        q = byte(o, right + 8 + j)
        if p != q:
            return choose(p < q, 1, 0)
        j = j + 1
    return choose(a < b, 1, 0)

def local_insert(o:mutbuf, idx:u64, n:u64) -> u64:
    at = n
    while at > 0:
        prev = load_word(o, 815000 + (at - 1) * 8)
        if local_less(o, 786432 + idx * 144, 786432 + prev * 144) == 0:
            store_word(o, 815000 + at * 8, idx)
            return 0
        store_word(o, 815000 + at * 8, prev)
        at = at - 1
    store_word(o, 815000, idx)
    return 0

def local_names(arena:mutbuf, o:mutbuf) -> u64:
    count = load_word(o, 24)
    if count == 0 or count > 192:
        return 0
    i = 0
    n = 0
    used = 4
    while i < 512:
        item = load_word(o, 877568 + i * 8)
        if item != 0:
            idx = (item >> 32) - 1
            size = (item >> 20) & 255
            at = item & 1048575
            if idx >= count or n >= count or size == 0 or size > 128 or at + size > load_word(arena, 1048568):
                return 0
            dest = 786432 + idx * 144
            store_word(o, dest, size)
            j = 0
            while j < size:
                store(o, dest + 8 + j, byte(arena, at + j))
                j = j + 1
            local_insert(o, idx, n)
            n = n + 1
            used = used + size + 1
        i = i + 1
    return choose(n == count, used, 0)

def local_address(w:mutbuf, id:u64, length_code:u64) -> u64:
    if id == load_word(w, 24):
        return length_code
    symbol = load_word(w, 858112 + 64 + 8 * id)
    return load_word(w, 858112 + 56000 + 8 * symbol) - 1

def local_table(w:mutbuf, o:mutbuf, length_code:u64, sym:u64, strings:u64) -> u64:
    obj_field(o, sym + 28, 3, 1)
    obj_field(o, sym + 30, 1, 2)
    obj_field(o, sym + 48, 1, 4)
    obj_field(o, sym + 54, 1, 2)
    obj_field(o, strings + 1, 0x7824, 2)
    i = 0
    used = 4
    while i < load_word(w, 24):
        idx = load_word(w, 815000 + i * 8)
        from_addr = local_address(w, idx, length_code)
        to_addr = local_address(w, idx + 1, length_code)
        if from_addr >= to_addr or to_addr > length_code:
            return 0
        at = sym + 72 + i * 24
        obj_field(o, at, used, 4)
        obj_field(o, at + 4, 2, 1)
        obj_field(o, at + 5, 2, 1)
        obj_field(o, at + 6, 1, 2)
        obj_field(o, at + 8, from_addr, 8)
        obj_field(o, at + 16, to_addr - from_addr, 8)
        base = 786432 + idx * 144
        size = load_word(w, base)
        j = 0
        while j < size:
            store(o, strings + used + j, byte(w, base + 8 + j))
            j = j + 1
        used = used + size + 1
        i = i + 1
    return used

def local_file(w:mutbuf, o:mutbuf, text:u64, string_bytes:u64) -> u32:
    entries = load_word(w, 24) + 3
    sym = (64 + text + 7) & 18446744073709551608
    strings = sym + 24 * entries
    names = strings + string_bytes
    note = names + 60
    hdr = (note + 7) & 18446744073709551608
    if hdr + 448 > length(o):
        return NO_SPACE
    i = text
    while i > 0:
        i = i - 1
        store(o, 64 + i, byte(o, i))
    fill_range(o, 0, 64, 0)
    fill_range(o, 64 + text, hdr + 448 - (64 + text), 0)
    obj_field(o, 0, 0x00010102464c457f, 8)
    obj_field(o, 16, 1, 2)
    obj_field(o, 18, 183, 2)
    obj_field(o, 20, 1, 4)
    obj_field(o, 40, hdr, 8)
    obj_field(o, 52, 64, 2)
    obj_field(o, 58, 64, 2)
    obj_field(o, 60, 7, 2)
    obj_field(o, 62, 5, 2)
    if local_table(w, o, text, sym, strings) != string_bytes:
        return INVALID
    obj_section_names(o, names)
    obj_section(o, hdr + 64, 1, 1, 6, 64, text, 0, 0, 16, 0)
    obj_section(o, hdr + 128, 7, 4, 0, sym, 0, 3, 1, 8, 24)
    obj_section(o, hdr + 192, 18, 2, 0, sym, 24 * entries, 4, entries, 8, 24)
    obj_section(o, hdr + 256, 26, 3, 0, strings, string_bytes, 0, 0, 1, 0)
    obj_section(o, hdr + 320, 34, 3, 0, names, 60, 0, 0, 1, 0)
    obj_section(o, hdr + 384, 44, 1, 0, note, 0, 0, 0, 1, 0)
    return hdr + 448
"""


# The four small operators live after the original private bulk range.
# Guard condition 2 accepts no unsigned borrow, 3 accepts no carry.
CHECKED = """
if tag >= 47 and tag <= 52:
    emit(o, arena, 0xeb0a013f)
    cc = 0
    if tag == 48:
        cc = 1
    if tag == 49:
        cc = 11
    if tag == 50:
        cc = 13
    if tag == 51:
        cc = 12
    if tag == 52:
        cc = 10
    emit(o, arena, 0x9a9f07e9 | ((cc ^ 1) << 12))
    return 0
if tag == 53 or tag == 54:
    emit(o, arena, choose(tag == 53, 0xab0a0129, 0xeb0a0129))
    guard(o, arena, 7)
    return 0
if tag == 55:
    emit(o, arena, 0x9b4a7d2b)
    emit(o, arena, 0x9b0a7d29)
    emit(o, arena, 0x937ffd2c)
    emit(o, arena, 0xeb0c017f)
    guard(o, arena, 0)
    return 0
if tag == 46:
    emit(o, arena, 0xaa2903e9)
    return 0
if tag == 44:
    emit(o, arena, 0xeb0a0129)
    guard(o, arena, 2)
    return 0
if tag == 43 or tag == 45:
    if tag == 43:
        emit(o, arena, 0xab0a0129)
        if width == 64:
            guard(o, arena, 3)
            return 0
    else:
        if width == 64:
            emit(o, arena, 0x9bca7d2b)
        emit(o, arena, 0x9b0a7d29)
    if width != 64:
        emit(o, arena, 0xd340fd2b | (width << 16))
    emit(o, arena, 0xf100017f)
    guard(o, arena, 0)
    return 0
"""


def grammar():
    common = named.numeric_reader()
    symbols = bind.reader()
    opcode = next(node for node in common if node.name=="opcode")
    for tag,name in EXTRA.items():
        opcode.body.insert(0,ast.parse(f"if {eat(name+'(')}:\n    return {tag}").body[0])
    bind.edit(common,"bulk_check","if tag < 34 and active == 0:",
              "if (tag < 34 or tag >= 43) and active == 0:")
    bind.edit(symbols,"named_fn","must(arena, 26, 8386658421572968489, 8587348958965278835, 7021802503053535602, 10608)",
              "local_effects(arena)")
    types = next(n for n in common if n.name=="typ")
    types.body.insert(0,ast.parse(f"if {eat('i64')}:\n    return 66").body[0])
    bind.edit(common,"kind_width","if kind == 65:","if kind == 65 or kind == 66:")
    bind.edit(symbols,"named_expression","imm = decimal(arena)","imm = local_integer(arena, o, d)")
    bind.edit(symbols,"named_expression","row(o, start, tag, d, imm, width, count)",
              "row(o, start, local_tag(arena, o, tag, start, count, d), d, imm, width, count)")
    return [*common,*symbols]


def backend():
    nodes = src.compiler_nodes()
    names = {n.name:n for n in nodes}
    need(len(bulk.ref.TAGS)==42,"known tag range")
    bind.edit(nodes,"index_rows","tag > 33","tag > 55 or tag == 42")
    bind.edit(nodes,"index_rows","if d == 0 and (imm != 3 or width != 32):",
              "if load_word(arena, 1048560) == 0 and d == 0 and (imm != 3 or width != 32):")
    bind.edit(nodes,"index_rows","valid(tag, width, imm, count, functions) == 0",
              "local_valid(arena, tag, width, imm, count, functions) == 0")
    prologue = names["prologue"]
    tests = [n for n in ast.walk(prologue) if isinstance(n,ast.If) and ast.unparse(n.test)=="fn == 0"]
    need(len(tests)==2,"entry convention")
    for node in tests:
        node.test = ast.parse("fn == 0 and load_word(arena,1048560) == 0", mode="eval").body
    for i,(width,arity) in enumerate(((0,5),(128,1),(0,1),(64,2),(0,3),(0,2),(0,3),(0,4)),34):
        rule = f"if tag == {i}:\n    return choose(width == {width} and count == {arity} and imm == 0, 1, 0)"
        names["valid"].body.insert(0,ast.parse(rule).body[0])
    names["valid"].body[:0] = ast.parse("""
if tag >= 47 and tag <= 55:
    return choose(width == choose(tag <= 52, 1, 64) and count == 2 and imm == 0, 1, 0)
if tag >= 43 and tag <= 46:
    return choose((width == 8 or width == 32 or width == 64) and count == choose(tag == 46, 1, 2) and imm == 0, 1, 0)
""").body
    lower = names["lower"].body
    need(ast.unparse(lower[5])=="start = row + 40","operand layout")
    lower[6:6] = ast.parse(bulk.EMIT+bulk.LOWER+bulk.MOVE).body
    names["arithmetic"].body[:0] = ast.parse(CHECKED).body
    bind.update_compiler(nodes)
    return nodes


def assembly():
    entry = src.ENTRY.replace("    k = widen(read(o, w))", """    local = local_request(o)
    store_word(w, 1048560, local)
    if local == 1:
        k = widen(named_read(o, w))
        if k > 786432:
            return INVALID
        sizes = local_names(o, w)
        if sizes == 0:
            return INVALID
        store_word(w, 1048568, k)
        m = widen(compile(w, o))
        if m == 0 or m > 786432 or (m & 3) != 0:
            return INVALID
        return local_file(w, o, m, sizes)
    k = widen(read(o, w))
    if k > 858112:
        k = widen(named_read(o, w))""")
    startup = entry + src.cold.START[src.cold.START.index("    used = 8192 + m"):]
    elf = helpers(container.SOURCE,{"section","section_names","field","put"},"obj_")
    bind.edit(elf,"obj_field","8 + at","at")
    nodes = [*ast.parse(startup).body, *ast.parse(src.compose.MAIN).body[1:3],
             *src.frontend_nodes(), *grammar(), *backend(), *ast.parse(src.cold.ASSEMBLE).body,
             *src.runtime_nodes(), *elf, *ast.parse(LOCAL).body]
    need(len(nodes) == len({n.name for n in nodes}) <= 192, "private function count")
    code = ast.unparse(ast.fix_missing_locations(ast.Module(body=nodes, type_ignores=[])))
    return src.compact(src.cold.author.source(text=code, module="selfhost_exec"))
