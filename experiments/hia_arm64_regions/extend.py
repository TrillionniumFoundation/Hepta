# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Author the HIA assembler extension. The installation uses the resulting HIA diff."""
import ast
from pathlib import Path
import sys
from types import SimpleNamespace

MORE = ("buffer.copy_range","buffer.load.u64.be","buffer.store.u64.be",
        "borrow.read","loan.end","buffer.move_within")


def setup(root):
    sys.path.insert(0,str(root/"experiments/hia_arm64_expanded_host"))
    import generate
    cli=generate.bind(root)
    return generate,cli


# X9/X10 are the two disjoint buffer pointers. X11/X12 are their respective
# offsets. X13 holds the length. X14 is reused after checking each bound.
# Do not use X15 (high slot addressing) or X16 (recursion budget).
COPY = """
def range_copy(o:mutbuf, arena:mutbuf, start:u64, source:u64, moving:u64) -> u64:
    load(o, arena, 12, 64 + load_word(arena, start + 24), 0)
    other = source
    if moving == 0:
        load(o, arena, 13, 64 + load_word(arena, start + 32), 0)
        other = 64 + load_word(arena, start + 8)
    else:
        emit(o, arena, 2852914157)
        emit(o, arena, 2852848620)
        emit(o, arena, 2852783083)
        emit(o, arena, 2852717546)
    load(o, arena, 14, source, 1)
    emit(o, arena, 3943563647)
    guard(o, arena, 9)
    emit(o, arena, 3406496206)
    emit(o, arena, 3943563711)
    guard(o, arena, 9)
    load(o, arena, 14, other, 1)
    emit(o, arena, 3943563679)
    guard(o, arena, 9)
    emit(o, arena, 3406561742)
    emit(o, arena, 3943563711)
    guard(o, arena, 9)
    emit(o, arena, 2332754217)
    emit(o, arena, 2332819786)
    if moving != 0:
        emit(o, arena, 3943432575)
        emit(o, arena, 1409286441)
        emit(o, arena, 2332885289)
        emit(o, arena, 2332885322)
        emit(o, arena, 3019899437)
        emit(o, arena, 945814862)
        emit(o, arena, 941620526)
        emit(o, arena, 4043310509)
        emit(o, arena, 1426063265)
        emit(o, arena, 335544332)
    emit(o, arena, 4043317695)
    emit(o, arena, 1409286307)
    emit(o, arena, 4164977998)
    emit(o, arena, 4160783662)
    emit(o, arena, 3506446765)
    emit(o, arena, 402653179)
    emit(o, arena, 3019899053)
    emit(o, arena, 943723854)
    emit(o, arena, 939529518)
    emit(o, arena, 4043310509)
    emit(o, arena, 1426063265)
    return 0
"""


def front_end(g,cli,compose):
    once=g.once
    reader=SimpleNamespace(**vars(compose.reader))
    reader.TEXT=once(reader.TEXT,'''    result = typ(s, w)
    want(s, w, ") effects(read,write,trap)")''','''    result = 0
    if expected != 0 and load_word(w, 24) == 1:
        if arity != 0:
            fail(w)
        want(s, w, ") effects()")
    else:
        result = typ(s, w)
        want(s, w, ") effects(read,write,trap)")''')
    reader.TEXT=once(reader.TEXT,'    if take(s, w, "ret(v") == 1:',
                  '''    if take(s, w, "ret()") == 1:
        row(o, start, 3, 0, 0, 0, 0)
    elif take(s, w, "ret(v") == 1:''')
    compose.reader=reader
    text=once(g.NAMES,'''    if load_word(w, 24) == 0:
        want(s, w, "v")
        return decimal(s, w)''','''    if load_word(w, 24) == 0:
        pos = load_word(w, 0)
        if pos + 1 >= length(s):
            fail(w)
            return 0
        q = byte(s, pos + 1)
        high = load_word(w, 40)
        if byte(s, pos) == 118 and q >= 48 and q <= 57:
            want(s, w, "v")
            slot = decimal(s, w)
            if slot >= 3520 - load_word(w, 8192):
                fail(w)
                return 0
            if slot + 1 > high:
                store_word(w, 40, slot + 1)
            return slot
        slot = intern(s, w, 8192, 1024, define)
        if high + load_word(w, 8192) > 3520:
            fail(w)
            return 0
        return 3519 - slot''')
    text=once(text,'''    if load_word(w, 24) != 0:
        fail(w)
        return 0
    p = load_word(w, 0)''','''    store_word(w, 24, 0)
    store_word(w, 32, 0)
    store_word(w, 40, 0)
    store_word(w, 2048, 0)
    store_word(w, 8192, 0)
    p = load_word(w, 0)''')
    # Named functions after the entry must be no-argument, no-result
    # helpers. Numeric calls use only the separately recorded fN table.
    text=once(text,"ordinal != 0 or length(s) > 65536","ordinal == 0 and length(s) > 131072")
    text=once(text,"load_word(w, 24) != 0 or original >= 192","original >= 192")
    config=SimpleNamespace(compose=compose,bind=cli.bind,reader=cli.reader)
    return cli.bind(g.reader,NAMES=text)(config)


