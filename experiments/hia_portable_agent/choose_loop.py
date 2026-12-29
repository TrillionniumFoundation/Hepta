"""Freeze a loop plan on one run, then score it using a different process report.

Reads measurement evidence only. Does not execute candidate programs.
"""
from __future__ import annotations

import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import random
from statistics import median
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
DRIVER="09aab5fd0e161955d79b0a50195a48fec9e56642015622b9e08cc7f1ed77d84f"
if sha256((HERE/"time_loop.py").read_bytes()).hexdigest()!=DRIVER:
    raise ValueError("unexpected measurement driver")
import time_loop as trial
from time_loop import base,loop,need,pin,PANEL,ROUNDS


def wire(value):
    return json.dumps(value,sort_keys=True,separators=(",",":"),allow_nan=False).encode("ascii")


def read(path,limit=8<<20):
    with path.open("rb") as file:
        raw=file.read(limit+1)
    need(0<len(raw)<=limit,"report size")
    value=json.loads(raw)
    need(raw==wire(value)+b"\n","canonical report required")
    return value,pin(raw)


def context(report):
    return pin(wire({k:v for k,v in report.items() if k!="timing"}))


def verify(report,checksums,table):
    need(report["schema"]==trial.SCHEMA and report["status"]=="PASS" and
         report["input_index"]==base.INDEX and report["driver"]==DRIVER and
         report["helpers"]==trial.SOURCES and report["compiler"]==loop.COMPILER,"run identity")
    checks=report["checked"]
    need(checks["corpus_order"]==loop.CORPUS==pin(wire(checks["records"])) and
         checks["addresses_unsat"]==10 and checks["step_unsat"]==496 and
         checks["invalid_back_edges"]==496 and checks["invalid_packets"]==21 and
         len(checks["step_digests"])==496 and len(checks["bounds"])==10,"preflight coverage")
    need(checks["identities"]["emit"]["program"]==loop.PRODUCER and
         checks["identities"]["link"]["program"]==loop.LINKER,"native HIA programs")
    need(len(report["static"])==2 and all(part["affine_checks"]==496 for part in report["static"]),
         "static coverage")
    for role,sources in (("regular",base.workloads()),("guarded",trial.guarded_sources())):
        compilation=report["compilation"][role]
        need(compilation["cpp_flags"]==base.CPP and compilation["rust_flags"]==base.RUST
             and compilation["link_flags"]==base.LD,"compile options")
        for k in base.COMPILERS:
            build=compilation["builds"][k]
            source=sources["rust" if k=="rustc" else "cpp"]
            need(pin(source.encode("ascii"))==build["source"] and
                 build["inline_loops_without_call"]==248 and build["linked_leaf_matches"]==124,
                 "source and call boundaries "+k)
    t=report["timing"]
    need(t["panel"]==list(PANEL) and t["samples_per_cell"]==ROUNDS and t["samples"]==71424 and
         t["logical_fold_evaluations"]==71424*base.N and t["modeled_input_rows"]==base.N and
         t["wrong_counts"]==3720 and t["spot_checks"]==124*4*32 and t["warmups"]==248*12 and
         t["table_mod64"]==0 and t["row_words"]==6 and t["table_sha256"]==table and
         t["clock"]=="perf_counter_ns" and t["affinity_changed"] is False,"panel coverage")
    seed=t["timetable_seed"]
    need(type(seed) is int and 0<=seed<2**32,"seed")
    rng=random.Random(seed)
    profiles=base.TRIPLES.copy()
    rng.shuffle(profiles)
    changes=0
    for (i,w,p),row in zip(profiles,t["observations"],strict=True):
        need((row["plan"],row["width"])==(p,w),"profile order")
        modes=list(base.MODES)
        rng.shuffle(modes)
        need(row["mode_order"]==modes,"mode order")
        for m in modes:
            obs=row[m]
            need(obs["checksum"]==checksums[p,w,m] and obs["order"]==trial.orders(rng),
                 "independent checksum or balanced sequence")
            need(len(obs["driver_mod64"])==12 and obs["driver_mod64"][7:9]==[0,0] and
                 all(type(v) is int and 0<=v<64 for v in obs["driver_mod64"]),"driver alignment")
            need(len(obs["ns"])==ROUNDS,"round count")
            for ns,cpus in zip(obs["ns"],obs["cpus"],strict=True):
                need(len(ns)==12==len(cpus) and all(type(x) is int and 0<x<1<<63 for x in ns),
                     "time observations")
                for a,b in cpus:
                    need(type(a) is int and type(b) is int and min(a,b)>=0,"CPU observation")
                    changes+=a!=b
    need(changes==t["observed_cpu_changes"] and trial.summary(t["observations"])==t["summary"],
         "derived metrics")


def key(p,w,mode):
    return f"{mode}_u{w}_n{(len(p)+1)//2}"


