# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Independent instruction plan for known constant plus three AAPCS64 calls."""
from struct import unpack_from
import subprocess


def assemble(t,value,variant):
    t.c.need(value in (37,73),"reviewed immediate")
    sub = "sub sp, sp, #1, lsl #12\n"
    add = "add sp, sp, #1, lsl #12\n"
    if variant == 0:
        entry = sub+"str x30, [sp]\n"
        leave = "ldr x30, [sp]\n"+add
    elif variant == 1:
        entry = sub+"stp x29, x30, [sp]\nmov x29, sp\n"
        leave = "ldp x29, x30, [sp]\n"+add
    else:
        entry = "stp x29, x30, [sp, #-16]!\nmov x29, sp\n"+sub+"str xzr, [sp]\n"
        leave = "mov sp, x29\nldp x29, x30, [sp], #16\n"
    source = ".text\n"
    for i in range(4):
        source += f".L{i}:\n"+entry
        if not i:
            source += f"movz x0, #{value}\n"
            source += "".join(f"movk x0, #0, lsl #{shift}\n" for shift in (16,32,48))
        else:
            source += f"bl .L{i-1}\n"
        source += "str x0, [sp, #1024]\nldr x0, [sp, #1024]\n"+leave+"ret\n"
    subprocess.run(["clang-21","-target","aarch64-linux-gnu","-x","assembler","-c","-","-o","plan.o"],
                   input=source.encode(),cwd=t.tmp,check=True,timeout=10)
    subprocess.run(["llvm-objcopy-21","-O","binary","--only-section=.text","plan.o","plan.bin"],
                   cwd=t.tmp,check=True,timeout=10)
    code = (t.tmp/"plan.bin").read_bytes()
    t.c.need(len(code) == 140+16*variant,"four numerical procedures")
    return code


def elf(c,raw):
    c.need(raw[:6] == b"\x7fELF\2\1" and unpack_from("<HH",raw,16) == (1,183),"ELF AArch64")
    start, = unpack_from("<Q",raw,40)
    item,n,idx = unpack_from("<HHH",raw,58)
    c.need(item == 64 and start+item*n == len(raw) and 0 < idx < n,"ELF sections")
    sections = [unpack_from("<IIQQQQIIQQ",raw,start+i*item) for i in range(n)]

    def strings(i,pos):
        head = sections[i]
        off = head[4]+pos
        return raw[off:raw.index(0,off,head[4]+head[5])]

    text, = [i for i,s in enumerate(sections) if strings(idx,s[0]) == b".text"]
    sym, = [s for s in sections if s[1] == 2]
    c.need(sym[-1] == 24 and sym[5] % 24 == 0 and sections[text][2] & 6 == 6,"ELF tables")
    symbols = {}
    for pos in range(sym[4],sym[4]+sym[5],24):
        name,info,other,number,value,size = unpack_from("<IBBHQQ",raw,pos)
        if info:
            name = strings(sym[6],name)
            c.need(info in (2,18) and other == 0 and number == text and name not in symbols,"ELF function")
            symbols[name] = value,info == 18
    return sections[text][4],sections[text][5],symbols


def mach(c,raw,platform):
    c.need(unpack_from("<4I",raw) == (0xfeedfacf,0x100000c,0,1),"Mach-O ARM64")
    count,size = unpack_from("<2I",raw,16)
    pos = 32
    text = tables = system = None
    for _ in range(count):
        tag,n = unpack_from("<II",raw,pos)
        if tag == 0x19:
            sections, = unpack_from("<I",raw,pos+64)
            for k in range(sections):
                start = pos+72+k*80
                name,seg,va,extent,off = unpack_from("<16s16sQQI",raw,start)
                if name.rstrip(b"\0") == b"__text":
                    c.need(text is None and not va and seg.rstrip(b"\0") == b"__TEXT","Mach-O code")
                    text = off,extent
        elif tag == 2:
            tables = unpack_from("<4I",raw,pos+8)
        elif tag == 0x32:
            system, = unpack_from("<I",raw,pos+8)
        pos += n
    c.need(pos == 32+size and system == platform and tables and text,"Mach-O target")
    off,n,names,length = tables
    symbols = {}
    for pos in range(off,off+16*n,16):
        ix,tag,sect,desc,address = unpack_from("<IBBHQ",raw,pos)
        name = raw[names+ix:raw.index(0,names+ix,names+length)]
        c.need(sect == 1 and tag in (14,15) and not desc and name not in symbols,"Mach-O symbol")
        symbols[name.removeprefix(b"_")] = address,tag == 15
    return *text,symbols


def coff(c,raw):
    target,count,stamp,off,n,opt,flags = unpack_from("<HHIIIHH",raw)
    c.need(target == 0xaa64 and count == 3 and stamp == opt == flags == 0,"AArch64 COFF")
    name,_,_,size,start = unpack_from("<8s4I",raw,20)
    c.need(name.rstrip(b"\0") == b".text","COFF text")
    symbols = {}
    i = 0
    while i < n:
        name,value,number,kind,scope,aux = unpack_from("<8sIhHBB",raw,off+18*i)
        name = name.rstrip(b"\0")
        if number == 1 and not name.startswith(b"."):
            c.need(kind == 32 and scope in (2,3) and name not in symbols,"COFF function")
            symbols[name] = value,scope == 2
        i += aux+1
    return start,size,symbols


def inspect(c,index,raw,planned):
    if index < 2:
        off,size,symbols = elf(c,raw)
    elif index < 4:
        off,size,symbols = mach(c,raw,index-1)
    else:
        off,size,symbols = coff(c,raw)
    section = raw[off:off+size]
    c.need(section == planned,(index,off,size,"independent AArch64 instructions",section.hex()[:400]))
    delta = (0,4,4,4,8)[index]
    expected = {b"f1":(0,False),b"f2":(44+delta,False),b"f3":(76+2*delta,False),b"f0":(108+3*delta,True)}
    c.need(symbols == expected,(index,"public f0 and private providers",symbols))
    return dict(sha256=c.digest(raw),size=len(raw),text=c.digest(section),start=off,public_f0=symbols[b'f0'][0])
