# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Optional creation of the HIA object emitter source, without assembling a target."""
from pathlib import Path
from hashlib import sha256
import sys

BODY="""
def standalone(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    n = length(s)
    if n < 8 or n > 1048576 or length(o) != 14680064 or length(w) != 6291456:
        return INVALID
    if load_word(s, 0) != TAG:
        return INVALID
    at = 2097152
    used = compile(s, o, w, 0, n, at)
    if used <= 8192 or used > 1048576:
        return INVALID
    if load_word(w, at) != 0x10102464c457f:
        return INVALID
    end = load_word(w, at + 96)
    if end <= 8192 or end > used or (end & 3) != 0:
        return INVALID
    size = end - 8192
    if size > 786432:
        return INVALID
    symbols = (320 + size + 7) & 4294967288
    names = symbols + 16
    fill_range(o, 0, names + 16, 0)
    header(o, size)
    store_word(o, 160, symbols)
    store_word(o, 216, symbols | (1 << 32))
    store_word(o, 224, names | (12 << 32))
    store_word(o, 256, 1)
    store_word(o, symbols, 1 | (15 << 32) | (1 << 40))
    store_word(o, names, NAME_A)
    store_word(o, names + 8, NAME_B)
    i = 0
    while i + 8 <= size:
        store_word(o, 320 + i, load_word(w, at + 8192 + i))
        i = i + 8
    while i < size:
        store(o, 320 + i, byte(w, at + 8192 + i))
        i = i + 1
    return names + 12
"""


def make(root,core):
    data=(core/"author_entries.py").read_bytes()
    if sha256(data).hexdigest()!="948ce74dee4ec510247f008daf50bee066686b762aa1b89e527a9956e96c53bc":
        raise ValueError("Darwin generator")
    sys.path[:0]=[str(root/"experiments/hia_a64_self"),str(root),str(core)]
    from author import source
    from author_entries import HOST,stubs,BINDER
    text=BODY+BINDER[BINDER.index("def header("):]+stubs(HOST)
    name=b"\0_hia_entry\0"
    for key,word in (("TAG",b"hia-asm."),("NAME_A",name[:8]),("NAME_B",name[8:])):
        text=text.replace(key,str(int.from_bytes(word,"little")))
    return source(text=text,module="darwin_object")


if __name__=="__main__":
    sys.stdout.buffer.write(make(*(Path(s).resolve() for s in sys.argv[1:])))