def fold_evidence(records,plan,width,mode,strategy):
    need(pin(wire(records))==loop.CORPUS,"unrecognized product index")
    packet=loop.packet(plan,width,mode,strategy)
    m=base.MODES.index(mode)
    s=loop.STRATEGIES.index(strategy)
    index=loop.proof.PLANS.index(plan)*8+4*int(width==64)+2*m+s
    p,w,ma,sa,obj,lib,text,n=records[index]
    need((p,w,ma,sa)==(plan,width,m,s),"operation identity")
    return dict(plan=plan,width=width,mode=mode,strategy=strategy,packet=packet.hex(),
                object_sha256=obj,image_sha256=lib,text_sha256=text,text_bytes=n)


def freeze(train,digest):
    rows=train["timing"]["observations"]
    index=train["checked"]["records"]
    policy={}
    selected=[]
    for m in base.MODES:
        for w in (32,64):
            for n in range(2,7):
                group=[r for r in rows if r["width"]==w and (len(r["plan"])+1)//2==n]
                need(len(group)==2**(n-1),"complete sign contexts")
                metric=trial.ratios(group,m,"split","serial")
                # Predeclared strict threshold. Ties and small gains keep serial.
                choice="split" if metric["median"]<0.98 else "serial"
                k=key(group[0]["plan"],w,m)
                policy[k]=dict(strategy=choice,split_over_serial=metric)
                for r in sorted(group,key=lambda row:row["plan"]):
                    selected.append(fold_evidence(index,r["plan"],w,m,choice))
    need(len(policy)==20 and len(selected)==248,"frozen policy")
    return dict(schema="hepta.hia.x86-loop-context.v1",driver=pin(Path(__file__).read_bytes()),
                training_run=digest,training_seed=train["timing"]["timetable_seed"],
                experiment=context(train),corpus=loop.CORPUS,
                criterion="split iff median per-plan paired split/serial time is below 0.98",
                policy=policy,selected=selected)


def recommend(core,width,plan,mode,policy,records):
    """Bind a verified business Core to a suggested batch specialization.

    The caller supplies the agreed stream/chain reduction contract separately.
    A policy chooses between two prechecked widths/sign-compatible strategies.
    The output is descriptive data and confers no execution authority.
    """
    loop.proof.profile(core,width,plan)
    need(mode in base.MODES and policy["schema"]=="hepta.hia.x86-loop-context.v1" and
         policy["corpus"]==loop.CORPUS,"explicit batch mode and known corpus")
    choice=policy["policy"][key(plan,width,mode)]["strategy"]
    entry=fold_evidence(records,plan,width,mode,choice)
    need(entry in policy["selected"],"unbound recommendation")
    return dict(core_sha256=core.sha256,rows=base.N,record_bytes=48,
                target="x86_64-linux-gnu",abi="sysv",**entry)


def score(frozen,holdout):
    lookup={(o["plan"],o["width"],o["mode"]):o["strategy"] for o in frozen["selected"]}
    rows=holdout["timing"]["observations"]
    def one(group,mode,target):
        estimates=[]
        j=PANEL.index(target)
        for row in group:
            choice=lookup[row["plan"],row["width"],mode]
            i=PANEL.index(choice)
            estimates.append(median(ns[i]/ns[j] for ns in row[mode]["ns"]))
        return dict(profiles=len(estimates),median=median(estimates),
                    below_098=sum(x<0.98 for x in estimates),
                    within_two_percent=sum(0.98<=x<=1.02 for x in estimates),
                    above_102=sum(x>1.02 for x in estimates))
    return {str(w or "all"):{m:{target:one([r for r in rows if not w or w==r["width"]],m,target)
                                for target in PANEL} for m in base.MODES} for w in (32,64,None)}


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("training",type=Path)
    cli.add_argument("--frozen",type=Path)
    cli.add_argument("--holdout",type=Path)
    opts=cli.parse_args()
    need(bool(opts.frozen)==bool(opts.holdout),"supply both --frozen and --holdout")
    raw=base.data()
    table=pin(raw.tobytes())
    checksums={(p,w,m):v for i,w,p in base.TRIPLES
               for m,v in zip(base.MODES,base.expected(p,w,raw),strict=True)}
    training,first=read(opts.training)
    verify(training,checksums,table)
    result=freeze(training,first)
    if opts.holdout:
        frozen,frozen_id=read(opts.frozen,1<<20)
        need(wire(frozen)==wire(result),"training does not reproduce frozen decisions")
        holdout,second=read(opts.holdout)
        need(second!=first and holdout["timing"]["timetable_seed"]!=result["training_seed"],
             "separate schedule required")
        need(context(holdout)==result["experiment"],"experiment/build or proof identity changed")
        verify(holdout,checksums,table)
        result=dict(schema="hepta.hia.x86-loop-replay.v1",training=first,holdout=second,
                    frozen=frozen_id,training_seed=frozen["training_seed"],
                    holdout_seed=holdout["timing"]["timetable_seed"],
                    samples_per_process=71424,selected_profiles=Counter(e["strategy"] for e in frozen["selected"]),
                    holdout_ratios=score(frozen,holdout),static_strategies=holdout["timing"]["summary"],
                    scope="Offline holdout replay on measured cells. No policy lookup, build or RPC latency.")
    sys.stdout.buffer.write(wire(result)+b"\n")


if __name__=="__main__":
    main()
