# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Reproduce the checked-in HIA modules. The running tool does not need Python."""
from hashlib import sha256
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from dual_entry import boot

PLAN=r'''
def plan(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    n = length(s)
    if n < 8 or n > 8388608 or length(o) < 256:
        return INVALID
    tag = load_word(s, 0)
    if tag == RAW:
        if n > 1048576:
            return INVALID
        store_word(o, 0, 0)
        store_word(o, 8, n)
        return 1
    if tag != SELF and tag != CROSS:
        return INVALID
    count = choose(tag == SELF, 3, 16)
    at = 8
    i = 0
    while i < count:
        if n - at < 8:
            return INVALID
        size = load_word(s, at)
        at = at + 8
        if size < 8 or size > 1048576 or size > n - at:
            return INVALID
        if load_word(s, at) != RAW:
            return INVALID
        store_word(o, 16 * i, at)
        store_word(o, 16 * i + 8, size)
        at = at + size
        i = i + 1
    if at != n:
        return INVALID
    return count
'''


def generate(root,previous,mode):
    sys.path[:0]=[str(root/"experiments/hia_a64_self"),str(root),str(previous)]
    from author import source
    if mode=="plan":
        unit=PLAN
        for token,magic in (("RAW",b"hia-asm."),("SELF",b"HIAARM01"),("CROSS",b"HIACRA01")):
            unit=unit.replace(token,str(int.from_bytes(magic,"little")))
        return source(text=unit,module="arm64_plan")

    for name,key in (("entry.py","6b9f4c6627ed2fe90992aa5455169a03d152ea73564bfa07248ea4dcfc1ec1d2"),
                     ("author_link.py","859d50a7b6b64d0a3d70644aa3a20028e97a19afe27b924e8a2289b056bf654f")):
        if sha256((previous/name).read_bytes()).hexdigest()!=key:
            raise ValueError(name)
    sys.path.insert(0,str(previous))
    import author_link as prior
    # Keep the cross header and all cross relocations exactly unchanged.
    # Ask the prior authoring function for its input text, before HIA lowering.
    unit=prior.PACK
    for old,new in (("if length(s) != 128:","if length(s) != 128 and length(s) != 24:"),
                    ("while i < 128:","while i < length(s):"),
                    ("    code(s, o)","""    if length(s) == 24:
        store_word(o, 160, 27262976)
        dual(s, o)
    else:
        code(s, o)""")):
        if unit.count(old)!=1:
            raise ValueError(old)
        unit=unit.replace(old,new)
    import inspect
    base=inspect.getsource(prior.linker)
    marker='return source(text=unit+"    return at\\n",module="arm64_join")'
    if base.count(marker)!=1:
        raise ValueError("linker template")
    table=dict(prior.linker.__globals__,PACK=unit)
    exec(base.replace(marker,'return unit+"    return at\\n"'),table)
    unit=table["linker"](root)
    unit+="\ndef dual(s:readbuf, o:mutbuf) -> u64:\n"
    unit+="    compiler = 8192\n    join_at = compiler + load_word(s, 0)\n"
    unit+="    planner = join_at + load_word(s, 8)\n"
    addresses={"plan":"planner","compiler":"compiler","join":"join_at"}
    words,_=boot()
    for i in range(0,len(words),2):
        pair=words[i:i+2]
        offset=4096+4*i
        expr=[]
        for j,v in enumerate(pair):
            if isinstance(v,str):
                site=offset+4*j
                expr.append(f"({0x94000000} | (({addresses[v]} - {site}) >> 2))")
            else:
                expr.append(str(v))
        unit+=f"    store_word(o, {offset}, {expr[0]} | ({expr[1]} << 32))\n"
    return source(text=unit+"    return 0\n",module="arm64_dual_join")


if __name__=="__main__":
    if len(sys.argv)!=4 or sys.argv[3] not in ("plan","join"):
        raise SystemExit("usage: generate_dual.py HEPTA_ROOT EXPANDED_HOST plan|join")
    root,previous=[Path(s).resolve(strict=True) for s in sys.argv[1:3]]
    sys.stdout.buffer.write(generate(root,previous,sys.argv[3]))
