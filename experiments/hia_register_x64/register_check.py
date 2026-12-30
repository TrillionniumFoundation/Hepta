# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Independent readback of the entire scalar object and semantics of the actual instructions."""
from struct import pack,unpack_from
import re
import z3 as z


def require(test, message):
    if not test:
        raise ValueError(message)


def inspect(obj, symbol):
    require(re.fullmatch(r"[A-Za-z][A-Za-z0-9_]{0,62}",symbol) and 560 <= len(obj) <= 1600,
            "name or object length")
    table, = unpack_from("<Q",obj,40)
    require(table+384 == len(obj), "symbol table extent")
    size, = unpack_from("<Q",obj,table+96)
    require(1 <= size <= 769, "text size")
    body = obj[64:64+size]
    names = b"\0.text\0.symtab\0.strtab\0.shstrtab\0.note.GNU-stack\0"
    public = b"\0"+symbol.encode()+b"\0"
    syms = (64+size+7)&-8
    strings = syms+72
    nstart = strings+len(public)
    end = nstart+len(names)
    require(table == ((end+7)&-8), "section table")
    elf = bytearray(pack("<16sHHIQQQIHHHHHH",b"\x7fELF\x02\x01\x01",1,62,1,0,0,table,0,
                         64,0,0,64,6,4))
    elf.extend(body)
    elf.extend(bytes(syms-len(elf)+24))
    elf.extend(pack("<IBBHQQ",0,3,0,1,0,0))
    elf.extend(pack("<IBBHQQ",1,18,0,1,0,size))
    elf.extend(public+names+bytes(table-end)+bytes(64))
    def section(title,kind,flags,at,extent,link,info,align,stride):
        elf.extend(pack("<IIQQQQIIQQ",names.index(title+b"\0"),kind,flags,0,at,extent,link,info,align,stride))
    section(b".text",1,6,64,size,0,0,16,0)
    section(b".symtab",2,0,syms,72,3,2,8,24)
    section(b".strtab",3,0,strings,len(public),0,0,1,0)
    section(b".shstrtab",3,0,nstart,len(names),0,0,1,0)
    section(b".note.GNU-stack",1,0,end,0,0,0,1,0)
    require(elf == obj, "unexpected ELF bytes")
    return body


ABI = (7,6,2,1,8,9)
SCRATCH = {0,1,2,6,7,8,9,10,11}


def decode(obj, name, words):
    require(1 <= len(words) <= 6 and all(w.size()==64 for w in words), "ABI")
    body = inspect(obj, name)
    regs = {r:z.Extract(31,0,w) for r,w in zip(ABI, words)}
    flags, pc, instructions = {}, 0, 0

    def take(n=1):
        nonlocal pc
        pc += n
        require(pc<=len(body), "truncated")
        return int.from_bytes(body[pc-n:pc],"little")

    def read(r):
        require(r in regs, "missing register")
        return regs[r]

    while instructions <= 128:
        instructions += 1
        op = take()
        if op == 0xc3:
            require(pc==len(body),"after return")
            return z.ZeroExt(32,read(0)), dict(text_bytes=pc, instructions=instructions)
        prefix = 0
        if 0x40 <= op <= 0x4f:
            require(op in (0x41,0x44,0x45),"invalid prefix")
            prefix, op = op, take()
        if 0xb8 <= op <= 0xbf:
            dst = (op-0xb8)+8*(prefix&1)
            require(not prefix&4 and dst in SCRATCH, "immediate")
            regs[dst] = z.BitVecVal(take(4),32)
            continue
        extended = op==15
        if extended:
            op = take()
        modrm = take()
        require(modrm >> 6 == 3, "memory operand")
        reg = ((modrm>>3)&7) + 2*(prefix&4)
        rm = (modrm&7) + 8*(prefix&1)
        require(rm in SCRATCH, "callee-saved operand")
        if not extended and op==247:
            require(reg == 2,"unary opcode")
            regs[rm] = ~read(rm)
            continue
        require(reg in SCRATCH, "callee-saved operand")
        if extended:
            a,b = read(reg),read(rm)
            if op==0xaf:
                regs[reg] = a*b
                flags = {}
            else:
                require(op in flags, "condition not defined")
                regs[reg] = z.If(flags[op],b,a)
            continue
        b = read(reg)
        if op==0x89:
            regs[rm] = b
            continue
        a = read(rm)
        if op in (0x39,0x29):
            flags = {0x42:z.ULT(a,b),0x43:z.UGE(a,b),0x44:a==b,0x45:a!=b,
                     0x46:z.ULE(a,b),0x47:z.UGT(a,b)}
            if op==0x29:
                regs[rm] = a-b
        elif op==1:
            total = z.ZeroExt(1,a)+z.ZeroExt(1,b)
            bit = z.Extract(32,32,total)
            flags = {0x42:bit==1,0x43:bit==0}
            regs[rm] = z.Extract(31,0,total)
        else:
            require(op in (0x21,0x09,0x31),"opcode")
            regs[rm] = {0x21:a&b,0x09:a|b,0x31:a^b}[op]
            flags = {}
    raise ValueError("instruction limit")
