"""Paired cold-command trials, K=1, for two pinned HIA compiler variants."""
from collections import Counter
import argparse
import json
import os
from pathlib import Path
import random
from statistics import median
import sys
from tempfile import TemporaryDirectory

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import qualify_once as cases
import time_repeat as lab
import qualify_repeat as kit
from qualify_repeat import checked, need, digest, wire
from time_repeat import ns, spent, CPU, interval

MANIFEST="ce7e143cbd36210035b67d763f93949804f40db5ec7fd62e8364e361b2ef084c"
FIXTURES="78d1da8f1875b60d27825a8913c6d182ec22515391458b85443d74a2aaa8bd89"
CLOCKS="2830aad88026720ee80dcad6403834d1bfcdf77115af8827475576a42bdcd684"
SEEDS={"once":732701,"control":732702}
ROUNDS={"once":12,"control":6}
COSTS=("input","lookup","process","verify")
BUDGET=450*10**9
WALL=1500*10**9


def configuration(suite):
    checked(HERE/"qualify_once.py",FIXTURES)
    checked(HERE/"time_repeat.py",CLOCKS)
    reg=cases.evidence()
    doc=json.loads(checked(HERE/"tape-once-inputs.json",MANIFEST))
    need(doc["driver"]==FIXTURES and doc["roles"]==cases.ROLES and doc["build"]==cases.eq.BUILD,
         "qualification")
    role=doc["roles"][suite]
    meta=dict(schema="hepta.hia.agent-node-table.ab.session.v1",suite=suite,role=role,
              seed=SEEDS[suite],rounds=ROUNDS[suite],k=1,phases=list(COSTS),
              clock="CLOCK_MONOTONIC_RAW",cpu_budget_ns=BUDGET,wall_budget_ns=WALL,
              source=reg["images"][role]["source"],stock=reg["base"][role],
              candidate=reg["images"][role]["image"],inputs=MANIFEST,build=doc["build"],
              script=digest(Path(__file__).read_bytes()))
    return meta,doc["suites"][suite]


