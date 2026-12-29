"""Cross-target induction over final x86/A64 loop bytes, plus both Linux launchers."""
from __future__ import annotations

from pathlib import Path
import sys
from tempfile import TemporaryDirectory

import z3 as z

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import dual_loop as dual
from dual_loop import armfile,arm,loop
from check_loop import need,pin,fixed,base
from choose_loop import wire
from trial_core_loop import business
import prove_standalone_arm as aio


def system_v(raw,variables):
    """Closed AMD64 Linux caller. R12 and R13 survive SYSCALL, R12 survives CALL."""
    need(len(raw)==130,"exact System V entry extent")
    def fixed_at(i,pattern):
        code=bytes.fromhex(pattern)
        need(raw[i:i+len(code)]==code,"x86 instruction at "+str(i))
    def branch(i,opcode,pos):
        need(raw[i]==opcode and i+2+int.from_bytes(raw[i+1:i+2],"little",signed=True)==pos,
             "x86 short branch")
    def immediate(i,opcode):
        fixed_at(i,opcode)
        start=i+len(bytes.fromhex(opcode))
        return aio.number(int.from_bytes(raw[start:start+4],"little"))

    start=immediate(0,"41bc")
    count=immediate(6,"41bd")
    fixed_at(12,"31c0 31ff 4c89e6 4c89ea 0f05 4885c0")
    branch(27,0x7e,109)
    fixed_at(29,"4901c4 4929c5")
    branch(35,0x75,12)
    fixed_at(37,"31c0 31ff 4c89e6")
    tail=immediate(44,"ba")
    fixed_at(49,"0f05 4885c0")
    branch(54,0x75,109)
    fixed_at(56,"31ff")
    table=immediate(58,"be")
    rows=immediate(63,"ba")
    need(raw[68]==232 and 73+int.from_bytes(raw[69:73],"little",signed=True)==256,"CALL rel32")
    fixed_at(73,"49890424")
    outfd=immediate(77,"bf")
    source=immediate(82,"be")
    size=immediate(87,"ba")
    write_nr=immediate(92,"b8")
    fixed_at(97,"0f05 4883f8")
    exact=aio.number(int.from_bytes(raw[102:103],"little",signed=True))
    branch(103,0x75,116)
    fixed_at(105,"31ff")
    branch(107,0xeb,121)
    reject=immediate(109,"bf")
    branch(114,0xeb,121)
    failure=immediate(116,"bf")
    exit_nr=immediate(121,"b8")
    fixed_at(126,"0f05 0f0b")

    done,r,eof,wrote=variables
    cursor=start+done
    left=count-done
    valid=z.ULT(done,aio.SIZE)
    possible=z.And(valid,z.Or(r<0,z.ULE(r,left)))
    # TEST RAX,RAX then JLE rejects zero or a negative syscall result.
    proceed=z.And(possible,r>0)
    new_cursor=cursor+r
    remaining=left-r
    at_end=z.And(proceed,remaining==0)
    invoke=z.And(at_end,eof==0)
    zero=aio.number(0)
    status=z.If(z.Or(r<=0,eof!=0),reject,z.If(wrote==exact,zero,failure))
    wanted=z.If(z.Or(r<=0,eof!=0),aio.number(2),z.If(wrote==8,zero,aio.number(3)))
    return {
        "initial_window":z.Or(start!=aio.BASE,count!=aio.SIZE),
        "read_range":z.And(valid,z.Or(z.ULT(cursor,aio.BASE),z.UGE(cursor,aio.END),
                                  left==0,cursor+left!=aio.END)),
        "short_read_progress":z.And(proceed,z.Or(z.ULE(new_cursor,cursor),z.UGT(new_cursor,aio.END),
                                  z.UGE(remaining,left),new_cursor+remaining!=aio.END,
                                  (remaining==0)!=(new_cursor==aio.END))),
        "one_byte_probe":z.And(at_end,z.Or(tail!=1,new_cursor!=aio.END,
                                           z.UGT(new_cursor+tail,aio.LIMIT))),
        "leaf_arguments":z.And(invoke,z.Or(table!=aio.BASE,rows!=32768,table+rows*48!=aio.END)),
        "stored_result":z.And(invoke,z.Or(new_cursor!=aio.END,z.UGT(new_cursor+8,aio.LIMIT))),
        "write_range":z.And(invoke,z.Or(size!=8,write_nr!=1,outfd!=1,
                                        source!=new_cursor,z.UGT(source+size,aio.LIMIT))),
        "status":z.And(possible,z.Or(r<=0,remaining==0),z.Or(eof<0,z.ULE(eof,1)),
                       z.Or(wrote<0,z.ULE(wrote,8)),z.Or(status!=wanted,exit_nr!=60)),
    }


