# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Bind the Lean table to real signed executables. Inspect these fixed compiler products only."""
from pathlib import Path
import json
import re
from struct import unpack_from
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from build import SIGNED,EXPECTED
from layout import need,digest
from session import checked

TABLE = "3c5cdd37bb09ea09c55314fa0fb64744fc821d976843e02883b784cfe4cdc508"
RECEIPT = "a11dc9c801c1a70e356710c053be1c360d6eb7ff455cf361f00d692eebbbb371"


def branch(pc, word):
    if word & 0x7c000000 == 0x14000000:
        field, bits = word, 26
    elif word & 0xff000010 == 0x54000000 or word & 0x7e000000 == 0x34000000:
        field, bits = word >> 5, 19
    elif word & 0x7e000000 == 0x36000000:
        field, bits = word >> 5, 14
    else:
        return None
    sign = 1 << (bits-1)
    return pc+4*(((field & (2*sign-1)) ^ sign)-sign)


def inspect(exe, digest_, group, got, mib, cross):
    image = checked(exe,digest_)
    subprocess.run(["/usr/bin/codesign","--verify","--strict",exe],check=True,timeout=30)
    need(sorted(subprocess.check_output(["/usr/bin/nm","-u",exe]).split()) == [b"_read",b"_write"], "imports")
    start = group["starts"]
    stop = start[-1]
    need(stop == 16384+unpack_from("<Q",image,216)[0] and stop <= got-64, "extent")
    need(unpack_from("<4I",image) == (0xfeedfacf,0x100000c,0,2),"arm64 executable")
    pos = 32
    seen = set()
    for i in range(unpack_from("<I",image,16)[0]):
        op,n = unpack_from("<II",image,pos)
        if op == 25:
            segment,addr,extent,off,size,maximum,init = unpack_from("<16s4Q2I",image,pos+8)
            need(maximum & 6 != 6 and init & 6 != 6,"non-writable text")
            if segment.rstrip(b"\0") == b"__DATA":
                need(addr == (1<<32)+got+16384 and not size and extent == mib<<20,"BSS")
                seen.add("BSS")
        if op == 0x80000028:
            need(unpack_from("<Q",image,pos+8)[0] == 16384,"LC_MAIN")
            seen.add("entry")
        pos += n
    need(seen == {"BSS","entry"},"commands")
    adapter = start[1]-2176
    startup = []
    external = []
    internal = 0
    for i,left in enumerate([16384]+start[:-1]):
        right = start[i]
        for pc in range(left,right,4):
            word, = unpack_from("<I",image,pc)
            to = branch(pc,word)
            if to is None:
                continue
            if left <= to < right:
                if not i and word>>26 == 37:
                    startup.append([pc,word,to])
                else:
                    internal += 1
                continue
            need(word>>26 == 37, "outbound BL")
            if not i:
                need(to in start[:-1] or to in (got-64,got-52),"import or module")
                startup.append([pc,word,to])
            else:
                j = len(external)
                need(cross and i == 1 and pc == adapter+136*j+100 and to == start[j+1], "component target")
                external.append([pc,word,to])
    if cross:
        need(len(external) == 16 and len(startup) == 3 and external == group["calls"], "controller")
        for i in range(16):
            words = unpack_from("<34I",image,adapter+i*136)
            need(words[0] == 0xa9bf7bf0 and words[28:30] == (0xa8c17bf0,0xd65f03c0),"x16 and LR")
    else:
        need(len(startup) == 25 and not external and startup == group["calls"],"compiler")
    objdump = subprocess.check_output(["xcrun","--find","llvm-objdump"]).decode().strip()
    data = subprocess.check_output([objdump,"-d","--no-show-raw-insn",exe],timeout=120)
    need(not re.search(rb"\b[wx]18\b|<unknown>|\t(?:svc|blr|udf|hvc|smc|\.\w+)\b",data),"register or opcode")
    pc = 16384
    for m in re.finditer(rb"(?m)^([a-f0-9]+):\s+(\S+)(.*)$",data):
        address,insn,rest = m.groups()
        need(int(address,16) == (1<<32)+pc,"disassembly")
        if start[0] <= pc < stop:
            need(not re.search(rb"\b[wx](?:19|2[0-8])\b",rest),"callee-saved register")
        if insn == b"br":
            need(pc in (got-56,got-44) and rest.strip() == b"x16","dynamic import")
        if insn == b"ret":
            need(not rest.strip(),"LR")
        pc += 4
        if pc == stop:
            pc = got-64
    need(pc == got-40,"all instructions")
    summary = dict(text=digest(image[16384:stop]), words=(stop-16384)//4,
                   non_table_branches=internal, calls=len(startup)+len(external), reserved_mib=mib)
    return summary,startup+external


def verify(out):
    tables = json.loads(checked(HERE/"differential.json",RECEIPT))
    a, one = inspect(out/"hia-maker",SIGNED,tables["maker"],0x340000,106,False)
    b, two = inspect(out/"hia-cross",EXPECTED["hia-cross"],tables["cross"],0x680000,22,True)
    text = checked(HERE/"Cross.lean",TABLE).decode().split("def rows : ",1)[1].split("def callOK",1)[0]
    expected = [[int(n,0) for n in fields] for fields in
                re.findall(r"\(([0-9]+), (0x[0-9a-f]+), ([0-9]+)\)",text)]
    need(len(expected) == 44 and expected == one+two,"Lean table")
    return dict(maker=a,cross=b,table=TABLE)


if __name__ == "__main__":
    print(json.dumps(verify(Path(sys.argv[1]).resolve(strict=True)),sort_keys=True,indent=2))
