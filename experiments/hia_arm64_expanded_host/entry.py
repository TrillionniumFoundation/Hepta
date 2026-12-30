# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Author the HIA linker's fixed AArch64 instructions, plus test-only assembly."""
MODULES="route frontend flow buffer mutable win xreg areg wreg xcheck acheck guide rollback wbuf wmut wback".split()
MIB=1<<20
BASE=0x400000
START=0x1000
BODY=0x2000
ARENA=0x2000000


def entry():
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
    def validate():
        cmp(0,0)
        branch("bad","eq")
        const(9,MIB)
        cmpreg(0,9)
        branch("bad","hi")

    # Preserve the mode in x22 and the route in x20. Every HIA body
    # uses the private triple-buffer ABI, with x19..x28 callee-saved.
    emit(0xf94003e9,"ldr x9, [sp]")
    cmp(9,1)
    branch("usage","ne")
    const(19,ARENA)
    const(20,ARENA+MIB)
    const(21,0)
    const(23,MIB)
    emit(0xd1003ef7,"sub x23, x23, #15")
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
    arguments(1,2)
    call("route")
    validate()
    cmp(0,16)
    branch("bad","lo")
    emit(0xd1004015,"sub x21, x0, #16")
    emit(0xf9400296,"ldr x22, [x20]")
    add(19,20,16)
    cmp(22,0)
    branch("write_again","eq")
    cmp(22,3)
    branch("bad","lo")
    cmp(22,16)
    branch("bad","hi")
    cmp(22,6)
    branch("source","lo")
    branch("source","eq")
    cmp(22,13)
    branch("select_mode","lo")
    mark("source")
    move(0,19)
    move(1,21)
    arguments(3,5,skip=8)
    call("frontend")
    validate()
    const(19,ARENA+3*MIB)
    move(21,0)
    cmp(22,6)
    branch("windows","eq")
    cmp(22,14)
    branch("windows","hs")
    emit(0xf9400689,"ldr x9, [x20, #8]")
    emit(0xf9000269,"str x9, [x19]")
    add(21,21,8)
    branch("select_mode")
    mark("windows")
    add(19,19,8)
    mark("select_mode")
    move(0,19)
    move(1,21)
    arguments(6,7,capacity=3)
    for i,module in enumerate(MODULES[2:],3):
        cmp(22,i)
        branch("next_"+module,"ne")
        call(module)
        branch("ready")
        mark("next_"+module)
    branch("bad")
    mark("ready")
    validate()
    move(21,0)
    const(19,ARENA+6*MIB)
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
    if START+4*len(words)>BODY or [v for v in words if isinstance(v,str)]!=MODULES:
        raise ValueError("entry size or call order")
    return words,"\n".join(lines)+"\n"
