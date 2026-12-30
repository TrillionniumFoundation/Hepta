# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Offline authoring of a HIA delta. The rebuilt assembler uses no Python."""
import ast
import inspect
from pathlib import Path
import sys

PARAMS="""        must(s, w, 1, 58, 0, 0, 0)
        pos = load_word(w, 0)
        typ(s, w)
        size = load_word(w, 0) - pos
        if load_word(w, 8) != 0:
            return 0
        cell = 24592 + 24 * count
        if write == 0:
            j = 0
            while j < count:
                if load_word(w, 24592 + 24 * j) == ident:
                    fail(w)
                    return 0
                j = j + 1
            store_word(w, cell, ident)
            store_word(w, cell + 8, pos)
            store_word(w, cell + 16, size)
        else:
            if load_word(w, 32) == 1:
                if count >= load_word(w, 24584):
                    fail(w)
                    return 0
                if load_word(w, cell) != ident or load_word(w, cell + 16) != size:
                    fail(w)
                    return 0
                if same_id(s, pos, load_word(w, cell + 8), size) == 0:
                    fail(w)
                    return 0
            append(o, w, ident)"""


def create(h,region):
    sys.path.insert(0,str(region))
    import extend
    g,cli=extend.setup(h)
    once=g.once
    def revise(reader,compiler):
        for node in reader:
            text=ast.unparse(node)
            if node.name=="read":
                text=once(text,"length(w) < 24584","length(w) < 26128")
            elif node.name=="fn":
                text=once(text,"arity = params(s, o, w, 0)",
                          "arity = params(s, o, w, 0)\n    store_word(w, 24584, arity)")
            elif node.name=="params":
                text=once(text,"""        if write == 1:
            append(o, w, ident)
        elif ident != count:
            store_word(w, 8, INVALID)
        must(s, w, 1, 58, 0, 0, 0)
        typ(s, w)""",PARAMS)
            else:
                continue
            node.body=ast.parse(text).body[0].body
        for i,node in enumerate(compiler):
            text=ast.unparse(node)
            if node.name=="index_rows":
                text=once(text,"""                j = 0
                while j < count:
                    if load_word(arena, start + 8 * j) != j:
                        return 0
                    j = j + 1""","")
            elif node.name=="compile":
                text=once(text,"prologue(o, arena, fn, immediate)","prologue(o, arena, fn, immediate, start + 40)")
            elif node.name=="prologue":
                text=once(text,"arity: u64)","arity: u64, args: u64)")
                text=once(text,"while i < arity:","while i < arity:\n        slot = load_word(arena, args + 8 * i)")
                if text.count("64 + i,")!=4:
                    raise ValueError("formal save")
                text=text.replace("64 + i,","64 + slot,")
            else:
                continue
            compiler[i]=ast.parse(text).body[0]
        return cli.bind(cli.source,reader=lambda:reader,compiler=lambda:compiler)()
    text=once(inspect.getsource(extend.source),
              "cli.bind(cli.source,reader=lambda:front,compiler=lambda:nodes)()",
              "revise(front,nodes)")
    scope=dict(vars(extend),revise=revise)
    exec(text,scope)
    return scope["source"](h)


if __name__=="__main__":
    sys.stdout.buffer.write(create(*(Path(p).resolve(strict=True) for p in sys.argv[1:])))
