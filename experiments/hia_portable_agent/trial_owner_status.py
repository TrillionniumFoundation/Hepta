"""Exact merged ARM startup and host bootstrap checks. No devices or remote operations."""
from __future__ import annotations

import argparse
from collections import Counter
from contextlib import ExitStack
from pathlib import Path
import platform
from struct import pack
import subprocess
import sys
from tempfile import TemporaryDirectory
from types import FunctionType

import z3 as z

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import trial_arm_inspection as prior
from trial_arm_inspection import loop,reference,compare,describe,fixed,pin,need,sealed,QEMU,wire
from trial_arm_inspection import gate,advisor,dual,business,base,VECTORS,OUTPUTS,EDGE,EDGE_RESULTS,boundary_table
import owner_status_source as author
import unit_reference as unit
sys.path[:0]=[str(HERE.parent/"hia_a64_status"),str(HERE.parent/"hia_a64_assembler")]
import status_source
import toggle_io as model

START,AFTER,END=240,444,704
PRE_HEADER="7306ccac583a2bb850cd6574b663b2b432d376f19206f7a69adccdc87b3d16c0"
NEW_HEADER="f0f81c25730cdfdfc755a9426af6a4806e98a0e40eedf8e85ecac7c83d123170"
LEGACY="32597cde2d590126ffae9eb21dd2b2dd513080c306585ef9fd6e04a4e844e1de"
BOOT="86ebf99e2b0b1254dde3caadb40df14a626b8eed6732253e83776e7e1f8a5337"
BACK="0083780bebf041372d3b37eecfe659d30720e312a6c58fc329508a3fc5f29e50"
PROBE="b8477d20acae15a3df8fef469d5c4be043a87dfdb25679b457af5978d1491af3"
PROBE_OLD="96ac00cf450b56a531b1d800cc17b575a69241d8f4a8e758574ec8fa249213fd"
PROBE_ARM="a39bea7c9df1c8d84623c031e7c5530d6ec3f4db0f371bef4e508080d6e1ce9b"
PROBE_X="d72d04fded5f947ddf1a971e2a9f9179606c73b83fa900510caf285efbd755ec"
BRIDGE="264771c495f10094e3b0b5282754ee4c3ea5312209c833a24f60766d494782b5"
CORE="db9edf06792c4bff3f2b793f85a2a9a7c42e8c28c642b67ea3df48845a2b1fea"
NORMAL="44dc23281d2bc3a3a78984e977eb14858fc85e467846eac8ddc7b5a118ed71fc"
BUILDS={
    "inspect_loop_pair.hepta": "440512d9b6defecd7cd3f56367324c6f93ca2d1402682c48162224d959ab6f06",
    "recommend_loop.hepta": "c19004915767e4bdc8f2bab27289d4a095fe94ea5662209a2c57c15e015cf4e1",
    "standalone_x86_loop.hepta": "43ea0f289365642c76637147994d1ff21b38dd3c52d7e5a220452e86d6f5d64d",
    "standalone_arm_loop.hepta": "28663a6bf3f84508dc7fad11c36870b9b1f4d0a12eea6961384de1d3ec3f7a98"
}


def expected_header():
    rows=status_source.statements()
    labels={}
    pc=START
    for op,d,_,_ in rows:
        if op=="label":
            need(d not in labels,"unique label")
            labels[d]=pc
        else:pc+=4
    need(pc==END,"known startup extent")
    raw=bytearray()
    for op,d,a,b in rows:
        if op!="label":
            word=unit.src.layout.statement(op,d,a,b,START+len(raw),labels)
            raw.extend(pack("<I",word))
    result=bytes(raw).ljust(8192-START,b"\0")
    need(pin(result)==NEW_HEADER,"checked startup reference")
    return result


def reference_image(old,header,identity):
    # Only used by the checker. Executed images must come from HIA itself.
    need(pin(old[START:8192])==PRE_HEADER and pin(header)==NEW_HEADER,"versioned startup")
    result=old[:START]+header+old[8192:]
    need(pin(result)==identity,"independent expected identity")
    return result


