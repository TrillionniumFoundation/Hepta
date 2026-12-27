"""Two raw v2 files in, HIAMODC1 pair, HIALNK01 and ET_EXEC bytes out. No target execution."""
import argparse
from collections import Counter
import json
from hashlib import sha256
from pathlib import Path
import re
import runpy
import sys
from types import SimpleNamespace

ROOT=Path(__file__).resolve().parent
PINS="fad6f5cb93d2589b8624bc5542dbbef03b49c9ccdbb203db7df99f23e3de5536"
FRAME_DRIVER="aba62a63a951ad81a469de0abd41d2d38f7db21e0c8c5719b2d45b0994973e28"
FRONT_SOURCE="ef9a3980d0025299bddd42739472308ac8fea8a5c4cc0a233432a376d0bb09ad"
FRONT_CORE="6abbb4513835223c07e20991d9a00ef2cc311591ea02eaf6b930ced9d2969c15"
COMPOSED="f15bf8fcac671cfabeb4a412b2c1a6acee52a3c508753691a60ec6cd4be42334"
CORE="31dd5fb1d77362b1f114d8222af76004d540b6b14d4d51db54c5352afd806fed"
NATIVE={
    "implementation_sha256":"b657c65daaf6932af8847853e0952514b5ea973421d827917ef54504b2f52e98",
    "machine_text_sha256":"5c4e77fc9263172bb5603f2fa38de8a49206cbf7af80c7e0555fde72c6712e3d",
    "object_sha256":"0523db47c7a69ed39d33a71354dd4945726c8b4b87daf2096d0c6294f951d214",
    "artifact_sha256":"1a9ad54c9cc3b24364f3d10beab649205327b0054e1de8a286aecd7e58031237"}
ENTRY="source_pair"


def sha(data):
    return sha256(data).hexdigest()


def need(ok,why):
    if not ok:
        raise ValueError(why)


def bind(args):
    pair=args.pair_dir.resolve(strict=True)
    frame=args.frame_dir.resolve(strict=True)
    path=frame/"run_frame.py"
    raw=path.read_bytes()
    need(path==path.resolve(strict=True) and sha(raw)==FRAME_DRIVER,"pinned frame driver")
    ns={"__file__":str(path),"__name__":"_frame"}
    exec(compile(raw,"<frame>","exec"),ns)
    lib=SimpleNamespace(**{k:v for k,v in ns.items() if not k.startswith("_")})
    fp=lib.capture(frame,lib.PINS)
    pp=lib.capture(pair,lib.PARENT)
    pin_bytes=lib.capture(ROOT,{"inputs.json":PINS})["inputs.json"]
    local=lib.capture(ROOT,json.loads(pin_bytes))
    samples=lib.load(ROOT/"samples.py")
    parent=lib.load(pair/"run.py")
    corpus=lib.load(frame/"corpus.py")
    import cases
    return lib,fp,pp,local,samples,parent,corpus,cases


def assemble(h,pack):
    from hepta.hia_agent_assembly import assemble_program
    from hepta.hia_program import verify_program
    lib,fp,pp,local,_,parent,_,_=pack
    old,_=lib.composed(h,parent,pp["pair.hepta"],fp["frame.hepta"])
    original=parent.read(h/"examples/hia_bootstrap/assembly_v2_frontend.hepta",FRONT_SOURCE)
    check=assemble_program(original)
    need(check.sha256==FRONT_CORE,"original v2 identity")
    items=[(original,b"v2_"),(fp["frame.hepta"],b""),(pp["pair.hepta"],b"")]
    items.extend((src,prefix.encode()) for _,_,src,prefix in parent.parts(h))
    src=local["source.hepta"]
    for raw,prefix in items:
        src+=b"\n"+re.sub(rb"\bf[0-9]+\b",lambda m:prefix+m[0],raw.split(b"\n",1)[1])
    need(sha(src)==COMPOSED,"composed source")
    program=verify_program(assemble_program(src))
    front=check.as_dict()["functions"]
    for f in front:
        f["name"]="v2_"+f["name"]
        for block in f["blocks"]:
            for op in block["ops"]:
                if op["op"]=="call":
                    op["attrs"]["function"]="v2_"+op["attrs"]["function"]
    functions=program.as_dict()["functions"]
    need(program.sha256==CORE and len(functions)==134 and len(front)==21 and
         functions[5:26]==front and functions[26:]==old.as_dict()["functions"],"parent definitions")
    return program


