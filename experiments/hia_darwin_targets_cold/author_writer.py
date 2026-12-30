# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Optional HIA authoring step. Build and self-rebuild consume the pinned text diff instead."""
import difflib
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from mach import TEXT, DATA, STUBS, need, layout

TRANSFER = """
def module_text(s:readbuf,o:mutbuf,start:u64,dst:u64,size:u64) -> u64:
    index = 0
    while index < size:
        p = start+index
        addr = dst+index
        item = load_word(s,p-4) >> 32
        if item == 0xd2800ac0 and index+12 <= size and load_word(s,p+4) == 0xd4000001d2800bc8:
            if index == 0 or (load_word(s,p-4) & 0xfffffff0) != 0x54000080:
                return 0
            store_word(o,addr,0xd4200ac0d4200ac0)
            word(o,addr+8,0xd4200ac0)
            index = index+12
        else:
            if (item & 0xffe0001f) == 0xd4000001:
                return 0
            word(o,addr,item)
            index = index+4
    return 1
"""


def program(old):
    bridge = json.loads((HERE/"entry.json").read_text())
    fields = layout(0)
    first = TEXT+4*len(bridge)
    head = old[:old.index("    total = (cursor+65535)")]
    head = head.replace("    cursor = 8816", f"    cursor = {first}").replace("while i < 9:", "while i < 11:")
    start = "        transfer(s,o,offset+8192,cursor,used-8192)"
    need(head.count(start) == 1 and fields[0][216:224] == bytes(8), "pack ABI")
    head = head.replace(start, f"""        if cursor+used-8192 > {STUBS}:
            return INVALID
        if module_text(s,o,offset+8192,cursor,used-8192) != 1:
            return INVALID""")
    head += """    if offset != length(s):
        return INVALID
    return finish(o,w,cursor)
"""
    head += TRANSFER+old[old.index("def word("):old.index("def bridge(")]
    head += "def finish(o:mutbuf,w:mutbuf,cursor:u64) -> u64:\n"
    for off, raw in fields.items():
        for i in range(0, len(raw), 8):
            at = off+i
            value = int.from_bytes(raw[i:i+8], "little")
            if at == 216:
                head += f"    store_word(o,{at},cursor-{TEXT})\n"
            elif value or at < 176:
                head += f"    store_word(o,{at},{value})\n"
    bodies = ""
    for i, value in enumerate(bridge):
        if i % 60 == 0:
            if i:
                bodies += "    return 1\n\n"
            bodies += f"def startup{i}(o:mutbuf,w:mutbuf) -> u64:\n"
            head += f"    startup{i}(o,w)\n"
        if isinstance(value, str):
            bodies += f"    call_to(o,w,{TEXT+4*i},{value})\n"
        else:
            bodies += f"    word(o,{TEXT+4*i},{value})\n"
    return head+f"    return {DATA+len(fields[DATA])}\n\n"+bodies+"    return 1\n"


def render(h, stream):
    sys.path[:0] = [str(h/"experiments/hia_arm64_runtime_owned"), str(h)]
    import object_writer
    object_writer.PROGRAM = program(object_writer.PROGRAM)
    result = object_writer.source(h)
    prior = stream.split(b"hia-asm.v1 ")[9]
    patch = difflib.diff_bytes(difflib.unified_diff, (b"hia-asm.v1 "+prior).splitlines(True),
                               result.splitlines(True), b"a/writer", b"b/writer", n=0)
    return b"".join(patch)


if __name__ == "__main__":
    root, source = map(Path, sys.argv[1:])
    sys.stdout.buffer.write(render(root.resolve(), source.read_bytes()))
