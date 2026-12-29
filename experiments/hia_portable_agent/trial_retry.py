"""Dual-host HIA bootstrap for the bounded retry edition. No device activity."""
from __future__ import annotations

from contextlib import ExitStack
from pathlib import Path
import platform
from struct import pack
import sys
from tempfile import TemporaryDirectory

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import retry_source as source
import prove_retry as proof
from retry_source import owner,loop,compare,describe,fixed,pin,wire,need
from trial_owner_status import sealed,QEMU

AUTHOR_X="b6c324a753846fc3c2546146a7c777653dc75de2c952ddad6903e63b5b1e1074"
AUTHOR_A="ae57fac0a63e2f550a592c1437e4a6b63f112dd837fe8497c1c581dddecab3c0"
CORE="0110514d1faa53214720a9128e32c77760ed5de77974bbf4a023451a6f51e828"
NORMAL="f5ab8e92d25fdd4eb9d6f0306e71225c99f01431bc90e104162356fc71c6de81"
X0="6c97de2d0624d7d3a517fbdbd37eeff42a426eba07ac47e3fca4a13377475f84"
A_X="c94f118d1a69792bcfe736834bf666677c8c0b7e4b16140e4e9bd0ba4c05018d"


def exercise(cwd,q,original,changed,arm):
    need(pin(original)==owner.PROBE_X and changed==proof.reference(original) and
         pin(arm)==owner.PROBE_ARM,"reviewed comparison only")
    cap=1<<20
    values=(0,1,7,8,18,65544,cap-1,cap,cap+1,cap+2,(1<<31)-1,1<<31,
            0xfffffffd,0xfffffffe,0xffffffff,1<<32,(1<<64)-1)
    results=[]
    with ExitStack() as stack:
        commands=[]
        for i,image in enumerate([original,changed,arm]):
            fd,path=stack.enter_context(sealed(image))
            commands.append(([q[1],path],(q[0],fd)) if i==2 else ([path],(fd,)))
        def test(raw,rc,expected):
            for cmd in commands:
                result=owner.invoke(cmd,raw,cwd)
                need(result==(rc,expected),"probe output "+str((len(raw),rc)))
            results.append([len(raw),pin(raw),rc,len(expected),pin(expected)])
        for n in values:
            status=0 if n<=cap else 3 if n<0xffffffff else 2
            test(pack("<Q",n),status,b"Z"*n if not status else b"")
        for n in (0,1,7,9,16,cap-1,cap):
            test(bytes(n),2,b"")
        for n in (cap+1,cap+2):
            test(bytes(n),3,b"")
    return dict(cases=len(results),executions=3*len(results),ordered=pin(wire(results)),
                oversized_input=[cap+1,cap+2],targets=["legacy x86","candidate x86","ARM"],
                injected_syscalls=False)


