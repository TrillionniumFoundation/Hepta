import argparse
import json
from pathlib import Path
import sys
from statistics import median
import tempfile
sys.path.insert(0,str(Path(__file__).resolve().parent))
from model import *
import peers
from common import tree


def cohort(hepta,runtime):
    from corpus import extract
    stream=[]
    for row in map(json.loads,(HOLD/"inputs.jsonl").read_bytes().splitlines()):
        if row["decision"]!="timed" or row["group"]!="original":
            continue
        root=hepta if row["repo"]=="Hepta" else runtime
        raw=run.command("git","show",row["revision"]+":"+row["path"],cwd=root)
        contents=list(extract(row["path"],raw))[row["literal"]]
        require(run.digest(contents)==row["sha256"],"training input drift")
        stream.append((row,contents))
    stream.sort(key=lambda p:(p[0]["origin"]!="file",-p[0]["lines"],p[0]["repo"],p[0]["path"],p[0]["literal"]))
    cases=[(raw,row["tokens"]) for row,raw in stream]
    prior=json.loads((HOLD/"population.json").read_bytes())
    require(run.digest(run.pack(cases))==prior["groups"]["original"]["input_sha256"],"training cohort drift")
    return cases


def compile_peers(tmp,rustc,include_old=False):
    oldbuild=json.loads((HOLD.parent/"hia_read_leaf_tuned/matched/measurements.json").read_bytes())["identity"]["build"]
    actions={}
    src=peers.transfer()
    src.update(peers.running())
    if include_old:
        src.update(ports.sources())
    for name,body in src.items():
        rust=name.endswith("_rs")
        path=name+(".rs" if rust else ".cpp")
        (tmp/path).write_text(body)
        argv=oldbuild["commands"][int(not rust)][:-3]+[path,"-o",name+".o"]
        run.command(rustc if rust else argv[0],*argv[1:],cwd=tmp)
        require(not run.command("nm","-u",name+".o",cwd=tmp).strip(),"unexpected helper")
        digest=run.digest((tmp/(name+".o")).read_bytes())
        if name.startswith("port_"):
            require(digest==oldbuild["binary_sha256"][name+".o"],"compiler output drift")
        actions[name]={"command":argv,"source_sha256":run.digest(body.encode()),"object_sha256":digest}
    return actions


def image(tmp,name,obj):
    (tmp/"test.o").write_bytes(obj.object_bytes)
    run.command("objcopy","--redefine-sym","context_tokens="+name+"_tokens","test.o",name+".o",cwd=tmp)
    run.command("objcopy","-O","binary","--only-section=.text",name+".o","text.bin",cwd=tmp)
    require((tmp/"text.bin").read_bytes()==obj.text_bytes,"renaming changed instructions")
    return {"raw":obj.sha256,"object_sha256":run.digest((tmp/(name+".o")).read_bytes()),
            "core":obj.core_sha256,"plan":obj.machine_plan_sha256,"text":run.digest(obj.text_bytes),
            "bytes":len(obj.text_bytes),"frame":obj.function_frames[0][1],"implementation":obj.implementation_sha256}


def test(tmp,hepta,runtime,cpu,rustc,configs):
    snap,_=tree(tmp,core_only=True)
    import overlap
    cases=cohort(hepta,runtime)
    refs=compile_peers(tmp,rustc,True)
    refs["tuned"]=image(tmp,"tuned",match.bench.selected())
    for mode in configs:
        p,conf=plan(mode!="suffix")
        refs[mode]=image(tmp,mode,overlap.emit(p,plan=conf,mode=mode))
    names=["tuned",*configs,"suffix_rs","suffix_cpp","port_rs","port_cpp","carry_rs","carry_cpp"]
    proto=(HOLD/"host.c").read_text()
    import re
    decl=", ".join(n+"_tokens" for n in names)
    proto=re.sub(r"extern counter .*?;",f"extern counter {decl};",proto)
    proto=re.sub(r"functions\[\] = .*?;",f"functions[] = {{{decl}}};",proto,flags=re.S)
    proto=proto.replace("number(argv[2], 5)",f"number(argv[2], {len(names)-1})")
    (tmp/"pilot.c").write_text(proto)
    argv=["gcc","-std=c11","-O3","-march=x86-64","-mtune=generic","-no-pie","-Wl,-z,noexecstack",
          "pilot.c",*(k+".o" for k in names),"-o","pilot"]
    run.command(*argv,cwd=tmp)
    report={"objects":refs,"cpu":cpu,"build":argv,"buckets":{}}
    for lo,hi in ((64,255),(256,511),(512,1023),(64,1023)):
        inputs=[s for s in cases if lo<=len(s[0])<=hi]
        stream=run.pack(inputs)
        size=sum(len(s[0]) for s in inputs)
        reps=min(65536,(4<<20)//size+1)
        raw=[]
        for r in range(2*len(names)):
            pair={}
            for j in range(len(names)):
                idx=(r//2+(-1)**r*j)%len(names)
                vals=run.command("./pilot",str(cpu),str(idx),str(reps),cwd=tmp,data=stream)
                pid,actual,got,n,k,got_size,total,first,wall,thread=map(int,vals.split())
                require([actual,got,n,k,got_size,total]==[cpu,idx,len(inputs),reps,size,sum(t for _,t in inputs)],"mismatch")
                pair[names[idx]]=thread
            raw.append(pair)
        ratios={n:median(x[n]/x["tuned"] for x in raw) for n in names}
        report["buckets"][str(hi) if lo!=64 or hi!=1023 else "all"]={"lo":lo,"hi":hi,"n":len(inputs),"bytes":size,
                 "sha256":run.digest(stream),"reps":reps,"raw_thread_ns":raw,"ratios":ratios}
        print(lo,hi,len(inputs),{n:round(x,4) for n,x in ratios.items()},flush=True)
    return report


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--hepta",type=Path,default=HERE.parents[1])
    p.add_argument("--runtime",type=Path,required=True)
    p.add_argument("--cpu",type=int,default=8)
    p.add_argument("--rustc",default="rustc")
    p.add_argument("--output",type=Path)
    p.add_argument("--variants",nargs="+",default=["entry_sum","entry_sumu","entry_strip","entry_stripu"])
    args=p.parse_args()
    with tempfile.TemporaryDirectory(dir=HERE) as td:
        report=test(Path(td),args.hepta,args.runtime,args.cpu,args.rustc,args.variants)
    if args.output:
        with args.output.open("xb") as out:
            out.write(run.json_bytes(report))
