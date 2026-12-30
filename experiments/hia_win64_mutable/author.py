# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Reproduce both HIA prefixes. Build and production commands do not run Python."""
import ast
from hashlib import sha256
from pathlib import Path
import runpy
import sys


# Win64 code fragments. reference.py independently regenerates complete functions.
ENTRY=(
    "4881ec880400004889cf4889d64d89c24d89cb4881feffff00007613b80100000048c1e0"
    "204881c4880400005e5fc34885f674334885ff7513b80200000048c1e0204881c4880400"
    "005e5fc34889f84801f07313b80300000048c1e0204881c4880400005e5fc34981fbffff"
    "00007613b80100000048c1e0204881c4880400005e5fc34d85db745b4d85d27513b80200"
    "000048c1e0204881c4880400005e5fc34c89d04c01d87313b80300000048c1e0204881c4"
    "880400005e5fc34885f674234839f8761e4889f84801f04c39d07613b80400000048c1e0"
    "204881c4880400005e5fc3"
)
STEP="4881ec00100000c6042400"
SHADOW="4c899424800400004c89d24c8d9424880400004d85db741131c08a0c0241880c0248ffc04c39d872f1"
COMMIT="4889c148c1e920751f4d85db741a488b94248004000031c9458a040a4488040a48ffc14c39d972f0"
EXIT="4881c4880400005e5fc3"
TX_EXIT="4881c4880401005e5fc3"

PROLOGUE=r'''
def prologue(w:mutbuf, o:mutbuf, block:u64) -> u64:
    seq_guard(o)
    p = next_node(w, item(w, field(w, block, K_params), 1))
    i = 0
    while p != NONE:
        if i >= 2:
            put(o, ERROR, 1)
            return 0
        # Two pushed nonvolatile registers, return address and Win64 home space.
        ins(o, 3, 0x24848b)
        ins(o, 4, FRAME + 56 + i * 8)
        memory(o, 1, 0, slot_id(o, p))
        i = i + 1
        p = next_node(w, p)
    return 0
'''


def once(body,old,new):
    if body.count(old)!=1:
        raise ValueError("unexpected authoring source")
    return body.replace(old,new)


def unwind(tx):
    # Code offsets after each push and sub rsp. The 4 KiB steps each have
    # a 7-byte SUB followed by 4-byte initialization of the new stack page.
    allocations=16 if tx else 0
    end=9+11*allocations
    codes=bytearray((1,end,4+2*allocations,0,end,1,145,0))
    for i in reversed(range(allocations)):
        codes.extend((9+i*11,1,0,2))
    codes.extend((2,0x60,1,0x70))
    return bytes(codes)


def envelope(coff,tx):
    data=unwind(tx)
    insert=[]
    for offset in range(0,len(data),8):
        value=int.from_bytes(data[offset:offset+8],"little")
        insert.append(f"    store_word(o, xdata + {offset}, {value})")
    # Last store zeroes the first four bytes of pdata (begin offset 0).
    coff=once(coff,"pdata = xdata + 8","pdata = xdata + "+str(len(data)))
    coff=once(coff,"xdata, 8,","xdata, "+str(len(data))+",")
    return once(coff,"    store_word(o, xdata, 0x0049010700020701)","\n".join(insert))


def generate(scalar,mutable,tx):
    base=scalar/"author.py"
    source=mutable/"author.py"
    if sha256(base.read_bytes()).hexdigest()!="ae745b9c3485e94a753ccb88119b25c78e15b46db614d048da2f3836360d4fff":
        raise ValueError("unexpected Win64 flow writer")
    if sha256(source.read_bytes()).hexdigest()!="5a92e85160e3a4f8a8707dec0b16db6efccd6c4684b9b4171e9d2e832eb9e34b":
        raise ValueError("unexpected mutable writer")
    win=runpy.run_path(str(base))
    buf=runpy.run_path(str(source))
    author=buf["author"]
    body=buf["BODY"]
    body=body[:body.index("    if length(s) <= 8")] + (
        "    if length(s) == 0 or length(s) > 65528 or length(o) < 1048576:\n        return BAD\n"
    ) + body[body.index("    if widen(core_admission("):]
    body=body[:body.index("    if target != X86")] + win["FINISH"] + body[body.index("\ndef index_graph("):]
    prologue=PROLOGUE.replace("FRAME",str(66696 if tx else 1160))
    body=body[:body.index("\ndef prologue(")] + prologue + body[body.index("\ndef fetch("):]
    body=body[:body.index("\ndef aop(")] + body[body.index("\ndef xop("):]
    body=body[:body.index("\ndef elf(")] + envelope(win["COFF"],tx)
    body=once(body,"    put(o, X64, choose(target == X86, 1, 0))\n","")
    body=body.replace("    x = get(o, X64)\n","")
    chunks=buf["chunks"]
    enter=("5756"+STEP*16+ENTRY.replace(EXIT,TX_EXIT)+SHADOW) if tx else "5756"+ENTRY
    leave=COMMIT+TX_EXIT if tx else EXIT
    body=once(body,chunks(buf["SEQUENCES"]["guard"][0]),chunks(enter))
    body=once(body,
              "            ins(o, 3, 0xc48148)\n            ins(o, 4, 1152)\n            ins(o, 1, 0xc3)\n",
              "".join("    "+line for line in chunks(leave).splitlines(True)))
    trimmed=ast.unparse(win["X64"]().visit(ast.parse(body)))
    if "X64" in trimmed or "aop(" in trimmed:
        raise ValueError("unhandled branch")
    author.__globals__["BODY"]=trimmed
    return author()


if __name__=="__main__":
    if len(sys.argv)!=5 or sys.argv[4] not in ("mutable","rollback"):
        raise SystemExit("usage: author.py ROOT WIN64_SOURCE_DIR PORTABLE_MUTABLE_DIR mutable|rollback")
    sys.stdout.write(generate(Path(sys.argv[2]),Path(sys.argv[3]),sys.argv[4]=="rollback"))
