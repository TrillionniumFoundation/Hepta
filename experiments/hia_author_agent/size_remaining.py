# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Reconcile the selected ledger and measure every remaining distinct-operand single-site proposal."""
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path
import resource
import sys
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from commute import IMAGE, RULES, certify
from commute_size import COMPILER, compile_bytes, process
from rename import digest, pinned, require, wire
from rename_corpus import BASE, INDEX, inventory

FIRST = "9494d50f9715fea9b0241c99e4a04574819fb86b1b90a545339b1c340c17e3d6"
SIZE = "70aa2d7b3c6991ad2016191e27e2d024fb67a8d0c0cdb37e67fa0f2001d665b2"


def verify(records):
    previous = json.loads(pinned(HERE/"commute-586d7e1.json",FIRST))
    report = json.loads(pinned(HERE/"commute-size-586d7e1.json",SIZE))
    for name,pin in report["drivers"].items():
        pinned(HERE/name,pin)
    first = report["attempts"]["first"]
    require(first["product_deltas"] == previous["whole_product_byte_deltas"] and
            first["attempted"] == previous["exact_changed_modules"] and
            first["compared_products"] == previous["compared_products"], "prior proposals")
    require(previous["revision"] == report["revision"] == BASE and
            previous["pinned_matrix"] == report["pinned_matrix"] == INDEX, "reference identity")
    improved = report["improved"]
    expected = {r[0]:r for r in records}
    sums, methods, routes, surfaces = Counter(),Counter(),Counter(),Counter()
    for name, (method, count, old, savings) in improved.items():
        _,_,surface,_,route,products = expected[name]
        require(method in report["attempts"] and 1 <= count <= 16 and
                len(savings) == len(products) and min(savings) > 0 and sum(savings) < old, name)
        sums.update(selected_sites=count, saved_bytes=sum(savings), strictly_smaller_products=len(savings))
        methods[method] += 1
        routes[route] += 1
        surfaces[surface] += 1
    require(all(report[k] == v for k,v in sums.items()) and len(improved) == report["selected_sources"] and
            report["selected_bytes"] + report["saved_bytes"] == report["original_bytes"] and
            report["selected_by_surface"] == surfaces and report["selected_by_route"] == routes and
            report["selected_by_method"] == dict(methods,original=len(records)-len(improved)), "selection ledger")
    attempts = report["attempts"].values()
    cost = report["cost"]
    require(cost["core_swap_checks"] == sum(d["attempted"] for d in attempts) and
            cost["native_swap_calls"] == 2 * cost["core_swap_checks"] and
            cost["compiler_calls"] == report["original_products"] + cost["raw_refusals"] +
            sum(d["compared_products"] for d in attempts), "cost")
    return report,previous


def scan(job):
    root, inputs, checker, compiler, record = job
    sys.path.insert(0,str(root))
    from hepta.hia_agent_assembly import assemble_program
    path,pin,_,status,_,products = record
    raw = pinned(inputs/path,pin)
    original = process((*job,False))
    require(original["chosen"] == "original", "unexpected previous improvement")
    sizes = [p["bytes"] for p in original["products"]]
    incumbent = sizes
    proposal = None
    doc = assemble_program(raw).as_dict()
    checks = []
    cost = Counter()
    for fn in doc["functions"]:
        for block in fn["blocks"]:
            for op in block["ops"]:
                if op["op"] not in RULES or op["args"][0] == op["args"][1]:
                    continue
                site = dict(function=fn["name"],block=block["id"],output=op["out"][0]["name"])
                candidate,proof = certify(checker,raw,pin,[site])
                require(proof["all_other_core_fields_unchanged"] and proof["exact_source_inverse"],path)
                cost.update(core_swap_checks=1,native_swap_calls=2,native_input_bytes=2*(48+len(raw)),
                            native_output_bytes=2*len(raw),swap_sites=1)
                if status:
                    require(compile_bytes(compiler,candidate) == (status,b""), "unwrapped refusal " + path)
                    cost.update(compiler_calls=1,raw_refusals=1,compiler_input_bytes=len(candidate))
                new = []
                identities = []
                for prefix,_,*suffix in products:
                    request = prefix.encode()+candidate+"".join(suffix).encode()
                    code,image = compile_bytes(compiler,request)
                    require(code == 0, "backend refusal "+path)
                    new.append(len(image))
                    identities.append(digest(image))
                    cost.update(compiler_calls=1,compiler_input_bytes=len(request),compiler_output_bytes=len(image))
                deltas = [a-b for a,b in zip(new,sizes,strict=True)]
                if all(a < b for a,b in zip(new,incumbent,strict=True)):
                    incumbent = new
                    proposal = site
                checks.append([site,digest(wire(proof)),identities,deltas])
    attempts = original["tries"]
    verdict = "no_sites" if not attempts else "+".join(t["verdict"] for t in attempts)
    require(bool(attempts) == bool(checks), "eligibility")
    deltas = Counter(str(d) for c in checks for d in c[-1])
    record = dict(prior=verdict, original_bytes=sizes, sites=len(checks), deltas=deltas)
    if proposal is not None:
        record.update(winning_site=proposal, savings=[n-m for n,m in zip(sizes,incumbent,strict=True)])
    return path,record,digest(wire([original,checks])),original["cost"],cost


