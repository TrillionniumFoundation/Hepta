"""Unified HIA ARM64 candidate for scalar exports, local objects and selfhost_exec."""
from __future__ import annotations

import ast
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/"hia_a64_local_object")]
import local_source as local
from local_source import src, bind, need, eat, must, container, helpers

# AAPCS64 int arguments use only the low 32 bits. Private SSA slots
# hold sign-extended i32 words. Only this entry uses the narrow convention.
ENTRY = """
if load_word(arena, 1048560) == 2:
    emit(o, arena, 0x93407c09)
    save(o, arena, 9, 64, 0)
    save(o, arena, 31, 64, 1)
    emit(o, arena, 0x93407c29)
    save(o, arena, 9, 65, 0)
    save(o, arena, 31, 65, 1)
    return 0
"""

EXTRA = """
if tag == 65:
    emit(o, arena, 0xd360fd2b)
    emit(o, arena, 0xf100017f)
    guard(o, arena, 0)
    return 0
if tag == 56 or tag == 57 or tag == 58:
    if tag == 56:
        emit(o, arena, 0x6b0903e9)
    else:
        emit(o, arena, choose(tag == 57, 0x2b0a0129, 0x6b0a0129))
    guard(o, arena, 7)
    emit(o, arena, 0x93407d29)
    return 0
if tag == 59:
    emit(o, arena, 0x93407d29)
    return 0
if tag == 60:
    emit(o, arena, 0x93407d2b)
    emit(o, arena, 0xeb0b013f)
    guard(o, arena, 0)
    return 0
if tag >= 61 and tag <= 64:
    emit(o, arena, 0xf100015f)
    guard(o, arena, 1)
    emit(o, arena, 0xb100055f)
    emit(o, arena, 0x540000c1)
    emit(o, arena, choose(tag >= 63, 0x6b0903eb, 0xeb0903eb))
    guard(o, arena, 7)
    emit(o, arena, 0x9aca0d2c)
    if tag == 61 or tag == 63:
        emit(o, arena, 0xaa0c03e9)
    else:
        emit(o, arena, 0x9b0aa589)
    return 0
"""

SIGNED = f"""
def signed_export(arena:mutbuf, o:mutbuf) -> u64:
    {must("exports(")}
    if {eat("__")}:
        return 0
    if {eat("_start)")}:
        return 0
    if {eat("_init)")}:
        return 0
    if {eat("_fini)")}:
        return 0
    if {eat("start)")}:
        return 0
    if {eat("main)")}:
        return 0
    start = load_word(arena, 1048544)
    fill_range(o, 877568, 4096, 0)
    store_word(o, 876064, 0)
    named_lookup(arena, o, 0, 1)
    size = load_word(arena, 1048544) - start
    if size == 0 or size > 128:
        return 0
    store_word(o, 786432, size)
    j = 0
    while j < size:
        store(o, 786440 + j, byte(arena, start + j))
        j = j + 1
    {must(")"+chr(10))}
    resume = load_word(arena, 1048544)
    {must("fn ")}
    named_lookup(arena, o, 0, 0)
    store_word(arena, 1048544, resume)
    return choose(load_word(arena, 1048552) == 0, 1, 0)

def signed_tag(arena:mutbuf, o:mutbuf, tag:u64, start:u64, count:u64, d:u64) -> u64:
    if load_word(arena, 1048552) != 0:
        return 0
    dest = load_word(o, 858112 + 8 * d)
    if tag == 6 and dest == 66:
        return tag
    if count == 0:
        fail(arena)
        return 0
    first = load_word(o, 858112 + 8 * load_word(o, start + 40))
    if tag == 7 or tag == 60:
        if first == 66 and dest == 67:
            return choose(tag == 7, 59, 60)
        if first == 67 and dest == 66:
            return 7
    if (tag == 15 or tag == 16) and first == 1 and dest == 1:
        return tag
    if tag == 14 and first == 1 and (dest == 66 or dest == 67):
        return tag
    if first == 66 or first == 67:
        if tag >= 25 and tag <= 30 and dest == 1:
            return tag + 22
        if dest == first:
            if tag == 43 or tag == 44:
                return tag + choose(first == 66, 10, 14)
            if tag == 56 and first == 67:
                return tag
            if tag == 32 or tag == 33:
                return tag + choose(first == 66, 29, 31)
    fail(arena)
    return 0

def signed_file(w:mutbuf, o:mutbuf, text:u64) -> u32:
    name = load_word(w, 786432)
    if name == 0 or name > 128 or text > 786432:
        return INVALID
    i = 0
    while i < name:
        store(w, 64 + i, byte(w, 786440 + i))
        i = i + 1
    i = 0
    while i < text:
        store(w, 64 + name + i, byte(o, i))
        i = i + 1
    size = obj_elf_size(name, text)
    if size + 8 > length(o):
        return NO_SPACE
    fill_range(o, 0, size + 8, 0)
    obj_elf(w, o, name, text)
    i = 0
    while i < size:
        store(o, i, byte(o, 8 + i))
        i = i + 1
    return size
"""


