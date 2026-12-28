"""Rebuild the frozen counters, verify fresh cases and collect two independent host schedules."""
import argparse
import json
import os
from pathlib import Path
import platform
import sys
import tempfile
import time

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import corpus
import generated
import independent
import preflight
from corpus import TUNED,trial,match,run,require

BATCH = 4<<20
GROUPS = ("original","additions","rendered","builders")


def freeze():
    files=("corpus.py","generated.py","independent.py","preflight.py","holdout.py","host.c",
           "inputs.jsonl","population.json","../hia_read_leaf_tuned/matched-freeze.json",
           "../hia_read_leaf_tuned/matched/measurements.json","../hia_token_followup/results/fresh.jsonl",
           "../hia_token_followup/fresh.py")
    return {p:run.digest((HERE/p).read_bytes()) for p in files}


def build(tree,tmp,args):
    prior=json.loads((trial.PRIOR/"results/measurements.json").read_bytes())
    first=json.loads((TUNED/"results/measurements.json").read_bytes())["identity"]
    second=json.loads((TUNED/"matched/measurements.json").read_bytes())["identity"]
    require(first["freeze"]==match.bench.freeze() and second["freeze"]==match.freeze(),"changed counter code")
    _,base=match.bench.build(tree,tmp,args.hepta.resolve(),args.rustc,prior)
    require(base==first["build"],"primary build drift")
    new=match.link(tmp,args.rustc,base)
    require(new==second["build"],"different matched binary")
    host=independent.build(tmp,new["linked"])
    runner=run.digest((tmp/"runner").read_bytes())
    require(runner==new["binary_sha256"]["runner"],"frozen runner drift")
    return {"host":host,"matched_runner_sha256":runner, "original_implementation":base["implementation_sha256"]}


def measure(tmp,cpu,group,cases,meta,saved):
    repeats = (BATCH+meta["unique_bytes"]-1)//meta["unique_bytes"]
    require(1<repeats<=65536 and len(cases)*repeats<=131072,"batch budget")
    compact=run.pack(cases)
    repeated=run.pack(cases*repeats)
    timing={"timed_bytes":meta["unique_bytes"]*repeats,"tokens":meta["unique_tokens"]*repeats,
            "calls":len(cases)*repeats,"passes":repeats,"stream_sha256":run.digest(repeated)}
    require(run.digest(compact)==meta["input_sha256"],"different unique stream")
    if saved is None:
        raw=match.bench.collect(tmp,cpu,repeated)
        for row in raw:
            row["counter"]=match.SLOTS.get(row["counter"],row["counter"])
        single=independent.collect(tmp,cpu,compact,repeats)
    else:
        raw= saved["matched"]["raw"]
        single=saved["single_host"]["raw"]
    first=match.summarize(raw,timing,cpu)
    second=independent.summarize(single,cpu,meta,repeats)
    result={"batch":timing,"matched":{"raw":raw,"summary":first},"single_host":{"raw":single,"summary":second}}
    require(saved is None or result==saved,"sample mismatch "+group)
    print(group,"unique bytes",meta["unique_bytes"],"passes",repeats,flush=True)
    for clock,stats in (("matched",first["elapsed_ns"]),("packed",second["warm_pass_ns"]),
                        ("including startup",second["startup_inclusive_ns"])):
        print(clock,{k:round(v["median"],4) for k,v in stats["ratios"].items() if "port" in k},flush=True)
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--hepta",type=Path,default=HERE.parents[1])
    p.add_argument("--runtime",type=Path,required=True)
    p.add_argument("--rustc",default="rustc")
    p.add_argument("--cpu",type=int,default=8)
    p.add_argument("--output",type=Path,required=True)
    p.add_argument("--replay",action="store_true")
    args=p.parse_args()
    out=args.output.resolve()
    require(args.replay or (not out.exists() and out.parent.is_dir()),"new output required")
    require(args.cpu in os.sched_getaffinity(0),"CPU unavailable")
    require(not any(k.startswith("HEPTA_") for k in os.environ),"unexpected selectors")
    lock=json.loads((HERE/"freeze.json").read_bytes())
    require(lock==freeze(),"changed holdout")
    with tempfile.TemporaryDirectory(dir=out.parent,prefix=".holdout-") as work:
        tmp=Path(work)
        start=time.perf_counter_ns()
        snap,_=trial.V.snapshot(tmp)
        build_start=time.perf_counter_ns()
        identity=build(snap,tmp,args)
        selected=time.perf_counter_ns()
        manifest,pop,groups,checks=preflight.select(snap,args.hepta.resolve(),args.runtime.resolve())
        require(manifest==(HERE/"inputs.jsonl").read_bytes() and run.json_bytes(pop)==(HERE/"population.json").read_bytes(),
                "independent population changed")
        verification=time.perf_counter_ns()
        checked=trial.check(tmp,args.cpu,checks)
        require(checked["input_sha256"]==pop["checks_sha256"] and checked["checked"]==pop["checks"],"check drift")
        complete=time.perf_counter_ns()
        identity.update(freeze=lock,population=pop,checks=checked,cpu=args.cpu)
        if args.replay:
            report=json.loads((out/"measurements.json").read_bytes())
            require(report["identity"]==identity and set(report["workloads"])==set(GROUPS),"identity drift")
        else:
            model=next(s.split(":",1)[1].strip() for s in Path("/proc/cpuinfo").read_text().splitlines()
                       if s.startswith("model name"))
            report={"identity":identity,"cpu_model":model,"kernel":platform.release(),"python":platform.python_version(),
                    "setup_wall_ns":{"snapshot":build_start-start,"build_and_canaries":selected-build_start,
                                     "population":verification-selected,"differential":complete-verification},
                    "workloads":{}}
        for group in GROUPS:
            saved=report["workloads"].get(group)
            report["workloads"][group]=measure(tmp,args.cpu,group,groups[group],pop["groups"][group],saved)
        require(freeze()==lock,"changed during run")
        if not args.replay:
            report["total_wall_ns"]=time.perf_counter_ns()-start
            out.mkdir()
            (out/"measurements.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n")


if __name__=="__main__":
    main()
