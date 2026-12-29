# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Cross-check the native HIA proposal and size decision on the frozen ordinary and special product routes."""
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path
import resource
import sys
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from native_size import CHECKER, COMPILER, GOAL, IMAGE, preview
from rename import digest, pinned, require, wire
from rename_corpus import BASE, INDEX, inventory
from size_remaining import SIZE, verify

RECENT = "d681695c49faa11adcda5fcb1c7918fc049baed0479f9120c9316bb5095822d6"
BATCH = "0c73886a446dc36510bb259646c10b0673d3b510dabb75f6623b60bcdacac951"


def check(task):
    root,inputs,tool,checker,compiler,record = task
    sys.path.insert(0,str(root))
    path,pin,surface,status,route,products = record
    raw = pinned(inputs/path,pin)
    try:
        result = preview(tool,checker,compiler,raw,pin,GOAL,frozen=(status,route,products))
    except Exception as exc:
        raise ValueError(path+" "+str(exc)) from exc
    decision = result["decision"]
    savings = [a["bytes"]-b["bytes"] for a,b in
               zip(result["original_products"],result["candidate_products"],strict=True)]
    require(decision["take_candidate"]==(min(savings)>0) and len(savings)==len(products),"product comparison")
    count = result["available"]
    require(count==len(result["sites"]) and (result["proof"] is None)==(count==0),"site count")
    return dict(path=path,surface=surface,route=route,sites=count,decision=decision,savings=savings,
                cost=result["cost"],check=digest(wire(result)))


def run(root,inputs,refs,tool,checker,compiler,jobs):
    for path,pin in ((tool,IMAGE),(checker,CHECKER),(compiler,COMPILER)):
        pinned(path,pin)
    records = inventory(refs)
    previous,_ = verify(records)
    recent = json.loads(pinned(HERE/"recent-586d7e1.json",RECENT))
    batch = json.loads(pinned(HERE/"size-batch-586d7e1.json",BATCH))
    require(batch["prior_ledger"]==SIZE and batch["all_right_positions"]==recent["checked_sites"],
            "earlier receipts")
    tasks = [(root,inputs,tool,checker,compiler,r) for r in records]
    rows=[]
    with ProcessPoolExecutor(max_workers=jobs) as pool:
        for row in pool.map(check,tasks):
            rows.append(row)
            if len(rows)%25==0:
                print(len(rows),row["path"],row["sites"],row["decision"]["saved_bytes"],file=sys.stderr,flush=True)
    require([r["path"] for r in rows]==[r[0] for r in records] and
            sum(r["sites"] for r in rows)==recent["checked_sites"] and
            Counter(r["surface"] for r in rows if r["sites"])==recent["nonempty"],"discovery totals")
    selected=[r for r in rows if r["decision"]["take_candidate"]]
    exceptions={}
    for r in rows:
        path = r["path"]
        prior = previous["improved"].get(path)
        expanded = batch["improved"].get(path)
        measured = r["decision"]
        if prior:
            require(prior[2]==measured["original_bytes"],"original sizes")
        if expanded:
            require([r["sites"],r["savings"]]==expanded[:2],"expanded result "+path)
        elif prior and prior[0]=="right":
            require(r["sites"]==prior[1] and r["savings"]==prior[3],"right result "+path)
        elif prior:
            exceptions[path]=dict(earlier_sample=prior[3],native_recent=r["savings"],sites=r["sites"])
        else:
            require(r["sites"]==0 and not any(r["savings"]),"previously retained "+path)
    total=sum(r["decision"]["original_bytes"] for r in rows)
    saved=sum(r["decision"]["saved_bytes"] for r in rows)
    require(total==previous["original_bytes"] and sum(r["decision"]["products"] for r in rows)==564,"product totals")
    require(batch["saved_bytes"]-saved==sum(sum(v["earlier_sample"])-sum(v["native_recent"])
                                           for v in exceptions.values()),"method delta")
    return dict(schema="hepta.experimental.hia.native-size-corpus.v1",revision=BASE,pinned_matrix=INDEX,
                operator=IMAGE,checker=CHECKER,compiler=COMPILER,recent_receipt=RECENT,batch_receipt=BATCH,
                sources=len(rows),products=564,selected_sources=len(selected),
                strictly_smaller_products=sum(r["decision"]["products"] for r in selected),
                proposals=sum(r["sites"] for r in rows),selected_sites=sum(r["sites"] for r in selected),
                selected_by_route=Counter(r["route"] for r in selected),
                selected_by_surface=Counter(r["surface"] for r in selected),
                no_sites=sum(r["sites"]==0 for r in rows),original_bytes=total,selected_bytes=total-saved,
                saved_bytes=saved,prior_policy_saved_bytes=batch["saved_bytes"],
                forgone_bytes=batch["saved_bytes"]-saved,earlier_sample_comparisons=exceptions,
                cost=sum((r["cost"] for r in rows),Counter()),ordered_checks=digest(wire(rows)),
                drivers={n:digest((HERE/n).read_bytes()) for n in
                         ("native_size.py","native_size.hia.inc","native_size.sh","native_size_corpus.py",
                          "recent.hia.inc","commute.hepta","commute.py","size_batches.py","commute_size.py",
                          "size_remaining.py","rename.py","rename_corpus.py","bridge.py")},
                inputs_executed=False,products_loaded=False,writes_sources=False,products_written=False,
                backend_equivalence_proved=False,speedup_claimed=False)


if __name__=="__main__":
    start=time.perf_counter()
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ("root","tool","checker","compiler"):
        parser.add_argument(name,type=Path)
    parser.add_argument("--inputs",type=Path)
    parser.add_argument("--references",type=Path,default=HERE.parent/"hia_agent_audit")
    parser.add_argument("--jobs",type=int,choices=range(1,5),default=2)
    arg=parser.parse_args()
    paths=arg.root,arg.inputs or arg.root,arg.references,arg.tool,arg.checker,arg.compiler
    output=run(*(p.resolve(strict=True) for p in paths),arg.jobs)
    print(json.dumps(output,indent=2,sort_keys=True),flush=True)
    used=[resource.getrusage(key) for key in (resource.RUSAGE_SELF,resource.RUSAGE_CHILDREN)]
    print(json.dumps(dict(jobs=arg.jobs,wall_seconds=time.perf_counter()-start,
                          user_seconds=sum(r.ru_utime for r in used),
                          system_seconds=sum(r.ru_stime for r in used))),file=sys.stderr)
