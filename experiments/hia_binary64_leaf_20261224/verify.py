"""Independent bounded x86-64 decoder + SMT floating-point leaf model.

Only the disclosed SSE2/stack/integer-control subset is modeled. The Intel
instruction-model axioms, valid SysV stack/MXCSR, solver and loader are trusted.
This is not the ordinary typed HIA Core verifier or whole-ISA verification.
"""
from __future__ import annotations
from dataclasses import dataclass
from hashlib import sha256
import json
import z3

PROFILE = "hepta.hia.experimental.x86_64.binary64-add-finite-rne.v1"
MAX_BYTES=256
MAX_INSNS=40
MAX_PATHS=8
# Caller-clobbered operands only (x,y argument GPRs and status/result GPRs).
GPRS = {0,2,6,7}
XMM = {0,1}


class Rejected(ValueError):
    pass


def require(ok, reason):
    if not ok:
        raise Rejected("E_HIA_FP_LEAF: "+reason)


@dataclass(frozen=True)
class Instruction:
    offset:int
    size:int
    op:str
    args:tuple


def decode(text):
    require(type(text) is bytes and 0<len(text)<=MAX_BYTES,"bounded complete text required")
    ins=[]
    i=0
    while i<len(text):
        start=i
        def take(n):
            require(i+n<=len(text),"truncated instruction")
            return text[i:i+n]
        b=text[i:]
        if b.startswith(b"\x48\x89"):
            m=take(3)[2]; dst=m&7; src=(m>>3)&7
            require(m>>6==3 and dst in GPRS and src in GPRS,"closed MOV64 register form")
            op,args,n="mov64",(dst,src),3
        elif b.startswith(b"\x48\xc1"):
            t=take(4); m=t[2]
            require(m>>6==3 and (m>>3)&7==5 and m&7 in GPRS and t[3]<64,"closed SHR64 form")
            op,args,n="shr64",(m&7,t[3]),4
        elif b[0] in (0x25,0x3d):
            t=take(5);imm=int.from_bytes(t[1:],"little")
            op,args,n=("and_eax" if t[0]==0x25 else "cmp_eax"),(imm,),5
        elif b.startswith(b"\x0f\x84"):
            t=take(6); target=i+6+int.from_bytes(t[2:],"little",signed=True)
            op,args,n="je",(target,),6
        elif b.startswith(b"\x48\x83"):
            t=take(4)
            require(t[2] in (0xec,0xc4) and 0<t[3]<=32,"bounded explicit private stack adjustment")
            op,args,n=("sub_rsp" if t[2]==0xec else "add_rsp"),(t[3],),4
        elif b.startswith(b"\x0f\xae"):
            t=take(4);m=t[2];mode=m>>6;ext=(m>>3)&7
            require(ext in (2,3) and m&7==4 and t[3]==0x24 and mode in (0,1),"closed MXCSR stack operand")
            n=4 if mode==0 else 5; t=take(n)
            offset=0 if mode==0 else int.from_bytes(t[4:5],"little",signed=True)
            op,args=("ldmxcsr" if ext==2 else "stmxcsr"),(offset,)
        elif b.startswith(b"\xc7\x44\x24"):
            t=take(8);op,args,n="store32",(int.from_bytes(t[3:4],"little",signed=True),int.from_bytes(t[4:],"little")),8
        elif b.startswith(b"\x66\x48\x0f\x6e") or b.startswith(b"\x66\x48\x0f\x7e"):
            t=take(5);m=t[4];x=(m>>3)&7;g=m&7
            require(m>>6==3 and x in XMM and g in GPRS,"closed MOVQ xmm/GPR operands")
            op,args,n=("to_xmm" if t[3]==0x6e else "from_xmm"),(x,g),5
        elif b.startswith(b"\xf2\x0f\x58"):
            t=take(4);m=t[3]; dst=(m>>3)&7;src=m&7
            require(m>>6==3 and dst in XMM and src in XMM,"closed scalar ADDSD operands")
            op,args,n="addsd",(dst,src),4
        elif 0xb8<=b[0]<=0xbf:
            t=take(5);g=t[0]-0xb8
            require(g in GPRS,"closed MOV imm32 GPR")
            op,args,n="imm32",(g,int.from_bytes(t[1:],"little")),5
        elif b[0]==0x31:
            t=take(2);m=t[1];g=m&7
            require(m>>6==3 and (m>>3)&7==g and g in GPRS,"only XOR32 same register admitted")
            op,args,n="zero32",(g,),2
        elif b[0]==0xc3:
            op,args,n="ret",(),1
        else:
            raise Rejected(f"E_HIA_FP_LEAF: unknown opcode at {i}")
        ins.append(Instruction(start,n,op,args));i+=n
        require(len(ins)<=MAX_INSNS,"instruction count bound")
    offsets={x.offset for x in ins}
    for x in ins:
        if x.op=="je":
            require(x.args[0] in offsets and x.args[0]>x.offset+x.size,"JE must target forward verified instruction boundary")
    return {x.offset:x for x in ins}


