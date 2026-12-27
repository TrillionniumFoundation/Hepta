"""Reconstruct every order and expected result. Only arithmetic oracles run during review."""
from collections import Counter
from pathlib import Path
from statistics import median
from types import SimpleNamespace
import json, runpy, sys

HERE=Path(__file__).resolve().parent
t=SimpleNamespace(**{k:v for k,v in runpy.run_path(str(HERE/"trial.py")).items() if not k.startswith("_")})
p=t.P
def load(lanes):
    raw=(HERE/f"context-{lanes}.json").read_bytes()
    a=json.loads(raw)
    assert a["schema"]=="hia.u64.context-trial.v1" and a["protocol"]==t.PIN and a["columns"]==p["columns"]
    assert a["wrapper"]==t.digest((HERE/"trial.py").read_bytes()) and a["body_choices"]==t.m.PIN
    assert a["driver"]==t.digest(t.m.BENCH.read_bytes()) and a["measure"]==t.digest(t.b.C)
    assert (a["calls"],a["schedule"],a["cpus"],a["lanes"])==(p["iterations"],p["rounds"],p["logical_cpus"],lanes)
    assert len(a["layouts"])==p["layouts"] and a["flags"]==t.c.FLAGS
    t.bind()
    pre,proof,checks=t.b.prepare(lanes)
    assert len(proof)==len(checks)==47
    cpus=p["logical_cpus"]
    data={}
    for cpu in cpus:
        values=[[] for _ in proof]
        switches=0
        for l,layout in enumerate(a["layouts"]):
            schedule,header,asm,bodies=t.b.sources(pre,proof,l)
            assert layout["layout"]==l and layout["header"]==t.digest(header) and layout["assembly"]==t.digest(asm)
            assert layout["image"]["bodies"]==len(bodies)==141 and layout["image"]["stride"]==256
            assert [v["cpu"] for v in layout["runs"]]==(cpus if l!=1 else cpus[::-1])
            rows,=[r["rows"] for r in layout["runs"] if r["cpu"]==cpu]
            assert len(rows)==3*len(schedule)
            for i,(idx,*order) in enumerate(schedule):
                v={}
                for k,(j,n,col,ns,thread,cs,answer) in zip(order,rows[3*i:3*i+3],strict=True):
                    assert (i,idx,k)==(j,n,col) and min(ns,thread)>0 and cs>=0 and answer==checks[n]
                    switches+=cs>0
                    v[k]=(ns,thread)
                values[idx].append(v)
        by_name={}
        for obj,measurements in zip(proof,values,strict=True):
            freq=Counter(tuple(v) for v in measurements)
            assert len(freq)==6 and set(freq.values())=={6}
            by_name[obj["name"]]={p["columns"][k]:[median(a[0][j]/a[k][j] for a in measurements)
                                                   for j in (0,1)] for k in (1,2)}
        data[str(cpu)]=dict(cases=by_name,switched=switches)
    return dict(lanes=lanes,source=t.digest(raw),data=data,machine=a["machine"])

def main():
    runs=[load(n) for n in p["lanes"]]
    result={}
    passed=[]
    for cpu in map(str,p["logical_cpus"]):
        vals={};affected={}
        for run in runs:
            n=str(run["lanes"])
            changed=set(p["selected"][n])^set(p["static"])
            for name,row in run["data"][cpu]["cases"].items():
                vals[n+"/"+name]=row
                if name in changed:
                    affected[n+"/"+name]=row
        assert len(affected)==4 and len(vals)==94
        controls=[r for k,r in vals.items() if k not in affected]
        metric=lambda rows,col:median(x[col][0] for x in rows)
        primary=metric(affected.values(),"static")
        control=metric(controls,"static")
        condition=(primary<=p["threshold"] and p["identical_controls"][0]<=control<=p["identical_controls"][1])
        passed.append(condition)
        result[cpu]=dict(primary=primary,control=control,affected=affected,criterion=condition,
                         all_static=metric(vals.values(),"static"),all_prior=metric(vals.values(),"prior"))
    return dict(protocol=t.PIN,calibration_sha256=p["calibration_sha256"],
                status="PASS" if sum(passed)>=p["required_cpus"] else "HOLD",
                ratios=result,order=["wall","thread"],runs=runs)

if __name__=="__main__":
    print(json.dumps(main(),sort_keys=True,indent=2))
