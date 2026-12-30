# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Author the v1 grammar alongside the frozen v2 grammar. No case source is consumed."""
import ast
from hashlib import sha256
from pathlib import Path
import runpy
import sys


def generate(root, previous):
    path = previous/"author.py"
    if sha256(path.read_bytes()).hexdigest() != "67aa71bd34717430fe30da69a641eda624773d13786269eebdf622ed5373171c":
        raise ValueError("author")
    api = runpy.run_path(str(path))
    text = api["BODY"]

    def edit(old, new):
        nonlocal text
        if text.count(old) != 1:
            raise ValueError(old)
        text = text.replace(old, new)

    edit('    if take(s, w, "hia-asm.v2 hepta.hia.program.v8 ") == 0:',
         '''    if take(s, w, "hia-asm.v1 hepta.hia.program.v8 ") == 1:
        store_word(w, 56, 1)
    elif take(s, w, "hia-asm.v2 hepta.hia.program.v8 ") == 1:
        store_word(w, 56, 2)
    else:''')
    edit(r'''    if same(s, label, ident(s, w)) == 0 or take(s, w, "(*)\n") == 0:
        return 0
    return 1''',
         r'''    if same(s, label, ident(s, w)) == 0:
        return 0
    if load_word(w, 56) == 2:
        return take(s, w, "(*)\n")
    if take(s, w, "(") == 0:
        return 0
    i = 0
    while i < load_word(w, 48):
        if i > 0 and take(s, w, ",") == 0:
            return 0
        param = ident(s, w)
        if same(s, param, load_word(w, 128 + i*16)) == 0 or take(s, w, ":") == 0:
            return 0
        if scalar(s, w) != load_word(w, 136 + i*16):
            return 0
        i = i + 1
    return take(s, w, ")\n")''')
    edit('    if take(s, w, "const ") == 1:',
         '''    if load_word(w, 56) == 1 and take(s, w, 'const() {"value":') == 1:
        return 1
    if load_word(w, 56) == 2 and take(s, w, "const ") == 1:''')
    edit('''    copy_span(s, o, w, start, load_word(w, 0) - start)
    if tag == 1:
        if literal(s, o, w, kind) == 0:
            return 0
    else:''',
         '''    if tag == 1:
        emit(o, w, "const ")
        if literal(s, o, w, kind) == 0:
            return 0
        if load_word(w, 56) == 1 and take(s, w, "}") == 0:
            return 0
    else:
        copy_span(s, o, w, start, load_word(w, 0) - start)''')
    sys.path[:0] = [str(root/"experiments/hia_a64_self"), str(root)]
    from author import source
    nodes = ast.fix_missing_locations(api["Pack"]().visit(ast.parse(text)))
    return source(text=ast.unparse(nodes), module="selfhost_exec")


if __name__ == "__main__":
    sys.stdout.buffer.write(generate(*(Path(x).resolve(strict=True) for x in sys.argv[1:])))