def status_proof(old,new):
    # Adapted from ../hia_a64_status/prove.py. The input pair here is
    # the complete physical probe under each checked owner frontend.
    def fixed(path,digest):
        need(pin(path.read_bytes())==digest,"startup decoder identity")
    need(pin(old)==PROBE_OLD and pin(new)==PROBE_ARM,"exact probes")
    fixed(Path(model.__file__),'cf63e75902126c9e56722d5bf83792c5f45beea4011fa5d83db9d6bfd55af5a5')
    fixed(Path(model.body.__file__),'6b0e2ad47c3c8d3233286d57155bc1439b527c773910e9ef072aca1fcfc299ef')
    need(new[AFTER-4:AFTER]==old[AFTER-4:AFTER]==bytes.fromhex('20013fd6'),'call x9')
    need(old[model.WRITE:model.END]==new[model.WRITE+20:END],'write-loop bytes')
    word=z.BitVec('u32_result',32)
    value=z.ZeroExt(32,word)
    regs=[value]+[z.BitVec('incoming_'+str(i),64) for i in range(1,31)]
    paths=[]
    def decode(data,extra):
        # Each invocation has its own branch bounds. The decoder is left untouched.
        ns=dict(model.explore.__globals__,WRITE=model.WRITE+extra,END=model.END+extra)
        explore=FunctionType(model.explore.__code__,ns)
        return explore(data,AFTER,regs.copy(),model.bv(1),model.bv(0))
    def contract(row):
        need(not row.calls,'unexpected syscall')
        if row.kind=='write':
            return z.And(z.UGT(value,0),z.ULE(value,model.CAP),row.regs[19]==value,
                         row.regs[20]==model.DST,row.regs[21]==8)
        need(row.kind=='exit','unexpected handoff')
        return z.Or(z.And(value==0,row.regs[0]==0),
                    z.And(value==0xffffffff,row.regs[0]==2),
                    z.And(z.UGT(value,model.CAP),value!=0xffffffff,row.regs[0]==3))
    rows=decode(new,20)
    def query(label,expr,status):
        solver=z.Solver()
        solver.set(timeout=10000)
        solver.add(expr)
        answer=solver.check()
        need(answer==status,label)
        paths.append(dict(name=label,status=str(answer)))
    for i,row in enumerate(rows):
        query('reachable '+str(i),row.guard,z.sat)
        query('bad transfer '+str(i),z.And(row.guard,z.Not(contract(row))),z.unsat)
    query('uncovered',z.Not(z.Or(*(r.guard for r in rows))),z.unsat)
    query('overlap',z.Or(*(z.And(a.guard,b.guard) for i,a in enumerate(rows) for b in rows[:i])),z.unsat)
    prior=decode(old,0)
    query('old code loses capacity',z.And(value==0xfffffffe,z.Or(*(
          z.And(r.guard,z.Not(contract(r))) for r in prior))),z.sat)
    need(len(rows)==4 and pin(new[START:END])==
         "7f3022d3fe1cf37e1447551d73436fc3472907976a5a6edb966becc011ed9eb2","proved bytes")
    return dict(queries=paths,solver=z.get_version_string(),after_call=AFTER,
                end=END,full_u32=True,return_zero_extension_assumed=True,
                syscalls_proved=False,earlier_read_loop_verified_here=False)



def invoke(command,raw,cwd):
    args,fds=command
    proc=subprocess.run(args,input=raw,pass_fds=fds,capture_output=True,
                        timeout=60,cwd=cwd,env={"PATH":"","LC_ALL":"C"})
    need(not proc.stderr and proc.returncode in (0,2,3),f"unexpected response {proc.returncode}")
    return proc.returncode,proc.stdout


def statuses(cwd,x86,old,new,qemu):
    tests=[]
    cap=1<<20
    vals=[0,1,7,8,18,65544,cap-1,cap,cap+1,cap+2,(1<<31)-1,1<<31,
          0xfffffffd,0xfffffffe,0xffffffff,1<<32,(1<<64)-1]
    with ExitStack() as stack:
        def command(image,identity,arm):
            need(type(image) is bytes and pin(image)==identity,"only the pinned probe")
            fd,path=stack.enter_context(sealed(image))
            if arm:return ([qemu[1],path],(qemu[0],fd))
            return ([path],(fd,))
        cmds=[command(x86,PROBE_X,False),command(old,PROBE_OLD,True),command(new,PROBE_ARM,True)]
        for v in vals:
            data=pack("<Q",v)
            status=0 if v<=cap else 3 if v<0xffffffff else 2
            expected=b"Z"*v if not status else b""
            outputs=[invoke(c,data,cwd) for c in cmds]
            for _,raw in outputs:
                compare(raw,expected,"probe data")
            codes=[code for code,_ in outputs]
            need(codes==[status,2 if status==3 else status,status],"probe codes "+str((v,codes)))
            tests.append([v,codes,len(expected),pin(expected)])
        for size in (0,1,7,9,16):
            need(all(invoke(cmd,bytes(size),cwd)==(2,b"") for cmd in cmds),"wrong request extent")
    return dict(input="LE u64 with u32 guard",targets=["x86","old ARM","new ARM"],
                cases=tests,malformed_lengths=[0,1,7,9,16],
                capacity_repairs=sum(row[1]==[3,2,3] for row in tests))


