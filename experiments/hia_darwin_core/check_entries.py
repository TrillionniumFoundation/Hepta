# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Check the entry controller bodies, all argument bridges and every relocation."""
from pathlib import Path
from struct import pack,unpack_from
import subprocess
from tempfile import TemporaryDirectory

# Original input at 0, result at 16, workspace at 32. Each is a 16-byte pair.
HOST=[("darwin",0,32,1),("compiler",0,32,1),("compiler",0,16,1),
      ("join",32,16,1),("darwin",32,32,1)]
CROSS=[("route",0,32,1),("frontend",32,32,1)]+[
    (name,32,16,3) for name in
    "flow buffer mutable win xreg areg wreg xcheck acheck guide rollback wbuf wmut wback".split()]


def need(condition,where):
    if not condition:
        raise ValueError(where)


def assembled(modules):
    source=".text\n"
    for name,src,dest,space in modules:
        source+=f"""
    stp x16,x30,[sp,#-16]!
    mov x8,x0
    ldp x0,x6,[x8,#{src}]
    ldp x2,x7,[x8,#{dest}]
    ldp x4,x5,[x8,#32]
    ldr x9,[x8,#48]
    ldr x1,[x8,#64]
    ldr x10,[x8,#80]
    mov x3,#1048576
    mov x11,#{space<<20}
    cmp x9,x6
    b.hi 1f
    sub x6,x6,x9
    cmp x1,x6
    b.hi 1f
    cmp x10,x7
    b.hi 1f
    sub x7,x7,x10
    cmp x3,x7
    b.hi 1f
    cmp x11,x5
    b.hi 1f
    add x0,x0,x9
    add x2,x2,x10
    mov x5,x11
    bl _hia_{name}
    b 2f
1:  movn w0,#0
2:  ldp x16,x30,[sp],#16
    ret
    nop
    nop
    nop
    nop
"""
    with TemporaryDirectory() as tmp:
        file=Path(tmp)/"abi.o"
        subprocess.run(["clang","-target","arm64-apple-macos13","-x","assembler","-c","-","-o",file],
                       input=source.encode(),timeout=20,check=True)
        image=file.read_bytes()
    off,step=32,0
    for _ in range(unpack_from("<I",image,16)[0]):
        op,step=unpack_from("<2I",image,off)
        if op==25:
            size,start=unpack_from("<QI",image,off+112)
            need(size==136*len(modules),"adapter length")
            return image[start:start+size]
        off+=step
    raise ValueError("adapter section")


def envelope(role,text):
    modules=HOST if role=="host" else CROSS
    table=sorted({name for name,*_ in modules})
    n=len(modules)
    m=len(table)
    start=len(text)-136*n
    need(start>0 and start%4==0,"internal function table")
    # The model has already checked the unbound HIA body. Replace exactly
    # the final slots with our independent Clang assembly for comparison.
    code=text[:start]+assembled(modules)
    labels=b"\0_hia_entry\0"
    symbols=pack("<IBBHQ",1,15,1,0,0)
    for name in table:
        symbols+=pack("<IBBHQ",len(labels),1,0,0,0)
        labels+=b"_hia_"+name.encode()+b"\0"
    rels=b""
    for i,(name,*_) in enumerate(modules):
        addr=start+136*i+100
        rels=pack("<II",addr,0x2d000001+table.index(name))+rels
    size=len(code)
    reloc=(320+size+7)&-8
    syms=reloc+len(rels)
    header=pack("<8I",0xfeedfacf,0x0100000c,0,1,4,280,0,0)
    header+=pack("<II16s4Q4I",25,152,b"",0,size,320,size,7,7,1,0)
    header+=pack("<16s16s2Q8I",b"__text",b"__TEXT",0,size,320,4,reloc,n,0x80000400,0,0,0)
    header+=pack("<6I",50,24,1,13<<16,0,0)
    header+=pack("<6I",2,24,syms,m+1,syms+len(symbols),len(labels))
    header+=pack("<20I",11,80,0,0,0,1,1,m,*([0]*12))
    return (header.ljust(320,b"\0")+code).ljust(reloc,b"\0")+rels+symbols+labels
