"""Verify all command identities, schedule positions and paired workspace timings."""
import argparse
from collections import Counter
import csv
from datetime import datetime
from io import StringIO
import json
from pathlib import Path
import runpy

HERE=Path(__file__).resolve().parent
M=runpy.run_path(str(HERE/"measure.py"))
N,F,ROUTES,pin,need,digest=(M[k] for k in ("N","F","ROUTES","pin","need","digest"))
A=N["A"]


def metadata(doc):
    pin(HERE/"measure.py",doc["code"])
    need(doc["schema"]=="hia.reader.direct-pairs.v1" and doc["cpu"],"header")
    need(doc["routes"]=={k:list(v) for k,v in ROUTES.items()},"command bindings")
    need(doc["profile"]==dict(frames=71,lines=208762,assignments=148119,two_space_v=142840,
                              const=61961,call=23335,**{"int.cast":13295}),"frame profile")
    first,last=doc["blocks"]
    need(len(set(last["cpus"]))==2 and set(last["cpus"])<set(first["cpus"]),"affinity")
    groups=[{int(k) for k in v.split(",")} for v in doc["siblings"]]
    need(len(groups)==2 and groups[0].isdisjoint(groups[1]) and
         all(cpu in g for cpu,g in zip(last["cpus"],groups)),"separate cores")
    previous=None
    for block,record in enumerate(doc["blocks"]):
        begin,end=(datetime.fromisoformat(record[k]) for k in ("start","finish"))
        need(block==record["block"] and begin.tzinfo and begin<end and
             (not previous or previous<=begin),"timestamps")
        need(sorted(set(record["cpus"]))==record["cpus"],"CPU identities")
        need(all(len(record[k])==3 and min(record[k])>=0 for k in ("before","after")),"load")
        previous=end


def read(raw,block,inventory):
    rows=csv.reader(StringIO(raw.decode("ascii")))
    need(tuple(next(rows))==F["COLUMNS"],"header")
    slots,pairs=Counter(),Counter()
    out=[]
    for turn,rank,names in M["schedule"](block):
        stages=[r[0] for r in inventory[rank]["requests"]]+[4]
        for pos,name in enumerate(names):
            slots[rank,pos,name]+=1
            if pos:
                pairs[rank,names[pos-1],name]+=1
            running=0
            for i,stage in enumerate(stages):
                row=next(rows,None)
                key=[block,turn,rank,pos,name,stage,i]
                need(row and len(row)==14 and row[:7]==list(map(str,key)),"command order")
                values=list(map(int,row[7:]))
                need(min(values)>=0 and values[0]>0,"counters")
                if stage==4:
                    need(values[0]>=running,"workspace duration")
                else:
                    running+=values[0]
                out.append((block,turn,rank,name,stage,values))
    need(next(rows,None) is None and len(out)==522*6*12,"coverage")
    need(len(slots)==62*36 and len(pairs)==62*30 and
         set(slots.values())==set(pairs.values())=={2},"balance")
    return out


def summarize(rows):
    compare=A["summarize"]
    data=compare(rows,"fused",("lines","direct"))
    pairs={"lines/fused":data["paired"]["lines"],"direct/fused":data["paired"]["direct"]}
    for baseline in ("combined","lines","rust","cpp"):
        pairs["direct/"+baseline]=compare(rows,baseline,("direct",))["paired"]["direct"]
    data["paired"]=pairs
    return data


def analyze(folder):
    doc=json.loads((folder/"pairs.json").read_bytes())
    metadata(doc)
    build=json.loads(pin(folder/"build.json",doc["build"]))
    inventory,_=M["validate"](build)
    controls=build["controls"]
    need(controls["lanes"]==dict(counts={"0":664,"2":1691},
         transcript="ba76d0bab653fe19f52365ac7521090e94cb24edb8b0bec7c3eac3f01af80321"),"lane controls")
    need(controls["lane_vm"]==dict(cases=309,
         transcript="37853ef8464a640f28651e290cbed43b75c1fbdba47769c8fd3ab0273e941ea6"),"lane VM")
    blocks=[]
    for i,record in enumerate(doc["blocks"]):
        raw=A["stream"](folder,i)
        need(digest(raw)==record["sha256"],"timing identity")
        blocks.append(read(raw,i,inventory))
    return dict(blocks=[summarize(block) for block in blocks],pooled=summarize(blocks[0]+blocks[1]))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--records",type=Path,default=HERE)
    print(json.dumps(analyze(p.parse_args().records),sort_keys=True,indent=2))
