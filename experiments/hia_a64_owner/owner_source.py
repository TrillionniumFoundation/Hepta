"""Author the executable-only A64 assembler with bounded compiler workspace support."""
from __future__ import annotations

import ast
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent/"hia_a64_unit")]
import unit_source as unit
from unit_source import src, bind, need, eat


# The two static, disjoint RW regions correspond to one invocation of
# capacity and at most one invocation of frontend. The check wrapper
# additionally pins the input profiles and requires the complete Core check.
TAIL = """
    used = 8192 + m
    total = (used + 65535) & 0xffffffffffff0000
    if total > 1048576:
        return NO_SPACE
    i = m
    while i > 0:
        i = i - 1
        store(o, 8192 + i, byte(o, i))
    fill_range(o, 0, 8192, 0)
    fill_range(o, used, total - used, 0)
    fill_range(w, 858112, 187000, 0)
    store_word(w, 858112, 240)
    runtime(o, w)
    if load_word(w, 858120) != 0 or load_word(w, 858112) > 8192 or relocate(o, w) != 1:
        return INVALID
    headers(o, used, total)
    if load_word(w, 1048544) != 0:
        store_word(o, 160, 0xa00000)
    return total

def owner_shape(arena:mutbuf, o:mutbuf, start:u64, tag:u64, width:u64, d:u64, count:u64) -> u64:
    if load_word(arena, 1048552) != 0 or load_word(o, 876032) != 0:
        fail(arena)
        return 0
    if start > 858072 or d >= 2240 or count != choose(tag == 70, 3, 1):
        fail(arena)
        return 0
    if start + 40 + count * 8 > 858112:
        fail(arena)
        return 0
    i = 0
    while i < count:
        if load_word(o, start + 40 + i * 8) >= 2240:
            fail(arena)
            return 0
        i = i + 1
    kind = load_word(o, 858112 + load_word(o, start + 40) * 8)
    dest = load_word(o, 858112 + d * 8)
    sites = load_word(o, 1048544)
    if tag == 67:
        if sites >= 2 or kind != 65 or width != 260 or dest != 130 or d >= 2239:
            fail(arena)
            return 0
        if load_word(o, 858120 + d * 8) != 1:
            fail(arena)
            return 0
        store_word(o, 1048544, sites + 1)
        return sites
    if sites == 0:
        fail(arena)
        return 0
    if tag == 68 and kind == 130 and width == 128 and dest == 129:
        return 0
    if tag == 72 and (kind == 129 or kind == 130) and width == 128 and dest == 128:
        return 0
    if width == 0:
        if tag == 69 and kind == 130:
            return 0
        if tag == 71 and (kind == 129 or kind == 128):
            return 0
        if tag == 70 and kind == 129:
            other = load_word(o, 858112 + load_word(o, start + 48) * 8)
            size = load_word(o, 858112 + load_word(o, start + 56) * 8)
            if other == 128 and size == 65:
                return 0
    fail(arena)
    return 0
"""

# MOVZ x13, marker, LSL 16; LDR x14, [x13]; CMP x14, #0; guard EQ.
# x9 is the requested size. A successful allocation returns base, size,
# true, and marks the site used. An oversized one returns null, 0, false.
# x16 is the call-depth register and is never clobbered here.
LOWER = """
if tag == 67:
    load(o, arena, 9, 64 + load_word(arena, start), 0)
    emit(o, arena, 0xd2a0000d | ((165 + imm) << 5))
    emit(o, arena, 0xf94001ae)
    emit(o, arena, 0xf10001df)
    guard(o, arena, 0)
    emit(o, arena, 0xd2a0000a | (choose(imm == 0, 48, 16) << 5))
    emit(o, arena, 0xeb0a013f)
    emit(o, arena, 0x9a9f87eb)
    emit(o, arena, 0xd2a0000c | (choose(imm == 0, 176, 224) << 5))
    emit(o, arena, 0x9a9f918c)
    emit(o, arena, 0x9a9f9129)
    emit(o, arena, 0xf90001ab)
    save(o, arena, 12, d, 0)
    save(o, arena, 9, d, 1)
    save(o, arena, 11, d + 1, 0)
    save(o, arena, 31, d + 1, 1)
    return 0
if tag == 70:
    load(o, arena, 9, 64 + load_word(arena, start), 0)
    load(o, arena, 10, 64 + load_word(arena, start + 8), 0)
    load(o, arena, 13, 64 + load_word(arena, start + 16), 0)
    load(o, arena, 14, 64 + load_word(arena, start), 1)
    load(o, arena, 17, 64 + load_word(arena, start + 8), 1)
    emit(o, arena, 0xeb0e01bf)
    guard(o, arena, 9)
    emit(o, arena, 0xeb1101bf)
    guard(o, arena, 9)
    emit(o, arena, 0xb40000ed)
    emit(o, arena, 0x3940014e)
    emit(o, arena, 0x3900012e)
    emit(o, arena, 0x9100054a)
    emit(o, arena, 0x91000529)
    emit(o, arena, 0xf10005ad)
    emit(o, arena, 0x54ffff61)
    return 0
"""


