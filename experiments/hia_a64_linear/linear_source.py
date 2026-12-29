"""Emit HIA resource checks for the two one-shot workspace allocation sites."""
from __future__ import annotations

import ast
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "hia_a64_owner")]
import owner_source as owner
from owner_source import src, bind, need, eat

# Parser scratch immediately after the named SSA table. Slots and handles
# are 1-based, 0 means none. 955392 holds the live owner, 955400 the flag
# returned by try_new, 955408 its live child, 955416 the other borrowed view,
# 955424 its suspended parent, 955432 the first slot in this closed block,
# 955440 pending owner edges and 955448 the function allocation permission.
# The table at 956416 records destination owner position + 2, or 1 if a
# non-owner predecessor has already been seen. It has 256 words.
CHECK = """
def linear_edge(o:mutbuf, target:u64, at:u64, count:u64, handle:u64) -> u64:
    if target >= 256 or count > 64:
        return 0
    pointer = 956416 + target * 8
    old = load_word(o, pointer)
    if handle == 0:
        if old > 1:
            return 0
        store_word(o, pointer, 1)
        return 1
    if count == 0 or old != 0 or target <= load_word(o, 876088):
        return 0
    if load_word(o, at + (count - 1) * 8) + 1 != handle:
        return 0
    i = 0
    while i + 1 < count:
        if load_word(o, at + i * 8) + 1 == handle:
            return 0
        i = i + 1
    store_word(o, pointer, count + 1)
    store_word(o, 955440, load_word(o, 955440) + 1)
    return 1

def linear_block(o:mutbuf, ident:u64, at:u64, count:u64) -> u64:
    if ident >= 256 or count > 64 or count > load_word(o, 876080):
        return 0
    if load_word(o, 955392) != 0 or load_word(o, 955408) != 0 or load_word(o, 955416) != 0:
        return 0
    floor = load_word(o, 876080) - count
    store_word(o, 955432, floor)
    expected = load_word(o, 956416 + ident * 8)
    i = 0
    while i < count:
        slot = load_word(o, at + 8 * i)
        if slot != floor + i or slot >= 2240:
            return 0
        if load_word(o, 858112 + slot * 8) == 130:
            if i + 1 != count or expected != count + 1 or load_word(o, 955440) == 0:
                return 0
            store_word(o, 955392, slot + 1)
            store_word(o, 955440, load_word(o, 955440) - 1)
        i = i + 1
    if expected > 1 and load_word(o, 955392) == 0:
        return 0
    return 1

def linear_args(o:mutbuf, tag:u64, at:u64, count:u64, d:u64) -> u64:
    floor = load_word(o, 955432)
    i = 0
    while i < count:
        slot = load_word(o, at + i * 8)
        if slot < floor or slot >= 2240 or slot + 1 == load_word(o, 955424):
            return 0
        kind = load_word(o, 858112 + slot * 8)
        if kind == 0 or (tag >= 6 and d != 0 and slot >= d):
            return 0
        if kind == 130:
            if slot + 1 != load_word(o, 955392):
                return 0
            if tag != 5 and tag != 68 and tag != 69 and tag != 72:
                return 0
        if kind == 129 and tag == 13:
            j = 0
            while j < i:
                if slot == load_word(o, at + j * 8):
                    return 0
                j = j + 1
        i = i + 1
    return 1

def linear_transition(o:mutbuf, tag:u64, id:u64, d:u64) -> u64:
    owner = load_word(o, 955392)
    child = load_word(o, 955408)
    extra = load_word(o, 955416)
    if tag == 67:
        if owner != 0 or child != 0 or extra != 0:
            return 0
        store_word(o, 955392, d + 1)
        store_word(o, 955400, d + 2)
        return 1
    if tag == 68 or tag == 72:
        if owner == id + 1:
            if child != 0:
                return 0
            store_word(o, 955408, d + 1)
            return 1
        if tag != 72 or extra != 0 or child == id + 1:
            return 0
        store_word(o, 955416, d + 1)
        store_word(o, 955424, id + 1)
        return 1
    if tag == 69:
        if id + 1 != owner or child != 0:
            return 0
        store_word(o, 955392, 0)
        store_word(o, 955400, 0)
    elif tag == 71:
        if child == id + 1:
            store_word(o, 955408, 0)
        elif extra == id + 1:
            store_word(o, 955416, 0)
            store_word(o, 955424, 0)
        else:
            return 0
    else:
        return choose(tag == 70, 1, 0)
    store_word(o, 858112 + id * 8, 0)
    return 1

def linear_row(o:mutbuf, start:u64) -> u64:
    tag = load_word(o, start)
    if tag == 1:
        return 1
    if load_word(o, 955448) == 0:
        return choose(tag < 67, 1, 0)
    d = load_word(o, start + 8)
    next_block = load_word(o, start + 16)
    split = load_word(o, start + 24)
    count = load_word(o, start + 32)
    at = start + 40
    if count > 129 or at + 8 * count > 858112:
        return 0
    if tag == 2:
        return linear_block(o, d, at, count)
    if linear_args(o, tag, at, count, d) == 0:
        return 0
    if tag >= 67:
        if count == 0:
            return 0
        return linear_transition(o, tag, load_word(o, at), d)
    if tag == 66:
        store_word(o, 955392, 0)
        store_word(o, 955400, 0)
        store_word(o, 955408, 0)
        store_word(o, 955416, 0)
        store_word(o, 955424, 0)
        return 1
    if tag >= 6:
        return 1
    if load_word(o, 955408) != 0 or load_word(o, 955416) != 0:
        return 0
    handle = load_word(o, 955392)
    if tag == 3:
        return choose(handle == 0, 1, 0)
    if tag == 4 and handle == 0:
        return linear_edge(o, d, at, count, 0)
    if tag != 5 or split >= count:
        return 0
    if handle != 0 and load_word(o, 955400) != load_word(o, at) + 1:
        return 0
    if linear_edge(o, d, at + 8, split, handle) == 0:
        return 0
    if linear_edge(o, next_block, at + 8 + 8 * split, count - split - 1, handle) == 0:
        return 0
    store_word(o, 955392, 0)
    store_word(o, 955400, 0)
    return 1
"""


