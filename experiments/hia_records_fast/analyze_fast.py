"""Verify raw rows, command identities, full producer provenance and isolated reader timings."""
import argparse
import csv
from collections import Counter,defaultdict
from datetime import datetime
import json
from pathlib import Path
import runpy
from statistics import median


HERE=Path(__file__).resolve().parent
M=runpy.run_path(str(HERE/"measure_fast.py"))
C=runpy.run_path(str(HERE/"check_fast.py"))
A=runpy.run_path(str(HERE/"ablate.py"))
NATIVE=HERE.parent/"hia_records_native"
N=M["load"](NATIVE)
pin,need,digest,bind=(N[k] for k in ("pin","need","digest","bind"))
OLD="85d0927edca50f77f67d2ec1f3c2a8239bae9363158ce1898192a384594b9bd8"
PRIOR="b53c6d8d0b31f0e9f6384048df4ecc7db648ba4a5d2d1db47a7d1303f3c509b5"
PAIRS=(("lists","full"),("attrs","full"),("fused","full"),("fused","lists"),("fused","attrs"),
       ("fused","rust"),("fused","cpp"),("full","rust"),("full","cpp"),("cpp","rust"))
ABLATION=(("lists","full"),("attrs","full"),("joint","lists"),("joint","attrs"),("joint","full"),
          ("early","joint"),("fused","early"),("fused","full"))


def validate(data,flow):
    pin(NATIVE/"analyze.py",OLD)
    native=runpy.run_path(str(NATIVE/"analyze.py"))
    base=json.loads(pin(NATIVE/"native.json",M["NATIVE"]))
    controls=json.loads(pin(NATIVE/"controls.json",native["CONTROLS"]))
    native["validate"](base,controls,flow)
    need(data["schema"]=="hia.workspace.fast.v1" and data["code"]==M["sources"]() and
         data["runner"]==M["RUNNER"] and data["baseline"]==M["NATIVE"],"provenance")
    for field in ("flow","build","head","tree","driver","controls","frames_before_measurement","inventory"):
        need(data[field]==base[field],field)
    images=data["images"]
    need(set(images)==set(base["images"])|set(M["PINS"]) and
         all(images[k]==v for k,v in base["images"].items()),"reference images")
    need(data["routes"]=={k:list(v) for k,v in M["ROUTES"].items()},"command selection")
    need(data["generated"]=={k+".hepta":v[0] for k,v in M["PINS"].items()},"reader sources")
    need(all(images[k]["static_exec"] and images[k]["bytes"]>0 and images[k]["sha256"]==v[1]
             for k,v in M["PINS"].items()),"readers")
    need(len({r["sha256"] for r in images.values()})==len(images),"duplicate binaries")
    pin(HERE/"fused.hepta",M["PINS"]["fused"][0])
    x,y=data["blocks"]
    need([x["block"],y["block"]]==[0,1] and set(y["cpus"])<set(x["cpus"]) and
         len(set(y["cpus"]))==len(set(data["siblings"]))==2 and
         datetime.fromisoformat(x["start"])<datetime.fromisoformat(x["finish"])
         <=datetime.fromisoformat(y["start"])<datetime.fromisoformat(y["finish"]),"measurement blocks")
    return native


def verify(data,validation,controls):
    prior=json.loads(pin(HERE.parent/"hia_records_scan/validation.json",PRIOR))
    for item in ("agent","candidate","compiler","controls","frame_transcript","frames","schema","source",
                 "transcript","tree","vm"):
        need(validation[item]==prior[item],item)
    code=digest((HERE/"check_fast.py").read_bytes())
    need(validation["code"]==controls["code"]==code and controls["generator"]==C["CHECKER"]
         and controls["schema"]=="hia.workspace.fast-control.v1","controls")
    images=validation["images"]
    need(set(images)=={"base",*M["PINS"]} and images["base"]==prior["images"]["base"],"compiler comparison")
    all_executables=set()
    for key,(source,command) in M["PINS"].items():
        need(images[key]["source"]==source and images[key]["optimized"]==command==data["images"][key]["sha256"],
             "compiled readers")
    for row in images.values():
        for key in ("seed","optimized"):
            need(len(bytes.fromhex(row[key]))==32,"executable digest")
            all_executables.add(row[key])
    need(len(all_executables)==12 and controls["limits"]["transcript"]==C["LIMITS"] and
         sum(controls["limits"]["counts"].values())==80,"resource limits")
    simple=runpy.run_path(str(HERE.parent/"hia_records_scan/check_reader.py"))["BASE"]["SIMPLE"]
    extra=Counter(k for k,_ in C["extra"](simple))
    need(controls["extra"]["transcript"]=="6691307a0b6500da63f2517e99ad597f6b422f25c339bff8a2dab963c7e8d467"
         and controls["dirty"]["transcript"]=="dd6d84490d5befbe5cf7ba1eb0586b6d6d1e1070b9d5385a15af968265e8064c",
         "extended transcripts")
    check=Counter()
    for key,count in controls["extra"]["counts"].items():
        category,status=key.rsplit("_",1)
        need(status in ("0","2","3") and count>0,"status")
        check[category]+=count
    need(extra==check and controls["dirty"]["counts"]==
         {k:v*3 for k,v in extra.items() if k not in ("arity","punctuation")},"extra cases")


