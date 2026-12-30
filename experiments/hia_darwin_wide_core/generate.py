# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Reproduce the optional FP64 word-profile deltas from the original HIA authoring tools."""
import difflib
from hashlib import sha256
from pathlib import Path
import re
import sys

TAG = b"hepta.hia.program.fp64_words_research.v1"


def once(text,old,new):
    if text.count(old) != 1:
        raise ValueError("unexpected authoring context")
    return text.replace(old,new)


def frontend(g):
    # Only the grammar's loan annotation rule uses revision after this point.
    # Copy the actual schema into Core without modifying any opcode or attributes.
    g.LITERALS = dict(g.LITERALS,fp_a=TAG[:20].decode(),fp_b=TAG[20:].decode())
    begin = g.SOURCE.index("    if schema + 20 >= end")
    stop = g.SOURCE.index("    emit(o, w, L_module)",begin)
    g.SOURCE = g.SOURCE[:begin]+"""    stop = schema + 20
    revision = 0
    if stop >= end:
        return 4294967295
    if matches(s, schema, end, L_core) == 1:
        revision = byte(s, schema + 19)
        if revision < 54 or revision > 57:
            return 4294967295
    else:
        if version != 1 or start != 0 or schema != 11 or length(s) > 65536:
            return 4294967295
        if matches(s, schema, end, L_fp_a) == 0 or matches(s, stop, end, L_fp_b) == 0:
            return 4294967295
        stop = stop + 20
        if stop >= end or byte(s, stop) != 32:
            return 4294967295
        revision = 57
    module = space(s, stop, end)
    if module == stop or module == end or name_end(s, module, end) != end:
        return 4294967295
    emit(o, w, L_schema)
    copy(s, o, w, schema, stop)
"""+g.SOURCE[stop:]


def renderer(r):
    mark = "                if text_is(w, schema, L_hepta_hia_program_v9) == 0:\n"
    check = """                    if kind(w, schema) != 4 or count(w, schema) != 40:
                        return 4294967291
                    address = get(w, 64 + schema * 56 + 24)
"""
    for i in range(0,len(TAG),8):
        word = int.from_bytes(TAG[i:i+8],"little")
        check += f"                    if get(w, address + {i}) != {word}:\n"
        check += "                        return 4294967291\n"
    r.ENTRY = once(r.ENTRY,mark+"                    return 4294967291\n",mark+check)


def rename(text):
    body = text.split(b"\n",1)[1]
    return re.sub(rb"\bf(\d+)\b",lambda m:b"f"+str(int(m[1])+14).encode(),body)


def produce(root,kit,out):
    sys.path.insert(0,str(root))
    from tools import generate_hia_assembly_core_frontend as g
    from tools import generate_hia_assembly_renderer as r
    from hepta.hia_agent_assembly import render_assembly
    data = (kit/"round.stream").read_bytes()
    if sha256(data).hexdigest() != "6f828a7fbc86f1be3a996ee524e7d46575fac348ead729d33e5398c380124450":
        raise ValueError("cycle source")
    old = re.split(rb"(?<=\n)(?=hia-asm\.v1 )",data)
    def front():
        return render_assembly(g.document()).encode().replace(b" assembly_core_frontend\n",
                                                             b" pipeline_native\n",1)
    def suffix():
        return rename(render_assembly(r.document()).encode())
    orig = suffix()
    if old[6] != front() or not old[9].endswith(orig):
        raise ValueError("unmodified authoring sources")
    frontend(g)
    renderer(r)
    out.mkdir(mode=0o700)
    for name,k,raw in (("front",6,front()),("render",9,old[9][:-len(orig)]+suffix())):
        patch = difflib.diff_bytes(difflib.unified_diff,old[k].splitlines(True),raw.splitlines(True),
                                   ("a/"+name).encode(),("b/"+name).encode(),n=0)
        (out/(name+".patch")).write_bytes(b"".join(patch))


if __name__ == "__main__":
    produce(*(Path(s).resolve() for s in sys.argv[1:]))
