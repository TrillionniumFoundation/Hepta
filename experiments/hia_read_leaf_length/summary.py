"""Recompute medians from raw records, plus post-run paired intervals and setup costs."""
import json
from math import comb
from pathlib import Path
from statistics import median
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from study import HERE,freeze,require,run,summarize,native,match,agent


def pair_interval(values,family):
    n=len(values)
    tail=lambda k:2*sum(comb(n,j) for j in range(k))/(1<<n)
    k=max(r for r in range(1,n//2+1) if tail(r)*family<=0.05)
    order=sorted(values)
    return {"lower":order[k-1],"upper":order[-k],"indices":[k,n-k+1],"family_noncoverage":tail(k)*family}


def compact(module,result,cpu,meta):
    raw=result["raw"]
    metrics=module.summarize(raw,cpu,meta,result["passes"])
    require(metrics==result["summary"],"changed independent records")
    out={}
    for clock,key in (("startup_inclusive_ns","launch_ns"),("first_pass_ns","first_ns"),("warm_pass_ns","wall_ns")):
        rows=[{r["name"]:r[key] for r in raw if r["pair"]==i and bool(r["passes"])==(key=="wall_ns")} for i in range(18)]
        times={k:median(r[k] for r in rows)/(result["passes"] if key=="wall_ns" else 1) for k in module.NAMES}
        for name,t in times.items():
            require(abs(t-metrics[clock]["medians_ns"][name])<1.e-5,"timing drift")
        ratio={}
        for left,right in (("short","wrapped"),("agent","short"),("agent","tuned"),("agent","carry_rs"),
                           ("agent","carry_cpp"),("compiler","short"),("ordinary","short")):
            if left not in module.NAMES or right not in module.NAMES:
                continue
            values=[r[left]/r[right] for r in rows]
            ratio[left+"_over_"+right]={"median":median(values),"individual":pair_interval(values,1)}
        out[clock]={"ns":times,"ratios":ratio}
    return out


def report():
    path=HERE/"results/measurements.json"
    data=json.loads(path.read_bytes())
    ident=data["identity"]
    require(ident["lock"]==freeze(),"experiment drift")
    agent.validate(ident["plan"])
    cpu=ident["cpu"]
    output={"measurements_sha256":run.digest(path.read_bytes()),"suite_ns":data["suite_wall_ns"],
            "setup_ns":data["setup_wall_ns"],"groups":{},"entries":{}}
    for label,group in data["groups"].items():
        meta=group["population"]
        replay=summarize(group["raw"],cpu,meta["unique_tokens"]*group["passes"])
        require(replay==group["summary"],"primary timing drift")
        elapsed=replay["elapsed_ns"]
        ratios={}
        for other,rec in elapsed["ratios"].items():
            pair={"median":rec["median"],"slower_blocks":rec["slower"],"individual":rec["interval"]}
            if label!="original" and other in ("tuned","carry_rs","carry_cpp"):
                pair["joint"]=pair_interval(rec["pairs"],15)
            ratios[other]=pair
        costs={k:v/group["passes"] for k,v in elapsed["medians_ns"].items()}
        record={"population":meta,"batch_sweep_ns":costs,"agent_over":ratios}
        if "compact" in group:
            record["compact"]=compact(native.side,group["compact"],cpu,meta)
            record["compilers"]=compact(native.cost,group["compilers"],cpu,meta)
        output["groups"][label]=record
    for n,g in data["entries"].items():
        output["entries"][n]=compact(native.side,g["cost"],cpu,g["population"])
    print(json.dumps(output,indent=2,sort_keys=True))


if __name__=="__main__":
    report()
