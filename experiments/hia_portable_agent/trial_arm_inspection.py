"""AArch64 tool execution and matched offline vectors. No device operations."""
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

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import inspect_loop_pair as gate
from inspect_loop_pair import advisor,dual,loop,base,business
from check_loop import fixed,pin,need
from choose_loop import wire
from typed_linux import QEMU,sealed
from trial_dual_loop import boundary_table,EDGE,EDGE_RESULTS
import arm_pair_reference as reference

HOSTS=(loop.COMPILER,"a4d8a66057e9660690d5251ab71c8753740bb35700898c1cac3d127a7376d3cb")
OWNER_SOURCE="f95d3d39c37d4943359ebe3884f400e91484fbb8134fe11c2c2f28ddf6b05992"
BRIDGE="4ad186019243e1f08e6f44f0aafa4659090bdd9605fb8b275125b01f5fb5d300"
OWNER="6e3100ec106b012747387f9a51a876a145701fdf43a1f81d7f0788f04b1757d7"
OUTPUTS="6c5bf25b0f560a9ce4191bd4b017a4609a0cf2e513fd23e22cbb679b4d4e061b"
BUILDS={
    "inspect_loop_pair.hepta": "ce601c4f02d74e512fa7fe92350e4b50c1ed849177342025a06e14335eba0255",
    "recommend_loop.hepta": "9f85fae476ad03b953e98aac89a4ec15943487628f35df1794dd6d8587a4bf30",
    "standalone_x86_loop.hepta": "e438834a686f7a6b76bbf342027894fc4b1a26a2142561375f9fd814de67b343",
    "standalone_arm_loop.hepta": "8fffe1ce224ae9caf02f53fa9a4ea94514aa2082cacc25656ed7d6712db1a417"
}
VECTORS={
    ("a+b",32,"chain"):"chain32",
    ("a-b+c-d+e-f",64,"stream"):"stream64",
    ("a-b+c-d+e-f",64,"chain"):"chain64",
}


def describe(body):
    return dict(bytes=len(body),sha256=pin(body))


def compare(got,want,which):
    if got!=want:
        diff=next((i for i,(a,b) in enumerate(zip(got,want)) if a!=b),min(len(got),len(want)))
        raise ValueError(f"{which} length={len(got)}/{len(want)} first difference={diff} "
                         f"sha256={pin(got)} expected={pin(want)}")


def compile_host(compiler,cwd):
    need(type(compiler) is bytes and pin(compiler) in HOSTS,"known x86 compiler")
    source=fixed(HERE.parent/"hia_a64_owner/owner.hepta",OWNER_SOURCE,1<<20)
    doc=loop.assemble_program(source)
    canonical=loop.render_assembly(doc).encode()
    need(loop.assemble_program(canonical).canonical_bytes==doc.canonical_bytes and
         pin(canonical)=="2bc9d541ddaa4cea744165825bb16fb45586c66e54e347ff8f2b317657fbd637",
         "owner verified Core and normalized source")
    bridge=loop.invoke(compiler,source,cwd)
    need(pin(bridge)==BRIDGE,"bridge identity "+pin(bridge))
    owner=loop.invoke(bridge,source,cwd)
    need(pin(owner)==OWNER,"native ARM assembler "+pin(owner))
    tools={}
    for name,(raw,expected) in reference.references().items():
        need(pin(expected)==BUILDS[name],"reference identity "+name)
        core=loop.assemble_program(raw)
        canon=loop.render_assembly(core).encode()
        need(loop.assemble_program(canon).canonical_bytes==core.canonical_bytes,"verified program "+name)
        a=loop.invoke(bridge,raw,cwd)
        compare(a,expected,"native host "+name)
        compare(loop.invoke(bridge,canon,cwd),expected,"normalized "+name)
        tools[name]=(raw,canon,a,core.sha256)
    need(set(tools)==set(BUILDS),"fixed tools")
    return source,owner,tools


def kit_files(path,files):
    # No write to existing directories, no shell or executable file modes.
    rows={k:describe(v) for k,v in sorted(files.items())}
    sums="".join(v["sha256"]+"  "+k+"\n" for k,v in rows.items()).encode("ascii")
    if path is not None:
        path.mkdir(mode=0o700)
        for k,data in [*sorted(files.items()),("SHA256SUMS",sums)]:
            need(Path(k).name==k and not k.startswith("."),"flat known vector")
            p=path/k
            with p.open("xb") as f:
                f.write(data)
            p.chmod(0o400)
            compare(p.read_bytes(),data,"round trip "+k)
    return dict(files=rows,inventory_sha256=pin(sums),exported=path is not None)


def run(compiler,qemu,cwd,out):
    source,owner,tools=compile_host(compiler,cwd)
    report=dict(schema="hepta.hia.arm-loop-inspection.v1",driver=pin(Path(__file__).read_bytes()),
                independent_encoder=pin((HERE/"arm_pair_reference.py").read_bytes()),
                x86_compiler=pin(compiler),bridge=BRIDGE,owner_source=OWNER_SOURCE,owner=OWNER,
                tools={n:dict(raw=pin(r),normalized=pin(c),core=d,**describe(e))
                       for n,(r,c,e,d) in tools.items()},device_execution=False)
    if qemu is None:
        need(out is None,"exports require complete offline replay")
        return dict(report,arm_execution=None)
    need(type(qemu) is bytes and pin(qemu)==QEMU,"QEMU identity")
    table=base.data().tobytes()
    edges=boundary_table()
    edge=edges.tobytes()
    need(pin(table)==dual.armfile.TABLE and pin(edge)==EDGE,"test vectors")
    files={"seed-a":owner,"owner.hepta":source,"primary.bin":table,"boundary.bin":edge}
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
    kit=kit_files(out,files)
    execution=dict(qemu=QEMU,trace=trace,refusals=refusals,pairs=248,
                   accepted_frames_sha256=gate.FRAMES,verified_images_sha256=dual.PAIRS,
                   ordered_output_pairs_sha256=OUTPUTS,valid_table_runs=496,
                   final_table_rows=496*32768,profiles=groups,kit=kit)
    return dict(report,arm_execution=execution)


if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("compiler",type=Path)
    ap.add_argument("--borrowed",action="store_true",help="use the older reviewed borrowed x86 seed")
    ap.add_argument("--qemu",type=Path)
    ap.add_argument("--kit",type=Path,help="export fixed vectors after the complete QEMU trial")
    par=ap.parse_args()
    need(platform.system()=="Linux" and platform.machine()=="x86_64","Linux x86-64 host")
    compiler=fixed(par.compiler.resolve(strict=True),HOSTS[int(par.borrowed)],2<<20)
    qemu=fixed(par.qemu.resolve(strict=True),QEMU,128<<20) if par.qemu else None
    with TemporaryDirectory(prefix="hia-arm-loop-test-") as tmp:
        report=run(compiler,qemu,Path(tmp),par.kit)
    sys.stdout.buffer.write(wire(report)+b"\n")
