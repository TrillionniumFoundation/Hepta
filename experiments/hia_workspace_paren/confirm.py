"""Separate grouped-only follow-up on the four HIA compact list implementations."""
import argparse
from collections import Counter
import csv
from datetime import datetime
from io import StringIO
import json
from pathlib import Path
import random
import runpy

HERE=Path(__file__).resolve().parent
A=runpy.run_path(str(HERE/"analyze.py"))
L,F,S,need,digest,pin=(A[k] for k in ("L","F","S","need","digest","pin"))
bind=L["bind"]
ROUTES={key+"_four":("plan_fused",key,"lanes_short","wave") for key in ("paren","digits","types","listed")}
observer=bind(L["observer"],ROUTES=ROUTES,BASES=())
manifest=bind(L["manifest"],ROUTES=ROUTES)


def schedule(block):
    rng=random.Random(24437+block)
    for turn in range(8):
        order=list(range(62))
        rng.shuffle(order)
        for rank in order:
            keys=[tuple(ROUTES)[(rank+turn+block+i)%4] for i in (0,1,3,2)]
            yield turn,rank,keys


def run(base,root,build):
    raw=(base/"pairs.json").read_bytes()
    pairs=json.loads(raw)
    original=json.loads(pin(build/"build.json",pairs["build"]))
    inventory,_=L["validate"](original)
    L["manifest"](pairs,inventory)
    out=base/"followup"
    src=digest(Path(__file__).read_bytes())
    measure=bind(L["workspace"],ROUTES=ROUTES,schedule=schedule,observer=observer)
    measure(root,build,out,pairs["blocks"][1]["cpus"])
    pin(Path(__file__),src)
    doc=dict(schema="hia.workspace.listed-followup.v1",driver=src,previous=digest(raw),
             pairs=digest((out/"pairs.json").read_bytes()))
    (out/"run.json").write_text(json.dumps(doc,indent=2,sort_keys=True)+"\n")


def read(raw,index,inventory):
    stream=csv.reader(StringIO(raw.decode("ascii")))
    need(tuple(next(stream))==F["COLUMNS"],"columns")
    slots,neighbors=Counter(),Counter()
    measured=[]
    for turn,rank,names in schedule(index):
        stages=[r[0] for r in inventory[rank]["requests"]]
        stages=stages[:stages.index(3)+stages.count(3)//4]+[4]
        for pos,key in enumerate(names):
            slots[rank,key,pos]+=1
            if pos:
                neighbors[rank,names[pos-1],key]+=1
            elapsed=0
            for j,stage in enumerate(stages):
                row=next(stream,None)
                need(row and len(row)==14 and row[:7]==list(map(str,(index,turn,rank,pos,key,stage,j))),
                     "follow-up schedule")
                values=list(map(int,row[7:]))
                need(min(values)>=0 and values[0]>0,"timings")
                if stage==4:
                    need(values[0]>=elapsed,"elapsed")
                else:
                    elapsed+=values[0]
                measured.append((index,turn,rank,key,stage,values))
    need(next(stream,None) is None and len(measured)==10560 and len(slots)==62*16 and
         len(neighbors)==62*12 and set(neighbors.values())==set(slots.values())=={2},"schedule balance")
    return measured


def analyze(base):
    folder=base/"followup"
    doc=json.loads((folder/"run.json").read_bytes())
    need(doc["schema"]=="hia.workspace.listed-followup.v1","schema")
    pin(Path(__file__),doc["driver"])
    main=json.loads(pin(base/"pairs.json",doc["previous"]))
    pairs=json.loads(pin(folder/"pairs.json",doc["pairs"]))
    previous=json.loads((base/"isolated/pairs.json").read_bytes())
    need(previous["pairs"]==doc["previous"] and
         datetime.fromisoformat(previous["blocks"][-1]["finish"])<=datetime.fromisoformat(pairs["blocks"][0]["start"]),
         "after primary trial")
    inventory,_=L["validate"](json.loads(pin(base/"build.json",pairs["build"])))
    L["manifest"](main,inventory)
    manifest(pairs,inventory)
    need(all(main[k]==pairs[k] for k in ("cpu","siblings","build","groups","code")) and
         [v["cpus"] for v in main["blocks"]]==[v["cpus"] for v in pairs["blocks"]],"same hardware and images")
    blocks=[]
    for i,block in enumerate(pairs["blocks"]):
        raw=S["stream"](folder,i)
        need(digest(raw)==block["sha256"],"follow-up digest")
        blocks.append(read(raw,i,inventory))
    def summarize(rows):
        return S["summarize"](rows,"paren_four",("digits_four","types_four","listed_four"))
    return dict(blocks=[summarize(b) for b in blocks],pooled=summarize(blocks[0]+blocks[1]))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("base",type=Path)
    p.add_argument("--run",nargs=2,type=Path,metavar=("ROOT","BUILD"))
    args=p.parse_args()
    base=args.base.resolve()
    if args.run:
        run(base,*(p.resolve() for p in args.run))
    print(json.dumps(analyze(base),sort_keys=True,indent=2))
