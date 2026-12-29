"""Read-side and call setup checks for the pair of constrained u32 probes."""
from __future__ import annotations

from pathlib import Path
from struct import unpack_from
from tempfile import TemporaryDirectory
from types import FunctionType
import sys

import z3 as z

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from prove_owner_status_pair import trial,model,loop,pin,fixed,need,wire,decode_x86,BV,CAP


def entry(data,post):
    need(data[:7]==b"\x7fELF\x02\x01\x01" and
         unpack_from("<HHIQ",data,16)==(2,62,1,0x400000+176),"fixed Linux entry")
    pc=176
    def exact(pattern):
        nonlocal pc
        value=bytes.fromhex(pattern)
        need(data[pc:pc+len(value)]==value,"instruction at "+str(pc))
        pc+=len(value)
    def integer(*,signed=False):
        nonlocal pc
        value=int.from_bytes(data[pc:pc+4],"little",signed=signed)
        pc+=4
        return value
    def branch(pattern):
        exact(pattern)
        displacement=integer(signed=True)
        return pc+displacement
    def code(at):
        need(data[at]==191,"MOV EDI")
        return unpack_from("<I",data,at+1)[0]
    exact("48833c2401")
    arg=branch("0f85")
    need(code(arg)==64 and arg==post["body"]-14,"argument rejection")
    exact("b89d000000 bf04000000 31f6 31d2 4531d2 4531c0 0f05 4885c0")
    fail=branch("0f85")
    exact("b89d000000 bf03000000 0f05 4885c0")
    need(branch("0f85")==fail and fail==arg-10 and code(fail)==4,"setup errors")
    exact("31ff be")
    span=integer()
    exact("ba03000000 41ba22000000 49c7c0ffffffff 4531c9 b809000000 0f05 483d01f0ffff")
    need(branch("0f83")==fail,"mmap failure")
    exact("4989c4 4531ed")
    read=pc
    exact("31c0 31ff 4b8d342c ba")
    bound_field=pc
    limit=integer()
    exact("4c29ea 0f05 4883f8fc")
    need(branch("0f84")==read,"EINTR retry")
    exact("4885c0")
    need(branch("0f88")==fail,"read error")
    eof=branch("0f84")
    exact("4901c5 4981fd")
    cap_field=pc
    max_input=integer(signed=True)
    oversize=branch("0f87")
    need(code(oversize)==3 and oversize==fail-10,"oversized input")
    need(branch("e9")==read and pc==eof,"read backedge or f0 handoff")
    exact("4c89e7 4c89ee 498d9424")
    dst=integer(signed=True)
    exact("b9")
    capacity=integer()
    exact("4d8d8424")
    scratch=integer(signed=True)
    exact("41b9")
    workspace=integer()
    need(branch("e8")==post["body"] and pc==post["after"],"CALL displacement")
    return dict(read=read,handoff=eof,limit=limit,cap=max_input,span=span,
                destination=dst,capacity=capacity,scratch=scratch,workspace=workspace,
                input_extent_field=bound_field,maximum_field=cap_field)


