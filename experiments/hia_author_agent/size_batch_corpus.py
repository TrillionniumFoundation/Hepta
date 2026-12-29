# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Revisit modules exceeding sixteen recent-result exchanges and compare against the earlier size winners."""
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
from commute_size import COMPILER, compile_bytes, decide, plans
from rename import digest,pinned,require,wire
from rename_corpus import BASE, INDEX, inventory
from size_batches import IMAGE, compose, recent_results
from size_remaining import SIZE,verify


def measure(task):
    root,inputs,checker,compiler,record,earlier,show = task
    sys.path.insert(0,str(root))
    from hepta.hia_agent_assembly import assemble_program
    path,pin,_,status,route,products = record
    raw=pinned(inputs/path,pin)
    program=assemble_program(raw)
    doc=program.as_dict()
    sites=recent_results(doc)
    result=dict(path=path,available=len(sites),route=route)
    if len(sites) <= 16:
        return result
    alternatives=dict(plans(doc))
    require(earlier is not None and earlier[0] in alternatives and
            len(alternatives[earlier[0]]) == earlier[1] and alternatives.get("right") == sites[:16],
            "earlier selection "+path)
    proposal=alternatives[earlier[0]]
    cost=Counter()
    def emit(text):
        outputs=[]
        if status:
            require(compile_bytes(compiler,text) == (status,b""),"unwrapped refusal "+path)
            cost.update(compiler_calls=1,raw_refusals=1,compiler_input_bytes=len(text))
        for prefix,expected,*suffix in products:
            packet=prefix.encode()+text+"".join(suffix).encode()
            code,product=compile_bytes(compiler,packet)
            require(code == 0 and (text != raw or digest(product) == expected),"route "+path)
            cost.update(compiler_calls=1,compiler_input_bytes=len(packet),compiler_output_bytes=len(product))
            outputs.append(dict(bytes=len(product),sha256=digest(product)))
        return outputs
    original=emit(raw)
    before=[r["bytes"] for r in original]
    variants=[]
    for requested in (proposal,sites):
        changed,proof=compose(checker,raw,pin,requested)
        require(proof["core_sha256"] == program.sha256 and proof["all_other_core_fields_unchanged"] and
                proof["exact_source_inverse"], "incorrect proposal")
        cost.update(proof["cost"])
        variants.append(dict(proof=proof,products=emit(changed)))
    prior,expanded=([p["bytes"] for p in r["products"]] for r in variants)
    require(sum(before) == earlier[2] and
            [a-b for a,b in zip(before,prior,strict=True)] == earlier[3],"earlier size "+path)
    verdict=decide(prior,expanded)
    result.update(original=original,prior=variants[0],expanded=variants[1],verdict=verdict,cost=cost,
                  saved_vs_original=[a-b for a,b in zip(before,expanded,strict=True)],
                  additional=[a-b for a,b in zip(prior,expanded,strict=True)])
    if show:
        result.update(expanded_source=changed.decode(),expanded_sites=sites,
                      selected_expanded=verdict=="smaller")
    return result


def run(root,inputs,refs,checker,compiler,jobs,path=None):
    pinned(checker,IMAGE)
    pinned(compiler,COMPILER)
    records=inventory(refs)
    previous,_=verify(records)
    if path is not None:
        records=[r for r in records if r[0]==path]
        require(len(records) == 1,"unknown path")
    tasks=[(root,inputs,checker,compiler,r,previous["improved"].get(r[0]),path is not None) for r in records]
    rows=[]
    with ProcessPoolExecutor(max_workers=jobs) as pool:
        for r in pool.map(measure,tasks):
            rows.append(r)
            if len(rows)%25 == 0:
                print(len(rows),r["path"],r["available"],sum(r.get("additional",[])),file=sys.stderr,flush=True)
    pinned(checker,IMAGE)
    pinned(compiler,COMPILER)
    require([r["path"] for r in rows] == [r[0] for r in records],"coverage")
    if path is not None:
        return rows[0]
    tested=[r for r in rows if "verdict" in r]
    gains=[r for r in tested if r["verdict"] == "smaller"]
    extra=sum(sum(r["additional"]) for r in gains)
    improved={r["path"]:[r["available"],r["saved_vs_original"],r["additional"]] for r in gains}
    require(all(min(r["additional"]) > 0 for r in gains),"strict gains")
    return dict(schema="hepta.experimental.hia.size-batch-corpus.v1",revision=BASE,pinned_matrix=INDEX,
                prior_ledger=SIZE,compiler=COMPILER,checker=IMAGE,sources=len(rows),
                all_right_positions=sum(r["available"] for r in rows),
                max_positions=max(r["available"] for r in rows),tested=len(tested),
                verdicts=Counter(r["verdict"] for r in tested),
                tested_products=sum(len(r["original"]) for r in tested),
                improved_sources=len(gains),improved_products=sum(len(r["original"]) for r in gains),
                expanded_exchanges=sum(r["available"] for r in gains),
                original_bytes=previous["original_bytes"],prior_bytes=previous["selected_bytes"],
                selected_bytes=previous["selected_bytes"]-extra,
                saved_bytes=previous["saved_bytes"]+extra,additional_savings=extra,
                selected_sites=previous["selected_sites"]+sum(r["available"]-previous["improved"][r["path"]][1]
                                                             for r in gains),
                cost=sum((r["cost"] for r in tested),Counter()),ordered_checks=digest(wire(rows)),
                improved_fields=["sites","savings_vs_original","additional_savings"],improved=improved,
                drivers={n:digest((HERE/n).read_bytes()) for n in
                         ("size_batches.py","size_batch_corpus.py","size_remaining.py","commute_size.py",
                          "commute_corpus.py","commute.py","commute.hepta","rename.py","rename_corpus.py")},
                inputs_executed=False,writes_sources=False,products_loaded=False,
                backend_equivalence_proved=False,speedup_claimed=False)


if __name__ == "__main__":
    start=time.perf_counter()
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ("root","checker","compiler"):
        parser.add_argument(name,type=Path)
    parser.add_argument("--inputs",type=Path)
    parser.add_argument("--references",type=Path,default=HERE.parent/"hia_agent_audit")
    parser.add_argument("--jobs",type=int,choices=range(1,5),default=2)
    parser.add_argument("--one",help="inspect an expanded candidate for one frozen inventory path")
    arg=parser.parse_args()
    paths=arg.root,arg.inputs or arg.root,arg.references,arg.checker,arg.compiler
    output=run(*(p.resolve(strict=True) for p in paths),arg.jobs,arg.one)
    print(json.dumps(output,sort_keys=True,separators=(",",":"),ensure_ascii=False),flush=True)
    used=[resource.getrusage(key) for key in (resource.RUSAGE_SELF,resource.RUSAGE_CHILDREN)]
    print(json.dumps(dict(jobs=arg.jobs,wall_seconds=time.perf_counter()-start,
                          user_seconds=sum(r.ru_utime for r in used),
                          system_seconds=sum(r.ru_stime for r in used))),file=sys.stderr)
