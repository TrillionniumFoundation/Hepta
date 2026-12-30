# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Recreate the patched native compiler. Normal builds use the HIA patch."""
import ast
from hashlib import sha256
from pathlib import Path
import sys


def once(src,old,new):
    if src.count(old)!=1:
        raise ValueError(old)
    return src.replace(old,new)


# Reader scratch is borrowed from the 1 MiB output, while the instruction
# packet is in the other buffer. All tables die before code emission.
NAMES=r'''
def letters(s:readbuf, w:mutbuf) -> u64:
    first = load_word(w, 0)
    at = first
    while at < length(s):
        c = byte(s, at)
        if (c < 65 or c > 90) and (c < 97 or c > 122) and (at == first or (c != 95 and (c < 48 or c > 57))):
            if at == first:
                fail(w)
            store_word(w, 0, at)
            return at - first
        if at - first >= 63:
            fail(w)
            return 0
        at = at + 1
    fail(w)
    return 0

def same_id(s:readbuf, a:u64, b:u64, n:u64) -> u64:
    i = 0
    while i < n:
        if byte(s, a + i) != byte(s, b + i):
            return 0
        i = i + 1
    return 1

def intern(s:readbuf, w:mutbuf, table:u64, limit:u64, mode:u64) -> u64:
    # mode 0 reads an existing value, 1 defines a value, 2 interns a label.
    pos = load_word(w, 0)
    size = letters(s, w)
    if size == 0:
        return 0
    count = load_word(w, table)
    j = 0
    while j < count:
        at = table + 8 + j * 16
        if load_word(w, at + 8) == size and same_id(s, pos, load_word(w, at), size) != 0:
            if mode == 1:
                fail(w)
            return j
        j = j + 1
    if mode == 0 or count >= limit:
        fail(w)
        return 0
    store_word(w, table, count + 1)
    store_word(w, table + 8 + count * 16, pos)
    store_word(w, table + 16 + count * 16, size)
    return count

def bind_param(w:mutbuf, write:u64) -> u64:
    if write == 1 and load_word(w, 32) == 1:
        return 0
    return 1

def variable(s:readbuf, w:mutbuf, define:u64) -> u64:
    if load_word(w, 24) == 0:
        want(s, w, "v")
        return decimal(s, w)
    return intern(s, w, 8192, 1024, define)

def block_name(s:readbuf, w:mutbuf) -> u64:
    if load_word(w, 24) == 0:
        want(s, w, "b")
        return decimal(s, w)
    return intern(s, w, 2048, 256, 2)

def declare(s:readbuf, w:mutbuf, ordinal:u64) -> u64:
    if load_word(w, 24) != 0:
        fail(w)
        return 0
    p = load_word(w, 0)
    if p + 1 >= length(s):
        fail(w)
        return 0
    digit = byte(s, p + 1)
    if byte(s, p) == 102 and digit >= 48 and digit <= 57:
        want(s, w, "f")
        id = decimal(s, w)
        if id >= 192 or (ordinal == 0 and id != 0):
            fail(w)
            return 0
        if load_word(w, 64 + id * 8) != 0:
            fail(w)
            return 0
        store_word(w, 64 + id * 8, ordinal + 1)
        return 0
    if ordinal != 0 or length(s) > 65536:
        fail(w)
        return 0
    store_word(w, 24, 1)
    letters(s, w)
    return 0

def order_calls(o:mutbuf, w:mutbuf, funcs:u64) -> u64:
    # All function declarations are now known. Translate numeric call
    # targets to declaration ordinals, retaining forward and backward calls.
    pos = 40
    size = load_word(w, 16)
    while pos < size:
        if size - pos < 40:
            return 0
        n = load_word(o, pos + 32)
        if n > 129 or size - pos - 40 < n * 8:
            return 0
        if load_word(o, pos) == 13:
            original = load_word(o, pos + 16)
            if load_word(w, 24) != 0 or original >= 192:
                return 0
            mapped = load_word(w, 64 + original * 8)
            if mapped < 2 or mapped > funcs:
                return 0
            store_word(o, pos + 16, mapped - 1)
        pos = pos + 40 + n * 8
    return 1
'''


