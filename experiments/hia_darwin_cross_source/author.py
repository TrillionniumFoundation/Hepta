# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Reproduce the writer extension from the existing HIA authoring rules."""
import difflib
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from layout import cross_layout, compiler_layout, need, TAG, split


FRAMING = """
def cross_input(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    if length(s) <= 4194304 or length(s) > 8388608 or length(w) != 4194304:
        return INVALID
    if load_word(s,0) == 0x10102464c457f:
        return cross_bundle(s,o,w)
    if load_word(s,0) != TAG:
        return INVALID
    p = 8
    i = 0
    while i < 17:
        if length(s)-p < 8:
            return INVALID
        n = load_word(s,p)
        p = p+8
        if n < 32 or n > 1048576 or n > length(s)-p:
            return INVALID
        if load_word(s,p) != 0x2e6d73612d616968 or byte(s,p+n-1) != 10:
            return INVALID
        store_word(o,i*16,p)
        store_word(o,i*16+8,n)
        p = p+n
        i = i+1
    return choose(p == length(s),17,INVALID)
"""

CALLS = """
def dispatch(o:mutbuf,w:mutbuf) -> u64:
    if load_word(w,8) < load_word(w,0)+2180:
        return 0
    first = load_word(w,8)-2176
    i = 0
    while i < 16:
        p = first+i*136
        if marker(o,p,i) != 1:
            return 0
        abi(o,p)
        if i > 0:
            word(o,p+8,0xa9421900)
        if i > 1:
            word(o,p+12,0xa9411d02)
            word(o,p+36,0xd2a0060b)
        else:
            word(o,p+12,0xa9421d02)
        call_to(o,w,p+100,i+1)
        i = i+1
    return 1
"""


def generate(root, older, entry_dir, stream):
    sys.path[:0] = [str(older), str(entry_dir), str(root/"experiments/hia_arm64_runtime_owned"), str(root)]
    import author_writer
    import author_entries
    import object_writer
    original = split(stream)
    base = object_writer.PROGRAM
    object_writer.PROGRAM = author_writer.program(base)
    need(object_writer.source(root) == original[8],"previous writer")
    author_writer.HERE = HERE
    author_writer.layout = compiler_layout(older).layout
    program = author_writer.program(base)
    writer_head = "    if length(w) == 4194304:"
    need(program.count(writer_head) == 1, "writer protocol")
    program = program.replace(writer_head, """    if length(o) == 8388608:
        return cross_input(s,o,w)
"""+writer_head)
    group = program[program.index("def pack("):program.index("def module_text(")]
    mach = cross_layout(older)
    fields = mach.layout(0)
    words = json.loads((HERE/"cross.json").read_bytes())
    start = mach.TEXT+4*len(words)
    group = group.replace("def pack(", "def cross_bundle(")
    group = group.replace("length(s) > 4194304 or length(o) < 4194304",
                          "length(s) > 8388608 or length(o) != 8388608")
    group = re.sub(r"cursor = \d+",f"cursor = {start}",group,count=1)
    group = group.replace("while i < 11:","while i < 17:")
    group = group.replace("> 3407808:",f"> {mach.STUBS}:")
    group = group.replace("    return finish(o,w,cursor)","""    if dispatch(o,w) != 1:
        return INVALID
    return cross_header(o,cursor)
""")
    group += "def cross_header(o:mutbuf,cursor:u64) -> u64:\n"
    for at,raw in fields.items():
        for j in range(0,len(raw),8):
            value = int.from_bytes(raw[j:j+8],"little")
            if at+j == 216:
                group += f"    store_word(o,216,cursor-{mach.TEXT})\n"
            elif at+j < 272 or value:
                group += f"    store_word(o,{at+j},{value})\n"
    group += f"    cross_start(o)\n    return {mach.DATA+len(fields[mach.DATA])}\n"
    group += "\ndef cross_start(o:mutbuf) -> u64:\n"
    for i,word in enumerate(words):
        group += f"    word(o,{mach.TEXT+4*i},{word})\n"
    group += "    return 1\n"
    object_writer.PROGRAM = (program+FRAMING.replace("TAG",str(int.from_bytes(TAG,"little")))+group+
                             CALLS+author_entries.marker()+author_entries.template())
    new = object_writer.source(root)
    return b"".join(difflib.diff_bytes(difflib.unified_diff,original[8].splitlines(True),
                    new.splitlines(True),b"a/writer",b"b/writer",n=0))


if __name__ == "__main__":
    root, compiler, controller, stream = (Path(s).resolve(strict=True) for s in sys.argv[1:])
    sys.stdout.buffer.write(generate(root,compiler,controller,stream.read_bytes()))