def checked_inputs():
    source=fixed(HERE/"owner_status.hepta",author.SOURCE,1<<20)
    compare(source,author.assembly(),"composition")
    doc=loop.assemble_program(source)
    normal=loop.render_assembly(doc).encode()
    need(doc.sha256==CORE and pin(normal)==NORMAL and
         doc.canonical_bytes==loop.assemble_program(normal).canonical_bytes,"source and normalized Core")
    probe=fixed(HERE/"owner_status_probe.hepta",PROBE,4096)
    check=loop.assemble_program(probe)
    need(check.sha256=='04093888151ffbb00abd814d83d7412ddf0ea6ad4ba15065b27e98de2491ca92' and
         pin(loop.render_assembly(check).encode())=='3db2dd395047ed2113fc63d657481d55cdcfd1414303fbea757d735745c176e2',
         'probe Core and canonical form')
    return source,normal,probe


def build(compiler,qemu,cwd):
    need(type(compiler) is bytes and pin(compiler)==loop.COMPILER,"fixed x86 host")
    need(type(qemu) is bytes and pin(qemu)==QEMU,"fixed emulator")
    source,normal,probe=checked_inputs()
    header=expected_header()
    oldsrc,oldseed,oldtools=prior.compile_host(compiler,cwd)
    older=loop.invoke(compiler,oldsrc,cwd)
    need(pin(older)==prior.BRIDGE,"earlier cross assembler")
    bridge=loop.invoke(compiler,source,cwd)
    need(pin(bridge)==BRIDGE and loop.invoke(compiler,normal,cwd)==bridge,"new cross assembler")
    # The independent unit encoder supplies ordinary programs. The separate
    # oracle names just the two emitter programs needing owner support.
    g0=loop.invoke(older,source,cwd)
    need(pin(g0)==LEGACY,"first generation")
    # owner_status is already entirely numbered. The direct reader preserves
    # its explicit slot IDs. Named-source renumbering would change the layout.
    compare(oldseed,unit.src.oracle(oldsrc),"original numbered reference")
    compare(g0,unit.src.oracle(source),"independent first generation")
    expected=reference_image(g0,header,BOOT)
    seed=loop.invoke(bridge,source,cwd)
    compare(seed,expected,"new ARM seed")
    compare(loop.invoke(bridge,normal,cwd),seed,"normalized bootstrap")
    previous=reference_image(oldseed,header,BACK)
    compare(loop.invoke(bridge,oldsrc,cwd),previous,"prior source under current runtime")
    arm_old=loop.invoke(older,probe,cwd)
    need(pin(arm_old)==PROBE_OLD,"legacy probe")
    compare(arm_old,unit.executable_oracle(probe),"independent legacy probe")
    arm_new=loop.invoke(bridge,probe,cwd)
    compare(arm_new,reference_image(arm_old,header,PROBE_ARM),"current probe")
    x86=loop.invoke(compiler,probe,cwd)
    need(pin(x86)==PROBE_X,"x86 probe")
    proof=status_proof(arm_old,arm_new)
    tools={}
    for name,(raw,canonical,before,identity) in oldtools.items():
        after=loop.invoke(bridge,raw,cwd)
        compare(after,reference_image(before,header,BUILDS[name]),"ARM program "+name)
        compare(loop.invoke(bridge,canonical,cwd),after,"normalized "+name)
        tools[name]=(raw,canonical,after,identity)
    need(len(tools)==4,"all companion programs")
    with ExitStack() as stack:
        q=stack.enter_context(sealed(qemu))
        def qrun(binary,identity,stdin,expected):
            need(pin(binary)==identity,"pinned ARM bootstrap")
            with sealed(binary) as (fd,path):
                rc,raw=invoke(([q[1],path],(q[0],fd)),stdin,cwd)
            need(rc==0,"ARM compilation status "+str(rc))
            compare(raw,expected,"ARM result "+pin(stdin))
            return raw
        stage=qrun(oldseed,prior.OWNER,source,g0)
        trace=[describe(stage)]
        for i in range(3):
            stage=qrun(stage,LEGACY if i==0 else BOOT,source,seed)
            trace.append(describe(stage))
        qrun(stage,BOOT,normal,seed)
        qrun(stage,BOOT,oldsrc,previous)
        qrun(previous,BACK,source,g0)
        qrun(oldseed,prior.OWNER,probe,arm_old)
        qrun(stage,BOOT,probe,arm_new)
        matrix=statuses(cwd,x86,arm_old,arm_new,q)
    report=dict(schema="hepta.hia.owner-status.v1",driver=pin(Path(__file__).read_bytes()),
                composer=pin((HERE/"owner_status_source.py").read_bytes()),compiler=pin(compiler),
                source=author.SOURCE,canonical=NORMAL,core=CORE,qemu=QEMU,
                earlier_bridge=prior.BRIDGE,current_bridge=describe(bridge),
                stages=trace,old_source_new_header=BACK,old_source_old_header=prior.OWNER,
                unchanged_after_8192=pin(seed[8192:]),header_sha256=NEW_HEADER,old_header=PRE_HEADER,
                probes={"source":PROBE,"x86":PROBE_X,"prior":PROBE_OLD,"merged":PROBE_ARM},
                proof=proof,capacity=matrix,
                tools={n:dict(raw=pin(r),normalized=pin(c),core=d,**describe(e))
                       for n,(r,c,e,d) in tools.items()},device_execution=False)
    return source,seed,tools,report,probe,arm_new


