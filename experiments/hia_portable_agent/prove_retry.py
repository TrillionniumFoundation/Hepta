"""Derive the candidate startup independently and compare actual read/write transitions.

Work on linked, identity-checked program bytes. This module never executes
a candidate image. trial_retry.py binds these results to native output.
"""
from __future__ import annotations

from pathlib import Path
from struct import pack_into,unpack_from
import sys
from tempfile import TemporaryDirectory
from types import FunctionType

import z3 as z

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import prove_owner_status_pair as legacy
import prove_owner_status_input as ingress
from prove_owner_status_pair import trial,loop,model,pin,need,wire,fixed,BV,CAP

OLD="ea949362216c5560bd94e330e2076c0f9f7e6691e325d3602380b60462102a46"
NEW="1e239e13fcbcaebefbc5f825d4d83100308d86fb46b70faa33e790d574168025"
# Addresses in the first version. Every relative edge in its entry is listed.
EDGES=(181,212,233,280,314,323,329,345,351,389,397,406,417,437,465,474,486,493,503,513,523)
MOV=bytes.fromhex("bd08000000")
JNE_DEC=bytes.fromhex("7508 ffcd")


def template(data,body,digest):
    need(type(data) is bytes and body<len(data)<=1<<20,"bounded binary")
    need(unpack_from("<QQ",data,96)==(len(data),len(data)),"complete text extent")
    need(pin(data[:96]+bytes(16)+data[112:body])==digest,"complete entry identity")


def relocate(at):
    return at+5*(at>=292)+4*(at>=314)+5*(at>=434)+4*(at>=465)


def reference(data):
    # The HIA backend emits all actual files. This differential byte oracle
    # has no authoring or execution role and does not read retry.inc.
    template(data,542,OLD)
    x=legacy.decode_x86(data)
    y=ingress.entry(data,x)
    need((y["read"],x["after"],x["write"],x["body"])==(292,394,434,542),"old call layout")
    new=bytearray(data)
    for at,raw in [(465,JNE_DEC),(434,MOV),(314,JNE_DEC),(292,MOV)]:
        new[at:at]=raw
    for at in EDGES:
        need(data[at] in (15,232,233),"rel32 opcode")
        size=6 if data[at]==15 else 5
        end=at+size
        dst=end+unpack_from("<i",data,end-4)[0]
        origin=relocate(at)
        pack_into("<i",new,origin+size-4,relocate(dst)-origin-size)
        if at in (314,465):
            need(data[at:at+2]==b"\x0f\x84","original JE")
            new[origin+1]=0x89
    pack_into("<QQ",new,96,len(new),len(new))
    result=bytes(new)
    template(result,560,NEW)
    need(result[560:]==data[542:],"unmodified generated program")
    return result


def decode(image,reading):
    initializer,site=(292,315) if reading else (443,475)
    need(image[initializer]==189,"MOV EBP,imm32")
    budget=unpack_from("<I",image,initializer+1)[0]
    need(image[site:site+3]==bytes.fromhex("4883f8"),"CMP RAX,sign-extended immediate")
    error=unpack_from("<b",image,site+3)[0]
    need(image[site+4:site+8]==JNE_DEC and image[site+8:site+10]==b"\x0f\x89","JNE +8, DEC EBP, JNS")
    target=site+14+unpack_from("<i",image,site+10)[0]
    need(target==initializer+5,"back edge must not replenish EBP")
    need(image[site+14:site+19]==bytes.fromhex("4885c00f88" if reading else "4885c00f8e"),"fallthrough")
    return dict(initial=budget,interrupted=error,back=target,site=site,init=initializer)


def retry(what,r,n):
    # JNE bypasses DEC and JNS unless CMP matched. JNS reads the sign
    # of the 32-bit decrement, including the zero to UINT32_MAX case.
    test=r==what["interrupted"]
    dec=z.Extract(31,0,n)-BV(1,32)
    again=z.And(test,z.Extract(31,31,dec)==0)
    following=z.If(test,z.ZeroExt(32,dec),n)
    return again,following


