"""Opt in to an unsigned scalar entry while leaving normal HIA buffer entries alone."""
from pathlib import Path
import re
import sys

HERE=Path(__file__).resolve().parent
RECOVERY=HERE.parent/"hia_a64_worker_recovery"
sys.path[:0]=[str(HERE),str(RECOVERY)]
from recovery_plan import pin,need

ENTRY="""
def emit(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(o) < 4:
        return 4294967294
    value = widen(invoke(s,o,w))
    store(o,0,value & 255)
    store(o,1,(value >> 8) & 255)
    store(o,2,(value >> 16) & 255)
    store(o,3,(value >> 24) & 255)
    return 4

def widen(value:u32) -> u64:
    return value

def invoke(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    return 0
"""

UNSIGNED="""
def word(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(s) != 4:
        return 0
    n = byte(s,0) | (byte(s,1) << 8)
    return n | (byte(s,2) << 16) | (byte(s,3) << 24)
"""

BUFFER="""
def echo(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(s) > length(o):
        return 4294967294
    i = 0
    while i < length(s):
        store(o,i,byte(s,i))
        i = i+1
    if length(w) == 8:
        i = 0
        while i < 8:
            store(w,i,(length(s) >> (8*i)) & 255)
            i = i+1
        return 0
    return length(s)
"""


def render(code):
    from hepta.hia_agent_assembly import render_assembly
    from tools.generate_hia_artifact_publication import document
    return render_assembly(document(code,"selfhost_exec")).encode()


def adapt(source,*,result="bytes"):
    if result=="bytes":
        return source
    need(result=="u32le","explicit unsigned result profile")
    signature=b"fn f0(v0:readbuf,v1:mutbuf,v2:mutbuf) -> (u32) effects(read,write,trap) entry(b0)\n"
    first,body=source.split(b"\n",1)
    need(first in (b"hia-asm.v1 hepta.hia.program.v8 selfhost",b"hia-asm.v1 hepta.hia.program.v8 selfhost_exec")
         and body.startswith(signature),"canonical three-buffer source with u32 result")
    template=render(ENTRY)
    prefix=template[:template.index(b"fn f2(")]
    need(b'"function":"f2"' in prefix and template.count(b"\nfn ")==3,"single call to original entry")
    def shift(code,skip):
        return re.sub(rb"\bf([0-9]+)\b",lambda m:b"f"+str(int(m[1])+skip).encode(),code)
    moved=shift(body,2)
    need(shift(moved,-2)==body,"original function bytes")
    return prefix+moved
