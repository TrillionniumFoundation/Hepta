# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Optional typed HIA author source. Never reads the input programs."""
import ast
from pathlib import Path
import sys

BODY = r'''
def lower(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(o) < 65536 or length(w) < 1024:
        return NO_SPACE
    if length(s) > 8192:
        return INVALID
    store_word(w, 0, 0)
    store_word(w, 8, 0)
    store_word(w, 16, 0)
    if signature(s, w) == 0:
        return INVALID
    header(s, o, w)
    steps = 0
    while steps <= 40:
        if take(s, w, "  ret(") == 1:
            name = ident(s, w)
            if name == 0 or lookup(s, w, name) != load_word(w, 32):
                return INVALID
            if take(s, w, ")\nend\n") == 0 or load_word(w, 0) != length(s):
                return INVALID
            emit(o, w, "  ret(v_")
            copy_name(s, o, w, name)
            emit(o, w, ")\nend\n")
            return load_word(w, 8)
        if steps == 40 or statement(s, o, w) == 0:
            return INVALID
        steps = steps + 1
    return INVALID

def read_part(s:readbuf, p:u64, n:u64) -> u64:
    if n >= 8:
        return load_word(s, p)
    t = 0
    while n > 0:
        n = n - 1
        t = (t << 8) | byte(s, p + n)
    return t

def take(s:readbuf, w:mutbuf, n:u64, a:u64, b:u64, c:u64, d:u64) -> u64:
    p = load_word(w, 0)
    if p + n > length(s) or read_part(s, p, n) != a:
        return 0
    if n > 8 and read_part(s, p + 8, n - 8) != b:
        return 0
    if n > 16 and read_part(s, p + 16, n - 16) != c:
        return 0
    if n > 24 and read_part(s, p + 24, n - 24) != d:
        return 0
    store_word(w, 0, p + n)
    return 1

def emit(o:mutbuf, w:mutbuf, n:u64, a:u64, b:u64, c:u64, d:u64) -> u64:
    p = load_word(w, 8)
    store_word(o, p, a)
    store_word(o, p + 8, b)
    store_word(o, p + 16, c)
    store_word(o, p + 24, d)
    store_word(w, 8, p + n)
    return 1

def copy_span(s:readbuf, o:mutbuf, w:mutbuf, p:u64, n:u64) -> u64:
    at = load_word(w, 8)
    j = 0
    while j < n:
        store(o, at + j, byte(s, p + j))
        j = j + 1
    store_word(w, 8, at + n)
    return n

def copy_name(s:readbuf, o:mutbuf, w:mutbuf, name:u64) -> u64:
    return copy_span(s, o, w, name >> 8, name & 255)

def letter(ch:u64) -> bool:
    return (ch >= 65 and ch <= 90) or (ch >= 97 and ch <= 122) or ch == 95

def ident(s:readbuf, w:mutbuf) -> u64:
    p = load_word(w, 0)
    if p >= length(s) or letter(byte(s, p)) == False:
        return 0
    j = p + 1
    while j < length(s):
        ch = byte(s, j)
        if letter(ch) == False and (ch < 48 or ch > 57):
            store_word(w, 0, j)
            return (p << 8) | (j - p)
        j = j + 1
        if j - p > 48:
            return 0
    return 0

def same(s:readbuf, x:u64, y:u64) -> u64:
    if x == 0 or y == 0 or (x & 255) != (y & 255):
        return 0
    j = 0
    while j < (x & 255):
        if byte(s, (x >> 8) + j) != byte(s, (y >> 8) + j):
            return 0
        j = j + 1
    return 1

def lookup(s:readbuf, w:mutbuf, name:u64) -> u64:
    j = 0
    while j < load_word(w, 16):
        if same(s, name, load_word(w, 128 + 16*j)) == 1:
            return load_word(w, 136 + 16*j)
        j = j + 1
    return 0

def define(s:readbuf, w:mutbuf, name:u64, kind:u64) -> u64:
    n = load_word(w, 16)
    if name == 0 or kind == 0 or n >= 46 or lookup(s, w, name) != 0:
        return 0
    store_word(w, 128 + n*16, name)
    store_word(w, 136 + n*16, kind)
    store_word(w, 16, n + 1)
    return 1

def scalar(s:readbuf, w:mutbuf) -> u64:
    if take(s, w, "u8") == 1:
        return 8
    if take(s, w, "u32") == 1:
        return 32
    return 0

def signature(s:readbuf, w:mutbuf) -> u64:
    if take(s, w, "hia-asm.v2 hepta.hia.program.v8 ") == 0:
        return 0
    mod = ident(s, w)
    if mod == 0 or take(s, w, "\n") == 0:
        return 0
    store_word(w, 40, mod)
    export = 0
    if take(s, w, "exports(") == 1:
        export = ident(s, w)
        if export == 0 or take(s, w, ")\n") == 0:
            return 0
    if take(s, w, "fn ") == 0:
        return 0
    name = ident(s, w)
    if name == 0 or (export != 0 and same(s, export, name) == 0):
        return 0
    store_word(w, 24, name)
    if take(s, w, "(") == 0 or arglist(s, w) == 0:
        return 0
    store_word(w, 48, load_word(w, 16))
    if take(s, w, " -> (") == 0:
        return 0
    kind = scalar(s, w)
    if kind == 0 or take(s, w, ") effects() entry(") == 0:
        return 0
    store_word(w, 32, kind)
    label = ident(s, w)
    if label == 0 or take(s, w, ")\nblock ") == 0:
        return 0
    if same(s, label, ident(s, w)) == 0 or take(s, w, "(*)\n") == 0:
        return 0
    return 1

def arglist(s:readbuf, w:mutbuf) -> u64:
    while load_word(w, 16) < 6:
        name = ident(s, w)
        if take(s, w, ":") == 0:
            return 0
        kind = scalar(s, w)
        if define(s, w, name, kind) == 0:
            return 0
        if take(s, w, ")") == 1:
            return 1
        if take(s, w, ",") == 0:
            return 0
    return 0

def write_type(o:mutbuf, w:mutbuf, kind:u64) -> u64:
    if kind == 8:
        return emit(o, w, "_u8")
    return emit(o, w, "_u32")

def symbol(s:readbuf, o:mutbuf, w:mutbuf) -> u64:
    emit(o, w, "port_")
    copy_name(s, o, w, load_word(w, 24))
    return emit(o, w, "_u32")

def header(s:readbuf, o:mutbuf, w:mutbuf) -> u64:
    emit(o, w, "hia-asm.v2 hepta.hia.program.v8 ")
    emit(o, w, "abi_")
    copy_name(s, o, w, load_word(w, 40))
    emit(o, w, "_from")
    n = load_word(w, 48)
    j = 0
    while j < n:
        write_type(o, w, load_word(w, 136 + j*16))
        j = j + 1
    emit(o, w, "_to")
    write_type(o, w, load_word(w, 32))
    emit(o, w, "\nexports(")
    symbol(s, o, w)
    emit(o, w, ")\nfn ")
    symbol(s, o, w)
    emit(o, w, "(")
    j = 0
    while j < n:
        if j != 0:
            emit(o, w, ",")
        if load_word(w, 136 + j*16) == 8:
            emit(o, w, "a_")
        else:
            emit(o, w, "v_")
        copy_name(s, o, w, load_word(w, 128 + j*16))
        emit(o, w, ":u32")
        j = j + 1
    emit(o, w, ") -> (u32) effects() entry(b)\n")
    emit(o, w, "block b(*)\n  mask:u32 = const ")
    emit(o, w, "255\n")
    j = 0
    while j < n:
        if load_word(w, 136 + j*16) == 8:
            name = load_word(w, 128 + j*16)
            emit(o, w, "  v_")
            copy_name(s, o, w, name)
            emit(o, w, ":u32 = bit.and(a_")
            copy_name(s, o, w, name)
            emit(o, w, ",mask)\n")
        j = j + 1
    return 1

def opcode(s:readbuf, w:mutbuf) -> u64:
    if take(s, w, "const ") == 1:
        return 1
    if take(s, w, "int.add.wrap(") == 1:
        return 2
    if take(s, w, "int.sub.wrap(") == 1:
        return 3
    if take(s, w, "int.mul.wrap(") == 1:
        return 4
    if take(s, w, "bit.and(") == 1:
        return 5
    if take(s, w, "bit.or(") == 1:
        return 6
    if take(s, w, "bit.xor(") == 1:
        return 7
    if take(s, w, "compare.lt(") == 1:
        return 8
    if take(s, w, "compare.le(") == 1:
        return 9
    if take(s, w, "compare.gt(") == 1:
        return 10
    if take(s, w, "compare.ge(") == 1:
        return 11
    if take(s, w, "compare.eq(") == 1:
        return 12
    if take(s, w, "compare.ne(") == 1:
        return 13
    if take(s, w, "select(") == 1:
        return 14
    return 0

def statement(s:readbuf, o:mutbuf, w:mutbuf) -> u64:
    if take(s, w, "  ") == 0:
        return 0
    dest = ident(s, w)
    if dest == 0 or take(s, w, ":") == 0:
        return 0
    kind = scalar(s, w)
    if kind == 0 and take(s, w, "bool") == 1:
        kind = 1
    if kind == 0 or take(s, w, " = ") == 0:
        return 0
    start = load_word(w, 0)
    tag = opcode(s, w)
    if tag == 0:
        return 0
    narrow = kind == 8 and tag >= 2 and tag <= 4
    if narrow:
        emit(o, w, "  t_")
    else:
        emit(o, w, "  v_")
    copy_name(s, o, w, dest)
    if kind == 1:
        emit(o, w, ":bool = ")
    else:
        emit(o, w, ":u32 = ")
    copy_span(s, o, w, start, load_word(w, 0) - start)
    if tag == 1:
        if literal(s, o, w, kind) == 0:
            return 0
    else:
        if operands(s, o, w, kind, tag) == 0:
            return 0
    if take(s, w, "\n") == 0 or define(s, w, dest, kind) == 0:
        return 0
    emit(o, w, "\n")
    if narrow:
        emit(o, w, "  v_")
        copy_name(s, o, w, dest)
        emit(o, w, ":u32 = bit.and(t_")
        copy_name(s, o, w, dest)
        emit(o, w, ",mask)\n")
    return 1

def literal(s:readbuf, o:mutbuf, w:mutbuf, kind:u64) -> u64:
    p = load_word(w, 0)
    if kind == 1 or p >= length(s):
        return 0
    j = p
    value = 0
    while j < length(s) and byte(s, j) >= 48 and byte(s, j) <= 57:
        value = 10*value + byte(s, j) - 48
        if value > 4294967295 or (kind == 8 and value > 255):
            return 0
        j = j + 1
    if j == p or (j - p > 1 and byte(s, p) == 48):
        return 0
    store_word(w, 0, j)
    return copy_span(s, o, w, p, j - p)

def operand(s:readbuf, o:mutbuf, w:mutbuf) -> u64:
    name = ident(s, w)
    if name == 0:
        return 0
    emit(o, w, "v_")
    copy_name(s, o, w, name)
    return lookup(s, w, name)

def operands(s:readbuf, o:mutbuf, w:mutbuf, kind:u64, tag:u64) -> u64:
    if tag == 14:
        if operand(s, o, w) != 1 or take(s, w, ",") == 0:
            return 0
        emit(o, w, ",")
    x = operand(s, o, w)
    if x < 8 or take(s, w, ",") == 0:
        return 0
    emit(o, w, ",")
    y = operand(s, o, w)
    if x != y or take(s, w, ")") == 0:
        return 0
    emit(o, w, ")")
    if tag >= 8 and tag <= 13:
        if kind != 1:
            return 0
    else:
        if kind != x:
            return 0
    return 1
'''


class Pack(ast.NodeTransformer):
    """Pack fixed grammar tokens into up to four little-endian words."""
    def visit_Call(self, node):
        self.generic_visit(node)
        if node.func.id in ("take", "emit"):
            data = node.args.pop().value.encode("ascii")
            if not 1 <= len(data) <= 32:
                raise ValueError(data)
            node.args.append(ast.Constant(len(data)))
            for offset in range(0, 32, 8):
                node.args.append(ast.Constant(int.from_bytes(data[offset:offset+8], "little")))
        return node


def generate(root):
    sys.path[:0] = [str(root / "experiments/hia_a64_self"), str(root)]
    from author import source
    tree = ast.fix_missing_locations(Pack().visit(ast.parse(BODY)))
    return source(text=ast.unparse(tree), module="selfhost_exec")


if __name__ == "__main__":
    sys.stdout.buffer.write(generate(Path(sys.argv[1]).resolve(strict=True)))
