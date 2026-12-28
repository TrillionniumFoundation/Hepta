"""Replay all input checks and compare the frozen length policy on separate cohorts."""
import argparse
import json
import os
from pathlib import Path
import platform
from statistics import median
import sys
import tempfile
import time

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from model import HOLD,T,run,old,trial,require,match
import native_trials as native
import agent
import cohort_extra

GROUPS=("fresh","additions","rendered","builders","original","historical")
DIAGNOSTICS=(0,1,15,16,63,64,65,127,255,511,1023,1024,1025)
LOCK=("model.py","overlap.py","entry.py","peers.py","training.py","selection.json","agent.py","plan.json",
      "cohort_extra.py","additional.jsonl","native_trials.py","study.py","masked.hepta",
      "../hia_read_leaf_holdout/freeze.json","../hia_read_leaf_holdout/results/measurements.json",
      "../hia_token_optimized/runner.c","../hia_read_leaf/canary.c")


def freeze():
    return {name:run.digest((HERE/name).read_bytes()) for name in LOCK}


def collect(tmp,cpu,stream):
    records=[]
    for i in range(16):
        data=run.command("./bench",str(cpu),str(i%8),cwd=tmp,data=stream)
        for l in data.decode().splitlines():
            pid,actual,block,slot,name,elapsed,thread,tokens=l.split()
            records.append([int(pid),int(actual),int(block),int(slot),name,int(elapsed),int(thread),int(tokens)])
    return records


def summarize(data,cpu,total):
    require(len(data)==16*64 and len({s[0] for s in data})==16,"process count")
    processes=[]
    for i in range(16):
        blocks=[]
        for b in range(8):
            rows=data[64*i+b*8:64*i+(b+1)*8]
            for pos,r in enumerate(rows):
                require(r[0]==data[64*i][0] and r[1:4]==[cpu,b,pos] and
                        r[4]==native.PRIMARY[(i+b+native.SEED[pos])%8] and
                        r[5]>0 and r[6]>0 and r[7]==total,"bad sample")
            blocks.append({r[4]:r for r in rows})
        processes.append(blocks)
    output={}
    for clock,index in (("elapsed_ns",5),("thread_ns",6)):
        medians={name:median(median(b[name][index] for b in unit) for unit in processes) for name in native.PRIMARY}
        ratios={}
        for name in native.PRIMARY[1:]:
            pairs=[median(b["agent"][index]/b[name][index] for b in unit) for unit in processes]
            ratios[name]={"pairs":pairs,"median":median(pairs),"interval":match.bench.interval(pairs),
                          "slower":sum(b["agent"][index]>b[name][index] for unit in processes for b in unit)}
        output[clock]={"medians_ns":medians,"ratios":ratios}
    return output


def stream_meta(cases,plan):
    return {"unique_files":len(cases),"unique_bytes":sum(len(d) for d,n in cases),"unique_tokens":sum(n for d,n in cases),
            "short_calls":sum(agent.route(plan,len(d))=="short" for d,n in cases),
            "short_bytes":sum(len(d) for d,n in cases if agent.route(plan,len(d))=="short"),
            "input_sha256":run.digest(run.pack(cases))}


def packed(module,tmp,cpu,cases,reps,meta,saved):
    data=module.collect(tmp,cpu,run.pack(cases),reps) if saved is None else saved["raw"]
    return {"raw":data,"passes":reps,"summary":module.summarize(data,cpu,meta,reps)}


def series(tmp,cpu,plan,cases,saved):
    meta=stream_meta(cases,plan)
    require(all(0<=n<=len(s) for s,n in cases),"invalid timed input")
    reps=((4<<20)+meta["unique_bytes"]-1)//meta["unique_bytes"]
    batch=run.pack(cases*reps)
    raw=collect(tmp,cpu,batch) if saved is None else saved["raw"]
    result={"population":meta,"passes":reps,"batch_sha256":run.digest(batch),"raw":raw,
            "summary":summarize(raw,cpu,meta["unique_tokens"]*reps)}
    if reps>1:
        result["compact"]=packed(native.side,tmp,cpu,cases,reps,meta,None if saved is None else saved["compact"])
        passes=((64<<10)+meta["unique_bytes"]-1)//meta["unique_bytes"]
        result["compilers"]=packed(native.cost,tmp/"cost",cpu,cases,passes,meta,None if saved is None else saved["compilers"])
    require(saved is None or result==saved,"altered timing data")
    print(meta["unique_files"],meta["unique_bytes"],meta["short_calls"],
          {k:round(v["median"],4) for k,v in result["summary"]["elapsed_ns"]["ratios"].items()},flush=True)
    return result


