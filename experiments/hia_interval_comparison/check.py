"""Recreate C stdout for all measurements and recompute per-task paired ratios."""
from pathlib import Path
from statistics import median,quantiles
import json
import runpy
import struct
import sys

HERE = Path(__file__).resolve().parent
assert sys.flags.isolated and sys.dont_write_bytecode and __debug__
sys.path.insert(0,str(HERE))
import inputs

bench = runpy.run_path(str(HERE/"__main__.py"))
methods = bench["METHODS"]
sha = bench["sha"]
edge = HERE.parent/"hia_interval_source/EDGE_DOMAIN.json"
objects = json.loads((HERE.parent/"hia_interval_machine/objects.json").read_bytes())["objects"]
choices = json.loads((HERE.parent/"hia_interval_choices/objects.json").read_bytes())["objects"]
plans = {"linux":["p26","p27"],"arm":["arm23","armmax"]}
tables = [inputs.encode(i,edge) for i in (0,1)]
assert [sha(x[0]) for x in tables]==bench["STREAMS"]


def check(host):
    raw = json.loads((HERE/(host+".json")).read_bytes())
    files = {"driver.c","__main__.py","inputs.py","rules.rs","rules.cpp","EDGE_DOMAIN.json"}
    expected = {k:sha((edge if k=="EDGE_DOMAIN.json" else HERE/k).read_bytes()) for k in files}
    for osname,group in plans.items():
        name = "linux-x64" if osname=="linux" else "arm64-apple-macos13"
        expected[osname+".o"]=objects[name]["object_sha256"]
        for k,v in zip("ab",group,strict=True):
            expected[osname+"_"+k+".o"]=choices[v+"-"+name]["object_sha256"]
    assert raw["hashes"]==expected
    platform = "linux-x64" if host in "ab" else "arm64-apple-macos13"
    assert len(raw["builds"])==2 and len(raw["trials"])==4
    signatures={}
    builds={}
    for b in raw["builds"]:
        l=b["layout"]
        assert l in (0,1) and l not in builds
        code=b["code"]
        pos=[b["offsets"][m] for m in methods]
        assert sorted(pos,reverse=bool(l))==pos and len(set(pos))==7 and all(x%16==0 for x in pos)
        for m in methods:
            assert signatures.setdefault(m,code[m])==code[m]
        assert sha(bytes.fromhex(code[methods[0]]))==objects[platform]["text_sha256"]
        targets=plans["linux" if host in "ab" else "arm"]
        for m,leaf in zip(methods[1:3],targets,strict=True):
            assert sha(bytes.fromhex(code[m]))==choices[leaf+"-"+platform]["text_sha256"]
        builds[l]=b"".join(bytes.fromhex(code[m]) for m in methods)
    records={}
    calls=0
    for t in raw["trials"]:
        l,s=t["layout"],t["seed"]
        live=builds[l]
        plan=bench["schedule"](0,l,s)
        assert sha(bytes(x for p in plan for x in p))==t["schedule_sha256"]
        assert len(t["measurements"])==len(plan)==700
        out=bytearray(live)
        for i,((task,method),(wall,cpu)) in enumerate(zip(plan,t["measurements"])):
            ref=tables[s][1][task]
            assert wall>0 and cpu>0
            key=l,s,i//35,task,method
            assert key not in records
            records[key]=wall,cpu
            calls+=ref["calls"]
            out.extend(struct.pack("<4Q",wall,cpu,ref["calls"],ref["total"]))
        out.extend(live)
        assert sha(out)==t["raw_sha256"]
    stats={}
    for task,name in enumerate(inputs.TASKS):
        for c,clock in enumerate(("wall","cpu")):
            for v in (1,2):
                row=stats[str(v)+"-"+name+"-"+clock]={}
                for m in range(7):
                    if m==v:
                        continue
                    ratios=[records[l,s,r,task,v][c]/records[l,s,r,task,m][c]
                            for l in range(2) for s in range(2) for r in range(20)]
                    row[methods[m]]=dict(iqr=[round(x,5) for x in quantiles(ratios,n=4,method="inclusive")],
                        layout_median=[round(median(p),5) for p in (ratios[:40],ratios[40:])],
                        wins=sum(t<1 for t in ratios))
    assert len(records)==2800 and calls==1465817920
    return dict(calls=calls,blocks=len(records),stats=stats)


if __name__=="__main__":
    results={h:check(h) for h in "abcd"}
    assert results==json.loads((HERE/"metrics.json").read_bytes())
    print(json.dumps(dict(calls=sum(v["calls"] for v in results.values()),
                          blocks=sum(v["blocks"] for v in results.values()),hosts=len(results))))
