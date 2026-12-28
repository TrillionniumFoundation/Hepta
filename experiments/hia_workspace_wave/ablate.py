"""Measure the original and four grouped HIA writers on the same 64 physical requests."""
import argparse
from collections import defaultdict
import json
import os
from pathlib import Path
import random
import resource
import runpy
from statistics import median
import subprocess
import sys
import time
from types import FunctionType

HERE=Path(__file__).resolve().parent
A=runpy.run_path(str(HERE/"analyze.py"))
M,need,pin,digest=(A[k] for k in ("M","need","pin","digest"))
D,W,F=(M[k] for k in ("D","W","F"))
G=D["G"]
KEYS=("plain","copy","zeros","both")
ROUTES=("single",)+KEYS


def variant(root,label):
    # The first two edits enable grouping. Only the two independent
    # transformations of move and index may be omitted.
    seen=[]
    def select(program,old,new):
        changed=G["once"](program,old,new)
        if "transfer(o,s,out,offset,size)" in new:
            seen.append("copy")
            return changed if label in ("both","copy") else program
        if "j+8<=n and load_word(" in new:
            seen.append("zeros")
            return changed if label in ("both","zeros") else program
        return changed
    fn=G["hia"]
    raw=FunctionType(fn.__code__,dict(fn.__globals__,once=select))(root)
    need(seen==["copy","zeros"] and (label!="both" or digest(raw)==D["HIA"]),"selected changes")
    return raw


