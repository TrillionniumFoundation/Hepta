# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Reproduce the HIA Win64 read-only writer from the pinned portable sources."""
import ast
from hashlib import sha256
from pathlib import Path
import runpy
import sys

PROLOGUE=r'''
def prologue(w:mutbuf, o:mutbuf, block:u64) -> u64:
    # Entry RSP = 8 mod 16. Allocate 144 slots plus eight alignment bytes.
    xbytes("48 81 ec 88 04 00 00")
    # R10 holds RCX (base), R11 holds RDX (size), both volatile in Win64.
    xbytes("49 89 ca 49 89 d3")
    xbytes("49 81 fb ff ff 00 00")
    xbytes("76 11")
    failure(o, 1)
    xbytes("4d 85 db 74 2f")
    xbytes("4d 85 d2 75 11")
    failure(o, 2)
    xbytes("4c 89 d0 4c 01 d8 73 11")
    failure(o, 3)
    p = next_node(w, child(w, field(w, block, K_params)))
    i = 0
    while p != NONE:
        if i >= 4:
            put(o, ERROR, 1)
            return 0
        if i < 2:
            ins(o, 3, choose(i == 0, 0xc08944, 0xc88944))
        else:
            # Win64 slots 5 and 6 after the return address and home space.
            ins(o, 3, 0x24848b)
            ins(o, 4, 1160 + 8 * (i + 3))
        memory(o, 1, 0, slot_id(o, p))
        i = i + 1
        p = next_node(w, p)
    return 0

def failure(o:mutbuf, status:u64) -> u64:
    ins(o, 1, 0xb8)
    ins(o, 4, status)
    xbytes("48 c1 e0 20")
    xbytes("48 81 c4 88 04 00 00 c3")
    return 0

def access_buffer(w:mutbuf, o:mutbuf, inst:u64, op:u64) -> u64:
    if op == 19:
        xbytes("4c 89 d8")
        return 0
    put(o, READS, 1)
    memory(o, 0, 0, slot_id(o, argument(w, o, inst, 1)))
    if op == 20:
        # unsigned i < length, then MOVZX from [r10 + rax]
        xbytes("4c 39 d8 72 02 0f 0b")
        xbytes("41 0f b6 04 02")
    else:
        # length >= 8, i <= length - 8, then a little-endian unaligned load.
        xbytes("49 83 fb 08 73 02 0f 0b")
        xbytes("4c 89 d9 48 83 e9 08")
        xbytes("48 39 c8 76 02 0f 0b")
        xbytes("49 8b 04 02")
    return 0
'''


def generate(root,scalar,buffer):
    base=scalar/"author.py"
    source=buffer/"author.py"
    if sha256(base.read_bytes()).hexdigest()!="ae745b9c3485e94a753ccb88119b25c78e15b46db614d048da2f3836360d4fff":
        raise ValueError("unexpected Win64 flow writer")
    if sha256(source.read_bytes()).hexdigest() not in {
        "e91a2ccc296991ad79b2be8cc69eb35ac93667b32315dc3b22544cf5b17f2ff5",
        "af34f9ff5209ff3da26999563b1b6bde3c421c26806bcd1330560fb322993326",
    }:
        raise ValueError("unexpected buffer writer")
    win=runpy.run_path(str(base))
    buf=runpy.run_path(str(source))
    author=buf["author"]
    body=buf["BODY"]
    body=body[:body.index("    if length(s) <= 8")] + (
        "    if length(s) == 0 or length(s) > 65528 or length(o) < 1048576:\n        return BAD\n"
    ) + body[body.index("    if widen(core_admission("):]
    body=body[:body.index("    if target != X86")] + win["FINISH"] + body[body.index("\ndef index_graph("):]
    prologue=buf["re"].sub(r'xbytes\("([0-9a-f ]+)"\)',buf["sequence"],PROLOGUE)
    body=body[:body.index("\ndef prologue(")] + prologue + body[body.index("\ndef checked("):]
    body=body[:body.index("\ndef aop(")] + body[body.index("\ndef xop("):]
    # The low 16 bits of the second slot encode 1160/8 = 145.
    container=win["COFF"].replace("0x0049010700020701","0x0091010700020701")
    body=body[:body.index("\ndef elf(")] + container
    for old,new in (("    put(o, X64, choose(target == X86, 1, 0))\n",""),
                    ("ins(o, 4, 1152)","ins(o, 4, 1160)")):
        if body.count(old)!=1:
            raise ValueError("writer changed")
        body=body.replace(old,new)
    body=body.replace("    x = get(o, X64)\n","")
    trimmed=ast.unparse(win["X64"]().visit(ast.parse(body)))
    if "X64" in trimmed or "aop(" in trimmed:
        raise ValueError("unhandled branch")
    author.__globals__["BODY"]=trimmed
    core=(root/"examples/hia_bootstrap/core_admission.hepta").read_text()
    return author()+core.split("\n",1)[1].replace("fn f0(","fn f76(",1)


if __name__=="__main__":
    root=Path(sys.argv[1]).resolve(strict=True)
    dirs=[Path(x).resolve(strict=True) for x in sys.argv[2:]] or [
        root/"experiments/hia_win64_source",root/"experiments/hia_portable_buffer"]
    sys.stdout.write(generate(root,*dirs))
