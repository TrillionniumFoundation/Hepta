# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Prepare an offline HIA object assembler for Linux AArch64."""
import ast
from pathlib import Path
import sys
from textwrap import dedent

NEW=("int.add.checked","int.sub.checked","int.mul.checked","bool.not")
ARITH=dedent("""
    if tag == 40 or tag == 41 or tag == 42:
        if tag == 40:
            emit(o, arena, 2869559593)
            guard(o, arena, 3)
        elif tag == 41:
            emit(o, arena, 3943301417)
            guard(o, arena, 2)
        else:
            if width == 64:
                emit(o, arena, 2613738796)
                emit(o, arena, 4043309471)
                guard(o, arena, 0)
            emit(o, arena, 2601155881)
        if width != 64 and tag != 41:
            emit(o, arena, choose(width == 8, 3544775980, 3546348844))
            emit(o, arena, 4043309471)
            guard(o, arena, 0)
        return 0
    if tag == 43:
        emit(o, arena, 4043309375)
        emit(o, arena, 2594117609)
        return 0
    if tag >= 44 and tag <= 47:
        emit(o, arena, 3943301439)
        if tag == 44:
            emit(o, arena, 2594154473)
        elif tag == 45:
            emit(o, arena, 2594162665)
        elif tag == 46:
            emit(o, arena, 2594166761)
        else:
            emit(o, arena, 2594158569)
        return 0
""")


def adjust_nodes(g,reader,compiler):
    once=g.once
    for node in reader:
        data=ast.unparse(node)
        if node.name=="read":
            data=once(data,"length(w) < 26128","length(w) < 54288")
            data=once(data,"if active != 0 or funcs == 0:","if active != 0 or funcs != 1:")
            data=once(data,"fill_range(w, 24, 1592, 0)","fill_range(w, 24, 1592, 0)\n    fill_range(w, 26128, 28160, 0)")
        elif node.name=="params":
            data=once(data,"        typ(s, w)","""        code = typ(s, w)
        if ident >= 3520:
            fail(w)
            return 0
        if write == 0 and (code != 128 or count > 1 or load_word(w, 0) - pos + count != 7):
            fail(w)
            return 0
        store_word(w, 26128 + 8 * ident, code)""")
        elif node.name=="typ":
            head,tail=data.split("\n",1)
            data=head+"\n    if eat(s, w, 3, 3421801, 0, 0, 0) == 1:\n        return 65\n"+tail
        elif node.name=="expression":
            data=once(data,"            imm = decimal(s, w)","""            if eat(s, w, 1, 45, 0, 0, 0) == 1:
                mag = decimal(s, w)
                if width != 65 or mag == 0 or mag > 9223372036854775808:
                    fail(w)
                    return 0
                imm = 18446744073709551615 - mag + 1
            else:
                imm = decimal(s, w)
                if width == 65 and imm >= 9223372036854775808:
                    fail(w)
                    return 0""")
            op="    row(o, start, tag, d, imm, width, count)"
            data=once(data,op,"""    if load_word(w, 8) != 0 or d >= 3520:
        fail(w)
        return 0
    if count != 0:
        first = load_word(o, start + 40)
        if first >= 3520:
            fail(w)
            return 0
        if load_word(w, 26128 + 8 * first) == 65:
            if tag >= 27 and tag <= 30:
                tag = tag + 17
            elif tag != 25 and tag != 26 and tag != 7:
                fail(w)
                return 0
    if width != 0:
        store_word(w, 26128 + 8 * d, width)
    if width == 65:
        if tag != 6 and tag != 7 and tag != 14:
            fail(w)
            return 0
        width = 64
"""+op)
        elif node.name=="opcode":
            use=[]
            for i,s in enumerate(NEW,40):
                b=(s+"(").encode()
                vals=[len(b)]+[int.from_bytes(b[j:j+8],"little") for j in range(0,32,8)]
                use.append("    if eat(s, w, "+", ".join(map(str,vals))+") == 1:\n        return "+str(i))
            data=once(data,"    fail(w)","\n".join(use)+"\n    fail(w)")
        else:
            continue
        node.body=ast.parse(data).body[0].body
    for node in compiler:
        data=ast.unparse(node)
        if node.name=="index_rows":
            data=once(data,"tag > 39","tag > 47")
            data=once(data,"imm != 3 or width != 32","imm != 2 or width != 32")
        elif node.name=="arithmetic":
            node.body=ast.parse(ARITH).body+node.body
            continue
        elif node.name=="valid":
            head,body=data.split("\n",1)
            data=head+"\n"+"""    if tag == 43:
        return choose(width == 1 and count == 1 and imm == 0, 1, 0)
    if tag == 40 or tag == 41 or tag == 42:
        return choose((width == 8 or width == 32 or width == 64) and count == 2 and imm == 0, 1, 0)
    if tag >= 44 and tag <= 47:
        return choose(width == 1 and count == 2 and imm == 0, 1, 0)
"""+body
        else:
            continue
        node.body=ast.parse(data).body[0].body


def generate(h,region,formals):
    sys.path.insert(0,str(region))
    import extend
    g,cli=extend.setup(h)
    def finish(reader,compiler):
        adjust_nodes(g,reader,compiler)
        entry=cli.ordinary("    if length(s) < 40","    k = widen",cli.cold.START)
        entry=g.once(entry,"length(w) != 1048576","length(w) < 1048576")
        entry=cli.ordinary("    if mode == 1","    store_word(w, 1048568",entry)
        entry=entry.split("    if mode == 2:")[0]+"""    obj = single_entry(o, w, 0, m)
    move_bytes(w, o, 0, 0, obj)
    return obj
"""
        helpers=[n for n in ast.parse(cli.compose.MAIN).body
                 if n.name in {"widen","move_bytes","single_entry","header"}]
        if len(helpers)!=4:
            raise ValueError("object helpers")
        nodes=ast.parse(entry).body+helpers+reader+compiler
        body=ast.unparse(ast.fix_missing_locations(ast.Module(body=nodes,type_ignores=[])))
        return cli.cold.author.source(text=body,module="selfhost_exec")
    text=(formals/"author.py").read_text()
    text=g.once(text,"return cli.bind(cli.source,reader=lambda:reader,compiler=lambda:compiler)()",
                "return finish(reader,compiler)")
    scope=dict(__name__="two_author",finish=finish)
    exec(text,scope)
    return scope["create"](h,region)


if __name__=="__main__":
    sys.stdout.buffer.write(generate(*(Path(p).resolve(strict=True) for p in sys.argv[1:])))