from export_source import READER, EMIT, encoding

# Internal packet descriptors. Ordinary width values retain their meaning.
MULTI = f"""
def index_slots(arena:mutbuf, start:u64, count:u64) -> u64:
    high = 0
    i = 0
    while i < count:
        slot = load_word(arena, start + i * 8)
        if slot >= 1984:
            high = 1
        if slot >= 2240:
            return 2
        i = i + 1
    return high

def index_header(arena:mutbuf, state:u64, d:u64, n:u64, functions:u64, imm:u64, count:u64, width:u64) -> u64:
    if state != 0 and state != 3 or d != n or d >= functions or imm > 64 or count != 0:
        return 0
    if load_word(arena, 1048560) == 0 and d == 0 and (imm != 3 or width != 32):
        return 0
    if load_word(arena, 1048560) != 1 and width == 0 and (imm != 0 or n == 0 or n + 1 != functions):
        return 0
    return 1

def return_count(width:u64) -> u64:
    if width == 0:
        return 0
    if width == 258:
        return 3
    return choose(width >= 256 and width <= 259, 2, 1)

def return_kind(width:u64, i:u64) -> u64:
    if width == 256:
        return choose(i == 0, 64, 65)
    if width == 257:
        return choose(i == 0, 1, 64)
    if width == 258:
        return choose(i == 0, 32, 65)
    if width == 259:
        return 65
    return width

def result_width(arena:mutbuf, o:mutbuf, arity:u64) -> u64:
    if load_word(o, 1048560) == 2:
        if arity != 2 or load_word(o, 858112) != 67 or load_word(o, 858120) != 67:
            fail(arena)
            return 0
        {must("i32) effects(trap)")}
        return 64
    if {eat(") effects(write,trap)")}:
        if load_word(o, 1048560) != 1:
            fail(arena)
        return 0
    if {eat(") effects()")}:
        return 0
    kind = typ(arena)
    result = kind_width(kind)
    if {eat(",")}:
        if kind == 64:
            {must("usize")}
            result = 256
        elif kind == 1:
            {must("u64")}
            result = 257
        elif kind == 32:
            {must("usize,usize")}
            result = 258
        elif kind == 65:
            {must("usize")}
            result = 259
        else:
            fail(arena)
            return 0
    local_effects(arena)
    return result

def result_bundle(arena:mutbuf, o:mutbuf, d:u64, kind:u64) -> u64:
    width = choose(kind == 64, 256, choose(kind == 1, 257, choose(kind == 32, 258, 259)))
    if return_kind(width, 0) != kind or d + return_count(width) > 2240:
        fail(arena)
        return 0
    i = 1
    while i < return_count(width):
        if i > 1:
            {must(",")}
        ident = named_lookup(arena, o, 2, 1)
        {must(":")}
        ty = typ(arena)
        if ty != return_kind(width, i) or ident != d + i:
            fail(arena)
            return 0
        declare_slot(arena, o, ident, ty)
        i = i + 1
    return width

def result_ret(arena:mutbuf, o:mutbuf, start:u64) -> u64:
    width = load_word(o, 876096)
    i = 0
    while i < return_count(width):
        if i > 0:
            {must(",")}
        which = named_lookup(arena, o, 2, 0)
        if width >= 256 and load_word(o, 858112 + 8 * which) != return_kind(width, i):
            fail(arena)
            return 0
        append(o, arena, which)
        i = i + 1
    {must(")")}
    if load_word(o, 876032) != 0 or i == 0:
        fail(arena)
        return 0
    row(o, start, 3, 0, 0, 0, i)
    return 0

def result_tag(arena:mutbuf, o:mutbuf, tag:u64, start:u64, count:u64, d:u64) -> u64:
    if tag == 65:
        if count != 1 or load_word(arena, 1048552) != 0:
            fail(arena)
            return 0
        first = load_word(o, start + 40)
        if load_word(o, 858112 + 8 * first) != 65 or load_word(o, 858112 + 8 * d) != 32:
            fail(arena)
        return tag
    if load_word(o, 1048560) == 2:
        return signed_tag(arena, o, tag, start, count, d)
    return local_tag(arena, o, tag, start, count, d)

def unit_mode(arena:mutbuf) -> u64:
    store_word(arena, 1048544, 0)
    if {eat("hia-asm.v1 hepta.hia.program.v6 ")}:
        return 2
    return local_request(arena)
"""