def execute(prog,row,controlled,parent):
    args=row["args"]
    name=row["name"]
    if not controlled:
        from hepta.hia_agent_buffers import reference_observation
        inv=dict(function=ENTRY,arguments=[dict(bytes_hex=v.hex()) for v in args])
        r=reference_observation(prog,inv,((ENTRY,16384),),steps=parent.STEPS,heap=parent.HEAP)
        need(r["status"]=="returned" and r["values"]==[row["status"]],
             name+" VM "+str(r.get("values")))
        ledger=r["ledger"]
        res=ledger["resources"]
        need(ledger["program_sha256"]==CORE and not any(res[k] for k in
             ("live_bytes","live_owners","live_chains","live_chain_nodes","live_local_loans"))
             and res["allocations"]==res["frees"]==res["owners_dropped"]==res["owners_created"]
             and res["loans_started"]==res["loans_ended"],"VM ownership")
        bufs=r["buffers"]
        need([x["sha256"] for x in bufs[:2]]==list(map(sha,args[:2])) and
             [x["byte_length"] for x in bufs]==list(map(len,args)),"VM buffers")
        return [b["sha256"] for b in bufs[2:]],None,dict(steps=ledger["steps"],resources=res)
    from hepta.hia_native_byte_runner import invoke_byte_program
    r=invoke_byte_program(prog,ENTRY,args,maximum_bytes=16384,timeout_ms=5000,memory_bytes=256<<20)
    need(r["status"]=="returned" and r["core_status"]==row["status"],name+" native "+str(r.get("core_status")))
    build=r["build_receipt"]
    need(r["execution_started"] and r["leader_termination_confirmed"] and r["termination_confirmed"]
         and r["returncode"]==0 and r["runner_source_unchanged"] and r["runner_sha256"]==parent.RUNNER
         and r["core_sha256"]==CORE and r["artifact_sha256"]==NATIVE["artifact_sha256"]
         and all(build[k]==val for k,val in NATIVE.items())
         and build["foreign_buffer_exports"]==[[ENTRY,16384]] and r["abi_status"]==0
         and r["arguments"][:2]==args[:2] and r["stderr_sha256"]==sha(b""),"child identity or bounds")
    out=r["arguments"][2:]
    return list(map(sha,out)),out,dict(child={k:r[k] for k in ("status","execution_started","returncode",
        "termination_confirmed","leader_termination_confirmed","runner_sha256","runner_source_unchanged",
        "core_sha256","artifact_sha256","abi_status","core_status","stdout_sha256","stderr_sha256")})


def run(args):
    need(sys.flags.isolated and sys.dont_write_bytecode and __debug__,"use -I -B")
    path=ROOT/"run_source.py"
    driver=sha(path.read_bytes())
    pack=bind(args)
    lib,fp,pp,local,samples,parent,corpus,cases=pack
    h=parent.setup(args)
    from hepta.hia_scalar_modules import module_packet
    from hepta.hia_native_byte_runner import _runner_identity
    need(_runner_identity()==parent.RUNNER,"runner")
    checked=assemble(h,pack)
    legacy=cases.capture()
    baseline={r["name"]:r for r in json.loads(pp["controlled.json"])["records"] if r["core_status"]==0}
    corpus_rows=samples.samples(local)
    need(len(corpus_rows)==len({v["name"] for v in corpus_rows})==25,"inventory")
    records=[]
    for row in corpus_rows:
        hashes,outputs,extra=execute(checked,row,args.controlled,parent)
        expected=row["args"][2:]
        if not row["status"]:
            # Only the post-return oracle sees unframed v1 texts or declaration bytes.
            raw=samples.unframed_reference(row,legacy,fp["declarations.txt"])
            ref=dict(row,args=raw)
            expected,detail=corpus.expected(ref,baseline,module_packet,cases.wire)
            need(hashes[0]==baseline[row["base"]]["output_sha256"],"inherited link result")
            extra.update(detail,expanded_sha256=list(map(sha,raw[:2])),decl_sha256=sha(raw[2]))
            if outputs is not None:
                n=16+detail["app_frame_bytes"]+detail["lib_frame_bytes"]
                extra.update(frames_hex=outputs[1][:n].hex())
        need(hashes==list(map(sha,expected)) and (outputs is None or outputs==expected),"outputs "+row["name"])
        records.append(dict(name=row["name"],status=row["status"],input_bytes=list(map(len,row["args"])),
                            input_sha256=list(map(sha,row["args"])),output_sha256=hashes,**extra))
        if args.verbose:
            print(row["name"],row["status"],file=sys.stderr,flush=True)
    need(sha(path.read_bytes())==driver and _runner_identity()==parent.RUNNER and cases.capture()==legacy
         and lib.capture(args.frame_dir.resolve(),lib.PINS)==fp and lib.capture(args.pair_dir.resolve(),lib.PARENT)==pp
         and sha((args.frame_dir/"run_frame.py").read_bytes())==FRAME_DRIVER,"source stability")
    need(lib.capture(ROOT,json.loads(lib.capture(ROOT,{"inputs.json":PINS})["inputs.json"]))==local,"local inputs")
    parent.checkout(h)
    return dict(schema="hia.two-source-controller.v1",entry=ENTRY,driver_sha256=driver,inputs_sha256=PINS,
            checkout=parent.CHECKOUT,core_sha256=CORE,composed_source_sha256=COMPOSED,frame_core_sha256=lib.CORE,
            frontend_source_sha256=FRONT_SOURCE,frontend_core_sha256=FRONT_CORE,
            functions=dict(total=134,unchanged_frame=108,renamed_frontend=21,controller=5),
            controlled=args.controlled,records=records,status_counts=dict(Counter(r["status"] for r in records)),
            budgets=(dict(timeout_ms=5000,memory_bytes=256<<20,runner_sha256=parent.RUNNER,**NATIVE)
                     if args.controlled else dict(heap=parent.HEAP,steps=parent.STEPS)),
            generated_target_invoked=False,whole_loop_proved=False,release_qualified=False,runtime_authority=False,
            default_enabled=False)


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--checkout",type=Path,required=True)
    cli.add_argument("--pair-dir",type=Path,default=ROOT.parent/"native-link-pair")
    cli.add_argument("--frame-dir",type=Path,default=ROOT.parent/"native-module-frame")
    cli.add_argument("--controlled",action="store_true")
    cli.add_argument("--verbose",action="store_true")
    sys.stdout.buffer.write((json.dumps(run(cli.parse_args()),sort_keys=True,indent=2)+"\n").encode())
