# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Author a bounded, monomorphic call inliner in HIA. No sample programs are read."""
import ast
from hashlib import sha256
from pathlib import Path
import runpy
import sys

# w[0:64] holds input cursor, output length, number of functions, common
# width, module token, next emitted SSA index and two spare words.
# Each function has a 768-byte slice from offset 128. A slice stores
# name, parameter, body, active, visited, local count, caller, resume PC
# followed by at most 40 pairs of local name and emitted SSA index.
BODY = r'''
def inline(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(w) < 8192 or length(o) < 16384:
        return NO_SPACE
    if length(s) > 8192:
        return INVALID
    store_word(w, 0, 0)
    store_word(w, 8, 0)
    store_word(w, 16, 0)
    store_word(w, 24, 0)
    store_word(w, 40, 2)
    root = scan(s, w)
    if root == 0:
        return INVALID
    header(s, o, w, root)
    if enter(w, root, 0, 1) == 0:
        return INVALID
    f = root
    ticks = 0
    while ticks < 80:
        if take(s, w, "  ret(") == 1:
            result = resolve(s, w, f, ident(s, w))
            if result == 0 or take(s, w, ")\nend\n") == 0:
                return INVALID
            store_word(w, f+24, 0)
            f = load_word(w, f+48)
            if f == 0:
                if reached(w) == 0:
                    return INVALID
                emit(o, w, "  ret(")
                atom(o, w, result)
                emit(o, w, ")\nend\n")
                return load_word(w, 8)
            store_word(w, 0, load_word(w, f+56))
            store_word(w, f+56+16*load_word(w, f+40), result)
        else:
            f = statement(s, o, w, f)
            if f == 0:
                return INVALID
        ticks = ticks + 1
    return INVALID

def reached(w:mutbuf) -> u64:
    i = 0
    while i < load_word(w, 16):
        if load_word(w, 160+768*i) != 1:
            return 0
        i = i + 1
    return 1

def named(s:readbuf, w:mutbuf, name:u64) -> u64:
    i = 0
    while i < load_word(w, 16):
        slot = 128 + 768*i
        if same(s, name, load_word(w, slot)) == 1:
            return slot
        i = i + 1
    return 0

def scan(s:readbuf, w:mutbuf) -> u64:
    if take(s, w, "hia-asm.v1 hepta.hia.program.v8 ") == 0 and take(s, w, "hia-asm.v1 hepta.hia.program.v9 ") == 0:
        return 0
    module = ident(s, w)
    if module == 0 or take(s, w, "\nexports(") == 0:
        return 0
    store_word(w, 32, module)
    export = ident(s, w)
    if export == 0 or take(s, w, ")\n") == 0:
        return 0
    i = 0
    while load_word(w, 0) < length(s):
        if i == 8 or signature(s, w, 128 + 768*i) == 0:
            return 0
        while take(s, w, "\nend\n") == 0:
            j = load_word(w, 0)
            if j >= length(s):
                return 0
            store_word(w, 0, j + 1)
        i = i + 1
        store_word(w, 16, i)
    return named(s, w, export)

def signature(s:readbuf, w:mutbuf, f:u64) -> u64:
    if take(s, w, "fn ") == 0:
        return 0
    name = ident(s, w)
    if name == 0 or named(s, w, name) != 0 or take(s, w, "(") == 0:
        return 0
    param = 0
    typ = 0
    if take(s, w, ")") == 0:
        param = ident(s, w)
        if param == 0 or take(s, w, ":") == 0:
            return 0
        typ = scalar(s, w)
        if typ == 0 or take(s, w, ")") == 0:
            return 0
    if take(s, w, " -> (") == 0:
        return 0
    result = scalar(s, w)
    if result == 0 or (param != 0 and typ != result):
        return 0
    if load_word(w, 24) != 0 and load_word(w, 24) != result:
        return 0
    store_word(w, 24, result)
    if take(s, w, ") effects() entry(") == 0:
        return 0
    label = ident(s, w)
    if take(s, w, ")\nblock ") == 0 or same(s, label, ident(s, w)) == 0:
        return 0
    if take(s, w, "(") == 0:
        return 0
    if param != 0:
        if same(s, param, ident(s, w)) == 0 or take(s, w, ":") == 0 or scalar(s, w) != typ:
            return 0
    if take(s, w, ")\n") == 0:
        return 0
    store_word(w, f, name)
    store_word(w, f+8, param)
    store_word(w, f+16, load_word(w, 0))
    store_word(w, f+24, 0)
    store_word(w, f+32, 0)
    return 1

def enter(w:mutbuf, f:u64, parent:u64, arg:u64) -> u64:
    if f == 0 or load_word(w, f+24) == 1:
        return 0
    param = load_word(w, f+8)
    if parent != 0 and param == 0:
        return 0
    store_word(w, 0, load_word(w, f+16))
    store_word(w, f+24, 1)
    store_word(w, f+32, 1)
    store_word(w, f+40, 0)
    store_word(w, f+48, parent)
    if param != 0:
        store_word(w, f+40, 1)
        store_word(w, f+64, param)
        store_word(w, f+72, arg)
    return f

def resolve(s:readbuf, w:mutbuf, f:u64, name:u64) -> u64:
    i = 0
    while i < load_word(w, f+40):
        if same(s, name, load_word(w, f+64+i*16)) == 1:
            return load_word(w, f+72+i*16)
        i = i + 1
    return 0

def add(w:mutbuf, f:u64, name:u64, ref:u64) -> u64:
    count = load_word(w, f+40)
    if count >= 40:
        return 0
    store_word(w, f+64+16*count, name)
    store_word(w, f+72+16*count, ref)
    store_word(w, f+40, count + 1)
    return f

def atom(o:mutbuf, w:mutbuf, ref:u64) -> u64:
    pos = load_word(w, 8)
    store(o, pos, 118)
    store(o, pos+1, 65 + (ref >> 4))
    store(o, pos+2, 65 + (ref & 15))
    store_word(w, 8, pos+3)
    return 1

def symbol(s:readbuf, o:mutbuf, w:mutbuf, f:u64) -> u64:
    if load_word(w, 24) == 8:
        emit(o, w, "lift_")
    return copy_name(s, o, w, load_word(w, f))

def header(s:readbuf, o:mutbuf, w:mutbuf, root:u64) -> u64:
    emit(o, w, "hia-asm.v2 hepta.hia.program.v8 ")
    emit(o, w, "abi_")
    copy_name(s, o, w, load_word(w, 32))
    emit(o, w, "_from")
    kind = load_word(w, 24)
    param = load_word(w, root+8)
    if param == 0:
        emit(o, w, "_void")
    else:
        write_type(o, w, kind)
    emit(o, w, "_to")
    write_type(o, w, kind)
    emit(o, w, "\nexports(")
    symbol(s, o, w, root)
    emit(o, w, ")\nfn ")
    symbol(s, o, w, root)
    emit(o, w, "(")
    if param != 0:
        if kind == 8:
            emit(o, w, "x:u32")
        else:
            emit(o, w, "vAB:u32")
    emit(o, w, ") -> (u32) effects() entry(b)\n")
    emit(o, w, "block b(*)\n  mask:u32 = const ")
    emit(o, w, "255\n")
    if param != 0 and kind == 8:
        emit(o, w, "  vAB:u32 = bit.and(x,mask)\n")
    return 1

def statement(s:readbuf, o:mutbuf, w:mutbuf, f:u64) -> u64:
    if take(s, w, "  ") == 0:
        return 0
    name = ident(s, w)
    if name == 0 or resolve(s, w, f, name) != 0:
        return 0
    if take(s, w, ":") == 0 or scalar(s, w) != load_word(w, 24) or take(s, w, " = ") == 0:
        return 0
    if take(s, w, "call(") == 1:
        arg = resolve(s, w, f, ident(s, w))
        if arg == 0 or take(s, w, ') {"function":"') == 0:
            return 0
        target = named(s, w, ident(s, w))
        if target == 0 or take(s, w, '"}\n') == 0 or add(w, f, name, 0) == 0:
            return 0
        store_word(w, f+56, load_word(w, 0))
        return enter(w, target, f, arg)
    ref = load_word(w, 40)
    if ref > 81:
        return 0
    emit(o, w, "  ")
    atom(o, w, ref)
    emit(o, w, ":u32 = ")
    if take(s, w, 'const() {"value":') == 1:
        emit(o, w, "const ")
        if literal(s, o, w, load_word(w, 24)) == 0 or take(s, w, "}\n") == 0:
            return 0
        emit(o, w, "\n")
    else:
        if binary(s, o, w, f) == 0:
            return 0
        if load_word(w, 24) == 8:
            emit(o, w, "  ")
            atom(o, w, ref+1)
            emit(o, w, ":u32 = bit.and(")
            atom(o, w, ref)
            emit(o, w, ",mask)\n")
            ref = ref + 1
    store_word(w, 40, ref+1)
    return add(w, f, name, ref)

def binary(s:readbuf, o:mutbuf, w:mutbuf, f:u64) -> u64:
    if take(s, w, "int.add.wrap(") == 1:
        emit(o, w, "int.add.wrap(")
    elif take(s, w, "int.sub.wrap(") == 1:
        emit(o, w, "int.sub.wrap(")
    elif take(s, w, "int.mul.wrap(") == 1:
        emit(o, w, "int.mul.wrap(")
    else:
        return 0
    x = resolve(s, w, f, ident(s, w))
    if x == 0 or take(s, w, ",") == 0:
        return 0
    y = resolve(s, w, f, ident(s, w))
    if y == 0 or take(s, w, ")\n") == 0:
        return 0
    atom(o, w, x)
    emit(o, w, ",")
    atom(o, w, y)
    return emit(o, w, ")\n")
'''


def generate(root, prev):
    path = prev/"author.py"
    if sha256(path.read_bytes()).hexdigest() != "67aa71bd34717430fe30da69a641eda624773d13786269eebdf622ed5373171c":
        raise ValueError("u8 author")
    previous = runpy.run_path(str(path))
    helpers = {"read_part", "take", "emit", "copy_span", "copy_name", "letter",
               "ident", "same", "scalar", "literal", "write_type"}
    tree = ast.parse(BODY)
    tree.body.extend(n for n in ast.parse(previous["BODY"]).body if n.name in helpers)
    sys.path[:0] = [str(root/"experiments/hia_a64_self"), str(root)]
    from author import source
    return source(text=ast.unparse(ast.fix_missing_locations(previous["Pack"]().visit(tree))),
                  module="selfhost_exec")


if __name__ == "__main__":
    sys.stdout.buffer.write(generate(*(Path(s).resolve(strict=True) for s in sys.argv[1:])))
