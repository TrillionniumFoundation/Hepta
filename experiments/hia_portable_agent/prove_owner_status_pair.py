"""Post-call result contract over two locked Linux programs.

Take the caller bytes as inputs to a restricted decoder. No probe runs.
Compiler execution is limited to the fixed x86 emitter and checked source.
"""
from __future__ import annotations

import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from types import FunctionType
import z3 as z

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import trial_owner_status as trial
from trial_owner_status import loop,pin,fixed,need,wire,model

CAP=1<<20
BV=z.BitVecVal


def decode_x86(data):
    prefix=bytes.fromhex("4c89e7 4c89ee 498d942400001000 b900001000 4d8d842400002000 41b900001000 e8")
    need(data.count(prefix)==1,"one fixed three-buffer handoff")
    pc=data.index(prefix)+len(prefix)

    def field(n,*,signed=False):
        nonlocal pc
        need(pc+n<=len(data),"instruction extent")
        word=int.from_bytes(data[pc:pc+n],"little",signed=signed)
        pc+=n
        return word

    def exact(pattern):
        nonlocal pc
        raw=bytes.fromhex(pattern)
        need(data[pc:pc+len(raw)]==raw,"unexpected x86 instruction at "+str(pc))
        pc+=len(raw)

    def branch(op):
        exact(op)
        d=field(4,signed=True)
        return pc+d

    call=field(4,signed=True)
    start=pc
    body=pc+call
    exact("83f8")
    invalid_at=pc
    invalid=field(1,signed=True)
    jump_invalid=branch("0f84")
    exact("83f8")
    overflow=field(1,signed=True)
    jump_overflow=branch("0f84")
    exact("3d")
    cap_at=pc
    cap=field(4)
    jump_excess=branch("0f87")
    exact("4189c6 4d8dbc24")
    offset_at=pc
    offset=field(4,signed=True)
    write=pc
    exact("4d85f6")
    jump_zero=branch("0f84")
    transfer=pc
    exact("b801000000 bf01000000 4c89fe 4c89f2 0f05 4883f8")
    interrupt=field(1,signed=True)
    need(branch("0f84")==write,"EINTR retry target")
    exact("4885c0")
    jump_error=branch("0f8e")
    exact("4901c7 4929c6")
    need(branch("e9")==write,"short write back edge")
    need(pc==jump_zero,"empty buffer dispatch")
    exact("31ff")
    done=branch("e9")
    need(pc==jump_invalid,"invalid result target")
    exact("bf")
    code_invalid=field(4)
    need(branch("e9")==done and pc==jump_overflow==jump_excess,"capacity dispatch")
    exact("bf")
    code_capacity=field(4)
    need(branch("e9")==done and pc==jump_error,"output failure dispatch")
    exact("bf")
    code_error=field(4)
    need(branch("e9")==done,"common exit")
    exact("bf40000000")
    need(pc==done,"exits meet at syscall setup")
    exact("b83c000000 0f05 0f0b")
    need(pc==body,"entry calls the adjacent compiled f0")
    return dict(after=start,write=write,transfer=transfer,body=body,invalid=invalid,overflow=overflow,
                capacity=cap,offset=offset,interrupt=interrupt,invalid_exit=code_invalid,
                capacity_exit=code_capacity,write_error=code_error,
                fields={"sentinel":invalid_at,"capacity":cap_at,"address":offset_at})


def classify(x,word):
    # CMP EAX, imm8 sign extends the immediate. JA uses an unsigned comparison.
    invalid=word==BV(x["invalid"],32)
    excess=z.Or(word==BV(x["overflow"],32),z.UGT(word,x["capacity"]))
    code=z.If(invalid,BV(x["invalid_exit"],64),z.If(excess,BV(x["capacity_exit"],64),
              z.If(word==0,BV(0,64),BV(1,64))))
    return code


