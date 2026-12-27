"""Check data, layout rotation and per-batch checksums without executing recorded code."""
import json, sys, runpy
from collections import Counter
from pathlib import Path
from statistics import median
from types import SimpleNamespace

HERE=Path(__file__).resolve().parent
m=SimpleNamespace(**{k:v for k,v in runpy.run_path(str(HERE/"bench.py")).items() if not k.startswith("_")})

def verify(lanes):
    raw=(HERE/f"feedback-{lanes}.json").read_bytes()
    d=json.loads(raw)
    cpus=d["cpus"]
    assert len(cpus)==len(set(cpus))==2 and d["schema"]=="hia.u64.feedback.v1" and d["lanes"]==lanes
    assert d["driver"]==m.digest((HERE/"bench.py").read_bytes()) and d["measure"]==m.digest(m.C)
    assert (d["flags"],d["calls"],d["schedule"])==(m.core.FLAGS,262144,12)
    assert (d["proof"],d["campaign"],d["selected"])==(m.core.PROOF,m.core.CAMPAIGN,m.resolved.PIN)
    assert len(d["layouts"])==3 and d["mode"]=="resolved"
    pre,proof,checks=m.prepare(lanes)
    assert len(checks)==47
    results={}
    for cpu in cpus:
        trials=[[] for _ in proof]
        switches=0
        for l,layout in enumerate(d["layouts"]):
            order,header,asm,bodies=m.sources(pre,proof,l)
            assert layout["layout"]==l and layout["header"]==m.digest(header) and layout["assembly"]==m.digest(asm)
            assert layout["image"]["bodies"]==len(bodies)==141 and layout["image"]["stride"]==256
            assert [v["cpu"] for v in layout["runs"]]==(cpus if l!=1 else cpus[::-1])
            rows,=[v["rows"] for v in layout["runs"] if v["cpu"]==cpu]
            assert len(rows)==3*len(order)
            for j,(i,*keys) in enumerate(order):
                sample={}
                for k,(t,ii,kk,wall,thread,cs,total) in zip(keys,rows[3*j:3*j+3],strict=True):
                    assert (j,i,k)==(t,ii,kk) and checks[i]==total and min(wall,thread)>0 and cs>=0
                    switches+=cs>0
                    sample[k]=(wall,thread)
                trials[i].append(sample)
        pairs={}
        for item,case in zip(proof,trials,strict=True):
            assert len(case)==36 and set(Counter(tuple(x) for x in case).values())=={6}
            pairs[item["name"]]={lang:[median(x[0][metric]/x[k][metric] for x in case) for metric in (0,1)]
                                 for k,lang in ((1,"rust"),(2,"cpp"))}
        results[str(cpu)]=dict(switched_batches=switches,per_function=pairs,
                   median={lang:[round(median(v[lang][metric] for v in pairs.values()),6) for metric in (0,1)]
                           for lang in ("rust","cpp")})
    both={}
    for lang in ("rust","cpp"):
        a,b=(v["per_function"] for v in results.values())
        both[lang]=dict(lower_by_5pct=[n for n in a if max(a[n][lang][0],b[n][lang][0])<0.95],
                        higher_by_5pct=[n for n in a if min(a[n][lang][0],b[n][lang][0])>1.05])
    return dict(lanes=lanes,column_order=["wall","thread"],ratios=results,both=both,
                machine=d["machine"],timed_batches=10152,timed_calls=10152*262144,file=m.digest(raw))

if __name__=="__main__":
    print(json.dumps([verify(n) for n in (1,8)],sort_keys=True,indent=2))
