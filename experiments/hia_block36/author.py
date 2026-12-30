# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Reproduce the HIA source delta from the existing wide backend."""
from pathlib import Path
import re
import runpy
import sys


def author(root):
    exp = root/"experiments"
    sys.path.insert(0,str(root))
    from tools import generate_hia_selfhost as g
    from tools.hia_selfhost_cli import _bytes
    def code(module):
        return runpy.run_path(str(exp/module))
    wide = code("hia_wide_direct/generate.py")
    edge = code("hia_a64_x86_replay/compiler.py")
    borrowed = code("hia_native_byte_exports/generate.py")
    once = borrowed["once"]
    adjunct = code("hia_x64_additional/author.py")
    emit = code("hia_partition_next/backend.py")["emit"]
    base = wide["widen"](wide["entry"](g.source_program(), _bytes))
    source = wide["bounded"](edge["extend"](base))
    cursor = "        if get(w, 1032) == 1:\n            state_put32(w, 0, 4)\n"
    source = once(source,cursor,"")
    source = borrowed["capture"](borrowed["frame"](source))
    source = once(source,"""        else:
            next_token(s, w)
        expect(s, w, 300)""","""        else:
            if get(w, 1032) == 1:
                state_put32(w, 0, 4)
            next_token(s, w)
        expect(s, w, 300)""")
    source = adjunct["outputs"](adjunct["adapt"](source,once))
    def render(src):
        return once(emit(g,src), b" selfhost\n", b" pipeline_native\n")
    return source,render


def extend(src):
    """Keep function parameters, origins, control fields and the stack layout unchanged."""
    def one(s, a, b):
        if s.count(a) != 1:
            raise ValueError(a)
        return s.replace(a,b)
    src = one(src, "count >= 25 or signature", "count >= 36 or signature")
    src = one(src, "n >= 25 or is_edge", "n >= 36 or is_edge")
    pos = "1048576 + state_get32(w, 88) * 320"
    src = one(src, f"""state_put32(w, {pos} + 32 + count * 8, v)
                state_put32(w, {pos} + 36 + count * 8, t)""",
              f"state_put32(w, {pos} + 32 + count * 4, v | (t << 16))")

    def reads(m):
        op = "& 65535" if m[1] == "32" else ">> 16"
        return f"(state_get32(w, bb + 32 + {m[2]} * 4) {op})"

    src,n = re.subn(r"state_get32\(w, bb \+ (32|36) \+ (i|root|parent) \* 8\)", reads, src)
    if n != 13:
        raise ValueError(n)
    return src


if __name__ == "__main__":
    root = Path(sys.argv[1]).resolve(strict=True)
    s,render = author(root)
    if render(s) != Path(sys.argv[2]).read_bytes():
        raise ValueError("changed baseline")
    sys.stdout.buffer.write(render(extend(s)))
