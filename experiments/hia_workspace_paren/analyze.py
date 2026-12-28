"""Verify all physical calls and summarize paired pass times for the two experiments."""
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
L=runpy.run_path(str(HERE/"measure.py"))
A,F,need,pin,digest=(L[k] for k in ("A","F","need","pin","digest"))
S=A["A"]
NEW={
    "boundary":"c3bbadac619230475c8b558a08e9a69fccacf126300ddcde40f354de6eafdea6",
    "partial":"64f86e694aeac000632ae1ff06c00b3579dd7da967e139b267d2d512a3581c84",
}


def expected(block,inventory,isolated):
    if isolated:
        for step in L["isolated_order"](block):
            yield *step,[1]
        return
    for turn,rank,keys in L["schedule"](block):
        stages=[row[0] for row in inventory[rank]["requests"]]
        grouped=stages[:stages.index(3)+stages.count(3)//4]
        for slot,key in enumerate(keys):
            yield turn,rank,slot,key,(stages if key in L["BASES"] else grouped)+[4]


def read(raw,block,inventory,isolated):
    rows=csv.reader(StringIO(raw.decode("ascii")))
    need(tuple(next(rows))==F["COLUMNS"],"columns")
    slots,neighbors=Counter(),Counter()
    measured=[]
    for turn,rank,slot,key,stages in expected(block,inventory,isolated):
        slots[rank,key,slot]+=1
        if slot:
            neighbors[rank,previous,key]+=1
        previous=key
        elapsed=0
        for index,stage in enumerate(stages):
            row=next(rows,None)
            need(row and len(row)==14 and row[:7]==list(map(str,(block,turn,rank,slot,key,stage,index))),
                 "scheduled command")
            counters=list(map(int,row[7:]))
            need(min(counters)>=0 and counters[0]>0,"resources")
            if stage==4:
                need(counters[0]>=elapsed,"workspace time")
            else:
                elapsed+=counters[0]
            measured.append((block,turn,rank,key,stage,counters))
    n,files,count=(10,71,7100) if isolated else (8,62,22656)
    need(next(rows,None) is None and len(measured)==count,"row count")
    need(len(slots)==files*n*n and len(neighbors)==files*n*(n-1) and
         set(slots.values())==set(neighbors.values())=={1},"order balance")
    return measured


def summarize(rows,isolated):
    result=S["summarize"](rows,"paren",())
    passes=defaultdict(lambda:[0,0])
    files=defaultdict(list)
    for b,t,rank,k,stage,v in rows:
        sums=passes[b,t,k,stage]
        sums[0]+=v[0]
        sums[1]+=v[1]+v[2]
        if stage==(1 if isolated else 4):
            files[k,rank].append(v[0])
    if isolated:
        names=L["READERS"]
        compare=[(k,"paren") for k in names if k!="paren"]
        compare+=[("listed",k) for k in names if k not in ("listed","paren")]
        stages=(1,)
    else:
        names=L["ROUTES"]
        compare=[(a,b) for a in ("listed_four","paren_four") for b in names if a!=b]
        stages=(1,3,4)
    for key,base in compare:
        values=result["paired"][key+"/"+base]=dict(
            faster_inputs=sum(median(files[key,i])<median(files[base,i]) for i in range(71 if isolated else 62)))
        for stage in stages:
            raw=[(v,passes[b,t,base,s]) for (b,t,k,s),v in passes.items() if k==key and s==stage]
            need(raw and min(min(pair) for item in raw for pair in item)>0,"paired values")
            ratios=[left[0]/right[0] for left,right in raw]
            values[S["STAGES"][stage]]=dict(
                ratio=round(median(ratios),6),passes=len(raw),wins=sum(v<1 for v in ratios),
                saved_ms=round(median(right[0]-left[0] for left,right in raw)/1e6,3),
                cpu_ratio=round(median(left[1]/right[1] for left,right in raw),6))
    return result


def analyze(folder):
    raw=(folder/"pairs.json").read_bytes()
    pairs=json.loads(raw)
    build=json.loads(pin(folder/"build.json",pairs["build"]))
    inventory,_=L["validate"](build)
    for name,expected_digest in NEW.items():
        need(build["checks"][name]["transcript"]==expected_digest,"extra control transcript")
    transfer=L["manifest"](pairs,inventory)
    pin(HERE/"listed.hepta",build["sources"]["listed"][0])
    isolated=json.loads((folder/"isolated/pairs.json").read_bytes())
    need(isolated["schema"]=="hia.workspace.listed-slices.v1" and isolated["pairs"]==digest(raw) and
         isolated["readers"]==list(L["READERS"]) and len(isolated["blocks"])==2,"isolated reference")
    previous=datetime.fromisoformat(pairs["blocks"][-1]["finish"])
    for i,block in enumerate(isolated["blocks"]):
        start,end=[datetime.fromisoformat(block[k]) for k in ("start","finish")]
        need(block["block"]==i and previous<=start<end and block["cpus"]==pairs["blocks"][i]["cpus"],"block")
        need(all(len(block[k])==3 and min(block[k])>=0 for k in ("before","after")),"load")
        previous=end
    report=dict(writer_bytes=transfer)
    for key,data,path,solo in (("workspace",pairs,folder,False),("isolated",isolated,folder/"isolated",True)):
        blocks=[]
        for i,block in enumerate(data["blocks"]):
            raw=S["stream"](path,i)
            need(digest(raw)==block["sha256"],"trace digest")
            blocks.append(read(raw,i,inventory,solo))
        report[key]=dict(blocks=[summarize(b,solo) for b in blocks],
                         pooled=summarize(blocks[0]+blocks[1],solo))
    return report


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder",type=Path)
    print(json.dumps(analyze(p.parse_args().folder),sort_keys=True,indent=2))