def grammar():
    nodes = owner.grammar()
    bind.edit(nodes, "named_fn", "fill_range(o, 858112, 17920, 0)",
              "fill_range(o, 955392, 3072, 0)\n    fill_range(o, 858112, 17920, 0)")
    bind.edit(nodes, "named_read", "if active != 1 or load_word(o, 876032) != 0:",
              "if active != 1 or load_word(o, 876032) != 0 or load_word(o, 955440) != 0:")
    bind.edit(nodes, "named_read", "rows = rows + 1", """if load_word(arena, 1048552) != 0:
                return INVALID
            if linear_row(o, start) == 0:
                return INVALID
            rows = rows + 1""")
    return nodes


def helpers():
    nodes = owner.helpers()
    bind.edit(nodes, "local_effects", "def local_effects(arena: mutbuf)",
              "def local_effects(arena: mutbuf, o: mutbuf)")
    token = eat(") effects(alloc,read,write,trap)")
    bind.edit(nodes, "local_effects", "if "+token+":", "if "+token+":\n        store_word(o, 955448, 1)")
    bind.edit(nodes, "result_width", "local_effects(arena)", "local_effects(arena, o)")
    return nodes


def assembly():
    entry = src.ENTRY.replace("    k = widen(read(o, w))", """    if local_request(o) != 0:
        return INVALID
    store_word(w, 1048560, 0)
    store_word(w, 1048544, 0)
    k = widen(read(o, w))
    if k > 858112:
        k = widen(named_read(o, w))""").replace("m > 786432", "m > 1040384")
    startup = entry + owner.TAIL + "\n" + src.cold.START[src.cold.START.index("def headers("):]
    nodes = [*ast.parse(startup).body, *ast.parse(src.compose.MAIN).body[1:3],
             *src.frontend_nodes(), *grammar(), *owner.backend(), *ast.parse(src.cold.ASSEMBLE).body,
             *src.runtime_nodes(), *helpers(), *ast.parse(CHECK).body]
    need(len(nodes) == len({n.name for n in nodes}) <= 192, "bounded lifetime tool")
    code = ast.unparse(ast.fix_missing_locations(ast.Module(body=nodes, type_ignores=[])))
    return src.compact(src.cold.author.source(text=code, module="selfhost_exec"))
