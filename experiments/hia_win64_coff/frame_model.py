# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Bounded stack, home slots, saved GPRs and prologue unwind model."""
import z3 as z
from fixtures import need
from coff import strip


def prove(code,n,framed,unwind):
    # strip verifies the complete restricted encoding of entry/exit.
    # The separate register decoder forbids memory and RSP in the body.
    strip(code,n,framed)
    word=z.BitVecSort(64)
    entry=z.BitVec("entry",64)
    initial=z.Array("initial",word,word)
    rdi,rsi=z.BitVecs("rdi rsi",64)
    stats=[]
    solver=z.Solver()
    solver.set(timeout=5000)
    # 8-byte spills and arguments on a defined, non-wrapping Win64 stack.
    solver.add(entry&15==8,z.UGE(entry,24),z.ULE(entry,2**64-56))
    sp,stack,pc=entry,initial,0
    saved={7:rdi,6:rsi}
    cuts=[(pc,sp,stack)]
    if framed:
        # Interpret the fixed pushes in stream order, then SUB RSP, imm8.
        for opcode in code[:2]:
            sp=sp-8
            stack=z.Store(stack,sp,saved[opcode-0x50])
            pc+=1
            cuts.append((pc,sp,stack))
        sp=sp-code[5]
        pc+=4
        cuts.append((pc,sp,stack))
        stats.append(sp&15==0)
    for i in range(4,n):
        # These are 32-bit MOV loads. The rest of the carrier is unconstrained.
        addr=sp+code[pc+4]
        stats.extend((addr==entry+40+8*(i-4),
                      z.Extract(31,0,stack[addr])==z.Extract(31,0,initial[entry+8*(i+1)])))
        pc+=5
    if framed:
        need(len(unwind)==12 and unwind[0]==1 and unwind[1]==6 and unwind[2]==3
             and unwind[3]==0 and not any(unwind[10:]),"UNWIND_INFO layout")
        # Reverse completed prologue actions at each instruction boundary,
        # including offset 0 (before push) and 6 (body). The body may overwrite
        # either saved GPR, so neither live value is assumed available there.
        for where,ptr,memory in cuts:
            regs=saved.copy() if where<6 else {k:z.BitVec("body"+str(k),64) for k in saved}
            for i in range(4,10,2):
                off=unwind[i]
                kind,info=unwind[i+1]&15,unwind[i+1]>>4
                if off>where:
                    continue
                if kind==2:
                    ptr+=8+8*info
                elif kind==0 and info in saved:
                    regs[info]=memory[ptr]
                    ptr+=8
                else:
                    raise ValueError("unmodeled unwind operation")
            stats.extend((ptr==entry,regs[7]==rdi,regs[6]==rsi,memory[ptr]==initial[entry]))
        sp+=code[-4]
        for opcode in code[-3:-1]:
            stats.append(stack[sp]==saved[opcode-0x58])
            sp+=8
    else:
        need(not unwind,"leaf unwind")
    stats.extend((sp==entry,stack[sp]==initial[entry],sp+8==entry+8))
    # The push slots below RSP are not required to retain their old contents.
    # All other aligned qword slots, including the home area, are preserved.
    q=z.BitVec("slot",64)
    stats.append(z.Implies(z.And(q!=entry-8,q!=entry-16),stack[q]==initial[q]))
    need(solver.check()==z.sat,"inconsistent stack domain")
    solver.add(z.Not(z.And(*stats)))
    verdict=solver.check()
    need(verdict!=z.unknown,"stack model inconclusive")
    need(verdict==z.unsat,"stack model mismatch")
