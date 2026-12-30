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
from cold import digest,read as checked,SIGNED,need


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


def inspect(exe):
    image = checked(exe,SIGNED)
    got, mib = 0x3c0000, 172
    subprocess.run(["/usr/bin/codesign","--verify","--strict",exe],check=True,timeout=30)
    need(sorted(subprocess.check_output(["/usr/bin/nm","-u",exe]).split()) == [b"_read",b"_write"], "imports")
    start = [18032,133396,570916,1172520,1655432,1658740,2304776,2588464,2907032,3070068,3426740,3511836]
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
    startup = []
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
                raise ValueError("unexpected call between modules")
    text = (HERE/"Round.lean").read_text().split("def rows : ",1)[1].split("def callOK",1)[0]
    expected = [[int(n,0) for n in fields] for fields in
                re.findall(r"\(([0-9]+), (0x[0-9a-f]+), ([0-9]+)\)",text)]
    need(len(expected) == 30 and expected == startup,"Lean table")
    # Fixed LDRB, CMP, B.NE, SUBS, B.NE loop. Two distinct branches.
    gate = unpack_from("<6I",image,16384+145*4)
    need(gate == (0x3840152c,0x3840156d,0x6b0d019f,0x54000841,0xf100054a,0x54ffff61),
         "comparison opcodes")
    need(branch(16384+148*4,gate[3]) == 16384+214*4 and
         branch(16384+150*4,gate[5]) == 16384+145*4,"reject or continue")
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
    return dict(text=digest(image[16384:stop]),words=(stop-16384)//4,callee_calls=len(startup),
                other_internal_branches=internal,reserved_mib=mib,
                gate=[hex(w) for w in gate],table=digest((HERE/"Round.lean").read_bytes()))


if __name__ == "__main__":
    print(json.dumps(inspect(Path(sys.argv[1]).resolve(strict=True)),sort_keys=True,indent=2))
