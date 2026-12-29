"""Retain local HIA type identities in a private parser scratch interval.

While reading, o[0:858112] is the packet. After reading, compile() repurposes
o[858112:] as its original scratch area. No packet format or ABI changes.
"""
import ast
from qualify_arm import need

# The original parser intentionally conflates both buffer types (128 bits)
# and both 64-bit integer types. Retain four distinct tags until row emission.
RULES = """
def kind_width(kind:u64) -> u64:
    if kind == 129:
        return 128
    if kind == 65:
        return 64
    return kind

def declare_slot(arena:mutbuf, o:mutbuf, slot:u64, kind:u64) -> u64:
    if slot >= 2240:
        fail(arena)
        return 0
    old = load_word(o, 858112 + slot * 8)
    if old != 0 and old != kind:
        fail(arena)
        return 0
    store_word(o, 858112 + slot * 8, kind)
    return 0

def check_copy(arena:mutbuf, o:mutbuf, start:u64, count:u64) -> u64:
    if count != 5 or start > 858032 or load_word(arena, 1048552) != 0:
        fail(arena)
        return 0
    index = 0
    while index < 5:
        slot = load_word(o, start + 40 + index * 8)
        if slot >= 2240:
            fail(arena)
            return 0
        kind = load_word(o, 858112 + slot * 8)
        if kind != choose(index == 0, 129, choose(index == 1, 128, 65)):
            fail(arena)
            return 0
        index = index + 1
    return 0
"""


def retain_kinds(nodes):
    rules = {n.name: n for n in nodes}

    def replace(key, old, new):
        raw = ast.unparse(rules[key])
        need(raw.count(old) == 1, "reader grammar " + key)
        rules[key] = ast.parse(raw.replace(old, new)).body[0]

    replace("read", "if length(o) - start < 40:", "if start > 858072:")
    replace("append", "if length(o) - at < 8:", "if at > 858104:")
    replace("typ", "112654349006189, 0, 0, 0) == 1:\n        return 128",
                   "112654349006189, 0, 0, 0) == 1:\n        return 129")
    replace("typ", "435845428085, 0, 0, 0) == 1:\n        return 64",
                   "435845428085, 0, 0, 0) == 1:\n        return 65")
    replace("fn", "number = decimal(arena)", "fill_range(o, 858112, 17920, 0)\n    number = decimal(arena)")
    replace("fn", "result = typ(arena)", "result = kind_width(typ(arena))")
    replace("params", "typ(arena)", "kind = typ(arena)\n        declare_slot(arena, o, ident, kind)")
    replace("expression", "width = typ(arena)",
            "kind = typ(arena)\n        declare_slot(arena, o, d, kind)\n        width = kind_width(kind)")
    replace("expression", "imm = 0", "if tag == 34:\n        check_copy(arena, o, start, count)\n    imm = 0")
    return [*rules.values(), *ast.parse(RULES).body]
