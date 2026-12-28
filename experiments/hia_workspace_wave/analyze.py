"""Reconstruct the grouped frame inventory and balanced paired schedules offline."""
import argparse
from collections import Counter, defaultdict
import csv
from datetime import datetime
from io import StringIO
import json
from pathlib import Path
import runpy
from statistics import median

HERE=Path(__file__).resolve().parent
M=runpy.run_path(str(HERE/"measure.py"))
N,F,ROUTES,BASES,pin,need,digest=(M[k] for k in ("N","F","ROUTES","BASES","pin","need","digest"))
A=N["A"]
GROUPS="cf2fc0979702aea44551f7c5145bcfc14a2b91ed6a7b34a50c16fb8a827c6f63"


def cpus(name):
    result=set()
    for part in name.split(","):
        values=list(map(int,part.split("-")))
        need(1<=len(values)<=2 and 0<=values[0]<=values[-1]<65536,"siblings")
        result.update(range(values[0],values[-1]+1))
    return result


def validate(data,inventory):
    pin(HERE/"measure.py",data["code"])
    need(data["schema"]=="hia.workspace.grouped-pairs.v1" and data["cpu"] and
         data["routes"]=={k:list(v) for k,v in ROUTES.items()},"route metadata")
    first,last=data["blocks"]
    a,b=map(cpus,data["siblings"])
    need(a.isdisjoint(b) and len(last["cpus"])==2 and last["cpus"][0] in a and last["cpus"][1] in b and
         set(last["cpus"])<set(first["cpus"]),"affinity")
    previous=None
    for i,block in enumerate(data["blocks"]):
        start,stop=[datetime.fromisoformat(block[k]) for k in ("start","finish")]
        need(block["block"]==i and start.tzinfo and start<stop and
             (not previous or previous<=start) and sorted(set(block["cpus"]))==block["cpus"],"block")
        need(all(len(block[k])==3 and min(block[k])>=0 for k in ("before","after")),"load")
        previous=stop
    groups=iter(data["groups"])
    totals=Counter()
    for rank,source in enumerate(inventory):
        writer=[row for row in source["requests"] if row[0]==3]
        count=len(writer)//4
        need(len(writer)==count*4 and count>0,"parts")
        for i in range(count):
            group=next(groups,None)
            size=sum(row[2] for row in writer[i::count])+32
            need(group is not None and group[:4]==[rank,writer[i][1],size,writer[i][3]]
                 and len(group)==5 and len(bytes.fromhex(group[4]))==32 and size<=1048576,"writer group")
            totals["old_requests"]+=4*group[1]
            totals["new_requests"]+=group[1]
            totals["new_responses"]+=size
            totals["old_responses"]+=size-32
            totals["max_reply"]=max(totals["max_reply"],size)
    need(next(groups,None) is None and len(data["groups"])==64,"group count")
    need(digest(json.dumps(data["groups"],separators=(",",":")).encode())==GROUPS,"grouped responses")
    return dict(totals)


def read(raw,block,inventory):
    rows=csv.reader(StringIO(raw.decode("ascii")))
    need(tuple(next(rows))==F["COLUMNS"],"header")
    slots,pairs=Counter(),Counter()
    measured=[]
    for turn,rank,names in M["schedule"](block):
        stages=[v[0] for v in inventory[rank]["requests"]]
        front=stages.index(3)
        short=stages[:front+stages.count(3)//4]
        for pos,key in enumerate(names):
            slots[rank,key,pos]+=1
            if pos:
                pairs[rank,names[pos-1],key]+=1
            elapsed=0
            for i,stage in enumerate((stages if key in BASES else short)+[4]):
                row=next(rows,None)
                need(row and len(row)==14 and row[:7]==list(map(str,(block,turn,rank,pos,key,stage,i))),
                     "physical command schedule")
                values=list(map(int,row[7:]))
                need(min(values)>=0 and values[0]>0,"counters")
                if stage==4:
                    need(values[0]>=elapsed,"total elapsed")
                else:
                    elapsed+=values[0]
                measured.append((block,turn,rank,key,stage,values))
    need(next(rows,None) is None and len(measured)==27264,"complete block")
    need(len(slots)==62*8*8 and len(pairs)==62*8*7 and set(slots.values())==set(pairs.values())=={1},"balance")
    return measured


def summarize(rows):
    result=A["summarize"](rows,"regular",())
    stages=A["STAGES"]
    passes=defaultdict(lambda:[0,0])
    files=defaultdict(list)
    for b,turn,rank,key,stage,values in rows:
        p=passes[b,turn,key,stages[stage]]
        p[0]+=values[0]
        p[1]+=values[1]+values[2]
        if stage==4:
            files[key,rank].append(values[0])
    compare=[(k+"_four",k) for k in BASES]
    compare+=[("regular_four",k) for k in ("direct_four","rust_four","cpp_four")]
    compare+=[("regular",k) for k in ("direct","rust","cpp")]
    for name,base in compare:
        values=result["paired"][name+"/"+base]=dict(files_faster=sum(median(files[name,i])<median(files[base,i])
                                                                     for i in range(62)))
        for stage in ("reader","writer","total"):
            items=[(a,passes[b,t,base,s]) for (b,t,k,s),a in passes.items() if k==name and s==stage]
            need(min(min(v) for item in items for v in item)>0,"elapsed and CPU")
            ratios=[a[0]/z[0] for a,z in items]
            values[stage]=dict(ratio=round(median(ratios),6),wins=sum(r<1 for r in ratios),passes=len(ratios),
                               saved_ms=round(median(z[0]-a[0] for a,z in items)/1e6,3),
                               cpu_ratio=round(median(a[1]/z[1] for a,z in items),6))
    return result


def analyze(folder):
    doc=json.loads((folder/"pairs.json").read_bytes())
    build=json.loads(pin(folder/"build.json",doc["build"]))
    inventory,_=M["validate"](build)
    pin(HERE/"writer.hepta",build["writer"])
    for lang,ext in (("cpp","cpp"),("rust","rs")):
        need(digest(M["D"]["G"][lang]())==build["native"][ext],"generated native source")
    transfer=validate(doc,inventory)
    blocks=[]
    for i,record in enumerate(doc["blocks"]):
        raw=A["stream"](folder,i)
        need(digest(raw)==record["sha256"],"CSV digest")
        blocks.append(read(raw,i,inventory))
    return dict(writer_bytes=transfer,blocks=[summarize(b) for b in blocks],pooled=summarize(blocks[0]+blocks[1]))


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder",type=Path)
    print(json.dumps(analyze(parser.parse_args().folder),sort_keys=True,indent=2))
