# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Generate a private-symbol Darwin target controller for the fixed HIA region ABI."""
from hashlib import sha256
from pathlib import Path
import sys


BODY = """
def main(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    n = length(s)
    if n < 16 or n > 1048584 or length(o) != 14680064 or length(w) != 6291456:
        return INVALID
    tag = load_word(s, 0)
    if tag != MAC_TAG and tag != PHONE_TAG:
        return INVALID
    meta = choose(tag == MAC_TAG, 1 | (13 << 48), 2 | (16 << 48))
    base = 2097152
    size = compile(s, o, w, 8, n-8, base)
    if size <= 8192 or size > 1048576:
        return INVALID
    if load_word(w,base) != 0x10102464c457f or load_word(w,base+24) != 0x4000f0:
        return INVALID
    end = load_word(w,base+96)
    if end < 8208 or end > size or (end & 3) != 0:
        return INVALID
    if load_word(w,base+104) != end or load_word(w,base+128) != size:
        return INVALID
    text = end-8192
    syms = (320+text+7) & 4294967288
    count = 0
    p = 0
    start = base + 8192
    while p < text:
        v = load_word(w,start+p)
        if (v & 0xffe0001f) == 0xd4000001:
            return INVALID
        if v == 0x910003fda9bf7bfd:
            if count >= 192 or p+12 > text:
                return INVALID
            adjust = load_word(w,start+p+8)
            if (adjust & 0xffc003ff) != 0xd14003ff or (adjust & 0x3ffc00) == 0:
                return INVALID
            store_word(o,syms+16*count+8,p)
            count = count+1
        if (p & 7) == 0:
            if p+8 > text:
                v = v & 4294967295
            store_word(o,320+p,v)
        p = p+4
    if count == 0 or load_word(o,syms+8) != 0:
        return INVALID
    strings = syms + 16*count
    cursor = strings+1
    index = 0
    p = 8
    while p+8 <= n:
        if (load_word(s,p) & 4294967295) == 0x206e660a:
            if index >= count:
                return INVALID
            store_word(o,syms+16*index,(cursor-strings) | (14 << 32) | (1 << 40))
            store(o,cursor,95)
            cursor = cursor+1
            first = p+4
            p = first
            while p < n and byte(s,p) != 40:
                if p-first >= 64 or byte(s,p) <= 32:
                    return INVALID
                store(o,cursor,byte(s,p))
                cursor = cursor+1
                p = p+1
            if first == p or p == n:
                return INVALID
            cursor = cursor+1
            index = index+1
        p = p+1
    if index != count:
        return INVALID
    used = (cursor + 7) & 4294967288
    store_word(o, 0, 0x0100000cfeedfacf)
    store_word(o, 8, 1 << 32)
    store_word(o, 16, 4 | (280 << 32))
    store_word(o, 32, 25 | (152 << 32))
    store_word(o, 64, text)
    store_word(o, 72, 320)
    store_word(o, 80, text)
    store_word(o, 88, 7 | (7 << 32))
    store_word(o, 96, 1)
    store_word(o, 104, 0x747865745f5f)
    store_word(o, 120, 0x545845545f5f)
    store_word(o, 144, text)
    store_word(o, 152, 320 | (4 << 32))
    store_word(o, 160, syms)
    store_word(o, 168, 0x80000400)
    store_word(o, 184, 50 | (24 << 32))
    store_word(o, 192, meta)
    store_word(o, 208, 2 | (24 << 32))
    store_word(o, 216, syms | (count << 32))
    store_word(o, 224, strings | ((used-strings) << 32))
    store_word(o, 232, 11 | (80 << 32))
    store_word(o, 240, count << 32)
    store_word(o, 248, count)
    store_word(o, 256, count)
    return used
"""


def generate(root, core):
    sys.path[:0] = [str(core), str(root/"experiments/hia_a64_self"), str(root)]
    if sha256((core/"author_entries.py").read_bytes()).hexdigest() != (
            "948ce74dee4ec510247f008daf50bee066686b762aa1b89e527a9956e96c53bc"):
        raise ValueError("fixed component stubs")
    import author_entries
    from author import source

    text = BODY + author_entries.stubs(author_entries.HOST)
    for marker, value in (("MAC_TAG", b"macos13\n"), ("PHONE_TAG", b"ios16.0\n")):
        text = text.replace(marker, str(int.from_bytes(value, "little")))
    return source(text=text, module="darwin_private")


if __name__ == "__main__":
    sys.stdout.buffer.write(generate(*(Path(arg).resolve(strict=True) for arg in sys.argv[1:])))