def source(root):
    g,cli=setup(root)
    once=g.once
    if len(cli.compose.TAGS)!=34:
        raise ValueError("base opcode table")
    compose=SimpleNamespace(**vars(cli.compose))
    compose.TAGS=compose.TAGS+MORE
    front=front_end(g,cli,compose)
    nodes=g.compiler(cli)
    for i,fn in enumerate(nodes):
        text=ast.unparse(fn)
        if fn.name=="index_rows":
            text=once(text,"tag > 33","tag > 39")
            first,body=text.split("\n",1)
            text=first+"\n    result_count = 1\n"+body
            text=once(text,"            n = n + 1",
                      "            result_count = choose(width == 0, 0, 1)\n            n = n + 1")
            text=once(text,"if count != 1 or d != 0 or imm != 0 or (width != 0):",
                      "if count != result_count or d != 0 or imm != 0 or (width != 0):")
        elif fn.name=="compile":
            line="            load(o, arena, 0, 64 + load_word(arena, start), 0)"
            text=once(text,line,"            if count == 1:\n    "+line)
        elif fn.name=="valid":
            text=once(text,"    if tag == 31:", """    if tag == 37:
        return choose(width == 128 and count == 1 and imm == 0, 1, 0)
    if tag == 38:
        return choose(width == 0 and count == 1 and imm == 0, 1, 0)
    if tag == 39:
        return choose(width == 0 and count == 4 and imm == 0, 1, 0)
    if tag == 34:
        return choose(width == 0 and count == 5 and imm == 0, 1, 0)
    if tag == 35:
        return choose(width == 64 and count == 2 and imm == 0, 1, 0)
    if tag == 36:
        return choose(width == 0 and count == 3 and imm == 0, 1, 0)
    if tag == 31:""")
        elif fn.name=="lower":
            text=once(text,"    elif tag == 8:", """    elif tag == 38:
        return 0
    elif tag == 8:""")
            text=once(text,"        if tag == 31:", """        if tag == 37:
            load(o, arena, 10, source, 1)
            save(o, arena, 9, d, 0)
            save(o, arena, 10, d, 1)
            return 0
        elif tag == 34 or tag == 39:
            range_copy(o, arena, start, source, choose(tag == 39, 1, 0))
            return 0
        elif tag == 35:
            memory(o, arena, 11, source)
            emit(o, arena, 3670019369)
        elif tag == 36:
            emit(o, arena, 3670019435)
            memory(o, arena, 12, source)
            return 0
        elif tag == 31:""")
        else:
            continue
        nodes[i]=ast.parse(text).body[0]
    nodes+=ast.parse(COPY).body
    return cli.bind(cli.source,reader=lambda:front,compiler=lambda:nodes)()


if __name__=="__main__":
    sys.stdout.buffer.write(source(Path(sys.argv[1]).resolve(strict=True)))
