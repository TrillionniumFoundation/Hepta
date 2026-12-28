"""Recompute paired summaries, source-size context and multiplicity-adjusted sign intervals."""
import json
from math import comb
from pathlib import Path
from statistics import median
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from holdout import GROUPS,trial,independent,match,run,require,freeze


def sizing(rows):
    values=sorted(r["bytes"] for r in rows if r["decision"]=="timed")
    return {"inputs":len(values),"median_bytes":median(values),"mean_bytes":sum(values)/len(values),
            "top_two_byte_share":sum(values[-2:])/sum(values),"bytes":sum(values)}


def intervals(per,family=8):
    n=len(per)
    def tail(k):
        return 2*sum(comb(n,i) for i in range(k))/(1<<n)
    k=max(i for i in range(1,n//2+1) if tail(i)*family<=0.05)
    vals=sorted(per)
    return {"ranks":[k,n-k+1],"lower":vals[k-1],"upper":vals[-k],
            "family_failure_bound":tail(k)*family,"paired_units":n}


def main():
    path=HERE/"results/measurements.json"
    report=json.loads(path.read_bytes())
    identity=report["identity"]
    meta=identity["population"]
    require(identity["freeze"]==freeze(),"changed protocol")
    require(run.digest((HERE/"inputs.jsonl").read_bytes())==meta["manifest_sha256"],"changed inventory")
    rows=list(map(json.loads,(HERE/"inputs.jsonl").read_bytes().splitlines()))
    chosen=[r for r in rows if r["decision"]=="timed"]
    for name in ("sha256","core_sha256","abstract_sha256","body_sha256"):
        require(len(set(r[name] for r in chosen))==len(chosen),"duplicate "+name)
    require(all(r["earlier_windows"]==0 for r in chosen),"overlapping window")
    earlier = set()
    for prior in (trial.PRIOR/"results/runtime.jsonl",trial.V.OLD/"results/fresh.jsonl"):
        for row in map(json.loads,prior.read_bytes().splitlines()):
            digest=row.get("core_sha256") or row.get("admitted_core_sha256")
            if digest:
                earlier.add(digest)
    require(not earlier.intersection(row["core_sha256"] for row in chosen),"earlier Core overlap")
    context={label:sizing(list(map(json.loads,(trial.PRIOR/"results"/(label+".jsonl")).read_bytes().splitlines())))
             for label in ("historical","runtime")}
    summary={}
    for name in GROUPS:
        data=report["workloads"][name]
        group=meta["groups"][name]
        sizes=sizing([r for r in rows if r["group"]==name])
        require(sizes["bytes"]==group["unique_bytes"] and sizes["inputs"]==group["unique_files"],"wrong cohort")
        repeated=match.summarize(data["matched"]["raw"],data["batch"],identity["cpu"])
        host=independent.summarize(data["single_host"]["raw"],identity["cpu"],group,data["batch"]["passes"])
        require(repeated==data["matched"]["summary"] and host==data["single_host"]["summary"],"summary drift")
        elapsed=repeated["elapsed_ns"]
        costs={k:v["median_ns"]/data["batch"]["passes"] for k,v in elapsed["timings"].items()}
        ratios={}
        for other in ("port_rs","port_cpp"):
            key="tuned_over_"+other
            sample=elapsed["ratios"][key]
            ratio={"median":sample["median"],"slower_blocks":sample["first_slower"],
                   "sign_interval":sample["sign_interval"],
                   "joint_primary_sign_interval":intervals(sample["process_ratios"])}
            ratio["secondary"]={clock:{"median":v["ratios"][key]["median"],
                                       "sign_interval":v["ratios"][key]["sign_interval"]}
                                for clock,v in host.items()}
            ratios[other]=ratio
        summary[name]={"sizes":sizes,"unique_sweep_ns":costs,"ratios":ratios}
    print(json.dumps({"data_sha256":run.digest(path.read_bytes()),"previous_sizes":context,"earlier_known_core_ids":len(earlier),
                      "primary":"eight wall-clock comparisons with the two ported controls on the frozen runner",
                      "joint_method":"two-sided sign intervals with Bonferroni correction over those eight ratios",
                      "assumption":"independent process summaries within each endpoint and a common continuous median",
                      "groups":summary},indent=2,sort_keys=True))


if __name__=="__main__":
    main()
