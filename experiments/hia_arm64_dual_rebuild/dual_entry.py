# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Author the HIA linker's fixed AArch64 instructions, plus test-only assembly."""
MODULES=["compiler","join","plan"]
CALLS=["plan","compiler","join","join"]
MIB=1<<20
BASE=0x400000
START=0x1000
BODY=0x2000
ARENA=0x2000000


def boot():
    labels={}
    words=[]
    lines=[".text",".global _start","_start:"]
    def emit(word,asm):
        words.append(word)
        lines.append("    "+asm)
    def mark(name):
        labels[name]=len(words)
        lines.append(name+":")
    def branch(name,cc=None):
        insn="b"+("."+cc if cc else "")
        cond={"eq":0,"ne":1,"hs":2,"lo":3,"hi":8,"le":13}
        emit((name,cond[cc] if cc else None),insn+" "+name)
    def call(name):
        emit(name,"bl hia_"+name)
    def const(r,n):
        shift=0
        if n>=65536:
            if n&65535:
                raise ValueError(n)
            n>>=16
            shift=1
        emit(0xd2800000 | shift<<21 | n<<5 | r,f"movz x{r}, #{n}, lsl #{16*shift}")
    def move(d,s):
        emit(0xaa0003e0 | s<<16 | d,f"mov x{d}, x{s}")
    def alu(op,d,x,y):
        code=0x8b000000 if op=="add" else 0xcb000000
        emit(code | y<<16 | x<<5 | d,f"{op} x{d}, x{x}, x{y}")
    def add(d,s,amount):
        emit(0x91000000 | amount<<10 | s<<5 | d,f"add x{d}, x{s}, #{amount}")
    def cmp(r,n):
        emit(0xf100001f | n<<10 | r<<5,f"cmp x{r}, #{n}")
    def cmpreg(a,b):
        emit(0xeb00001f | b<<16 | a<<5,f"cmp x{a}, x{b}")
    def syscall(n):
        const(8,n)
        emit(0xd4000001,"svc #0")
    def transfer(n):
        syscall(n)
        emit(0xb100101f,"cmn x0, #4")
    def arguments(out,scratch,capacity=1,skip=0):
        const(2,ARENA+out*MIB)
        if skip:
            add(2,2,skip)
        const(3,MIB)
        const(4,ARENA+scratch*MIB)
        const(5,capacity*MIB)
    def validate(cap=MIB):
        cmp(0,0)
        branch("bad","eq")
        const(9,cap)
        cmpreg(0,9)
        branch("bad","hi")

    def load(d,s,offset=0):
        emit(0xf9400000 | (offset//8)<<10 | s<<5 | d,f"ldr x{d}, [x{s}, #{offset}]")

    # Linux entry. Request at [0,8 MiB + 1), HIA plan in MiB 9, compiler
    # output in MiB 10 and scratch in MiB 11. The final ELF starts at MiB 12.
    emit(0xf94003e9,"ldr x9, [sp]")
    cmp(9,1)
    branch("usage","ne")
    const(19,ARENA)
    const(20,ARENA+9*MIB)
    const(21,0)
    const(23,8*MIB)
    add(23,23,1)
    mark("read_again")
    const(0,0)
    alu("add",1,19,21)
    alu("sub",2,23,21)
    transfer(63)
    branch("read_again","eq")
    cmp(0,0)
    branch("read_done","eq")
    branch("io","le")
    alu("add",21,21,0)
    cmpreg(21,23)
    branch("bad","hs")
    branch("read_again")
    mark("read_done")
    move(0,19)
    move(1,21)
    arguments(9,11)
    call("plan")
    cmp(0,1)
    branch("accepted","eq")
    cmp(0,3)
    branch("accepted","eq")
    cmp(0,16)
    branch("bad","ne")
    mark("accepted")
    move(22,0)                    # count
    move(25,0)                    # remaining
    move(23,20)                   # current source descriptor
    add(26,20,256)                # current output length slot
    const(24,ARENA+12*MIB)         # destination
    const(9,BODY)
    alu("add",24,24,9)

    mark("loop")
    # Each component sees fresh zero-initialized compiler buffers.
    const(9,ARENA+10*MIB)
    const(10,ARENA+12*MIB)
    mark("zero")
    emit(0xa8817d3f,"stp xzr, xzr, [x9], #16")
    cmpreg(9,10)
    branch("zero","lo")
    load(0,23)
    load(1,23,8)
    alu("add",0,19,0)
    arguments(10,11)
    call("compiler")
    validate()
    cmp(22,1)
    branch("standalone","eq")

    # Extract this module directly into the output image. Even the final
    # 1 MiB destination view remains entirely within the 26 MiB arena.
    move(1,0)
    const(0,ARENA+10*MIB)
    move(2,24)
    const(3,MIB)
    const(4,ARENA+11*MIB)
    const(5,MIB)
    call("join")
    validate(786432)
    emit(0xf9000340,"str x0, [x26]")
    add(26,26,8)
    alu("add",24,24,0)
    add(23,23,16)
    emit(0xf1000739,"subs x25, x25, #1")
    branch("loop","ne")

    # The second join call emits the prefix and all resolved BL offsets.
    add(0,20,256)
    alu("sub",1,26,0)
    arguments(12,11)
    call("join")
    const(9,BODY)
    cmpreg(0,9)
    branch("bad","ne")
    const(19,ARENA+12*MIB)
    load(21,19,128)
    const(9,13*MIB)
    cmpreg(21,9)
    branch("bad","hi")
    alu("add",9,19,21)
    cmpreg(9,24)
    branch("bad","lo")
    branch("write_again")
    mark("standalone")
    move(21,0)
    const(19,ARENA+10*MIB)
    mark("write_again")
    cmp(21,0)
    branch("success","eq")
    const(0,1)
    move(1,19)
    move(2,21)
    transfer(64)
    branch("write_again","eq")
    cmp(0,0)
    branch("io","le")
    alu("add",19,19,0)
    alu("sub",21,21,0)
    branch("write_again")
    for name,number in (("bad",2),("io",4),("usage",64),("success",0)):
        mark(name)
        const(0,number)
        syscall(93)
    for i,word in enumerate(words):
        if isinstance(word,tuple):
            name,cond=word
            offset=labels[name]-i
            if not -(1<<18)<=offset<(1<<18):
                raise ValueError(name)
            words[i]=(0x14000000 | (offset&0x3ffffff) if cond is None else
                      0x54000000 | (offset&0x7ffff)<<5 | cond)
    if len(words)%2:
        emit(0xd503201f,"nop")
    if START+4*len(words)>BODY or [v for v in words if isinstance(v,str)]!=CALLS:
        raise ValueError("entry size or call order")
    return words,"\n".join(lines)+"\n"
