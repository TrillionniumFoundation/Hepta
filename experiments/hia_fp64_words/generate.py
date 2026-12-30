# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Development-only authoring of the isolated HIA fp64-word assembler."""
from hashlib import sha256
from pathlib import Path
import runpy
import sys

SCHEMA = "hepta.hia.program.fp64_words_research.v1"
OPS = ("buffer.len", "const", "compare.ge", "buffer.load.u64.le", "compare.eq", "bool.and",
       "compare.le", "int.cast", "int.mul.checked", "int.add.checked", "compare.lt", "bit.and",
       "compare.ne", "buffer.store.u64.le", "select", "bit.xor", "bit.not", "int.shr.checked",
       "bool.not", "compare.gt", "bool.or")


def keywords():
    # Do not let the legacy fast path for f0, f1, ... swallow f64.bits.*.
    text = "\ndef research_token(s:readbuf, at:u64, n:u64) -> u64:\n"
    for k, token in enumerate((SCHEMA, "f64.bits.mul.rne", "f64.bits.add.rne"),403):
        raw = token.encode("ascii")
        terms = []
        for i in range(0, len(raw), 8):
            offset = min(i,len(raw)-8)
            value = int.from_bytes(raw[offset:offset+8],"little")
            terms.append(f"load_word(s, at + {offset}) == {value}")
        text += f"    if n == {len(raw)}:\n        if "+" and ".join(terms)+f":\n            return {k}\n"
    return text+"    return 0\n"


def fp(pack):
    # Variables hold u64 bit patterns. Private stack words 0 and 4 save
    # the full MXCSR and install RNE, masked exceptions and gradual underflow.
    return """
def fp_binary(o:mutbuf, w:mutbuf, op:u64, n:u64, a:u64, b:u64, at:u64, bt:u64, t:u64) -> u64:
    if n != 2 or at != 1 or bt != 1 or t != 1:
        return fail(w, 68)
    load_var(o, w, 0, a, 0)
    load_var(o, w, 1, b, 0)
""" + pack("48 83 ec 10 0f ae 1c 24 c7 44 24 04 80 1f 00 00 0f ae 54 24 04"
           " 66 48 0f 6e c0 66 48 0f 6e c9") + """    if op == 404:
        emit_bytes(o, w, 0xc1590ff2, 4)
    else:
        emit_bytes(o, w, 0xc1580ff2, 4)
""" + pack("66 48 0f 7e c0 0f ae 14 24 48 83 c4 10") + "    return 0\n"


def only_ops(g):
    text = "\ndef research_op(op:u64) -> u64:\n"
    for k in sorted([g.W[op] for op in OPS]+[404,405]):
        text += f"    if op == {k}:\n        return 1\n"
    return text+"    return 0\n"


def generate(root):
    for path, allowed in {
        "tools/generate_hia_selfhost.py":"46ec42b4a400628d05f3058c2826a3cfa77f5a20ab66f74025584a1b07f1c5ce",
        "experiments/hia_native_byte_exports/generate.py":"fcb98319064a15e24a824db0bc4c30da9258a4500a09b7b67de2681188eb15b2",
        "experiments/hia_partition_next/backend.py":"3999eb74880a7254c42bd35114532a908e3cd52cb4c5a476d9fb1001ab124aaa",
    }.items():
        if sha256((root/path).read_bytes()).hexdigest()!=allowed:
            raise ValueError("unexpected author "+path)
    sys.path.insert(0,str(root))
    from tools import generate_hia_selfhost as g
    from tools.hia_selfhost_cli import _bytes
    base = g.source_program()
    if sha256(base.encode()).hexdigest()!="42069a43c4249d7ba114f756f0c4e165d5c289a1d8040f6353ad3da85b1dee71":
        raise ValueError("unexpected input")
    borrowed = runpy.run_path(str(root/"experiments/hia_native_byte_exports/generate.py"))
    emit = runpy.run_path(str(root/"experiments/hia_partition_next/backend.py"))["emit"]
    once = borrowed["once"]
    source = borrowed["capture"](borrowed["frame"](base))
    # The normal 1 MiB workspace has unused bytes between the last RAX
    # metadata word (1040568) and the word-memory feature switch (1048568).
    source = source.replace("3001344","1048480")
    a,b = source.index("    put(w, 1048480, 0)"),source.index("    put(w, 432, 1)")
    source = source[:a]+"    put(w, 1048480, 1048576)\n"+source[b:]
    a = source.index("        if get(w, 1048480) != 0:")
    b = source.index("        if byte(w, 232) == 1:",a)
    source = source[:a]+"""        next_token(s, w)
        expect(s, w, 300)
        expect(s, w, 403)
        put(w, 1048568, 9)
        if byte(w, 32) != 0:
            return 4294967295
        identifier(s, w)
        next_token(s, w)
        expect(s, w, 10)
        store(w, 232, 1)
        put(w, 640, 1)
        put(w, 648, 1)
        account_nodes(w, 2)
""" + source[b:]
    source = once(source, "    f = read_function_name(s, w, 1)\n", """    f = read_function_name(s, w, 1)
    if state_get32(w, 40) != 0 or f != 0:
        return fail(w, 68)
    if export_loader_hook(s, get(w, 456), get(w, 464)) == 1:
        return fail(w, 68)
    put(w, 1010448, get(w, 456))
    put(w, 1010456, get(w, 464))
    put(w, 1010464, get(w, 472))
""")
    source = once(source,"        if get(w, fb + 184) > 1:\n", """        if get(w, fb + 24) != 2 or get(w, fb + 48) != 6 or get(w, fb + 56) != 7:
            return fail(w, 68)
        if get(w, fb + 184) > 1:
""")
    source = once(source, "    if pos - begin >= 2:\n", """    kind = research_token(s, begin, pos - begin)
    if kind == 0 and pos - begin >= 2:
""")
    source = once(source, "    require_effects(w, instruction_effects(op))\n", """    if research_op(op) == 0:
        return fail(w, 68)
    require_effects(w, instruction_effects(op))
""")
    source = once(source, "    if op == 356 or op == 357 or (op >= 398 and op <= 401):\n", """    if op == 404 or op == 405:
        return fp_binary(o, w, op, n, a, b, at, bt, t)
    if op == 356 or op == 357 or (op >= 398 and op <= 401):
""")
    output = emit(g,source+keywords()+only_ops(g)+fp(_bytes))
    return once(output,b" selfhost\n",b" selfhost_exec\n")


if __name__ == "__main__":
    sys.stdout.buffer.write(generate(Path(sys.argv[1]).resolve(strict=True)))