def replace_span(nodes,name,start,end,replacement):
    node = next(n for n in nodes if n.name==name)
    source=ast.unparse(node)
    lo=source.index(start)
    hi=source.index(end,lo)
    bind.edit(nodes,name,source[lo:hi],replacement)


def grammar():
    nodes=local.grammar()
    common={n.name:n for n in nodes}
    common["typ"].body.insert(0,ast.parse(f"if {eat('i32')}:\n    return 67").body[0])
    for tag,token in ((56,"int.neg.checked("),(42,"bool.not(")):
        common["opcode"].body.insert(0,ast.parse(f"if {eat(token)}:\n    return {tag}").body[0])
    bind.edit(nodes,"bulk_check","if active != 0:", """if tag == 42:
        if active != 0 or count != 1 or kind != 1 or width != 1:
            fail(arena)
        return 0
    if active != 0:""")
    bind.edit(nodes,"kind_width","if kind == 65 or kind == 66:","if kind == 65 or kind == 66 or kind == 67:")
    bind.edit(nodes,"named_read","if eat(arena, 2, 8248, 0, 0, 0) == 0:",f"""if load_word(o, 1048560) == 2:
        {must("6 ")}
    elif eat(arena, 2, 8248, 0, 0, 0) == 0:""")
    bind.edit(nodes,"named_read","named_index(arena, o, 0)","""if load_word(o, 1048560) == 2:
        if signed_export(arena, o) != 1:
            return INVALID
    named_index(arena, o, 0)""")
    replace_span(nodes,"named_fn","result = 0","store_word(o, 876096, result)",
                 "result = result_width(arena, o, arity)\n    ")
    bind.edit(nodes,"named_expression","width = kind_width(kind)",f"""width = kind_width(kind)
        if {eat(',')}:
            width = result_bundle(arena, o, d, kind)""")
    bind.edit(nodes,"named_expression","if load_word(o, 876096) == 0:", """if width >= 256 and tag != 13:
        fail(arena)
        return 0
    if load_word(o, 876096) == 0 and load_word(o, 1048560) != 1:""")
    cast_token=' {"mode":"checked"}'
    old="must(arena, 16, 2478497599672449824, 9016892967783703098, 0, 0)"
    bind.edit(nodes,"named_expression",old,f"""if {eat(cast_token)}:
            tag = choose(load_word(o, 1048560) == 2, 60, 65)
        else:
            {old}""")
    bind.edit(nodes,"named_expression","local_tag(arena,","result_tag(arena,")
    replace_span(nodes,"named_instruction","append(o, arena, named_lookup(arena, o, 2, 0))",
                 "elif eat(arena, 5, 139325175146, 0, 0, 0) == 1:",
                 "result_ret(arena, o, start)\n    ")
    inst=next(n for n in nodes if n.name=="named_instruction")
    inst.body.insert(0,ast.parse(f"""
if {eat("trap user")}:
    if load_word(o, 876032) != 0 or load_word(o, 1048560) == 2:
        fail(arena)
        return 0
    row(o, start, 66, 0, 0, 0, 0)
    return 0
""").body[0])
    return nodes