def order():
    rng=random.Random(91731)
    for cycle in range(20):
        ranks=list(range(64))
        rng.shuffle(ranks)
        for rank in ranks:
            positions=(0,1,4,2,3)
            if (cycle//5)%2:
                positions=positions[::-1]
            for slot,pos in enumerate(positions):
                yield cycle,rank,slot,ROUTES[(cycle+rank+pos)%5]


def check(data,base):
    build=json.loads(pin(base/"build.json",data["build"]))
    inventory,_=M["validate"](build)
    pairs=json.loads(pin(base/"pairs.json",data["pairs"]))
    A["validate"](pairs,inventory)
    need(pairs["build"]==data["build"] and pairs["cpu"]==data["cpu"] and
         pairs["blocks"][1]["cpus"]==data["cpus"] and data["checks"]==M["CHECKS"],"same base")
    need(data["schema"]=="hia.workspace.grouped-ablation.v2" and data["start"]<data["finish"] and
         data["observer"]==digest(Path(__file__).read_bytes()),"observer")
    for name,original in (("sources",D["HIA"]),("images",D["OPT"])):
        values=data[name]
        need(set(values)==set(KEYS) and len(set(values.values()))==4 and values["both"]==original and
             all(len(bytes.fromhex(v))==32 for v in values.values()),"variant set")
    totals=defaultdict(lambda:[0,0])
    for expected,actual in zip(order(),data["samples"],strict=True):
        cycle,rank,slot,key=expected
        wall,user,system=actual[4:]
        need(actual[:4]==list(expected) and all(type(v) is int and v>=0 for v in actual[4:]) and wall>0,"sample")
        totals[key,cycle][0]+=wall
        totals[key,cycle][1]+=user+system
    summary={}
    for key in ROUTES:
        runs=[totals[key,i] for i in range(20)]
        ratios=[[curr[j]/totals["plain",i][j] for i,curr in enumerate(runs)] for j in (0,1)]
        summary[key]=dict(wall_ms=round(median(row[0] for row in runs)/1e6,3),
                          cpu_ms=round(median(row[1] for row in runs)/1e3,3),
                          wall_ratio=round(median(ratios[0]),6),cpu_ratio=round(median(ratios[1]),6),
                          wins=sum(v<1 for v in ratios[0]))
    summary["plain"]["vs_single"]=round(median(totals["plain",i][0]/totals["single",i][0]
                                                   for i in range(20)),6)
    return summary


def run(base,root,driver,tools,out):
    need(sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize,"isolation")
    need(not any(out.is_relative_to(p) for p in (root,tools,base,HERE.parent)),"fresh output")
    os.umask(0o077)
    out.mkdir(mode=0o700)
    pairs=(base/"pairs.json").read_bytes()
    original=json.loads(pairs)
    build=json.loads(pin(base/"build.json",original["build"]))
    inventory,flow=M["validate"](build)
    A["validate"](original,inventory)
    comp,m,f=M["B"]["modules"](root,flow)
    cpus=original["blocks"][1]["cpus"]
    cpu=next(v.split(":",1)[1].strip() for v in Path("/proc/cpuinfo").read_text().splitlines()
             if v.startswith("model name"))
    need(cpu==original["cpu"] and M["M"]["topology"](set(cpus))==("sysfs",original["siblings"]),"same processor")
    pin(driver,flow["driver"])
    images=build["images"]
    need(all(m["binary_info"](tools/k)==v for k,v in images.items()),"writer set")
    samples,observed=F["reference"](root,tools,f,m,comp,images)
    need(observed==inventory,"reference")
    frames=[(i,msg,answer) for i,item in enumerate(samples)
            for stage,msg,answer in W["combine"](item)[3] if stage==3]
    logical=[]
    for item in samples:
        work=[(tools/"writer_opt",msg,reply) for stage,msg,reply in item[3] if stage==3]
        count=len(work)//4
        need(count>0 and count*4==len(work),"logical groups")
        logical.extend(work[j::count] for j in range(count))
    need(len(logical)==len(frames)==64,"corresponding records")
    calls={"single":logical}
    for key in KEYS:
        calls[key]=[[(out/key,msg,reply)] for _,msg,reply in frames]
    need(original["groups"]==[[i,len(msg),len(reply),digest(msg),digest(reply)] for i,msg,reply in frames],
         "group inventory")
    data=dict(schema="hia.workspace.grouped-ablation.v2",build=original["build"],pairs=digest(pairs),cpu=cpu,
              observer=digest(Path(__file__).read_bytes()),cpus=cpus,sources={},images={},checks={},samples=[])
    for key in KEYS:
        source=variant(root,key)
        result=subprocess.run([driver],input=source,capture_output=True,timeout=45,check=True,cwd=out,env=m["ENV"])
        need(not result.stderr,"compiler")
        (out/key).write_bytes(result.stdout)
        (out/key).chmod(0o500)
        image=m["binary_info"](out/key)
        need(image["static_exec"],"static executable")
        data["sources"][key]=digest(source)
        data["images"][key]=image["sha256"]
    need(data["images"]["both"]==D["OPT"],"same tuned writer")
    def invoke(path,msg):
        return subprocess.run([path],input=msg,capture_output=True,cwd=out,env=m["ENV"],timeout=10)
    frame=runpy.run_path(str(root/"experiments/hia_workspace_writer/controls.py"))["frame"]
    for tag,msg,ok in W["cases"](frame):
        ref=invoke(tools/"wave",msg)
        need(ref.returncode==(0 if ok else 2) and not ref.stderr and bool(ref.stdout)==ok,"control")
        for key in KEYS:
            p=invoke(out/key,msg)
            need((p.returncode,p.stdout,p.stderr)==(ref.returncode,ref.stdout,ref.stderr),"changed control")
        name=tag+("_ok" if ok else "_refused")
        data["checks"][name]=data["checks"].get(name,0)+1
    need(data["checks"]==M["CHECKS"],"control count")
    initial=os.sched_getaffinity(0)
    need(set(cpus)<initial,"available processors")
    try:
        os.sched_setaffinity(0,cpus)
        for key in ROUTES:
            for commands in calls[key]:
                for path,msg,reply in commands:
                    p=invoke(path,msg)
                    need((p.returncode,p.stdout,p.stderr)==(0,reply,b""),"warmup")
        data["start"]=F["stamp"]()
        for cycle,rank,slot,key in order():
            totals=[0,0,0]
            for path,msg,reply in calls[key][rank]:
                before=resource.getrusage(resource.RUSAGE_CHILDREN)
                start=time.perf_counter_ns()
                p=invoke(path,msg)
                elapsed=time.perf_counter_ns()-start
                after=resource.getrusage(resource.RUSAGE_CHILDREN)
                need((p.returncode,p.stdout,p.stderr)==(0,reply,b""),"response")
                for i,v in enumerate(F["delta"](elapsed,before,after)[:3]):
                    totals[i]+=v
            data["samples"].append([cycle,rank,slot,key,*totals])
        data["finish"]=F["stamp"]()
        need(os.sched_getaffinity(0)==set(cpus),"affinity drift")
    finally:
        os.sched_setaffinity(0,initial)
    pin(driver,flow["driver"])
    pin(tools/"writer_opt",images["writer_opt"]["sha256"])
    for key in KEYS:
        pin(out/key,data["images"][key])
    result=check(data,base)
    (out/"ablation.json").write_text(json.dumps(data,sort_keys=True,separators=(",",":"))+"\n")
    return result


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("base",type=Path)
    p.add_argument("--run",nargs=4,type=Path,metavar=("ROOT","DRIVER","BIN","OUT"))
    args=p.parse_args()
    base=args.base.resolve()
    if args.run:
        result=run(base,*[v.resolve() for v in args.run])
    else:
        result=check(json.loads((base/"ablation.json").read_bytes()),base)
    print(json.dumps(result,indent=2,sort_keys=True))
