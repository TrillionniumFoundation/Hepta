"""Symbolic progress and I/O checks for the fixed Linux A64 entry.

Each returning read or write reports a negative error or an unsigned count
no larger than the request. The checked leaf returns with x19 preserved.
The model says nothing about a blocked call, scheduling, an OS signal or
the result of running in an environment without these Linux ABI guarantees.
"""
from __future__ import annotations

from pathlib import Path
from struct import unpack
import sys

import z3 as z

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import standalone_arm_loop as cli
from check_loop import need,pin
from choose_loop import wire

BASE=0x500000
SIZE=1572864
END=BASE+SIZE
LIMIT=END+8


def number(n):
    return z.BitVecVal(n,64)


def decode(block):
    words=unpack("<38I",block)

    def moves(lo,hi,registers):
        out=dict(registers)
        for w in words[lo:hi]:
            dest=w&31
            need(dest!=31,"ordinary X destination")
            if w>>23==0xd2800000>>23:  # MOVZ Xd, #imm, LSL #shift
                imm=(w>>5)&65535
                out[dest]=number(imm<<(16*((w>>21)&3)))
            else:
                need((w&0xffe0ffe0)==0xaa0003e0,"ORR Xd, XZR, Xm")
                out[dest]=out[(w>>16)&31]
        return out

    def branch(pc,kind,target):
        word=words[pc]
        need((word&0xff00001f)==kind,"condition and source")
        disp=(word>>5)&0x7ffff
        if disp&0x40000:
            disp-=0x80000
        need(pc+disp==target,"branch destination")

    def cmp(pc):
        w=words[pc]
        need(w&0xffc003ff==0xf100001f,"CMP X0, unshifted immediate")
        return (w>>10)&4095

    for pc in (6,16,27,36):
        need(words[pc]==0xd4000001,"SVC 0")
    branch(8,0x5400000d,32)   # B.LE after CMP X0
    branch(11,0x54000001,2)   # B.NE after SUBS
    branch(17,0xb5000000,32)  # CBNZ X0
    branch(29,0x54000001,34)  # B.NE after CMP X0
    need(words[9:11]==(0x8b000273,0xeb000294),"ADD cursor by X0 and SUBS remaining by X0")
    need(words[21]>>26==37 and 256+4*(21+(words[21]&0x3ffffff))==512,
         "BL to bound function at file offset 512")
    need(words[22]&0xffc003ff==0xf9000260,"STR X0, [X19,#scaled]")
    need(words[31]==0x14000004 and words[33]==0x14000002 and words[37]==0xd4200000,
         "shared exit and unreachable guard")

    done=z.BitVec("consumed",64)
    ret=z.BitVec("read_result",64)
    last=z.BitVec("eof_result",64)
    written=z.BitVec("write_result",64)
    init=moves(0,2,{})
    cursor=number(BASE)+done
    remaining=number(SIZE)-done
    invariant=z.ULT(done,SIZE)
    call=moves(2,6,{19:cursor,20:remaining})
    plausible=z.Or(ret<0,z.ULE(ret,remaining))
    accepted=ret>cmp(7)
    positive=z.And(invariant,plausible,accepted)
    advance=call[19]+ret
    rank=call[20]-ret
    continuing=rank!=0
    complete=z.And(positive,z.Not(continuing))
    eof=moves(12,16,{19:advance,20:rank})
    leaf=moves(18,21,{19:eof[19]})
    invoke=z.And(complete,last==0)
    # By the leaf register whitelist, X19 retains its value on normal RET.
    store=leaf[19]+number(8*((words[22]>>10)&4095))
    write=moves(23,27,{19:leaf[19]})
    success=moves(30,31,{})[0]
    reject=moves(32,33,{})[0]
    failure=moves(34,35,{})[0]
    exit_nr=moves(35,36,{})[8]
    status=z.If(z.Or(ret<=cmp(7),last!=0),reject,
                z.If(written==cmp(28),success,failure))
    expected=z.If(z.Or(ret<=0,last!=0),number(2),
                  z.If(written==8,number(0),number(3)))

    bad={
        "initial_window":z.Or(init[19]!=BASE,init[20]!=SIZE),
        "first_read":z.And(invariant,z.Or(call[8]!=63,call[0]!=0,
            call[1]!=cursor,call[2]!=remaining,call[2]==0,call[1]+call[2]!=END,
            z.ULT(call[1],BASE),z.UGT(call[1],END))),
        "read_status":z.And(invariant,plausible,accepted!=(ret>0)),
        "positive_progress":z.And(positive,z.Or(z.ULE(advance,cursor),z.UGT(advance,END),
            z.UGE(rank,remaining),advance!=number(BASE)+done+ret,rank!=number(SIZE)-(done+ret),
            continuing!=(advance!=END))),
        "one_byte_eof_probe":z.And(complete,z.Or(eof[8]!=63,eof[0]!=0,
            eof[1]!=END,eof[2]!=1,z.UGT(eof[1]+eof[2],LIMIT))),
        "valid_leaf_arguments":z.And(invoke,z.Or(leaf[0]!=0,leaf[1]!=BASE,leaf[2]!=32768,
            z.UGT(leaf[1]+leaf[2]*48,END))),
        "result_slot":z.And(invoke,z.Or(store!=END,z.UGT(store+8,LIMIT))),
        "write_range":z.And(invoke,z.Or(write[8]!=64,write[0]!=1,write[1]!=store,
            write[2]!=8,z.UGT(write[1]+write[2],LIMIT))),
        "ordinary_exit_status":z.And(invariant,plausible,z.Or(ret<=0,rank==0),
            z.Or(last<0,z.ULE(last,1)),z.Or(written<0,z.ULE(written,8)),
            z.Or(status!=expected,exit_nr!=93)),
    }
    return bad,(done,ret,last,written)


def check(key,formula,variables,sat=False):
    solver=z.SolverFor("QF_BV")
    solver.set(timeout=15000)
    solver.add(formula)
    smt=solver.to_smt2().encode("ascii")
    result=solver.check()
    need(result==(z.sat if sat else z.unsat),key+" returned "+str(result))
    row=dict(query=key,result=str(result),smt2_sha256=pin(smt))
    if sat:
        m=solver.model()
        row["witness"]={str(v):m.eval(v,model_completion=True).as_signed_long() for v in variables}
    return row


def run():
    raw=cli.caller()
    need(pin(raw)==cli.CALLER and len(cli.ledger())==248,"bound caller")
    bad,variables=decode(raw)
    proofs=[check(key,value,variables) for key,value in bad.items()]
    controls=[]
    for pc,word,name in ((14,0xd2800122,"one_byte_eof_probe"),
                         (22,0xf9000660,"result_slot"),
                         (28,0xf1001c1f,"ordinary_exit_status")):
        changed=raw[:4*pc]+word.to_bytes(4,"little")+raw[4*pc+4:]
        tests,vars_=decode(changed)
        control=check(name,tests[name],vars_,True)
        control.update(word_index=pc,modified=hex(word))
        controls.append(control)
    return dict(schema="hepta.hia.a64-io-proof.v1",driver=pin(Path(__file__).read_bytes()),
                caller=cli.CALLER,images=cli.LEDGER,solver=z.get_version_string(),
                proofs=proofs,controls=controls,
                assumptions=["Linux AArch64 syscall ABI and valid ELF mappings.",
                             "Returning calls report bounded counts or negative errors.",
                             "A normal leaf return preserves x19. Linux exit does not return.",
                             "No claim on blocking calls, signals or OS behavior outside these assumptions."])


if __name__=="__main__":
    sys.stdout.buffer.write(wire(run())+b"\n")