def schedule(meta,labels):
    rng=random.Random(meta["seed"])
    names=sorted(labels)
    # For each case and consecutive two rounds, choose AB/BA or BA/AB before any observation.
    for twin in range(meta["rounds"]//2):
        bits={name:rng.randrange(2) for name in names}
        for turn in (0,1):
            order=names.copy()
            rng.shuffle(order)
            for name in order:
                arms=["stock","candidate"]
                if bits[name]^turn:
                    arms.reverse()
                yield [name,2*twin+turn,arms]


def generate(opts,folder,meta):
    started=ns()
    role=meta["role"]
    raw=cases.eq.emit.source(opts,role)
    need(digest(raw)==meta["source"],"material")
    full=kit.regular(opts)["full"]
    checked(full,kit.BACKENDS["full"])
    projected=ns()
    status,product=kit.run(full,raw)
    emitted=ns()
    need(status==0 and digest(product)==meta["candidate"],"regeneration")
    target=folder/"candidate"
    with target.open("xb") as stream:
        stream.write(product)
    checked(target,meta["candidate"])
    target.chmod(0o500)
    return dict(projection=projected-started,compile=emitted-projected,write=ns()-emitted)


def sample(arm,path,expected,compiler,reference,cpu):
    pre=CPU()
    begin=ns()
    data=checked(path,expected["input"])
    need(len(data)==expected["bytes"],"request")
    prepared=ns()
    image=compiler[arm]
    checked(image,reference[arm])
    ready=ns()
    code,raw=kit.run(image,data)
    returned=ns()
    stamp=digest(raw)
    need(code==expected["status"] and stamp==expected["output"] and len(raw)==expected["output_bytes"],
         "result or refusal")
    del raw,data
    finish=ns()
    return dict(arm=arm,code=code,output=stamp,ns=finish-begin,moved=int(pre!=cpu or CPU()!=cpu),
                phases=[prepared-begin,ready-prepared,returned-ready,finish-returned])


def summary(pairs):
    times={arm:sum(p[arm] for p in pairs) for arm in ("stock","candidate")}
    ratios=[p["candidate"]/p["stock"] for p in pairs]
    oriented={}
    for order in ("stock","candidate"):
        selected=[t for t,p in zip(ratios,pairs,strict=True) if p["first"]==order]
        need(len(selected)*2==len(pairs),"pair balance")
        oriented[order]=median(selected)
    return dict(pairs=len(pairs),times_ns=times,net_ns=times["stock"]-times["candidate"],
                ratio_of_sums=times["candidate"]/times["stock"],median=median(ratios),
                faster=sum(x<1 for x in ratios),slower5=sum(x>1.05 for x in ratios),
                first_arm_medians=oriented)


def score(meta,labels,raw):
    need(raw["meta"]==meta,"identity")
    for state in [raw["before"],raw["after"]]:
        need(state["abi"]=="x86_64" and state["system"]=="Linux" and
             state["model"]==raw["before"]["model"] and state["processor"]==raw["cpu"] and
             state["affinity"]==[raw["cpu"]],"host")
    need(interval(raw["cpu_ns"])<=BUDGET and interval(raw["wall_ns"])<=WALL,"budgets")
    totals={k:Counter() for k in ("stock","candidate")}
    moved=0
    grouped={}
    classes={}
    all_pairs=[]
    for planned,row in zip(schedule(meta,labels),raw["observations"],strict=True):
        need(planned==row["plan"],"order")
        name,i,order=planned
        expected=labels[name]
        item={"first":order[0]}
        for arm,x in zip(order,row["samples"],strict=True):
            amounts=dict(zip(COSTS,x["phases"],strict=True))
            need(x["arm"]==arm and x["output"]==expected["output"] and x["code"]==expected["status"]
                 and type(x["moved"]) is int and x["moved"] in (0,1)
                 and sum(interval(p) for p in amounts.values())==interval(x["ns"])
                 and min(amounts.values())>0,"action")
            moved+=x["moved"]
            item[arm]=x["ns"]
            totals[arm].update(amounts)
        grouped.setdefault(name,[]).append(item)
        classes.setdefault(expected["kind"],[]).append(item)
        all_pairs.append(item)
    cells={k:summary(v) for k,v in grouped.items()}
    buckets={k:summary(v) for k,v in classes.items()}
    overall=summary(all_pairs)
    expected_count=72
    need(len(all_pairs)==expected_count and set(cells)==set(labels),"complete")
    builds=raw["build_phases"]
    fee=interval(raw["build_ns"])
    need(set(builds)=={"projection","compile","write"} and min(builds.values())>0 and
         sum(interval(t) for t in builds.values())<=fee,"preparation")
    shared=sum(interval(raw[k]) for k in ["identity_ns","inputs_ns","cleanup_ns"])
    used=sum(overall["times_ns"].values())+fee+shared
    need(used<=raw["wall_ns"],"disjoint charges")
    if meta["suite"]=="once":
        passed=all(x["median"]<.97 and x["faster"]>=8 and x["net_ns"]>0
                   for x in cells.values())
        test="ordinary_gain"
    else:
        passed=all(x["median"]<=1.05 and x["ratio_of_sums"]<=1.05 for x in buckets.values())
        test="control_overhead"
    cold=overall["net_ns"]-fee
    return dict(suite=meta["suite"],role=meta["role"],overall=overall,cells=cells,classes=buckets,
                phases_ns=totals,test=test,primary=not moved and passed,cpu_changes=moved,
                build_ns=fee,shared_ns=shared,net_cold_ns=cold,net_including_shared_ns=cold-shared,
                positive_cold=not moved and cold>0,positive_with_shared=not moved and cold>shared,
                wall_ns=raw["wall_ns"],cpu_ns=raw["cpu_ns"],other_harness_ns=raw["wall_ns"]-used)


def measure(opts):
    start=ns()
    work=spent()
    need(os.sched_getaffinity(0)=={opts.cpu} and CPU()==opts.cpu,"taskset")
    meta,labels=configuration(opts.suite)
    compiler={"stock":kit.regular(opts)[meta["role"]]}
    checked(compiler["stock"],meta["stock"])
    doc=dict(meta=meta,cpu=opts.cpu,before=lab.host(),observations=[])
    doc["identity_ns"]=ns()-start
    with TemporaryDirectory(prefix="once-",dir=opts.work) as name:
        folder=Path(name)
        t=ns()
        paths={}
        for i,(label,kind,data,code,stamp) in enumerate(cases.items(opts,opts.suite,folder)):
            ref=labels[label]
            need(label not in paths and ref["input"]==digest(data) and ref["bytes"]==len(data)
                 and ref["kind"]==kind and ref["status"]==code and stamp in (None,ref["output"]),"fixture")
            path=folder/str(i)
            with path.open("xb") as stream:
                stream.write(data)
            paths[label]=path
        need(set(paths)==set(labels),"all fixtures")
        doc["inputs_ns"]=ns()-t
        t=ns()
        doc["build_phases"]=generate(opts,folder,meta)
        compiler["candidate"]=folder/"candidate"
        doc["build_ns"]=ns()-t
        for index,plan in enumerate(schedule(meta,labels),1):
            label,turn,order=plan
            records=[sample(arm,paths[label],labels[label],compiler,meta,opts.cpu) for arm in order]
            doc["observations"].append(dict(plan=plan,samples=records))
            need(spent()-work<=BUDGET and ns()-start<=WALL,"budget")
            if index%12==0:
                print(opts.suite,index,spent()-work,file=sys.stderr,flush=True)
        doc["after"]=lab.host()
        t=ns()
    doc["cleanup_ns"]=ns()-t
    doc["wall_ns"]=ns()-start
    doc["cpu_ns"]=spent()-work
    doc["score"]=score(meta,labels,doc)
    return doc


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--suite",choices=SEEDS,required=True)
    parser.add_argument("--replay",type=Path)
    parser.add_argument("--cpu",type=int)
    for key in ("standalone","profile","root","work"):
        parser.add_argument("--"+key,type=Path)
    opts=parser.parse_args()
    if opts.replay:
        data=opts.replay.read_bytes()
        raw=json.loads(data)
        need(wire(raw)+b"\n"==data,"canonical")
        result=score(*configuration(opts.suite),raw)
        need(wire(result)==wire(raw["score"]),"exact replay")
    else:
        need(all((opts.standalone,opts.profile,opts.root,opts.work)) and opts.work.is_dir(),"inputs")
        result=measure(opts)
    sys.stdout.buffer.write(wire(result)+b"\n")


if __name__=="__main__":
    main()
