"""Standard library replay of receipts and a full independent 310-body reconstruction."""
from pathlib import Path
import sys,json,argparse
sys.path.insert(0,str(Path(__file__).resolve().parent))
import bridge as b
from bridge import need,sha,pretty,HERE
from pipeline import PINS


def load(name):
    raw=(HERE/(name+".json")).read_bytes()
    result=json.loads(raw)
    need(pretty(result)==raw,"canonical data")
    return result


def inventory(path,digest):
    folder=path.resolve(strict=True)
    raw=(folder/"SHA256SUMS").read_bytes()
    need(sha(raw)==digest,"prior inventory")
    for line in raw.decode().splitlines():
        pin,key=line.split("  ")
        p=folder/key
        need(p.resolve()==p and sha(p.read_bytes())==pin,"dependency identity")
    return folder


def general(case):
    import compose,offline,model
    raw,_=offline.load()
    doc=compose.snapshot(raw)
    sizes=case["split"]
    h=b.facts(doc)
    pages=compose.project(doc,sizes)
    wires=[model.wire(p) for p in pages]
    need(sha(raw)==case["source"] and sha(h)==case["facts"] and
         [sha(p) for p in wires]==case["assembly"]["pages"],"new projections from old bodies")
    summary,_,_=compose.analyze(raw,wires,sizes,"handoff")
    need(all(case["comparison"][k]==v for k,v in summary.items()),"independent replay")
    fs=doc["functions"]
    n=len(fs)
    byname={f["name"]:i for i,f in enumerate(fs)}
    edges=[(i,byname[op["attrs"]["function"]]) for i,f in enumerate(fs)
           for block in f["blocks"] for op in block["ops"] if op["op"]=="call"]
    outgoing={i:set() for i in range(n)}
    for i,j in edges:
        outgoing[i].add(j)
    closures=[compose.reach(outgoing,[i]) for i in range(n)]
    need(not any(i in closures[j] for i,j in edges if i!=j),"only singleton SCCs")
    bodies=[compose.size(f)[0] for f in fs]
    costs=[compose.size(compose.witness(f))[0] for f in fs]
    metrics=[]
    eligible=[]
    for i in range(1,n):
        a=[t for k,t in edges if k<i<=t]
        z=[t for k,t in edges if t<i<=k]
        left=4+sum(bodies[:i])+sum(costs[t] for t in set(a))
        right=4+sum(bodies[i:])+sum(costs[t] for t in set(z))
        imports=len(set(a+z))
        metrics.append([i,left,right,imports,0,len(a)+len(z)])
        if max(left,right)<=262144 and max(i,n-i)<=192:
            eligible.append([imports,max(left,right),i])
    observed=case["selection"]
    need(observed["all_metrics"]==sha(model.wire(metrics)) and min(eligible)[-1]==sizes[0] and
         len(eligible)==observed["within_bounds"] and observed["nearest"]==sorted(eligible)[:3],
         "all cut metrics")
    return dict(wire=sha(raw),replayed_bodies=n,all_cuts=n-1,eligible=len(eligible),
                instructions=summary["counts"]["instructions"])


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--composition-dir",type=Path,default=HERE.parent/"native-module-composition")
    p.add_argument("--fixups-dir",type=Path,default=HERE.parent/"native-module-call-fixups")
    opt=p.parse_args()
    prior=inventory(opt.composition_dir,"1486a560433974bc243c750f90e9b380e776d5bfc27407366bb4b2a46bd2b2dc")
    fix=inventory(opt.fixups_dir,b.PREVIOUS)
    sys.path.insert(0,str(prior))
    original=json.loads((prior/"audit.json").read_bytes())
    targets=json.loads((fix/"direct.json").read_bytes())
    observed,small,actual,graphs=[load(k) for k in ("observed","controls","actual","exhaustive")]
    identity=observed["program"]
    need(identity["sha256"]==b.KERNEL and identity["source"]==sha((HERE/"partition.hepta").read_bytes())
         and identity==small["program"]==actual["controller"]==graphs["program"],"controllers")
    need(all(observed[k] is False for k in ("whole_authority_issued","execution_authorized","object_loaded",
         "generated_object_invoked","thresholds_changed")) and observed["previous_inventory"]==b.PREVIOUS,
         "scope")
    proof=load("proof")
    need(proof["program"]==identity and not proof["global_proof"] and not proof["mutation_execution"]
         and proof["assume_exact_cut_costs"] and proof["assume_validated_records"],"local proof boundary")
    for f in ("match","pick","included"):
        for key,answer in [(f,"unsat"),(f+"_mutant","sat")]:
            row=proof["queries"][key]
            need((row["core"]==b.KERNEL)==(key==f) and row["z3"]==row["cvc5"]==answer
                 and row["smt2"].startswith("(set-logic QF_BV)") and row["smt2"].endswith("(check-sat)\n"),
                 "proof log "+key)
    summaries={}
    for k in ("general","control"):
        record=observed["records"][k]
        a=record["assembly"]
        info=record["comparison"]
        expected="E_HIA_LIMIT" if k=="general" else "accepted"
        need(record["whole_verdict"]==dict(wire=expected,dict=expected) and
             [record["facts"],record["scratch"],*a["pages"],record["receipt"],*a["inputs"]]==PINS[k],
             "bound chain")
        need(record["source"]==original[k]["whole"]==info["whole"] and
             info["flow"]==original[k]["flow"] and info["effects"]==original[k]["effects"]
             and info["differential"]==original[k]["differential"],"semantics")
        selected=record["selection"]
        size=record["split"]
        count=info["counts"]["crossing_calls"]
        need(selected["winner"]==[size[0],*record["nodes"],sum(len(p["imports"]) for p in info["sections"]),0,count]
             and selected["nearest"][0]==[selected["winner"][3],max(record["nodes"]),size[0]]
             and max(record["nodes"])<=262144 and max(size)<=192
             and sum(size)==info["counts"]["functions"]==selected["components"]
             and selected["blocked"]==0 and [p["sha256"] for p in info["sections"]]==a["pages"],
             "partition")
        old=targets["records"][k]["checked"]
        now=a["layout"]
        need(a["previous_inputs"]==[pin for pin,_ in targets["records"][k]["bindings"]]
             and a["unchanged_bytes"]==old["relocatable_bytes"]+old["text_bytes"]
             and now["counts"]["cross_calls"]==count and a["matched_whole_backend"]==(k=="control")
             and now["counts"]["core_calls"]==info["counts"]["calls"]==info["aliases"]["sites"]
             and all(old[key]==v for key,v in now.items() if key not in ("counts","dropped")),
             "static binding")
        summaries[k]=dict(split=size,nodes=record["nodes"],former_cross=old["counts"]["cross_calls"],
                          cross=count,matching_bytes=a["unchanged_bytes"],whole=expected)
    c=small["controls"]
    checks=actual["cases"]
    formal=[item for item in checks.values() if item["core"]=="accepted"]
    refused=[item for item in checks.values() if item["core"]!="accepted"]
    need(len(formal)==9 and all(item["hia"] in (25,27,28) for item in formal) and len(refused)==15
         and all(item["core"].startswith("E_HIA_") and item["hia"] is None for item in refused)
         and actual["previous_split"]["hia"]==25 and actual["pages"]==PINS["general"][2:4] and
         actual["object_emitted"] is False and actual["object_executed"] is False,"real negatives")
    need(len(c["split"])==18 and len(c["accept"])==10 and c["small"]["forced_status"]==25
         and c["unsplittable"]["winner"] is None and c["small"]["projection"]["blocked"]==1
         and small["mutants_invoked"] is False and small["emission"] is False,"negative controls")
    expected=dict(accepted_pages=176,accepted_pairs=88,all_reachable=256,blocked_cuts=384,
                  indivisible=168,unreachable=256)
    need(graphs["outcomes"]==expected and graphs["graphs"]==512 and graphs["emitted"] is False and
         graphs["executed_targets"] is False,"exhaustion")
    return dict(records=summaries,offline=general(observed["records"]["general"]),real_core_refusals=len(refused),
                admissible_alternates_denied=len(formal),stale_plan_denied=True,graphs=graphs["graphs"],
                control_receipts_only=True,local_queries=6,solvers_rerun=False,vm_rerun=False,execution=False)

if __name__=="__main__":
    sys.stdout.buffer.write(pretty(main()))