def diagnostics(tmp,cpu,plan,saved):
    results={}
    for n in DIAGNOSTICS:
        text=b"Z"*n
        cases=[(text,T.oracle(text)[0])]
        meta=stream_meta(cases,plan)
        reps=min(65536,(512<<10)//max(1,n))
        x=packed(native.side,tmp,cpu,cases,reps,meta,None if saved is None else saved[str(n)]["cost"])
        results[str(n)]={"population":meta,"cost":x}
    require(saved is None or saved==results,"entry sample drift")
    return results


def population(snap,args):
    rows,groups,checks=cohort_extra.select(snap,args.hepta.resolve(),args.runtime.resolve())
    require(b"".join(run.json_bytes(r) for r in rows)==(HERE/"additional.jsonl").read_bytes(),"changed fixtures")
    hist=[]
    for r in map(json.loads,(trial.PRIOR/"results/historical.jsonl").read_bytes().splitlines()):
        b=(snap/r["path"]).read_bytes()
        require(run.digest(b)==r["sha256"] and r["decision"]=="timed","changed historical input")
        hist.append((b,r["tokens"]))
    groups["historical"]=hist
    require(len(hist)==411 and sum(len(d) for d,n in hist)==50109325,"missing long source")
    return groups,checks


def verify(tmp,cpu,groups,checks):
    records={}
    for name,inputs in (("prior",(*T.controls(),*trial.lane.cases())),("tails",native.tail_controls())):
        records[name]=native.verify(tmp,cpu,[(s,T.oracle(s)[0]) for s in inputs])
    records["checked"]=native.verify(tmp,cpu,checks)
    records["fresh"]=native.verify(tmp,cpu,groups["fresh"])
    records["historical"]=native.verify(tmp,cpu,groups["historical"])
    return records


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--hepta",type=Path,default=HERE.parents[1])
    p.add_argument("--runtime",type=Path,required=True)
    p.add_argument("--rustc",default="rustc")
    p.add_argument("--cpu",type=int,default=8)
    p.add_argument("--output",type=Path,required=True)
    p.add_argument("--replay",action="store_true")
    args=p.parse_args()
    require(args.cpu in os.sched_getaffinity(0) and not any(k.startswith("HEPTA_") for k in os.environ),"host environment")
    path=args.output.resolve()
    require(args.replay or not path.exists(),"output exists")
    saved=json.loads(path.read_bytes()) if args.replay else None
    route=json.loads((HERE/"plan.json").read_bytes())
    agent.validate(route)
    lock=json.loads((HERE/"freeze.json").read_bytes())
    require(lock==freeze() and old.freeze()==json.loads((HOLD/"freeze.json").read_bytes()),"experiment drift")
    with tempfile.TemporaryDirectory(dir=HERE) as temp:
        start=time.perf_counter_ns()
        tmp=Path(temp)
        snap,_=trial.V.snapshot(tmp)
        t0=time.perf_counter_ns()
        build,cost=native.build(snap,tmp,args,route)
        t1=time.perf_counter_ns()
        print("Build and canaries complete",flush=True)
        groups,checks=population(snap,args)
        t2=time.perf_counter_ns()
        print("Population replay complete",flush=True)
        verified=verify(tmp,args.cpu,groups,checks)
        t3=time.perf_counter_ns()
        print("Differential checks complete",flush=True)
        identity={"cpu":args.cpu,"lock":lock,"plan":route,"build":build,"verified":verified}
        if saved:
            require(saved["identity"]==identity and set(saved["groups"])==set(GROUPS),"measurement drift")
        data={}
        for k in GROUPS:
            print(k,end=" ",flush=True)
            data[k]=series(tmp,args.cpu,route,groups[k],saved["groups"][k] if saved else None)
        costs=diagnostics(tmp,args.cpu,route,saved["entries"] if saved else None)
        require(lock==freeze(),"experiment changed")
        if not saved:
            report={"identity":identity,"groups":data,"entries":costs,
                    "cpu_model":next(l.split(":",1)[1].strip() for l in Path("/proc/cpuinfo").read_text().splitlines() if l.startswith("model name")),
                    "kernel":platform.release(),"python":platform.python_version(),
                    "setup_wall_ns":{"snapshot":t0-start,"build":t1-t0,"population":t2-t1,"checks":t3-t2,**cost},
                    "suite_wall_ns":time.perf_counter_ns()-start}
            with path.open("xb") as out:
                out.write(run.json_bytes(report))
        print("Replay passed" if saved else "Trials recorded",flush=True)


if __name__=="__main__":
    main()