def compare(p,w,m,s,x86,a64):
    """Induction relation pairs the live GP state after every row.

    Each target decoder independently checks initialization, count guard,
    read addresses, loop stride and decrement. A split stream retains n
    state words. Otherwise only the prior return is live on the back edge.
    """
    n=(len(p)+1)//2
    xb,xjoin,xtail,_=loop.decode(x86,w,m,s,n)
    ab,ajoin,atail,_=arm.decode(a64,w,n,m,s)
    before=[z.BitVec("state"+str(i),64) for i in range(n)]
    row=[z.BitVec("row"+str(i),64) for i in range(n)]
    cut=lambda v:z.Extract(w-1,0,v)
    left={r:cut(v) for r,v in zip(loop.BANK,before)}
    right={r:cut(v) for r,v in zip(arm.BANK,before)}
    right[31]=z.BitVecVal(0,w)

    for op,r,off in xb:
        x=cut(row[off//8])
        if op==3:left[r]+=x
        elif op==43:left[r]-=x
        elif op==51:left[r]^=x
        elif op==139:left[r]=x
        else:raise ValueError("unmodeled x86 operation")
    if xjoin:
        op,r=xjoin
        left[0]=left[0]+left[r] if op==1 else left[0]-left[r]

    def apply(op,d,l,r):
        a,b=right[l],right[r]
        if op=="add":right[d]=a+b
        elif op=="sub":right[d]=a-b
        elif op=="xor":right[d]=a^b
        elif op=="or":right[d]=a|b
        else:raise ValueError("unmodeled A64 operation")
    for off,op,d,l,r in ab:
        right[9]=cut(row[off//8])
        apply(op,d,l,r)
    if ajoin:apply(*ajoin)

    live=n if m=="stream" and s=="split" else 1
    differences=[left[loop.BANK[i]]!=right[arm.BANK[i]] for i in range(live)]
    for op,r in xtail:
        left[0]=left[0]+left[r] if op==1 else left[0]-left[r]
    for op,d,l,r in atail:
        apply(op,d,l,r)
    differences.append(left[0]!=right[0])
    return z.Or(*differences),before+row



def run(compiler,work):
    tools=dual.build_tools(compiler,work)
    af,regs=aio.decode(armfile.caller())
    raw=dual.caller()
    xf=system_v(raw,regs)
    proofs=[aio.check("a64_"+k,v,regs) for k,v in af.items()]
    proofs.extend(aio.check("x86_"+k,v,regs) for k,v in xf.items())
    controls=[]
    for at,byte,key in ((45,9,"one_byte_probe"),(88,9,"write_range"),(102,7,"status")):
        mutated=raw[:at]+bytes([byte])+raw[at+1:]
        out=aio.check("x86_"+key,system_v(mutated,regs)[key],regs,True)
        out.update(offset=at,modified=byte)
        controls.append(out)
    hashes=[]
    witnesses=[]
    rows=[]
    for _,w,p in base.TRIPLES:
        _,core=business(p,w)
        for m in base.MODES:
            cert,ximg,aimg=dual.build(tools,core,w,p,m,work)
            s=cert["strategy"]
            idx=cert["index"]
            xn=cert["x86"]["object_binding"]["text_bytes"]
            an=cert["a64"]["object_binding"]["text_bytes"]
            x=ximg[512:512+xn]
            a=aimg[512:512+an]
            rows.append((idx,pin(ximg),pin(aimg)))
            bad,variables=compare(p,w,m,s,x,a)
            hashes.append([idx,aio.check("paired_state",bad,variables)["smt2_sha256"]])
            # Invert the last add/sub on each side independently. These are
            # decoder controls only. No altered bytes reach execution.
            footer=loop.decode(x,w,m,s,(len(p)+1)//2)[3]
            xoff=footer-3 if s=="serial" else footer-2 if m=="chain" else len(x)-3
            aoff=len(a)-(8 if m=="stream" and s=="split" else 20)+3
            xbad=x[:xoff]+bytes([x[xoff]^40])+x[xoff+1:]
            abad=a[:aoff]+bytes([a[aoff]^64])+a[aoff+1:]
            for side,u,v,pos in (("x86",xbad,a,xoff),("a64",x,abad,aoff)):
                wrong,registers=compare(p,w,m,s,u,v)
                item=aio.check(side+"_wrong_operator",wrong,registers,True)
                item.update(index=idx,offset_in_function=pos)
                witnesses.append(item)
    need(len(hashes)==248 and len(witnesses)==496 and len(proofs)==17 and
         tuple(rows)==tuple(row[:3] for row in dual.ledger()),"paired coverage")
    return dict(schema="hepta.hia.linux-loop-pair-proof.v1",driver=pin(Path(__file__).read_bytes()),
                solver=z.get_version_string(),compiler=loop.COMPILER,producer_sha256=list(map(pin,tools)),
                dependencies={name:pin((HERE/(name+".py")).read_bytes()) for name in
                              ("dual_loop","arm_loop","check_loop","prove_standalone_arm")},
                pairs_sha256=dual.PAIRS,paired_state_unsat=len(hashes),ordered_steps_sha256=pin(wire(hashes)),
                arithmetic_sat=len(witnesses),ordered_controls_sha256=pin(wire(witnesses)),
                example_controls=witnesses[:2],entry_unsat=len(proofs),entry_proofs=proofs,
                x86_entry_controls=controls,executed_target_files=False,
                assumptions=["Bytes match both fixed ELF layouts and decoded leaf grammars.",
                             "Identical rows and live state at the start of a fold iteration.",
                             "Normal System V and AAPCS64 returns, including preserved R12 and X19.",
                             "Linux entry stack and mapping guarantees, bounded syscall counts or errors.",
                             "Signals, blocking, kernel correctness and process isolation are out of scope."])


if __name__=="__main__":
    need(len(sys.argv)==2,"usage: prove_dual_loop.py COMPILER")
    compiler=fixed(Path(sys.argv[1]).resolve(strict=True),loop.COMPILER,2<<20)
    with TemporaryDirectory(prefix="hia-loop-pair-proof-") as root:
        report=run(compiler,Path(root))
    sys.stdout.buffer.write(wire(report)+b"\n")