def run(root,inputs,refs,checker,compiler,jobs):
    pinned(checker,IMAGE)
    pinned(compiler,COMPILER)
    records=inventory(refs)
    report,previous=verify(records)
    todo=[(root,inputs,checker,compiler,r) for r in records if r[0] not in report["improved"]]
    with ProcessPoolExecutor(max_workers=jobs) as pool:
        results=list(pool.map(scan,todo))
    data={r[0]:r[1] for r in results}
    require(len(data) == report["kept_original"] and
            [k for k,v in data.items() if not v["sites"]] == previous["unchanged"] and
            sum(r[2] for r in report["improved"].values())+
            sum(sum(r["original_bytes"]) for r in data.values()) == report["original_bytes"], "coverage")
    pinned(checker,IMAGE)
    pinned(compiler,COMPILER)
    savings=sum(sum(r.get("savings",[])) for r in data.values())
    return dict(schema="hepta.experimental.hia.size-remaining.v1",revision=BASE,pinned_matrix=INDEX,
                prior_proposals=FIRST, prior_selection=SIZE, remaining=len(data),
                prior_outcomes=Counter(r["prior"] for r in data.values()),
                single_site_checks=sum(r["sites"] for r in data.values()),
                product_deltas=sum((r["deltas"] for r in data.values()),Counter()),
                additional_sources=sum("winning_site" in r for r in data.values()),additional_savings=savings,
                replay_cost=sum((r[3] for r in results),Counter()),single_site_cost=sum((r[4] for r in results),Counter()),
                ordered_checks=digest(wire([r[2] for r in results])),sources=data,
                driver=digest(Path(__file__).read_bytes()),inputs_executed=False,products_loaded=False,
                writes_sources=False,backend_equivalence_proved=False,speedup_claimed=False)


if __name__ == "__main__":
    start=time.perf_counter()
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ("root","checker","compiler"):
        parser.add_argument(name,type=Path)
    parser.add_argument("--inputs",type=Path)
    parser.add_argument("--references",type=Path,default=HERE.parent/"hia_agent_audit")
    parser.add_argument("--jobs",type=int,choices=range(1,5),default=2)
    arg=parser.parse_args()
    paths=(arg.root,arg.inputs or arg.root,arg.references,arg.checker,arg.compiler)
    result=run(*(p.resolve(strict=True) for p in paths),arg.jobs)
    print(json.dumps(result,indent=2,sort_keys=True))
    used=[resource.getrusage(key) for key in (resource.RUSAGE_SELF,resource.RUSAGE_CHILDREN)]
    print(json.dumps(dict(jobs=arg.jobs, wall_seconds=time.perf_counter()-start,
                          user_seconds=sum(r.ru_utime for r in used),
                          system_seconds=sum(r.ru_stime for r in used))),file=sys.stderr)
