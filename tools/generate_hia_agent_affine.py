"""Author the resident HIA LEA + MOVZX producer. No host-side object generation.

The frame consists of the native name and truth table (392 bytes), then the
explicit multiplier and bias as u64 little-endian values. The HIA producer
checks all entries before it emits a single byte.
"""
from __future__ import annotations

import ast

from tools.generate_hia_scalar_leaf_native import source_program as base_program


ENTRY = """
def affine_leaf(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(o) < 4096 or length(w) < 4096:
        return 4294967293
    if length(s) != 408:
        return 4294967295
    namesize = word(s, 0)
    if namesize == 0 or namesize > 128:
        return 4294967295
    i = 0
    while i < namesize:
        if name_character(byte(s, 8 + i), choose(i == 0, 1, 0)) == 0:
            return 4294967295
        i = i + 1
    if reserved_name(s, 8, namesize) != 0:
        return 4294967295
    while i < 128:
        if byte(s, 8 + i) != 0:
            return 4294967295
        i = i + 1
    factor = word(s, 392)
    bias = word(s, 400)
    if bias > 255:
        return 4294967295
    sib = 0
    if factor == 2:
        sib = 63
    elif factor == 3:
        sib = 127
    elif factor == 5:
        sib = 191
    elif factor == 9:
        sib = 255
    else:
        return 4294967295
    x = 0
    while x < 256:
        if byte(s, 136 + x) != ((x * factor + bias) & 255):
            return 4294967295
        x = x + 1
    zero(o, 0, 64)
    put(w, 0, 64)
    emit(o, w, 141)
    emit(o, w, 68)
    emit(o, w, sib)
    emit(o, w, bias)
    emit(o, w, 15)
    emit(o, w, 182)
    emit(o, w, 192)
    emit(o, w, 195)
    return object_file(s, o, w)
"""


def source_program():
    # Retain the original ELF section writer and export rules. Only the
    # location of the length and name changes in this fixed-size frame.
    include = {"word", "emit", "out_word", "put", "get", "zero", "out_n",
               "section", "object_file", "reserved_name", "section_names", "name_character"}
    helpers = [fn for fn in ast.parse(base_program()).body if fn.name in include]
    if {fn.name for fn in helpers} != include:
        raise ValueError("missing common HIA leaf primitive")
    writer = next(fn for fn in helpers if fn.name == "object_file")
    offsets = {"namesize":"word(s, 0)", "nameat":"8"}
    for node in writer.body:
        if isinstance(node, ast.Assign) and node.targets[0].id in offsets:
            node.value = ast.parse(offsets.pop(node.targets[0].id), mode="eval").body
    if offsets:
        raise ValueError("missing name field")
    return ENTRY + "\n\n".join(ast.unparse(fn) for fn in helpers) + "\n"