def isolated_rows(records,meta,data,index,f):
    block=meta["blocks"][index]
    path=records/f"reader-{index}.csv"
    pin(path,block["sha256"])
    need(block["cpus"]==data["blocks"][index]["cpus"] and
         datetime.fromisoformat(block["start"])<datetime.fromisoformat(block["finish"]),"affinity")
    schedule=bind(f["schedule"],PROFILE=A["MODES"])
    slots,pairs=Counter(),Counter()
    rows=[]
    with path.open() as fp:
        stream=csv.reader(fp)
        need(tuple(next(stream))==A["HEADER"],"isolated columns")
        for turn,rank,order in schedule(index):
            count=sum(r[0]==1 for r in data["inventory"][rank]["requests"])
            for pos,mode in enumerate(order):
                slots[rank,mode,pos]+=1
                if pos:
                    pairs[rank,order[pos-1],mode]+=1
                for i in range(count):
                    row=next(stream,None)
                    need(row and len(row)==13 and row[:6]==list(map(str,(index,turn,rank,pos,mode,i))),"isolated row")
                    fields=list(map(int,row[6:]))
                    need(min(fields)>=0 and fields[0]>0,"timing")
                    rows.append((index,turn,mode,fields))
        need(next(stream,None) is None and len(rows)==5112,"isolated coverage")
    need(len(slots)==62*36 and len(pairs)==62*30 and set(slots.values())==set(pairs.values())=={2},"balance")
    return rows


def summarize_isolated(rows):
    totals=defaultdict(lambda:defaultdict(lambda:[0]*7))
    for block,turn,mode,nums in rows:
        values=totals[mode][block,turn]
        for i,x in enumerate(nums):
            values[i]+=x
    per={}
    for mode,passes in totals.items():
        per[mode]=dict(wall_ms=round(median(x[0] for x in passes.values())/1e6,3),
                       cpu_ms=round(median(x[1]+x[2] for x in passes.values())/1000,3),
                       major_faults=sum(x[6] for x in passes.values()))
    pairs={}
    for a,b in ABLATION:
        base=totals[b]
        ratios=[totals[a][t][0]/base[t][0] for t in base]
        pairs[a+"/"+b]=dict(ratio=round(median(ratios),6),wins=sum(x<1 for x in ratios),passes=len(ratios),
                            saved_ms=round(median(base[t][0]-totals[a][t][0] for t in base)/1e6,3))
    return dict(commands=len(rows),measured=per,paired=pairs)


def analyze(records,flow):
    data=json.loads((records/"fast.json").read_bytes())
    native=validate(data,flow)
    controls=json.loads((records/"controls.json").read_bytes())
    validation=json.loads(pin(records/"validation.json",controls["base"]))
    verify(data,validation,controls)
    metadata=json.loads((records/"ablation.json").read_bytes())
    need(metadata["schema"]=="hia.workspace.reader-pass.v1" and metadata["code"]==digest((HERE/"ablate.py").read_bytes())
         and metadata["source"]==digest((records/"fast.json").read_bytes()) and
         metadata["modes"]==list(A["MODES"]) and metadata["images"]==
         {k:data["images"][k]["sha256"] for k in A["MODES"]},"isolated bindings")
    x,y=metadata["blocks"]
    need(datetime.fromisoformat(x["finish"])<=datetime.fromisoformat(y["start"]),"reader blocks")
    f=N["instance"](flow)
    pin(flow/"analyze_flow.py",native["ANALYSIS"])
    base=runpy.run_path(str(flow/"analyze_flow.py"))
    block=bind(base["block"],F=f)
    report=bind(base["summarize"],PAIRS=PAIRS)
    full=[block(records,i,data) for i in (0,1)]
    reader=[isolated_rows(records,metadata,data,i,f) for i in (0,1)]
    return dict(blocks=[report(x) for x in full],pooled=report(full[0]+full[1]),
                isolated=dict(blocks=[summarize_isolated(x) for x in reader],
                              pooled=summarize_isolated(reader[0]+reader[1])))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--records",type=Path,default=HERE)
    p.add_argument("--flow",type=Path,default=HERE.parent/"hia_records_flow")
    print(json.dumps(analyze(**vars(p.parse_args())),sort_keys=True,indent=2))