def run(compiler,cwd):
    _,_,source=trial.checked_inputs()
    x86=loop.invoke(compiler,source,cwd)
    need(len(x86)==1451 and pin(x86)==trial.PROBE_X,"pinned x86 program")
    parsed=decode_x86(x86)
    old=trial.unit.executable_oracle(source)
    arm=trial.reference_image(old,trial.expected_header(),trial.PROBE_ARM)
    # Recheck the two pinned complete startup variants before using
    # the A64 decoder. Native production equality is tested separately.
    arm_proof=trial.status_proof(old,arm)
    env=dict(model.explore.__globals__,WRITE=model.WRITE+20,END=trial.END)
    decode=FunctionType(model.explore.__code__,env)
    checks=[]
    def query(name,formula,*,sat=False,show=()):
        solver=z.SolverFor("QF_BV")
        solver.set(timeout=15000)
        solver.add(formula)
        identity=pin(solver.to_smt2().encode())
        answer=solver.check()
        need(answer==(z.sat if sat else z.unsat),name+" "+str(answer))
        rec=dict(name=name,sha256=identity,result=str(answer))
        if sat:
            m=solver.model()
            rec["witness"]={str(v):m.eval(v,model_completion=True).as_long() for v in show}
        checks.append(rec)

    value=z.BitVec("u32_result",32)
    wide=z.ZeroExt(32,value)
    # Tag 1 denotes the transfer path. 0, 2 and 3 are the exit statuses.
    desired=z.If(value==0,BV(0,64),z.If(value==0xffffffff,BV(2,64),
                                 z.If(z.UGT(value,CAP),BV(3,64),BV(1,64))))
    def bad(x):
        outcome=classify(x,value)
        return z.Or(outcome!=desired,z.And(outcome==1,x["offset"]!=CAP))

    query("all AMD64 post-call outcomes",bad(parsed))
    regs=[wide]+[z.BitVec("incoming_"+str(i),64) for i in range(1,31)]
    outcomes=decode(arm,trial.AFTER,regs.copy(),BV(1,64),BV(0,64))
    need(len(outcomes)==4,"four A64 outcomes")
    for i,path in enumerate(outcomes):
        need(path.kind in ("write","exit") and not path.calls,"post-call destination")
        target=BV(1,64) if path.kind=="write" else path.regs[0]
        wrong=[target!=classify(parsed,value)]
        if path.kind=="write":
            wrong.extend([path.regs[19]!=wide,path.regs[20]!=model.DST,parsed["offset"]!=CAP])
        query("same dispatch "+str(i),z.And(path.guard,z.Or(*wrong)))
    for label,delta in (("sentinel",2),("capacity",1),("address",1)):
        at=parsed["fields"][label]
        mutation=x86[:at]+bytes([x86[at]^delta])+x86[at+1:]
        query("changed "+label,bad(decode_x86(mutation)),sat=True,show=(value,))

    # Compare a single returning write under Linux's count bound. EINTR
    # is retried unconditionally by x86 and with a finite budget on ARM.
    length,done,retries,wrote=z.BitVecs("length done retries write_result",64)
    remaining=length-done
    domain=z.And(z.ULT(done,length),z.ULE(length,CAP),z.ULE(retries,8),
                 wrote>=-4095,wrote<=remaining)
    writer=[z.BitVec("writer_"+str(i),64) for i in range(31)]
    writer[19:22]=[remaining,model.DST+done,retries]
    writes=decode(arm,model.WRITE+20,writer,BV(1,64),wrote)
    xinterrupt=wrote==parsed["interrupt"]
    retry=z.Or(xinterrupt,z.And(wrote>0,wrote<remaining))
    xresult=z.If(retry,BV(1,64),z.If(wrote>0,BV(0,64),BV(parsed["write_error"],64)))
    advanced=z.If(xinterrupt,done,done+wrote)
    xpointer=BV(parsed["offset"],64)+done
    query("x86 output range",z.And(domain,z.Or(z.ULT(xpointer,CAP),z.UGE(xpointer,2*CAP),
                          remaining==0,xpointer+remaining!=CAP+length)))
    query("short-write progress",z.And(domain,wrote>0,retry,
                         z.Or(z.ULE(advanced,done),z.UGE(advanced,length),z.UGE(length-advanced,remaining))))
    query("write coverage",z.And(domain,z.Not(z.Or(*(r.guard for r in writes)))))
    differences=[]
    for i,path in enumerate(writes):
        need(path.kind in ("write","exit") and len(path.calls)==1 and path.calls[0][0]==64,
             "one AArch64 write")
        _,fd,ptr,want=path.calls[0]
        regs=path.regs
        arm_out=BV(1,64) if path.kind=="write" else regs[0]
        differences.append(z.And(path.guard,xresult!=arm_out))
        faults=[fd!=1,ptr!=model.DST+done,want!=remaining]
        if path.kind=="write":
            faults.extend([regs[19]!=length-advanced,regs[20]!=model.DST+advanced,
                           regs[21]!=z.If(wrote==-4,retries-1,retries)])
        else:
            faults.extend([z.And(wrote==remaining,regs[0]!=0),z.And(wrote<=0,regs[0]!=4)])
        query("A64 and AMD64 transfer "+str(i),z.And(domain,path.guard,z.Or(*faults)))
    difference=z.Or(*differences)
    query("only exhausted ARM EINTR differs",z.And(domain,difference!=z.And(wrote==-4,retries==0)))
    query("retry-limit witness",z.And(domain,difference,length==8,done==0),
          sat=True,show=(length,done,retries,wrote))
    return dict(schema="hepta.hia.owner-status-pair-proof.v1",driver=pin(Path(__file__).read_bytes()),
                compiler=loop.COMPILER,source=trial.PROBE,x86=pin(x86),a64=pin(arm),
                x86_coordinates=parsed,x86_dispatch_sha256=pin(x86[parsed["after"]:parsed["body"]]),
                arm_dispatch_sha256=arm_proof["header"] if "header" in arm_proof else pin(arm[trial.START:trial.END]),
                solver=z.get_version_string(),checks=checks,
                unsat=sum(item["result"]=="unsat" for item in checks),
                sat=sum(item["result"]=="sat" for item in checks),probe_executed=False,
                assumptions=["Ordinary ABI return of f0, zero-extended w0 for AArch64.",
                             "Valid stable output areas, preserved x86 r12 base, unmodified syscall ABI.",
                             "A returning write gives a bounded count or -1 through -4095.",
                             "Only the output path is modeled. Signals, kernel behavior and blocking are excluded."],
                retry_difference="AArch64 exits 4 on EINTR with no retries left. AMD64 retries indefinitely.")


if __name__=="__main__":
    need(len(sys.argv)==2,"usage: prove_owner_status_pair.py COMPILER")
    compiler=fixed(Path(sys.argv[1]).resolve(strict=True),loop.COMPILER,2<<20)
    with TemporaryDirectory(prefix="hia-owner-pair-proof-") as folder:
        doc=run(compiler,Path(folder))
    sys.stdout.buffer.write(wire(doc)+b"\n")