def grammar():
    nodes = unit.grammar()
    names = {n.name: n for n in nodes}
    names["typ"].body.insert(0, ast.parse(f"if {eat('buffer')}:\n    return 130").body[0])
    for tag, token in enumerate(("buffer.try_new(", "borrow.mut(", "owner.drop(", "buffer.copy("), 67):
        names["opcode"].body.insert(0, ast.parse(f"if {eat(token)}:\n    return {tag}").body[0])
    bind.edit(nodes, "named_expression", "if width >= 256 and tag != 13:",
              "if width >= 256 and tag != 13 and (width != 260 or tag != 67):")
    bind.edit(nodes, "named_expression", "bulk_check(arena, o, start, tag, width, d, count)",
              """if load_word(o, 1048544) != 0:
        if tag == 35:
            tag = 72
        if tag == 36:
            tag = 71
    if tag >= 67:
        imm = owner_shape(arena, o, start, tag, width, d, count)
    else:
        bulk_check(arena, o, start, tag, width, d, count)""")
    return nodes


def backend():
    nodes = unit.backend()
    bind.edit(nodes, "index_rows", "tag > 66", "tag > 72")
    bind.edit(nodes, "lower", "if tag == 35:", "if tag == 35 or tag == 68 or tag == 72:")
    bind.edit(nodes, "lower", "if tag == 36:", "if tag == 36 or tag == 69 or tag == 71:")
    names = {n.name: n for n in nodes}
    names["valid"].body[:0] = ast.parse("""
if tag == 67:
    return choose(width == 260 and count == 1 and imm <= 1, 1, 0)
if tag == 68 or tag == 72:
    return choose(width == 128 and count == 1 and imm == 0, 1, 0)
if tag == 69 or tag == 70 or tag == 71:
    return choose(width == 0 and count == choose(tag == 70, 3, 1) and imm == 0, 1, 0)
""").body
    names["lower"].body[6:6] = ast.parse(LOWER).body
    return nodes


def helpers():
    keep = {"local_request", "local_effects", "local_integer", "local_tag", "local_valid",
            "index_slots", "index_header", "return_count", "return_kind", "result_width",
            "result_bundle", "result_ret", "result_tag", "signed_export", "signed_tag"}
    nodes = [n for n in unit.stages()[1] if n.name in keep]
    names = {n.name: n for n in nodes}
    names["local_effects"].body.insert(0, ast.parse(
        f"if {eat(') effects(alloc,read,write,trap)')}:\n    return 0").body[0])
    bind.edit(nodes, "return_count", "width <= 259", "width <= 260")
    bind.edit(nodes, "return_kind", "return width", """if width == 260:
        return choose(i == 0, 130, 1)
    return width""")
    bind.edit(nodes, "result_bundle", "if return_kind(width, 0) != kind", """if kind == 130:
        width = 260
    if return_kind(width, 0) != kind""")
    return nodes


def assembly():
    entry = src.ENTRY.replace("    k = widen(read(o, w))", """    if local_request(o) != 0:
        return INVALID
    store_word(w, 1048560, 0)
    store_word(w, 1048544, 0)
    k = widen(read(o, w))
    if k > 858112:
        k = widen(named_read(o, w))""").replace("m > 786432", "m > 1040384")
    startup = entry + TAIL + "\n" + src.cold.START[src.cold.START.index("def headers("):]
    nodes = [*ast.parse(startup).body, *ast.parse(src.compose.MAIN).body[1:3],
             *src.frontend_nodes(), *grammar(), *backend(), *ast.parse(src.cold.ASSEMBLE).body,
             *src.runtime_nodes(), *helpers()]
    need(len(nodes) == len({n.name for n in nodes}) <= 192, "bounded owner tool")
    code = ast.unparse(ast.fix_missing_locations(ast.Module(body=nodes, type_ignores=[])))
    return src.compact(src.cold.author.source(text=code, module="selfhost_exec"))
