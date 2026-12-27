"""Recompute matched measurements and compare both matched and unchanged groups."""
from pathlib import Path
from collections import Counter
from statistics import median
from types import SimpleNamespace
import json, runpy, sys
HERE=Path(__file__).resolve().parent
runner=SimpleNamespace(**{k:v for k,v in runpy.run_path(str(HERE/"measure.py")).items() if not k.startswith("_")})
m=runner.m

def verify(lanes,mode,subset):
    raw=(HERE/f"{mode}-{lanes}.json").read_bytes()
    d=json.loads(raw)
    runner.install(mode)
    pre,proof,checks=m.prepare(lanes)
    cpus=d["cpus"]
    assert len(cpus)==len(set(cpus))==2 and d["schema"]=="hia.u64.factor-feedback.v1" and d["lanes"]==lanes
    assert d["wrapper"]==m.digest((HERE/"measure.py").read_bytes()) and d["alternative"]==runner.PIN
    assert d["driver"]==m.digest(runner.BENCH.read_bytes()) and d["measure"]==m.digest(m.C)
    assert (d["flags"],d["calls"],d["schedule"])==(m.core.FLAGS,262144,12)
    assert (d["proof"],d["campaign"],d["selected"])==(m.core.PROOF,m.core.CAMPAIGN,m.resolved.PIN)
    assert len(d["layouts"])==3 and d["mode"]==mode and d["columns"]==m.core.LANG and len(checks)==47
    summary={}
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
        def ratio(case,k,col):
            return round(median(x[0][col]/x[k][col] for x in case),6)
        pairs={}
        for item,case in zip(proof,trials,strict=True):
            assert len(case)==36 and set(Counter(tuple(x) for x in case).values())=={6}
            pairs[item["name"]]={lang:[ratio(case,k,j) for j in (0,1)] for k,lang in enumerate(d["columns"]) if k}
        def group(names):
            return {lang:[round(median(pairs[n][lang][metric] for n in names),6)
                          for metric in (0,1)] for lang in d["columns"][1:]}
        summary[str(cpu)]=dict(with_switch=switches,pairs=pairs,overall=group(pairs),
                     proposed=group(subset),unchanged=group(set(pairs)-set(subset)))
    return dict(lanes=lanes,mode=mode,column_order=["wall","thread"],results=summary,
                machine=d["machine"],timed_batches=10152,timed_calls=10152*262144,file=m.digest(raw))

if __name__=="__main__":
    cases=json.loads((HERE/"proofs.json").read_bytes())["cases"]
    names=[x["name"] for x in cases]
    assert len(set(names))==len(names)==9
    print(json.dumps(dict(proposed=names,old_bytes=sum(x["prior_bytes"] for x in cases),
                     new_bytes=sum(x["text_bytes"] for x in cases),
                     runs=[verify(n,mode,names) for mode in ("prior","compilers") for n in (1,8)]),sort_keys=True,indent=2))