def prove(old,new,arm):
    need(pin(old)==trial.PROBE_X and pin(arm)==trial.PROBE_ARM,"locked probes")
    need(new==reference(old),"all candidate bytes match independently")
    ns=dict(model.explore.__globals__,WRITE=model.WRITE+20,END=trial.END)
    explore=FunctionType(model.explore.__code__,ns)
    checks=[]
    def check(label,formula,show=()):
        solver=z.SolverFor("QF_BV")
        solver.set(timeout=15000)
        solver.add(formula)
        digest=pin(solver.to_smt2().encode())
        result=solver.check()
        need(result==(z.sat if show else z.unsat),label+" "+str(result))
        row=dict(name=label,result=str(result),sha256=digest)
        if show:
            m=solver.model()
            row["witness"]={str(v):m.eval(v,model_completion=True).as_signed_long() for v in show}
        checks.append(row)

    n,r,total,used=z.BitVecs("allowance linux_result total done",64)
    gates={}
    for reading in (True,False):
        label="read" if reading else "write"
        what=decode(new,reading)
        gates[label]=what
        left=(CAP+1 if reading else total)-used
        progress=z.And(r>0,r<left)
        domain=z.And(z.ULE(n,8),r>=-4095,r<=left,
                     z.ULE(used,CAP) if reading else z.And(z.ULT(used,total),z.ULE(total,CAP)))
        again,following=retry(what,r,n)
        check(label+" initial budget",what["initial"]!=8)
        check(label+" retry transition",z.And(domain,z.Or(
            again!=z.And(r==-4,n!=0),z.And(again,following!=n-1),
            z.And(progress,following!=n))))
        check(label+" unsigned rank decreases",z.And(domain,z.Or(
            z.And(again,z.UGE(following,n)),
            z.And(progress,z.Or(z.UGE(left-r,left),z.ULE(used+r,used))))))
        regs=[z.BitVec(label+"_r"+str(i),64) for i in range(31)]
        if reading:
            regs[19:22]=[used,BV(CAP+1,64),n]
            paths=explore(arm,model.READ,regs,BV(1,64),r)
            terminal=z.If(r<0,BV(4,64),z.If(r==0,BV(1,64),BV(3,64)))
        else:
            regs[19:22]=[left,model.DST+used,n]
            paths=explore(arm,model.WRITE+20,regs,BV(1,64),r)
            terminal=z.If(r<=0,BV(4,64),BV(0,64))
        # Tag 5 means a loop back edge. Tag 1 means an f0 call.
        x=z.If(z.Or(again,progress),BV(5,64),terminal)
        check(label+" coverage",z.And(domain,z.Not(z.Or(*(p.guard for p in paths)))))
        for i,path in enumerate(paths):
            need(len(path.calls)==1 and path.calls[0][0]==(63 if reading else 64),"one transfer")
            _,fd,ptr,size=path.calls[0]
            reg=path.regs
            addr=model.SRC if reading else model.DST
            errors=[fd!=(0 if reading else 1),ptr!=addr+used,size!=left]
            if path.kind==label:
                arm_status=BV(5,64)
                updated=z.If(again,used,used+r)
                errors.extend([reg[21]!=following,z.UGT(following,8)])
                if reading:
                    errors.extend([reg[19]!=updated,reg[20]!=CAP+1])
                else:
                    errors.extend([reg[19]!=total-updated,reg[20]!=addr+updated])
            elif path.kind=="call":
                need(reading,"input handoff")
                arm_status=BV(1,64)
                args=[model.SRC,used,model.DST,CAP,model.WORK,CAP]
                errors.extend([reg[j]!=v for j,v in enumerate(args)])
            else:
                need(path.kind=="exit","transfer exit")
                arm_status=reg[0]
            errors.append(arm_status!=x)
            check(label+" path "+str(i),z.And(domain,path.guard,z.Or(*errors)))
        check(label+" exhausted after eight",z.And(domain,n==0,r==-4,x!=4))
        check(label+" prior difference retained",z.And(domain,n==0,r==-4,x!=5,used==0,total==8),(n,r))
        for key,at in (("budget",what["init"]+1),("error",what["site"]+3)):
            altered=new[:at]+bytes([new[at]^1])+new[at+1:]
            other=decode(altered,reading)
            broken,_=retry(other,r,n)
            if key=="budget":
                # A perturbed initial counter changes whether the ninth
                # interruption can redispatch the syscall.
                tries=BV(other["initial"],64)-8
                broken,_=retry(other,r,tries)
                mismatch=z.And(n==0,r==-4,broken)
            else:
                mismatch=z.And(r==-4,broken!=again)
            check(label+" changed "+key,z.And(domain,mismatch),(n,r))
    return dict(schema="hepta.hia.retry-proof.v1",driver=pin(Path(__file__).read_bytes()),
                x86_before=pin(old),x86_checked=pin(new),aarch64=pin(arm),gates=gates,
                solver=z.get_version_string(),queries=checks,branch_edges_checked=len(EDGES),
                unsat=sum(row["result"]=="unsat" for row in checks),
                sat=sum(row["result"]=="sat" for row in checks),
                assumptions=["Original caller proof and SysV/linux frame contract.",
                             "Successful x86 setup, bounded returns or -1..-4095, EBP preserved by Linux.",
                             "Equal transfer results at each step. Blocking and asynchronous behavior excluded."],
                generated_image_executed_here=False)


def standalone(compiler,cwd):
    _,_,raw=trial.checked_inputs()
    old=loop.invoke(compiler,raw,cwd)
    expected=reference(old)
    prior=trial.unit.executable_oracle(raw)
    arm=trial.reference_image(prior,trial.expected_header(),trial.PROBE_ARM)
    trial.status_proof(prior,arm)
    result=prove(old,expected,arm)
    result["mode"]="independent predicted bytes only"
    return result


if __name__=="__main__":
    need(len(sys.argv)==2,"usage: prove_retry.py COMPILER")
    compiler=fixed(Path(sys.argv[1]).resolve(strict=True),loop.COMPILER,2<<20)
    with TemporaryDirectory(prefix="hia-retry-proof-") as tmp:
        record=standalone(compiler,Path(tmp))
    sys.stdout.buffer.write(wire(record)+b"\n")
