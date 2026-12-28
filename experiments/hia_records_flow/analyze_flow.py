"""Audit source-to-workspace invocations and paired timings against both reference inventories."""
import argparse
from collections import defaultdict, Counter
import csv
from datetime import datetime
import json
from pathlib import Path
import runpy
from statistics import median


HERE=Path(__file__).resolve().parent
F=runpy.run_path(str(HERE/"flow.py"))
need, digest, pin = (F[k] for k in ("need","digest","pin"))
NAMES=F["PROFILE"]
STAGES=F["STAGES"] + ("total",)
PAIRS=[("records","stock"),("backend","records"),("fused","backend"),("fused","stock"),
       ("fused","rust"),("fused","cpp"),("rust","stock"),("cpp","stock")]


def validate(meta, build, experiments, binding):
    original = json.loads(pin(experiments/"hia_workspace_frontend/results.json",F["FRONTEND"]))["rows"]
    writer = json.loads(pin(experiments/"hia_workspace_writer/results.json",F["WRITER"]))["rows"]
    need(meta["schema"]=="hia.workspace.flow.v1" and meta["code"]==digest((HERE/"flow.py").read_bytes())
         and meta["routes"]=={k:list(v) for k,v in F["ROUTES"].items()} and meta["build"]==binding,"route pins")
    need(build["schema"]=="hia.workspace.flow-build.v1" and build["code"]==digest((HERE/"build.py").read_bytes())
         and build["driver"]==F["BUILD"]["LANES"] and build["tight"]==F["BUILD"]["BASE"],"toolchain")
    need(set(build["images"])=={v for route in F["ROUTES"].values() for v in route}
         and all(v["static_exec"] and v["bytes"]>0 for v in build["images"].values()), "executable inventory")
    need(build["head"]=="d4d84c54d67ace8e32f55f20c7a9d3a2db17b0c9" and
         build["tree"]=="0d12ea4ccf46c7c3034001ca0c506814333580db" and
         build["record_sources"]["measure_records.py"]==F["BUILD"]["MEASURE"],"clean base")
    need(build["sources"]["plan_fused"]==F["BUILD"]["FUSED"] and
         build["sources"]["writer_opt"]==build["sources"]["writer"]==F["BUILD"]["WRITER"] and
         build["images"]["lanes_short"]["sha256"]=="674a6ac513c669bc42d7e4e80cb28edefd8cbffd0fc9362b24e23454084bb31a",
         "experimental sources")
    for key, opts in (("rust",("-C","opt-level=3","target-cpu=native","lto=fat","target-feature=+crt-static")),
                      ("cpp",("-O3","-march=native","-flto","-static"))):
        need(all(v in build["flags"][key] for v in opts),"native compiler settings")
    need(meta["frontend"]==F["FRONTEND"] and meta["writer"]==F["WRITER"] and meta["producer"]==F["PRODUCER"],
         "reference bindings")
    c=meta["controls"]
    need(c["reader_refusals"]==3 and c["planner"]==dict(insufficient=43,cyclic=110,singletons=79,refusal=11)
         and c["records"]=="8e28d62c4cea6c8f4a8aa3d9f97fe5ecf58da1655465a22d5e05a7b9a2c718a6", "controls")
    for k in ("writer","writer_opt"):
        r=c["writer"][k]
        need(r["writer"]==build["images"][k]["sha256"] and r["cases"]==16 and r["segments"]==646
             and r["refusals"]==27 and r["accepted_frame"]==1,"writer controls")
    inv=meta["inventory"]
    need([r["name"] for r in inv]==sorted(original),"canonical order")
    need(len(inv)==62 and set(r["name"] for r in inv)==set(original)==set(writer),"coverage")
    sizes=[[0,0,0] for _ in range(4)]
    for row in inv:
        w=writer[row["name"]]
        f=original[row["name"]]
        need(w["source"]==row["source"] and w["size"]==row["final"] and
             w["workspace"]==row["workspace"]==f["workspace"] and f["functions"]==row["functions"], "reference")
        stages=[r[0] for r in row["requests"]]
        need(stages==[0]+[1,2]*f["batches"]+[3]*w["segments"],"stage order")
        need(row["requests"][0][-1]==w["plan"] and row["requests"][0][1]==row["bytes"]+1,"graph")
        need(sum(r[2]-1 for r in row["requests"] if r[0]==3)==row["final"],"workspace length")
        for index,(stage,a,b,req,reply) in enumerate(row["requests"]):
            need(0<a<=1048576 and 0<b<=1048576 and len(req)==len(reply)==64,"message")
            if stage==2:
                previous=row["requests"][index-1]
                need(previous[2]==a and previous[-1]==req,"reader adjacency")
            sizes[stage][0]+=1
            sizes[stage][1]+=a
            sizes[stage][2]+=b
    need([r[0] for r in sizes]==[62,71,71,256] and sizes[0][1]==8209971 and sizes[2][1:]==[20418048,20427125]
         and sizes[3][2]==20580952+256 and sum(r["functions"] for r in inv)==2112,"totals")
    first,second=meta["blocks"]
    need(set(second["cpus"])<set(first["cpus"]) and len(second["cpus"])==len(set(meta["siblings"]))==2
         and datetime.fromisoformat(first["start"])<datetime.fromisoformat(first["finish"])
         <=datetime.fromisoformat(second["start"])<datetime.fromisoformat(second["finish"]), "affinity")
    return dict(zip(STAGES,sizes))