def bv(v,w=64):return z3.BitVecVal(v,w)


def prove_text(text,*,timeout_ms=5000,query_records=None):
    require(type(timeout_ms) is int and 1<=timeout_ms<=5000,"bounded solver deadline")
    require(z3.get_version_string()=="4.15.4","exact solver version required")
    machine=decode(text)
    a,b=z3.BitVecs("left_bits right_bits",64)
    incoming=z3.BitVec("incoming_mxcsr",32)
    # Hardware-valid incoming MXCSR is an ABI assumption. Restore is
    # proved symbolically for all 32 bits, including host-supported
    # extensions; do not incorrectly assume every bit above 15 is zero.
    finite=z3.And(z3.Extract(62,52,a)!=bv(0x7ff,11),z3.Extract(62,52,b)!=bv(0x7ff,11))
    expected_fp=z3.fpAdd(z3.RNE(),z3.fpBVToFP(a,z3.Float64()),z3.fpBVToFP(b,z3.Float64()))
    expected_bits=z3.fpToIEEEBV(expected_fp)
    work=[(0,{7:a,6:b,0:z3.BitVec("initial_rax",64),2:z3.BitVec("initial_rdx",64)},
           {0:z3.BitVec("initial_xmm0_low",64),1:z3.BitVec("initial_xmm1_low",64)},
           0,{},incoming,None,z3.BoolVal(True),0)]
    visited=set();results=[];return_conditions=[]
    while work:
        i,g,x,sp,memory,mx,zf,cond,adds=work.pop()
        require(i in machine,"fall-through outside admitted text")
        visited.add(i); inst=machine[i]; op=inst.op;args=inst.args
        g=dict(g);x=dict(x);memory=dict(memory)
        nxt=i+inst.size
        def owned(offset):
            address=sp+offset
            require(sp<0 and sp<=address<=-4 and address%4==0,"MXCSR access outside private frame")
            return address
        if op=="mov64":g[args[0]]=g[args[1]]
        elif op=="shr64":g[args[0]]=z3.LShR(g[args[0]],args[1]);zf=None
        elif op=="and_eax":g[0]=z3.ZeroExt(32,z3.Extract(31,0,g[0])&bv(args[0],32));zf=None
        elif op=="cmp_eax":zf=z3.Extract(31,0,g[0])==bv(args[0],32)
        elif op=="je":
            require(zf is not None,"JE must consume defined CMP")
            work.append((args[0],g,x,sp,memory,mx,zf,z3.And(cond,zf),adds))
            cond=z3.And(cond,z3.Not(zf))
        elif op=="sub_rsp":
            sp-=args[0];require(-32<=sp<0,"private stack extent")
        elif op=="add_rsp":
            sp+=args[0];require(-32<=sp<=0,"private stack deallocation extent")
        elif op=="stmxcsr":memory[owned(args[0])]=mx
        elif op=="store32":memory[owned(args[0])]=bv(args[1],32)
        elif op=="ldmxcsr":
            address=owned(args[0]);require(address in memory,"uninitialized MXCSR stack load")
            mx=memory[address]
        elif op=="to_xmm":x[args[0]]=g[args[1]]
        elif op=="from_xmm":g[args[1]]=x[args[0]]
        elif op=="addsd":
            # Exact private RNE/masked/no-FTZ/no-DAZ control, with all flags
            # initially cleared. Model produced flags as unconstrained.
            require(z3.is_true(z3.simplify(mx==bv(0x1f80,32))),"ADDSD requires exact masked RNE gradual profile")
            adds+=1;require(adds==1,"only one FP arithmetic operation admitted")
            left=z3.fpBVToFP(x[args[0]],z3.Float64())
            right=z3.fpBVToFP(x[args[1]],z3.Float64())
            x[args[0]]=z3.fpToIEEEBV(z3.fpAdd(z3.RNE(),left,right))
            mx=z3.Concat(z3.Extract(31,6,mx),z3.BitVec(f"internal_flags_{i}",6))
        elif op=="imm32":g[args[0]]=bv(args[1])
        elif op=="zero32":g[args[0]]=bv(0);zf=None
        elif op=="ret":
            require(sp==0,"return must restore exact RSP")
            expected_status=z3.If(finite,bv(0),bv(1))
            expected_result=z3.If(finite,expected_bits,bv(0))
            violation=z3.Or(g[0]!=expected_status,g[2]!=expected_result,mx!=incoming,
                z3.And(finite,z3.BoolVal(adds!=1)),z3.And(z3.Not(finite),z3.BoolVal(adds!=0)),
                z3.And(finite,z3.fpIsNaN(expected_fp)))
            solver=z3.Solver();solver.set(timeout=timeout_ms)
            solver.add(cond,violation)
            query=solver.to_smt2()
            if query_records is not None:
                query_records.append({"ret_offset":i,"adds":adds,"smt2":query})
            outcome=solver.check()
            row={"ret_offset":i,"adds":adds,"solver":str(outcome),
                 "query_sha256":sha256(query.encode()).hexdigest()}
            if outcome!=z3.unsat:
                if outcome==z3.sat:
                    model=solver.model()
                    row["counterexample"]={str(v):str(model.eval(v,model_completion=True)) for v in (a,b,incoming)}
                raise Rejected("E_HIA_FP_LEAF: all-input refinement refused "+json.dumps(row,sort_keys=True))
            results.append(row);return_conditions.append(cond);require(len(results)<=MAX_PATHS,"path count bound")
            continue
        else:raise Rejected("E_HIA_FP_LEAF: unknown decoded operation")
        work.append((nxt,g,x,sp,memory,mx,zf,cond,adds))
        require(len(work)+len(results)<=MAX_PATHS,"symbolic path bound")
    require(visited==set(machine),"unreachable/unowned instruction bytes")
    require(len(results)==3 and sorted(x["adds"] for x in results)==[0,0,1],"complete finite/refusal branch partition")
    # Independently discharge completeness + pairwise disjointness of the
    # symbolic return partition; no input may disappear into an unmodeled path.
    partition=z3.Solver();partition.set(timeout=timeout_ms)
    overlap=[z3.And(left,right) for i,left in enumerate(return_conditions)
             for right in return_conditions[i+1:]]
    partition.add(z3.Or(z3.Not(z3.Or(*return_conditions)),*overlap))
    coverage_query=partition.to_smt2()
    coverage=partition.check()
    require(coverage==z3.unsat,"all-input return path coverage/disjointness refused")
    coverage_row={"solver":str(coverage),"query_sha256":sha256(coverage_query.encode()).hexdigest()}
    if query_records is not None:
        query_records.append({"kind":"return_partition_completeness","smt2":coverage_query})
    return {"schema":PROFILE+".proof","text_sha256":sha256(text).hexdigest(),
            "solver_version":z3.get_version_string(),"instruction_count":len(machine),"paths":results,"return_partition":coverage_row,
            "all_bitpattern_inputs_under_modeled_semantics":True,
            "authority":"DENY_ALL","ordinary_typed_core_accepted":False,"whole_isa_or_program_safety_proved":False,
            "assumptions":["x86-64 SysV caller valid private writable 16-byte frame below return address; input GPRs are exact bitpatterns; caller-clobbered XMM/GPRs may change.",
              "SSE2 ADDSD modeled IEEE binary64 RNE with all exception masks and gradual underflow; only finite inputs execute it.",
              "Incoming MXCSR must be hardware-valid (including any supported extension bits); all 32 saved bits restored symbolically, internal exception flags unconstrained.",
              "No signals, hardware faults, external concurrent FP environment mutation, side-channel or other ISA paths modeled; independent decoder and exact pinned Z3 trusted."]}
