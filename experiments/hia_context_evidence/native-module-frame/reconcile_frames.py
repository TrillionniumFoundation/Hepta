"""Reparse captured HIAMODC1 bytes, verify source slices, and reconstruct child stdout offline."""
import argparse
import base64
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import runpy
from struct import unpack_from,pack
import sys
from types import SimpleNamespace

HERE=Path(__file__).resolve().parent
DRIVER="aba62a63a951ad81a469de0abd41d2d38f7db21e0c8c5719b2d45b0994973e28"


def require(ok,label):
    if not ok:
        raise ValueError(label)


def sha(b):
    return sha256(b).hexdigest()


def wire(value):
    return (json.dumps(value,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()


def json_report(path):
    raw=path.read_bytes()
    doc=json.loads(raw)
    # run_frame.py sorted integer status keys before JSON string encoding.
    numeric={int(k):v for k,v in doc["status_counts"].items()}
    require(wire(dict(doc,status_counts=numeric))==raw,"canonical report")
    return doc


def decode(raw,source,which):
    # Independent fixed-width decoder. Confirm the full record, including
    # empty parameter slots and the exact retained suffix of source bytes.
    magic,version,n,imports,exports,size,a,b=unpack_from("<8s7Q",raw)
    require((magic,version,imports,exports,size,a,b)==
            (b"HIAMODC1",1,int(which=="app"),1,len(source),0,0),"header")
    pos=64
    def name(count):
        nonlocal pos
        require(1<=count<=128 and pos+count<=len(raw),"identifier")
        item=raw[pos:pos+count].decode("ascii")
        pos+=count
        require(item.isidentifier(),"identifier")
        return item
    module=name(n)
    require(source.startswith(b"hia-asm.v1 hepta.hia.program.v8 "+module.encode()+b"\n"),"module name")
    imp=None
    if imports:
        na,nt,nf,arity,result,*slots=unpack_from("<21Q",raw,pos)
        require(1<=arity<=6 and result==1 and slots==[1]*arity+[0]*(16-arity),"argument slots")
        pos+=168
        imp=(name(na),name(nt),name(nf),arity)
    local,public=unpack_from("<2Q",raw,pos)
    pos+=16
    body=name(local)
    require(name(public)==body and raw[pos:]==source,"body or export")
    return module,imp,body


def verify_frames(blob,args):
    a,b=unpack_from("<2Q",blob)
    require(64<=a<=4096 and 64<=b<=4096 and 16+a+b==len(blob),"proof length")
    main,provider=blob[16:16+a],blob[16+a:]
    left,imp,entry=decode(main,args[0],"app")
    right,empty,symbol=decode(provider,args[1],"lib")
    alias,target,fn,arity=imp
    require(not empty and left!=right and target==right and fn==symbol and entry=="entry","interface")
    text=left+".entry "+alias+"="+right+"."+symbol+"("+",".join(["u64"]*arity)+")->u64\n"
    require(text.encode()==args[2],"declaration")
    return dict(app_frame_bytes=a,lib_frame_bytes=b,app_frame_sha256=sha(main),lib_frame_sha256=sha(provider))


def check(args):
    require(sha((HERE/"run_frame.py").read_bytes())==DRIVER,"driver")
    engine=SimpleNamespace(**{k:v for k,v in runpy.run_path(str(HERE/"run_frame.py")).items()
                              if not k.startswith("_")})
    data=engine.capture(HERE,engine.PINS)
    folder=args.pair_dir.resolve(strict=True)
    base=engine.capture(folder,engine.PARENT)
    cases=engine.load(folder/"cases.py")
    corpus=engine.load(HERE/"corpus.py")
    inherited=json.loads(base["controlled.json"])
    previous={r["name"]:r for r in inherited["records"] if r["core_status"]==0}
    samples=corpus.inputs(cases.capture(),data["declarations.txt"])
    vm=json_report(HERE/"vm.json")
    native=json_report(HERE/"controlled.json")
    ctrl=vm["controller"]
    require(native["controller"]==ctrl and ctrl["core_sha256"]==engine.CORE and
            ctrl["parent_core_sha256"]==inherited["controller"]["core_sha256"] and
            [ctrl[k] for k in ("controller_functions","unchanged_parent_functions","functions")]==[10,98,108],
            "controller")
    status={str(k):v for k,v in Counter(c["status"] for c in samples).items()}
    require(status=={"0":7,"3":2,"4":1,"7":1,"10":5,"11":11,"12":3,"13":2},"corpus")
    for report,controlled in ((vm,False),(native,True)):
        require(report["schema"]=="hia.typed-source-frames.v1" and report["controlled"] is controlled
                and report["checkout"]==inherited["checkout"] and report["entry"]=="frame_pair"
                and report["run_sha256"]==DRIVER and report["local"]==engine.PINS and
                report["parent"]==engine.PARENT and report["status_counts"]==status and
                all(report[k] is False for k in ("generated_target_invoked","release_qualified",
                     "whole_loop_proved","default_enabled","runtime_authority")),"scope")
    runner=inherited["native"]["runner_sha256"]
    require(vm["budgets"]==dict(heap=32<<20,steps=5000000) and
            native["budgets"]==dict(runner_sha256=runner,timeout_ms=5000,memory_bytes=256<<20,**engine.NATIVE),
            "budgets")
    art=engine.NATIVE["artifact_sha256"]
    chain=sha256()
    good=[]
    max_steps=peak=0
    for case,v,w in zip(samples,vm["records"],native["records"],strict=True):
        original=case["args"]
        left,right,spec,linked,proof=original
        code=case["status"]
        detail={}
        if not code:
            blob=bytes.fromhex(w["frames_hex"])
            detail=verify_frames(blob,original)
            base_case=previous[case["base"]]
            packet=bytes.fromhex(base_case["packet_hex"])
            image=bytes.fromhex(base_case["image_hex"])
            require(packet.startswith(b"HIALNK01") and len(image)==4096 and image.startswith(b"\x7fELF"),
                    "prior envelope")
            payload=pack("<QQ",len(packet),len(image))+packet+image
            linked=payload+linked[len(payload):]
            proof=blob+proof[len(blob):]
            require(sha(linked)==base_case["output_sha256"],"old image")
            detail.update(link_packet_bytes=len(packet),image_bytes=len(image))
            good.append((blob,original))
        expected=dict(name=case["name"],status=code,input_sha256=list(map(sha,original)),
                      input_bytes=list(map(len,original)),output_sha256=[sha(linked),sha(proof)],**detail)
        msg=dict(schema="hepta.hia.byte-observation.v1",complete=True,artifact_sha256=art,
                 core_sha256=engine.CORE,runner_sha256=runner,function="frame_pair",abi_status=0,
                 core_status=code,arguments=[base64.b64encode(x).decode() for x in (left,right,spec,linked,proof)])
        stdout=(json.dumps(msg,sort_keys=True,separators=(",",":"))+"\n").encode()
        child=dict(status="returned",execution_started=True,returncode=0,termination_confirmed=True,
                   leader_termination_confirmed=True,runner_sha256=runner,runner_source_unchanged=True,
                   core_sha256=engine.CORE,artifact_sha256=art,abi_status=0,core_status=code,
                   stdout_sha256=sha(stdout),stderr_sha256=sha(b""))
        chain.update(bytes.fromhex(sha(stdout)))
        extra={} if code else dict(frames_hex=blob.hex())
        require(wire(w)==wire(dict(**expected,child=child,**extra)),"child reconstruction")
        r=v["resources"]
        require(wire(v)==wire(dict(**expected,resources=r,steps=v["steps"])) and 0<v["steps"]<=5000000
                and not any(r[k] for k in ("live_bytes","live_owners","live_chains","live_local_loans","live_chain_nodes"))
                and r["allocations"]==r["frees"]==r["owners_created"]==r["owners_dropped"]
                and r["loans_started"]==r["loans_ended"] and 0<=r["peak_bytes"]<=32<<20,"VM ledger")
        max_steps=max(max_steps,v["steps"])
        peak=max(peak,r["peak_bytes"])
    blob,original=good[0]
    edits={"length":0,"magic":16,"reserved":16+48,"padded_type":16+64+3+48,
           "caller_source":16+unpack_from("<Q",blob)[0]-8,"provider_source":len(blob)-4}
    for label,index in edits.items():
        changed=bytearray(blob)
        changed[index]^=1
        try:
            verify_frames(bytes(changed),original)
        except ValueError:
            continue
        raise ValueError("missed change "+label)
    return dict(schema="hia.typed-source-frames.reconciled.v1",core_sha256=engine.CORE,
                statuses=status,total=len(samples),successes=len(good),checked_frames=2*len(good),
                prior_link_outputs_exact=len(good),unchanged_refusals=len(samples)-len(good),
                distinct_prior_links=len(previous),stdout_digests_rebuilt=len(samples),
                stdout_chain_sha256=chain.hexdigest(),vm_peak_bytes=peak,max_steps=max_steps,
                corruption_controls=sorted(edits),generated_target_invoked=False,report_authenticated=False,
                vm_sha256=sha((HERE/"vm.json").read_bytes()),controlled_sha256=sha((HERE/"controlled.json").read_bytes()))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--pair-dir",type=Path,default=HERE.parent/"native-link-pair")
    sys.stdout.buffer.write(wire(check(p.parse_args())))