def reader(cli):
    raw=cli.compose.reader.TEXT
    raw=once(raw,'c != 95 and (c < 97','c != 95 and (c < 65 or c > 90) and (c < 97')
    raw=once(raw,'length(w) < 24','length(w) < 24584')
    raw=once(raw,'    store_word(w, 16, 40)','''    store_word(w, 16, 40)
    fill_range(w, 24, 1592, 0)
    store_word(w, 2048, 0)
    store_word(w, 8192, 0)''')
    raw=once(raw,'"fn f"','"fn "')
    raw=once(raw,'"block b"','"block "')
    raw=once(raw,'                ident = decimal(s, w)','''                ident = block_name(s, w)
                store_word(w, 32, load_word(w, 32) + 1)''')
    raw=once(raw,'    row(o, 0, MAGIC,','''    if order_calls(o, w, funcs) == 0:
        return INVALID
    row(o, 0, MAGIC,''')
    raw=once(raw,'    number = decimal(s, w)','    declare(s, w, expected)')
    raw=once(raw,'''    want(s, w, " entry(b0)")
    if number != expected:
        store_word(w, 8, INVALID)
    row(o, start, 1, number, arity, result, 0)''','''    want(s, w, " entry(")
    if block_name(s, w) != 0:
        fail(w)
    want(s, w, ")")
    row(o, start, 1, expected, arity, result, 0)''')
    raw=once(raw,'''        want(s, w, "v")
        ident = decimal(s, w)''','''        ident = variable(s, w, bind_param(w, write))''')
    raw=once(raw,'''        want(s, w, "v")
        append(o, w, decimal(s, w))''','''        append(o, w, variable(s, w, 0))''')
    raw=raw.replace('"ret(v"','"ret("').replace('"branch v"','"branch "')
    raw=raw.replace('append(o, w, decimal(s, w))','append(o, w, variable(s, w, 0))')
    raw=once(raw,'"jump b"','"jump "').replace('want(s, w, " b")','want(s, w, " ")')
    for v in ("to","left","right"):
        raw=once(raw,v+' = decimal(s, w)',v+' = block_name(s, w)')
    raw=once(raw,'''        want(s, w, "v")
        d = decimal(s, w)''','''        d = variable(s, w, 1)''')
    from types import SimpleNamespace
    c=cli.compose
    reader=SimpleNamespace(TEXT=raw+NAMES)
    helper=SimpleNamespace(reader=reader,TAGS=c.TAGS,rewrite=c.rewrite,literals=c.literals)
    return cli.bind(cli.reader,compose=helper)()


def compiler(cli):
    nodes=cli.compiler()
    for i,fn in enumerate(nodes):
        if fn.name=="index_rows":
            text=ast.unparse(fn)
            text=once(text,"""            if slot >= 1984:
                high = 1
            if slot >= 2240:""","""            if slot > high:
                high = slot
            if slot >= 3520:""")
            text=once(text,"""        if tag != 1 and high == 1:
            store_word(arena, 858112 + (1664 + fn * 8), 1)""","""        if tag != 1 and high >= 1984:
            reserve(arena, fn, high)""")
            text=once(text,"""                    store_word(arena, 858112 + (1664 + fn * 8), 1)
                if d >= 2240""","""                    reserve(arena, fn, d)
                if d >= 3520""")
            if text.count(">= 256")!=4:
                raise ValueError("block address checks")
            nodes[i]=ast.parse(text.replace(">= 256",">= 512")).body[0]
        if fn.name=="prologue":
            text=once(ast.unparse(fn),
                "choose(load_word(arena, 858112 + (1664 + fn * 8)) == 0, 3510641663, 3510642687)",
                "3510641663 + (load_word(arena, 858112 + (1664 + fn * 8)) << 10)")
            nodes[i]=ast.parse(text).body[0]
    nodes+=ast.parse("""
def reserve(arena:mutbuf, fn:u64, slot:u64) -> u64:
    if slot >= 1984 and slot < 3520:
        extra = 1 + ((slot - 1984) >> 8)
        at = 858112 + 1664 + fn * 8
        if load_word(arena, at) < extra:
            store_word(arena, at, extra)
    return 0
""").body
    return nodes


def bind(root):
    base=root/"experiments"
    sys.path[:0]=[str(base/"hia_v9_arm64"),str(base/"hia_a64_cli"),str(root)]
    import qualify,cli_seed,cli
    return cli


def generate(root):
    cli=bind(root)
    if sha256(cli.source()).hexdigest()!="83052f5315fb1c6b15fb8394a67bce5f743b729db273d7f1139ec948b7611e6d":
        raise ValueError("baseline source changed")
    return cli.bind(cli.source,reader=lambda:reader(cli),compiler=lambda:compiler(cli))()


if __name__=="__main__":
    sys.stdout.buffer.write(generate(Path(sys.argv[1]).resolve(strict=True)))
