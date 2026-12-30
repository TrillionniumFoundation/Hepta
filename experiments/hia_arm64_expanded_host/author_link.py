# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Optional authoring only. No assembler, linker or compiler is called here."""
import difflib
from pathlib import Path
from struct import pack
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from entry import ARENA,BASE,BODY,MIB,START,entry


def header():
    info=b"\x7fELF"+bytes([2,1,1])+bytes(9)
    raw=pack("<16sHHIQQQIHHHHHH",info,2,183,1,BASE+START,64,0,0,64,56,3,0,0,0)
    raw+=pack("<II6Q",1,5,0,BASE,BASE,0,0,65536)
    raw+=pack("<II6Q",1,6,0,ARENA,ARENA,0,10*MIB,65536)
    return raw+pack("<II6Q",0x6474e551,6,0,0,0,0,0,16)


PACK="""
def link(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(s) != 128:
        return extract(s, o)
    fill_range(o, 0, 8192, 0)
    i = 0
    total = 8192
    while i < 128:
        size = load_word(s, i)
        if size == 0 or size > 786432 or (size & 3) != 0:
            return INVALID
        total = total + size
        i = i + 8
    store_word(o, 96, total)
    store_word(o, 104, total)
    store_word(o, 128, (total + 65535) & 4294901760)
    prefix(o)
    code(s, o)
    return 8192

def extract(s:readbuf, o:mutbuf) -> u64:
    n = length(s)
    if n < 65536 or (n & 65535) != 0 or n > 1048576:
        return INVALID
    if load_word(s, 0) != MAGIC or load_word(s, 16) != KIND:
        return INVALID
    used = load_word(s, 96)
    if used <= 8192 or used > n or used > 794624 or (used & 3) != 0:
        return INVALID
    if load_word(s, 104) != used or load_word(s, 128) != n or n - used >= 65536:
        return INVALID
    at = 8192
    while at + 8 <= used:
        store_word(o, at - 8192, load_word(s, at))
        at = at + 8
    while at < used:
        store(o, at - 8192, byte(s, at))
        at = at + 1
    return used - 8192

def prefix(o:mutbuf) -> u64:
"""


def linker(root):
    sys.path[:0]=[str(root/"experiments/hia_a64_self"),str(root)]
    from author import source
    raw=header()
    def word(start):
        return int.from_bytes(raw[start:start+8],"little")
    unit=PACK.replace("MAGIC",str(word(0))).replace("KIND",str(word(16)))
    for offset in range(0,len(raw),8):
        value=word(offset)
        if value:
            unit+=f"    store_word(o, {offset}, {value})\n"
    unit+="    return 0\n\ndef code(s:readbuf, o:mutbuf) -> u64:\n    at = 8192\n"
    words,_=entry()
    index=0
    for i in range(0,len(words),2):
        pair=words[i:i+2]
        offset=START+4*i
        expr=[]
        for j,v in enumerate(pair):
            if isinstance(v,str):
                site=offset+4*j
                expr.append(f"({0x94000000} | ((at - {site}) >> 2))")
            else:
                expr.append(str(v))
        unit+=f"    store_word(o, {offset}, {expr[0]} | ({expr[1]} << 32))\n"
        if any(isinstance(v,str) for v in pair):
            unit+=f"    at = at + load_word(s, {index*8})\n"
            index+=1
    return source(text=unit+"    return at\n",module="arm64_join")


def route(root):
    sys.path.insert(0,str(root/"experiments/hia_cross_native"))
    import route as router
    fn=router.generate
    target="host=TARGETS[0]"
    import inspect
    original=inspect.getsource(fn)
    if original.count(target)!=1:
        raise ValueError("unexpected host selector")
    table=dict(fn.__globals__)
    exec(original.replace(target,"host=TARGETS[1]"),table)
    old=fn(root)
    if old!=(root/"experiments/hia_cross_native/route.hepta").read_bytes():
        raise ValueError("unexpected router")
    new=table["generate"](root)
    return "".join(difflib.unified_diff(old.decode().splitlines(True),new.decode().splitlines(True),
                                       "route.hepta","armroute.hepta",n=0)).encode()


if __name__=="__main__":
    root=Path(sys.argv[1]).resolve(strict=True)
    sys.stdout.buffer.write({"pack":linker,"route":route}[sys.argv[2]](root))
