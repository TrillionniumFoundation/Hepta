# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Read back AArch64 HIAREG01 ELF and model actual instructions, independently of the plan."""
from functools import lru_cache
from struct import pack,unpack_from
import re
import z3 as z


def require(test, message):
    if not test:
        raise ValueError(message)


def inspect(obj, symbol):
    require(re.fullmatch(r"[A-Za-z][A-Za-z0-9_]{0,62}",symbol) and 600 <= len(obj) <= 1760,
            "name or object length")
    table, = unpack_from("<Q",obj,40)
    require(table+384 == len(obj), "symbol table extent")
    size, = unpack_from("<Q",obj,table+96)
    require(12 <= size <= 1032 and size % 4 == 0, "text size")
    body = obj[64:64+size]
    names = b"\0.text\0.symtab\0.strtab\0.shstrtab\0.note.GNU-stack\0"
    public = b"\0$x\0"+symbol.encode()+b"\0"
    syms = (64+size+7)&-8
    strings = syms+96
    nstart = strings+len(public)
    end = nstart+len(names)
    require(table == ((end+7)&-8), "section table")
    elf = bytearray(pack("<16sHHIQQQIHHHHHH",b"\x7fELF\x02\x01\x01",1,183,1,0,0,table,0,
                         64,0,0,64,6,4))
    elf.extend(body)
    elf.extend(bytes(syms-len(elf)+24))
    elf.extend(pack("<IBBHQQ",0,3,0,1,0,0))
    elf.extend(pack("<IBBHQQ",1,0,0,1,0,0))
    elf.extend(pack("<IBBHQQ",4,18,0,1,0,size))
    elf.extend(public+names+bytes(table-end)+bytes(64))
    def section(title,kind,flags,at,extent,link,info,align,stride):
        elf.extend(pack("<IIQQQQIIQQ",names.index(title+b"\0"),kind,flags,0,at,extent,link,info,align,stride))
    section(b".text",1,6,64,size,0,0,16,0)
    section(b".symtab",2,0,syms,96,3,3,8,24)
    section(b".strtab",3,0,strings,len(public),0,0,1,0)
    section(b".shstrtab",3,0,nstart,len(names),0,0,1,0)
    section(b".note.GNU-stack",1,0,end,0,0,0,1,0)
    require(elf == obj, "unexpected ELF bytes")
    return body


ALLOWED = {0, 1, 2, 3, 4, 5, 9, 10, 11}


@lru_cache(maxsize=1)
def sub_lemma():
    """Discharge the AddWithCarry rewrite once for arbitrary 32-bit operands."""
    a, b = z.BitVecs("sub_left sub_right", 32)
    wide = z.ZeroExt(1, a) + z.ZeroExt(1, ~b) + 1
    result = z.Extract(31, 0, wide)
    carry, zero = z.Extract(32, 32, wide) == 1, result == 0
    solver = z.SolverFor("QF_BV")
    solver.set(timeout=8000)
    solver.add(z.Or(result != a-b, carry != z.UGE(a, b), z.Not(carry) != z.ULT(a, b),
                    zero != (a == b), z.Not(zero) != (a != b),
                    z.And(carry, z.Not(zero)) != z.UGT(a, b),
                    z.Or(z.Not(carry), zero) != z.ULE(a, b)))
    require(solver.check() == z.unsat, "subtraction, NZCV and unsigned predicates")
    return "unsat"


def decode(obj, symbol, words):
    """Model the low u32 inputs and the complete x0 after the fixed return move."""
    body = inspect(obj, symbol)
    require(1 <= len(words) <= 6 and all(w.size() == 64 for w in words), "argument words")
    code = unpack_from(f"<{len(body)//4}I", body)
    require(code[-2:] == (0x2a0903e0, 0xd65f03c0), "return sequence")
    regs = {i:z.Extract(31, 0, word) for i, word in enumerate(words)}
    flags = {}

    def read(reg):
        require(reg in regs, "read before definition")
        return regs[reg]

    pc = steps = 0
    while pc < len(code) - 2:
        ins = code[pc]
        pc += 1
        steps += 1
        require(steps <= 128, "operation limit")
        dst, rn, rm = ins & 31, (ins >> 5) & 31, (ins >> 16) & 31
        op = ins & 0xffe0fc00
        compare = op == 0x6b000000 and dst == 31
        require(compare or dst in ALLOWED, "destination")
        if ins & 0xffc00000 in (0x12800000, 0x52800000):
            # MOVN or MOVZ, optionally followed by MOVK of the high half.
            v = ((ins >> 5) & 65535) << (16 * ((ins >> 21) & 1))
            if not ins & (1 << 30):
                v ^= 0xffffffff
            if pc < len(code)-2 and code[pc] & 0xffe00000 == 0x72a00000:
                require(ins & 0xffe00000 == 0x52800000 and code[pc] & 31 == dst, "MOVK pair")
                v = (v & 65535) | (((code[pc] >> 5) & 65535) << 16)
                pc += 1
            regs[dst] = z.BitVecVal(v, 32)
        elif op == 0x2a000000 and rn == 31:
            regs[dst] = read(rm)  # MOV
        elif op == 0x2a200000:
            require(rn == 31 and rm == dst, "MVN")
            regs[dst] = ~read(rm)
        elif ins & 0xffe00c00 == 0x1a800000:
            cond = (ins >> 12) & 15
            require(rm == dst and cond in flags, "CSEL")
            regs[dst] = z.If(flags[cond], read(rn), read(rm))
        else:
            require(compare or rn == dst, "destructive destination")
            a, b = read(rn), read(rm)
            if op == 0x6b000000:
                sub_lemma()
                flags = {2:z.UGE(a,b), 3:z.ULT(a,b), 0:a==b, 1:a!=b, 8:z.UGT(a,b), 9:z.ULE(a,b)}
                if not compare:
                    regs[dst] = a - b
            elif op == 0x2b000000:
                wide = z.ZeroExt(1, a) + z.ZeroExt(1, b)
                bit = z.Extract(32, 32, wide)
                flags = {2:bit==1, 3:bit==0}
                regs[dst] = z.Extract(31, 0, wide)
            else:
                require(op in (0x0a000000, 0x2a000000, 0x4a000000, 0x1b007c00), "opcode")
                regs[dst] = {0x0a000000:a & b, 0x2a000000:a | b, 0x4a000000:a ^ b, 0x1b007c00:a * b}[op]
                flags = {}
    return z.ZeroExt(32, read(9)), dict(text_bytes=len(body), instructions=len(code), operations=steps)