def run(compiler,original,qemu,cwd):
    need(pin(compiler)==loop.COMPILER and pin(qemu)==QEMU,"tool identities")
    author,edits,reviewed=source.components(original)
    asm,_,probe=owner.checked_inputs()
    compare(loop.invoke(compiler,original,cwd),compiler,"older fixed point")
    bridge=loop.invoke(compiler,asm,cwd)
    need(pin(bridge)==owner.BRIDGE,"ARM bridge")
    armseed=loop.invoke(bridge,asm,cwd)
    need(pin(armseed)==owner.BOOT,"ARM compiler")
    # Produce the same exact 605330-byte x86-64 source using two HIA editors.
    author_x=loop.invoke(compiler,author,cwd)
    author_a=loop.invoke(bridge,author,cwd)
    need(pin(author_x)==AUTHOR_X and pin(author_a)==AUTHOR_A,"reviewed source editors")
    request=original+edits
    updated=loop.invoke(author_x,request,cwd)
    compare(updated,reviewed,"native HIA author")
    loop.invoke(author_x,request[:-1],cwd,True)
    document=loop.assemble_program(updated)
    normalized=loop.render_assembly(document).encode()
    need(pin(normalized)==NORMAL and document.sha256==CORE and document.canonical_bytes==
         loop.assemble_program(normalized).canonical_bytes,"same Core")
    x0=loop.invoke(compiler,updated,cwd)
    ax=loop.invoke(bridge,updated,cwd)
    need(pin(x0)==X0 and pin(ax)==A_X,"reviewed images")
    compare(loop.invoke(compiler,normalized,cwd),x0,"x86 boot spellings")
    compare(loop.invoke(bridge,normalized,cwd),ax,"ARM boot spellings")
    x1=loop.invoke(x0,updated,cwd)
    compare(x1,proof.reference(x0),"first bounded successor")
    stages=[describe(x0),describe(x1)]
    for _ in range(2):
        x2=loop.invoke(x1,updated,cwd)
        compare(x2,x1,"new fixed point")
        stages.append(describe(x2))
        x1=x2
    compare(loop.invoke(x1,normalized,cwd),x1,"normalized fixed point")
    older_new=loop.invoke(x1,original,cwd)
    compare(older_new,proof.reference(compiler),"back-compile earlier compiler")
    compare(loop.invoke(older_new,updated,cwd),x0,"recover initial compiler")
    actual=loop.invoke(x1,probe,cwd)
    oldprobe=loop.invoke(compiler,probe,cwd)
    armprobe=loop.invoke(bridge,probe,cwd)
    prior=owner.unit.executable_oracle(probe)
    owner.status_proof(prior,armprobe)
    checked=proof.prove(oldprobe,actual,armprobe)
    checked["mode"]="independent expected bytes compared to native output"
    incoming=proof.ingress.run(compiler,cwd)
    outgoing=proof.legacy.run(compiler,cwd)
    identities={
        "inspect_loop_pair.hepta":"cbd2d451727c698961add8df897050b6e99ceb45eaf3cebfde653c938e5339d3",
        "recommend_loop.hepta":"8ace53cd68e8332b7c677aa4cd80458c0888e7e5e74ee8daa375b810971c1aa3",
        "standalone_x86_loop.hepta":"d57368af10bfefd67996960204e6778911ab6f6ae61983798d1883253058cab6",
        "standalone_arm_loop.hepta":"650cea348808e626174ffbefdca4c5466423a152f00ee131c769e1bb389eac98",
    }
    versions={}
    calls=[]
    with ExitStack() as stack:
        q=stack.enter_context(sealed(qemu))
        def arm(tool,identity,packet,expected,status=0):
            need(pin(tool)==identity,"ARM identity")
            with sealed(tool) as (fd,path):
                rc,result=owner.invoke(([q[1],path],(q[0],fd)),packet,cwd)
            need(rc==status,"ARM status "+str(rc))
            compare(result,expected,"ARM product")
            calls.append([pin(tool),pin(packet),rc,pin(result)])
            return result
        arm(armseed,owner.BOOT,asm,armseed)
        arm(armseed,owner.BOOT,author,author_a)
        a_source=arm(author_a,AUTHOR_A,request,updated)
        arm(author_a,AUTHOR_A,request[:-1],b"",2)
        a_cross=arm(armseed,owner.BOOT,a_source,ax)
        arm(a_cross,A_X,updated,x1)
        arm(a_cross,A_X,normalized,x1)
        arm(a_cross,A_X,original,older_new)
        arm(a_cross,A_X,probe,actual)
        arm(armseed,owner.BOOT,probe,armprobe)
        programs={}
        for name,(raw,expected) in owner.reference.references().items():
            need(pin(expected)==owner.prior.BUILDS[name],"known test program")
            previous=loop.invoke(compiler,raw,cwd)
            need(pin(previous)==identities[name],"known x86 image "+name)
            candidate=loop.invoke(x1,raw,cwd)
            compare(candidate,proof.reference(previous),"only changed startup "+name)
            arm(a_cross,A_X,raw,candidate)
            programs[name]=candidate
            versions[name]=describe(candidate)
        need(set(programs)==set(identities),"all tools")
        matrix=exercise(cwd,q,oldprobe,actual,armprobe)
    rows=[]
    inventory=owner.dual.ledger()
    for _,width,plan in owner.base.TRIPLES:
        _,shape=owner.business(plan,width)
        for mode in owner.base.MODES:
            index,xid,aid,_=inventory[len(rows)]
            req=owner.advisor.query(shape,width,plan,mode)
            decision=loop.invoke(programs["recommend_loop.hepta"],req,cwd)
            owner.advisor.verify(shape,width,plan,mode,decision)
            x=loop.invoke(programs["standalone_x86_loop.hepta"],req,cwd)
            a=loop.invoke(programs["standalone_arm_loop.hepta"],req,cwd)
            need(pin(x)==xid and pin(a)==aid,"retained final business images")
            frame=req+x+a
            reply=loop.invoke(programs["inspect_loop_pair.hepta"],frame,cwd)
            compare(reply,decision,"inspection")
            loop.invoke(programs["inspect_loop_pair.hepta"],frame[:-1]+b"\x01",cwd,True)
            rows.append([index,pin(frame),reply.hex()])
    need(len(rows)==248 and pin(wire(rows))==owner.gate.FRAMES,"complete request matrix")
    return dict(schema="hepta.hia.retry-native.v1",driver=pin(Path(__file__).read_bytes()),
                compiler=loop.COMPILER,source=describe(updated),core=CORE,normalized=NORMAL,
                editor_source=source.AUTHOR,editor_x86=AUTHOR_X,editor_aarch64=AUTHOR_A,
                edits=source.DELTA,stages=stages,previous_compiler_with_new_entry=describe(older_new),
                cross=describe(ax),qemu=QEMU,arm_calls=calls,tools=versions,probe_matrix=matrix,
                original_input_check=pin(wire(incoming)),original_output_check=pin(wire(outgoing)),
                proof=checked,business_pairs=len(rows),accepted_frames=pin(wire(rows)),
                changed_final_byte_rejections=len(rows),business_images_executed_here=False,
                defaults_changed=False,device_execution=False)


if __name__=="__main__":
    need(len(sys.argv)==4,"usage: trial_retry.py COMPILER BOUNDED.hepta QEMU")
    need(platform.system()=="Linux" and platform.machine()=="x86_64","Linux x86-64")
    compiler=fixed(Path(sys.argv[1]).resolve(strict=True),loop.COMPILER,2<<20)
    original=fixed(Path(sys.argv[2]).resolve(strict=True),source.BOUNDED,1<<20)
    qemu=fixed(Path(sys.argv[3]).resolve(strict=True),QEMU,128<<20)
    with TemporaryDirectory(prefix="hia-retry-test-") as tmp:
        output=run(compiler,original,qemu,Path(tmp))
    sys.stdout.buffer.write(wire(output)+b"\n")
