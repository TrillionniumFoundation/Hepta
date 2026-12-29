"""Bind complete ordered slot inventories to a small HIA activation and recovery policy."""
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
RELA=HERE.parent/"hia_a64_relocation_delivery"
sys.path[:0]=[str(HERE),str(RELA)]
import rela_flow as prior
from rela_author import LINK,STATIC,words,finish,need,pin,cold,canonical,pack,old

POLICY="""
def control(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(s) != 2307 or length(o) < 80000 or length(w) < 8192:
        return 4294967295
    op = byte(s,0)
    active = byte(s,1)
    pending = byte(s,2)
    a = approved(s,o,w,3,1152,0,1) == 1
    b = approved(s,o,w,1155,1152,1,2) == 1
    known = active == 65 or active == 66
    clean = pending == 45
    valid = (active == 65 and a) or (active == 66 and b)
    if op == 73 and active == 45 and clean and a:
        return reply(o,87,65)
    if op == 80 and active == 65 and clean and a and b:
        return reply(o,80,66)
    if op == 67 and active == 65 and pending == 66 and a and b:
        return reply(o,87,66)
    if op == 75 and active == 66 and clean and a:
        return reply(o,87,65)
    if op == 82:
        if clean and valid:
            return reply(o,75,active)
        if a:
            return reply(o,87,65)
    if op == 83 and clean and valid:
        return reply(o,88,active)
    if op == 85 and known and clean and valid:
        return reply(o,85,85)
    store(o,0,33)
    return 1

def reply(o:mutbuf, verb:u64, slot:u64) -> u64:
    store(o,0,verb)
    store(o,1,slot)
    return 2
"""


def products(s):
    both={"compiler":("../source/stage3",s.images["stage3"])}
    for label,(tool,_) in old.TOOLS.items():
        both["tool-"+label]=(label+".artifact",s.tools.images[tool])
    both["writer"]=("r-writer",s.rela.images["r-writer"])
    a=dict(both,linker=("linker",s.link.builder))
    b=dict(both,linker=("r-linker",s.rela.images["r-linker"]))
    for row in s.link.rows.values():
        name="scalar-"+row.key
        a[name]=(row.key+".linked",(row.image,row.text))
        b[name]=("r."+row.key,s.rela.images["r."+row.key])
    need(len(a)==len(b)==18 and list(a)==list(b),"two fixed complete slots")
    return {"A":a,"B":b}


def inventory(slot):
    return "".join(pin(image) for path,(image,code) in slot.values()).encode()


def policy(slots):
    digests=[pin(inventory(slot)) for slot in slots.values()]
    need(len(set(digests))==2,"different slot contents")
    return finish(POLICY+words("bindings","".join(digests).encode()))