def block(records,index,meta):
    path=records/f"flow-{index}.csv"
    pin(path,meta["blocks"][index]["sha256"])
    slots,pairs=Counter(),Counter()
    data=[]
    with path.open() as fp:
        stream=csv.reader(fp)
        need(tuple(next(stream))==F["COLUMNS"],"header")
        for turn,rank,order in F["schedule"](index):
            sequence=[r[0] for r in meta["inventory"][rank]["requests"]]+[4]
            for pos,key in enumerate(order):
                slots[rank,key,pos]+=1
                if pos:
                    pairs[rank,order[pos-1],key]+=1
                rows=[]
                for i,stage in enumerate(sequence):
                    row=next(stream,None)
                    need(row and len(row)==14 and row[:7]==list(map(str,(index,turn,rank,pos,key,stage,i))),"row")
                    nums=list(map(int,row[7:]))
                    need(min(nums)>=0 and nums[0]>0,"timing")
                    rows.append(nums)
                    data.append((index,turn,rank,key,stage,nums))
                need(rows[-1][0]>=sum(r[0] for r in rows[:-1]),"transport")
        need(next(stream,None) is None and len(data)==37584,"complete sample")
    need(len(slots)==62*36 and len(pairs)==62*30 and set(slots.values())==set(pairs.values())=={2},"balance")
    return data


def summarize(data):
    observed=defaultdict(lambda:defaultdict(lambda:[0]*7))
    jobs=defaultdict(list)
    for i,turn,rank,key,stage,nums in data:
        sums=observed[key,STAGES[stage]][i,turn]
        for k,v in enumerate(nums):
            sums[k]+=v
        if stage==4:
            jobs[key,rank].append(nums[0])
    medians={}
    for (key,stage),trials in sorted(observed.items()):
        rows=list(trials.values())
        medians.setdefault(key,{})[stage]=dict(wall_ms=round(median(r[0] for r in rows)/1e6,3),
            cpu_ms=round(median(r[1]+r[2] for r in rows)/1000,3), faults=median(r[5] for r in rows),
            major_faults=sum(r[6] for r in rows))
    paired={}
    for a,b in PAIRS:
        ua,ub=observed[a,"total"],observed[b,"total"]
        ratios=[ua[k][0]/ub[k][0] for k in ua]
        item=dict(ratio=round(median(ratios),6),wins=sum(r<1 for r in ratios),passes=len(ua),
                  files_faster=sum(median(jobs[a,j])<median(jobs[b,j]) for j in range(62)))
        item["saved_ms"]={name:round(median(observed[b,name][k][0]-observed[a,name][k][0] for k in ua)/1e6,3)
                          for name in STAGES}
        paired[a+"/"+b]=item
    return dict(measured=medians,paired=paired,commands=sum(s<4 for _,_,_,_,s,_ in data),
                workspaces=sum(s==4 for _,_,_,_,s,_ in data))


def analyze(records, build, experiments):
    raw=build.read_bytes()
    meta=json.loads((records/"flow.json").read_bytes())
    size=validate(meta,json.loads(raw),experiments,digest(raw))
    rows=[block(records,n,meta) for n in (0,1)]
    return dict(stage_calls_input_output=size,blocks=[summarize(x) for x in rows],pooled=summarize(rows[0]+rows[1]))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--records",type=Path,default=HERE)
    p.add_argument("--build",type=Path,default=HERE/"build.json")
    p.add_argument("--experiments",type=Path,default=HERE.parent)
    print(json.dumps(analyze(**vars(p.parse_args())),sort_keys=True,indent=2))