def backend():
    nodes=local.backend()
    bind.edit(nodes,"index_rows","tag > 55 or (tag == 42)","tag > 66")
    bind.edit(nodes,"index_rows","if tag == 3:", """if tag == 66:
                if count != 0 or d != 0 or imm != 0 or width != 0:
                    return 0
                state = 3
            elif tag == 3:""")
    bind.edit(nodes,"compile","elif tag == 3:", """elif tag == 66:
            emit(o, arena, 3531606720)
            emit(o, arena, 3531606984)
            emit(o, arena, 3556769793)
        elif tag == 3:""")
    for test in ("width == 0 and (imm != 0 or n == 0 or n + 1 != functions)",
                 "binding_results(arena, fn) == 0 and (count != 0 or blocks != 0)",
                 "binding_results(arena, fn) == 0 and tag != 3 and (tag != 6)"):
        bind.edit(nodes,"index_rows","if "+test+":","if load_word(arena, 1048560) != 1 and "+test+":")
    bind.edit(nodes,"index_rows","if d >= 1984:", """if width >= 256 and d + return_count(width) > 2240:
                    return 0
                if d >= 1984 or (width >= 256 and d + return_count(width) > 1984):""")
    replace_span(nodes,"index_rows","high = 0","tag = load_word(arena, at)",
                 "high = index_slots(arena, start, count)\n        if high == 2:\n            return 0\n        ")
    replace_span(nodes,"index_rows","if state != 0 and state != 3","n = n + 1",
                 "if index_header(arena, state, d, n, functions, imm, count, width) == 0:\n                return 0\n            ")
    bind.edit(nodes,"binding_results","return choose(load_word(arena, row + 24) == 0, 0, 1)",
              "return return_count(load_word(arena, row + 24))")
    bind.edit(nodes,"compile","if count == 1:", """if count == 3:
                load(o, arena, 2, 64 + load_word(arena, start + 16), 0)
            if count >= 2:
                load(o, arena, 1, 64 + load_word(arena, start + 8), 0)
            if count >= 1:""")
    bind.edit(nodes,"compile","tag == 13 and immediate == fn and (is_tail",
              "tag == 13 and return_count(width) == 1 and binding_results(arena, fn) == 1 and immediate == fn and (is_tail")
    bind.edit(nodes,"lower","load_word(arena, descriptor + 24) == 0","load_word(arena, descriptor + 24) != width")
    bind.edit(nodes,"lower","emit(o, arena, 2432697872)", """if return_count(width) >= 2:
            save(o, arena, 1, d + 1, 0)
            save(o, arena, 31, d + 1, 1)
        if width == 258:
            save(o, arena, 2, d + 2, 0)
            save(o, arena, 31, d + 2, 1)
        emit(o, arena, 2432697872)
        if width == 0:
            return 0""")
    bind.edit(nodes,"lower","elif tag >= 15:", """elif tag == 42:
            emit(o, arena, 3926458687)
            emit(o, arena, 2594117609)
        elif tag >= 15:""")
    names={n.name:n for n in nodes}
    names["valid"].body[:0]=ast.parse("""
if tag == 13 and (width == 0 or (width >= 256 and width <= 259)):
    return choose(imm > 0 and imm < functions and count <= 64, 1, 0)
if tag == 42:
    return choose(width == 1 and count == 1 and imm == 0, 1, 0)
if tag == 65:
    return choose(width == 32 and count == 1 and imm == 0, 1, 0)
if tag >= 56 and tag <= 64:
    unary = choose(tag == 56 or tag == 59 or tag == 60, 1, 0)
    return choose(width == 64 and count == choose(unary == 1, 1, 2) and imm == 0, 1, 0)
""").body
    names["arithmetic"].body[:0]=ast.parse(EXTRA).body
    names["prologue"].body[3:3]=ast.parse(ENTRY).body
    return nodes


LOCAL = local.LOCAL.replace("obj_field(","priv_field(").replace("obj_section(","priv_section(").replace(
    "obj_section_names(","priv_section_names(")


def stages():
    branch="""    if obj_request(o) == 1:
        return obj_read(o, w)
    mode = unit_mode(o)
    store_word(w, 1048560, mode)
    if mode != 0:
        k = widen(named_read(o, w))
        if k > 786432:
            return INVALID
        store_word(w, 1048568, k)
        if mode == 2:
            if load_word(w, 24) != 1:
                return INVALID
        else:
            sizes = local_names(o, w)
            if sizes == 0:
                return INVALID
            store_word(w, 816640, sizes)
        m = widen(compile(w, o))
        if m == 0 or m > 786432 or (m & 3) != 0:
            return INVALID
        if mode == 2:
            return signed_file(w, o, m)
        return local_file(w, o, m, load_word(w, 816640))
    k = widen(read(o, w))
    if k > 858112:
        k = widen(named_read(o, w))"""
    private = helpers(container.SOURCE,{"section","section_names","field","put"},"priv_")
    bind.edit(private,"priv_field","8 + at","at")
    elf=helpers(container.SOURCE,{"elf_size","elf","section","section_names","copy","field","put"},"obj_")
    enc=helpers(encoding.SOURCE,{"constant","normalize","address","emit_word","get","put"},"enc_")
    return branch,[*ast.parse(LOCAL+MULTI+SIGNED+READER+EMIT).body,*private,*elf,*enc]


def assembly():
    branch,helpers_=stages()
    entry=src.ENTRY.replace("    k = widen(read(o, w))",branch)
    startup = entry + src.cold.START[src.cold.START.index("    used = 8192 + m"):]
    nodes = [*ast.parse(startup).body, *ast.parse(src.compose.MAIN).body[1:3],
             *src.frontend_nodes(), *grammar(), *backend(), *ast.parse(src.cold.ASSEMBLE).body,
             *src.runtime_nodes(), *helpers_]
    need(len(nodes)==len({n.name for n in nodes})<=192,"bounded unit tool")
    code=ast.unparse(ast.fix_missing_locations(ast.Module(body=nodes,type_ignores=[])))
    return src.compact(src.cold.author.source(text=code,module="selfhost_exec"))
