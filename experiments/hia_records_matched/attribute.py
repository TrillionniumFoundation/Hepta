"""Reconcile whole-route elapsed gaps and locate per-source child CPU costs."""
import argparse
from collections import defaultdict
import csv
from hashlib import sha256
import json
from pathlib import Path
import runpy


HERE=Path(__file__).resolve().parent
A=runpy.run_path(str(HERE/"analyze.py"))
need=A["need"]
STAGES=("planner","reader","records","writer","total")


def source_rows(folder):
    result=defaultdict(lambda:[0,0,0,0,0,0])
    for block in range(2):
        with (folder/f"flow-{block}.csv").open(newline="") as f:
            for row in csv.DictReader(f):
                need(int(row["block"])==block,"block")
                key=int(row["rank"]),row["route"]
                values=result[key]
                stage=int(row["stage"])
                values[stage]+=int(row["wall_ns"])
                if stage==1:
                    values[5]+=int(row["user_us"])+int(row["system_us"])
    return result


def compare(a,b,inventory,passes):
    totals={stage:0 for stage in STAGES}
    cpu=0
    sources=[]
    for rank,source in enumerate(inventory):
        differences=[x-y for x,y in zip(a[rank],b[rank],strict=True)]
        for stage,delta in zip(STAGES,differences[:5],strict=True):
            totals[stage]+=delta
        cpu+=differences[5]
        sources.append(dict(source=source["name"],input_bytes=source["bytes"],
                            reader_slices=sum(step[0]==1 for step in source["requests"]),
                            reader_cpu_us=differences[5],reader_wall_ns=differences[1],
                            route_wall_ns=differences[4]))
    totals["other"]=totals["total"]-sum(totals[k] for k in STAGES[:4])
    sources.sort(key=lambda r:(-r["reader_cpu_us"],r["source"]))
    return dict(passes=passes,wall_ns=totals,reader_cpu_us=cpu,
                mean_wall_ms={key:round(n/passes/1e6,4) for key,n in totals.items()},
                mean_reader_cpu_ms=round(cpu/passes/1000,4),by_reader_cpu=sources)


def aggregate(first,second,flow):
    by_source=defaultdict(lambda:[0,0,0,0,0,0])
    inventory=None
    receipts=[]
    for folder,repeat in ((first,False),(second,True)):
        summary=A["analyze"](folder,flow,repeat=repeat)
        need(summary["pooled"]["commands"]==66240 and summary["pooled"]["workspaces"]==8928,"samples")
        raw=(folder/"matched.json").read_bytes()
        data=json.loads(raw)
        receipts.append(sha256(raw).hexdigest())
        if inventory is not None:
            need(inventory==data["inventory"] and images==data["images"],"unmatched build or sources")
            need(end<=data["blocks"][0]["start"],"overlap")
        inventory,images=data["inventory"],data["images"]
        end=data["blocks"][1]["finish"]
        for key,values in source_rows(folder).items():
            for i,v in enumerate(values):
                by_source[key][i]+=v
    routes={name:[by_source[k,name] for k in range(len(inventory))] for name in data["routes"]}
    need(len(routes)==6 and all(min(row)>0 and sum(row[:4])<=row[4] for rows in routes.values() for row in rows),
         "stage coverage")
    return dict(schema="hia.workspace.matched-gaps.v1",reports=receipts,
                hia_minus_rust=compare(routes["hia"],routes["rust"],inventory,48),
                hia_minus_cpp=compare(routes["hia"],routes["cpp"],inventory,48))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--first",type=Path,default=HERE)
    p.add_argument("--second",type=Path,default=HERE/"repeat")
    p.add_argument("--flow",type=Path,default=HERE.parent/"hia_records_flow")
    print(json.dumps(aggregate(**vars(p.parse_args())),sort_keys=True,indent=2))