def run(compiler,qemu,cwd,out,smoke):
    source,owner,tools,report,probe,arm_new=build(compiler,qemu,cwd)
    if smoke:
        need(out is None,"full replay required for vectors")
        return report
    # Identical workload to trial_arm_inspection.py, with the corrected
    # owner source/seed, four current runtime headers and a separate kit.
    table=base.data().tobytes()
    edges=boundary_table()
    edge=edges.tobytes()
    need(pin(table)==dual.armfile.TABLE and pin(edge)==EDGE,"test vectors")
    files={"seed-a":owner,"owner_status.hepta":source,"primary.bin":table,"boundary.bin":edge}
    files.update({"owner_status_probe.hepta":probe,"owner_status_probe.arm":arm_new})
    modes=set()
    decisions=[]
    frozen=[]
    matches=[]
    groups=[]
    trace=Counter()
    refusals=Counter()
    inventory=dual.ledger()
    with ExitStack() as stack:
        qfd,exe=stack.enter_context(sealed(qemu))
        def command(pair,raw,label,status=0):
            fd,path=pair
            p=subprocess.run([exe,path],input=raw,pass_fds=(qfd,fd),capture_output=True,
                             cwd=cwd,env={"PATH":"","LC_ALL":"C"},timeout=60)
            need(p.returncode==status and not p.stderr and bool(p.stdout)==(status==0),
                 f"{label} status={p.returncode} stdout={len(p.stdout)} stderr={p.stderr[:120]!r}")
            trace[label]+=1
            return p.stdout
        seed=stack.enter_context(sealed(owner))
        result=command(seed,source,"owner-self")
        compare(result,owner,"ARM self-assembly")
        compiled={}
        for name,(raw,canon,expected,_) in tools.items():
            program=command(seed,raw,"owner-source")
            compare(program,expected,"ARM source "+name)
            compare(command(seed,canon,"owner-canonical"),expected,"ARM canonical "+name)
            files[name]=raw
            files[name.removesuffix(".hepta")+".arm"]=program
            compiled[name]=stack.enter_context(sealed(program))
        selector=compiled["recommend_loop.hepta"]
        inspector=compiled["inspect_loop_pair.hepta"]
        xgen=compiled["standalone_x86_loop.hepta"]
        agen=compiled["standalone_arm_loop.hepta"]
        def reject(tool,raw,label):
            command(tool,raw,"rejection",2)
            refusals[label]+=1
        for _,w,p in base.TRIPLES:
            business_source,core=business(p,w)
            special=base.expected(p,w,edges)
            for m,mode in enumerate(base.MODES):
                k=len(frozen)
                index,xid,aid,primary=inventory[k]
                query=advisor.query(core,w,p,mode)
                decision=command(selector,query,"recommend")
                advisor.verify(core,w,p,mode,decision)
                x=command(xgen,query,"x86-emission")
                a=command(agen,query,"arm-emission")
                need(pin(x)==xid and pin(a)==aid,"independent locked output bytes")
                frame=query+x+a
                reply=command(inspector,frame,"inspect")
                compare(reply,decision,"on-host independent approval")
                frozen.append([index,pin(frame),reply.hex()])
                decisions.append([index,str(special[m])])
                wrong=frame[:4]+bytes([frame[4]^6])+frame[5:]
                reject(inspector,wrong,"changed request")
                key=w,m,query[3]
                if key not in modes:
                    reject(xgen,decision,"prefilled x86")
                    reject(agen,decision,"prefilled ARM")
                    reject(inspector,query+a+x,"swapped images")
                    reject(inspector,frame[:-1]+b"\x01","nonzero last byte")
                    reject(inspector,frame[:-1],"truncated")
                    modes.add(key)
                # The x86 output is only compared as data. Only a pinned
                # and admitted AArch64 program executes under QEMU.
                need(a[:4]==b"\x7fELF" and a[16:20]==b"\x02\0\xb7\0" and
                     len(a)==65544 and pin(a)==aid,"reviewed executable")
                with sealed(a) as leaf:
                    ordinary=command(leaf,table,"primary")
                    boundary=command(leaf,edge,"boundary")
                    compare(ordinary,pack("<Q",int(primary)),"primary answer")
                    compare(boundary,pack("<Q",special[m]),"boundary answer")
                    if (p,w,mode) in VECTORS:
                        reject(leaf,b"","missing input")
                matches.append([index,ordinary.hex(),boundary.hex()])
                profile=VECTORS.get((p,w,mode))
                if profile:
                    groups.append(dict(label=profile,index=index,core=core.sha256,
                                       plan=p,width=w,mode=mode,packet=decision.hex()))
                    for suffix,body in (("hepta",business_source),("query",query),("answer",reply),
                                        ("primary",ordinary),("boundary",boundary),("x86",x),("arm",a)):
                        files[profile+"."+suffix]=body
    need(len(modes)==20 and len(matches)==248 and len(groups)==len(VECTORS) and
         pin(wire(frozen))==gate.FRAMES and pin(wire(decisions))==EDGE_RESULTS and
         pin(wire(matches))==OUTPUTS,"complete approved matrix")
    files["contexts.json"]=wire(groups)+b"\n"
    kit=prior.kit_files(out,files)
    need(kit["inventory_sha256"]=="d3a5bd7db6261329aa2885a4145e17e9d6d7ac981c700b8d914d6b6374a15303","new fixed vectors")
    execution=dict(qemu=QEMU,trace=trace,refusals=refusals,pairs=248,
                   accepted_frames_sha256=gate.FRAMES,verified_images_sha256=dual.PAIRS,
                   ordered_output_pairs_sha256=OUTPUTS,valid_table_runs=496,
                   final_table_rows=496*32768,profiles=groups,kit=kit)
    return dict(report,arm_execution=execution)



if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("compiler",type=Path)
    ap.add_argument("--qemu",type=Path,required=True)
    ap.add_argument("--kit",type=Path,help="export only after the complete QEMU trial")
    ap.add_argument("--smoke",action="store_true",help="bootstrap and capacity checks only")
    par=ap.parse_args()
    need(platform.system()=="Linux" and platform.machine()=="x86_64","Linux x86-64 host")
    compiler=fixed(par.compiler.resolve(strict=True),loop.COMPILER,2<<20)
    qemu=fixed(par.qemu.resolve(strict=True),QEMU,128<<20)
    with TemporaryDirectory(prefix="hia-owner-status-") as tmp:
        report=run(compiler,qemu,Path(tmp),par.kit,par.smoke)
    sys.stdout.buffer.write(wire(report)+b"\n")
