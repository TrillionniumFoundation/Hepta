# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Trusted fixed plans and an independent concrete interpreter for HIAREG01."""
from hashlib import sha256
from pathlib import Path
import random

HERE=Path(__file__).resolve().parent
MASK=(1<<32)-1
REG=("eax","ecx","edx","r8d","r9d","r10d","r11d","edi","esi")
CC={"clt":"b","cge":"ae","ceq":"e","cne":"ne","cle":"be","cgt":"a"}


def need(check,reason):
    if not check:
        raise ValueError(reason)


def digest(data):
    return sha256(data).hexdigest()


def pinned(file,expected):
    raw=file.read_bytes()
    need(not file.is_symlink() and digest(raw)==expected,file.name)
    return raw


def program(n,name,operations):
    return (f"HIAREG01 {n} {name}\n"+"\n".join(operations)+"\nret\n").encode()


def fixtures(reg):
    yield pinned(reg/"saturate.reg","e378387af059c30e5c9f15a47333d7584ab04b1b1a59d5c10f74f201a602fa00")
    yield pinned(HERE/"weighted.reg","67af19a188e230f3b0758011bef181ff450826a5c0f68d201d22d8d5da3f117a")
    yield program(1,"F",["mov r0 r1","inv r0"])
    yield program(2,"eight888",["mov r0 r1","add r1 r2","clt r0 r2"])
    yield program(3,"nine99999",["mov r0 r1","xor r0 r3","and r0 r2","ior r0 r3"])
    yield program(4,"select",["mov r0 r3","sub r1 r2","cne r0 r4"])
    yield program(5,"fifth",["mov r0 r5","mul r0 r2","add r0 r1","xor r0 r3","sub r0 r4"])
    yield program(6,"sixth",["mov r0 r6","sub r0 r5","add r0 r4","xor r0 r3","mul r0 r2","add r0 r1"])
    yield program(5,"saved7",["mov r7 r5","add r7 r3","mov r0 r7"])
    yield program(6,"saved8",["mov r8 r6","inv r8","xor r8 r5","mov r0 r8"])
    for op in CC:
        yield program(4,"choice_"+op,["cmp r1 r2","mov r0 r3",op+" r0 r4"])
    # Long name and maximum operation count. r8 inside a symbol alone is harmless.
    yield program(6,"r8"+"X"*61,["lit r5 ffffffff"]*126+["inv r5","mov r0 r5"])


    # Longest symbol, full instruction budget and stack frame together.
    # Distinct high literals make object truncation visible.
    yield program(6,"large_"+"x"*57,["mov r7 r6"]+
                  [f"lit r5 {0xa1234000+i:08x}" for i in range(125)]+["xor r7 r5","mov r0 r7"])
    yield program(4,"UWDATA",["mov r8 r4","cmp r1 r2","inv r8","mov r0 r3","cgt r0 r8"])
    yield program(1,"caller_saved",["mov r5 r1","inv r5","mov r6 r5","add r6 r1","mov r0 r6"])


def parts(raw):
    first,*ops,ret=raw.decode().splitlines()
    magic,n,name=first.split()
    need(magic=="HIAREG01" and ret=="ret","plan")
    return name,int(n),[line.split() for line in ops]


def vectors(n):
    for x in (0,1,0x7fffffff,0x80000000,0xfffffffe,MASK):
        yield [x]*n
    for i in range(n):
        row=[0]*n
        row[i]=MASK
        yield row
    for x,y in ((0,1),(1,0),(MASK,1),(MASK,0),(0,MASK),(0x80000000,0x7fffffff)):
        yield [x,y,17,13,11,7][:n]
    rng=random.Random(0x8664+n)
    for _ in range(96):
        yield [rng.getrandbits(32) for _ in range(n)]


def interpret(ops,args):
    regs={f"r{i+1}":x for i,x in enumerate(args)}
    flags={}
    for op,d,*rest in ops:
        if op=="inv":
            regs[d]=(~regs[d])&MASK
            continue
        arg,=rest
        if op=="lit":
            regs[d]=int(arg,16)
            continue
        y=regs[arg]
        if op=="mov":
            regs[d]=y
            continue
        if op in CC:
            if flags[op]:
                regs[d]=y
            continue
        x=regs[d]
        if op in ("sub","cmp"):
            flags={"clt":x<y,"cge":x>=y,"ceq":x==y,"cne":x!=y,"cle":x<=y,"cgt":x>y}
            if op=="cmp":
                continue
        elif op=="add":
            flags={"clt":x+y>MASK,"cge":x+y<=MASK}
        else:
            flags={}
        regs[d]={"add":x+y,"sub":x-y,"and":x&y,"ior":x|y,"xor":x^y,"mul":x*y}[op]&MASK
    return regs["r0"]


def framed(ops):
    return any(token in {"r7","r8"} for instruction in ops for token in instruction)


def oracle(name,n,ops):
    def reg(token):
        return REG[int(token[1:])]
    lines=[".intel_syntax noprefix",".text",f".globl {name}",f"{name}:"]
    frame=framed(ops)
    if frame:
        lines+=[".seh_proc "+name,"push rdi",".seh_pushreg rdi","push rsi",".seh_pushreg rsi",
                "sub rsp,8",".seh_stackalloc 8",".seh_endprologue"]
    for i in range(4,n):
        disp=8*(i+1)+(24 if frame else 0)
        lines.append(f"mov {REG[i+1]},DWORD PTR [rsp+{disp}]")
    for op,d,*tail in ops:
        dest=reg(d)
        if op=="lit":
            lines.append(f"mov {dest},0x{tail[0]}")
        elif op=="inv":
            lines.append("not "+dest)
        else:
            ins=("cmov"+CC[op]) if op in CC else {"mul":"imul","ior":"or"}.get(op,op)
            lines.append(f"{ins} {dest},{reg(tail[0])}")
    if frame:
        lines+=["add rsp,8","pop rsi","pop rdi"]
    lines.append("ret")
    if frame:
        lines.append(".seh_endproc")
    return ("\n".join(lines)+"\n").encode()