def run(compiler,cwd):
    _,_,source=trial.checked_inputs()
    data=loop.invoke(compiler,source,cwd)
    need(pin(data)==trial.PROBE_X,"x86 identity")
    post=decode_x86(data)
    xt=entry(data,post)
    old=trial.unit.executable_oracle(source)
    arm=trial.reference_image(old,trial.expected_header(),trial.PROBE_ARM)
    trial.status_proof(old,arm)
    ns=dict(model.explore.__globals__,WRITE=model.WRITE+20,END=trial.END)
    explore=FunctionType(model.explore.__code__,ns)
    tests=[]
    def check(name,formula,witness=()):
        solver=z.SolverFor("QF_BV")
        solver.set(timeout=15000)
        solver.add(formula)
        digest=pin(solver.to_smt2().encode())
        result=solver.check()
        need(result==(z.sat if witness else z.unsat),name+" "+str(result))
        row=dict(query=name,sha256=digest,result=str(result))
        if witness:
            m=solver.model()
            row["witness"]={str(v):m.eval(v,model_completion=True).as_signed_long() for v in witness}
        tests.append(row)

    argc,count,retries,r=z.BitVecs("argc consumed retries read_result",64)
    initial=[z.BitVec("r"+str(i),64) for i in range(31)]
    setup=explore(arm,model.START,initial.copy(),argc,r)
    check("setup coverage",z.Not(z.Or(*(a.guard for a in setup))))
    for i,row in enumerate(setup):
        need(not row.calls and row.kind in ("exit","read"),"argc path")
        regs=row.regs
        if row.kind=="exit":bad=z.Or(argc==1,regs[0]!=64)
        else:bad=z.Or(argc!=1,regs[19]!=0,regs[20]!=CAP+1,regs[21]!=8)
        check("argc "+str(i),z.And(row.guard,bad))
    reader=initial.copy()
    reader[19:22]=[count,BV(CAP+1,64),retries]
    cases=explore(arm,model.READ,reader,argc,r)
    requested=CAP+1-count
    domain=z.And(z.ULE(count,CAP),z.ULE(retries,8),r>=-4095,r<=requested)
    check("read coverage",z.And(domain,z.Not(z.Or(*(a.guard for a in cases)))))

    def request_error(x):
        want=x["limit"]-count
        return z.And(domain,z.Or(want==0,want!=requested,count+want!=CAP+1,
            z.And(r>0,z.UGT(count+r,x["cap"])!=(r==requested))))

    check("bounded extra byte and length",request_error(xt))
    check("argument regions on successful mmap",z.Or(xt["destination"]!=CAP,
        xt["scratch"]!=2*CAP,xt["capacity"]!=CAP,xt["workspace"]!=CAP,xt["span"]!=3*CAP,
        xt["destination"]+xt["capacity"]!=xt["scratch"],
        xt["scratch"]+xt["workspace"]!=xt["span"]))
    check("positive progress",z.And(domain,r>0,r<requested,z.Or(
        z.ULE(count+r,count),z.UGT(count+r,CAP),z.UGE(CAP+1-(count+r),requested))))
    # Observable tags 0 = ordinary read continuation, 1 = call f0,
    # 3 = too long, 4 = read error.
    x=z.If(r==-4,BV(0,64),z.If(r<0,BV(4,64),z.If(r==0,BV(1,64),
        z.If(z.UGT(count+r,xt["cap"]),BV(3,64),BV(0,64)))))
    gaps=[]
    for i,row in enumerate(cases):
        need(len(row.calls)==1 and row.calls[0][0]==63,"one read")
        _,fd,ptr,size=row.calls[0]
        regs=row.regs
        violations=[fd!=0,ptr!=model.SRC+count,size!=requested]
        if row.kind=="read":
            code=BV(0,64)
            violations.extend([regs[19]!=z.If(r==-4,count,count+r),regs[20]!=CAP+1,
                               regs[21]!=z.If(r==-4,retries-1,retries)])
        elif row.kind=="call":
            code=BV(1,64)
            violations.extend([r!=0,regs[9]!=model.BASE+model.BODY,regs[30]!=model.BASE+trial.AFTER])
            abi=(model.SRC,count,model.DST,xt["capacity"],model.WORK,xt["workspace"])
            violations.extend(regs[j]!=v for j,v in enumerate(abi))
        else:
            need(row.kind=="exit","read return")
            code=regs[0]
            violations.append(code!=z.If(r<0,BV(4,64),BV(3,64)))
        check("read path "+str(i),z.And(domain,row.guard,z.Or(*violations)))
        gaps.append(z.And(row.guard,code!=x))
    mismatch=z.Or(*gaps)
    check("exact retry difference",z.And(domain,mismatch!=z.And(retries==0,r==-4)))
    check("exhausted retry",z.And(domain,mismatch,count==0),(count,retries,r))
    for name in ("input_extent_field","maximum_field"):
        off=xt[name]
        changed=data[:off]+bytes([data[off]^1])+data[off+1:]
        check("altered "+name,request_error(entry(changed,post)),(count,r))
    return dict(schema="hepta.hia.owner-input-pair.v1",driver=pin(Path(__file__).read_bytes()),
                probe=trial.PROBE,compiler=loop.COMPILER,x86=pin(data),a64=pin(arm),
                x86_entry=xt,solver=z.get_version_string(),queries=tests,
                unsat=sum(t["result"]=="unsat" for t in tests),sat=sum(t["result"]=="sat" for t in tests),
                assumptions=["Correct startup stack, successful x86-specific setup and valid memory mappings.",
                             "Ordinary bounded reads or Linux errors, trusted syscall implementations.",
                             "Failure classification occurs before the one extra byte can be passed to f0.",
                             "No equivalence claimed for OS setup, exhausted EINTR budgets or asynchronous events."],
                executed_probes=False)


if __name__=="__main__":
    need(len(sys.argv)==2,"usage: prove_owner_status_input.py COMPILER")
    compiler=fixed(Path(sys.argv[1]).resolve(strict=True),loop.COMPILER,2<<20)
    with TemporaryDirectory(prefix="hia-owner-input-proof-") as tmp:
        doc=run(compiler,Path(tmp))
    sys.stdout.buffer.write(wire(doc)+b"\n")
