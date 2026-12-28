"""Validate paired workspace trajectories, reader identities and controls."""
import argparse
from collections import defaultdict
from datetime import datetime
import json
from pathlib import Path
import runpy
from statistics import median


HERE=Path(__file__).resolve().parent
M=runpy.run_path(str(HERE/"measure.py"))
V=runpy.run_path(str(HERE/"verify.py"))
REP=runpy.run_path(str(HERE/"repeat.py"))
NATIVE=HERE.parent/"hia_records_native"
N=M["load"](NATIVE)
pin,need,digest,bind=(N[k] for k in ("pin","need","digest","bind"))
CHECK="85d0927edca50f77f67d2ec1f3c2a8239bae9363158ce1898192a384594b9bd8"
PAIRS=(("hia","hia_scan"),("rust","rust_scan"),("cpp","cpp_scan"),("hia","rust"),("hia","cpp"),
       ("rust","cpp"),("hia_scan","rust_scan"),("hia_scan","cpp_scan"),("hia","rust_scan"),("hia","cpp_scan"))


def validate(data,files,flow,repeat=False):
    pin(NATIVE/"analyze.py",CHECK)
    old=runpy.run_path(str(NATIVE/"analyze.py"))
    base=json.loads(pin(NATIVE/"native.json",M["NATIVE"]))
    controls=json.loads(pin(NATIVE/"controls.json",old["CONTROLS"]))
    old["validate"](base,controls,flow)
    need(data["schema"]=="hia.workspace.matched.v1" and data["code"]==(REP if repeat else M)["sources"]()
         and data["runner"]==M["RUNNER"] and data["baseline"]==M["NATIVE"],"measure")
    for key in ("flow","build","head","tree","driver","controls","frames_before_measurement","inventory"):
        need(data[key]==base[key],key)
    need(data["routes"]=={k:list(v) for k,v in M["ROUTES"].items()},"command routes")
    need({k:data[k] for k in ("scalar_source","functions","generated")}==M["RESULTS"] and
         data["functions"]==81,"scalar syntax")
    for label,pin_value in data["generated"].items():
        directory=HERE.parent/"hia_records_lists" if label=="types.hepta" else files
        if repeat and files.resolve()==HERE/"repeat" and label in ("matched.cpp","matched.rs"):
            directory=HERE
        pin(directory/label,pin_value)
    images=data["images"]
    need(set(images)==set(base["images"])|set(M["NEW"]) and all(images[k]==v for k,v in base["images"].items()),
         "original binaries")
    need(all(images[k]["sha256"]==v and images[k]["static_exec"] and images[k]["bytes"]>0
             for k,v in M["NEW"].items()),"matched binaries")
    need(len(images)==len({row["sha256"] for row in images.values()}),"duplicate binaries")
    for lang in ("hia","rust","cpp"):
        a,b=[data["routes"][lang+suffix] for suffix in ("","_scan")]
        need([k for k in range(4) if a[k]!=b[k]]==[1],"reader-only substitution")
    x,y=data["blocks"]
    need([x["block"],y["block"]]==[0,1] and set(y["cpus"])<set(x["cpus"]) and
         len(set(y["cpus"]))==len(set(data["siblings"]))==2 and
         datetime.fromisoformat(x["start"])<datetime.fromisoformat(x["finish"])
         <=datetime.fromisoformat(y["start"])<datetime.fromisoformat(y["finish"]),"measurement blocks")
    return old


def validate_controls(controls,data,source):
    need(controls["schema"]=="hia.workspace.matched-control.v1"
         and controls["code"]==digest((HERE/"verify.py").read_bytes()) and controls["generators"]==V["FILES"]
         and controls["source"]==source,"verification")
    images={row[1]:data["images"][row[1]]["sha256"] for row in M["ROUTES"].values()}
    need(controls["images"]==images and len(images)==6,"reader coverage")
    need(set(controls["sets"])==set(V["TRANSCRIPTS"]),"control sets")
    for key,row in controls["sets"].items():
        need((sum(row["counts"].values()),row["transcript"])==V["TRANSCRIPTS"][key] and
             all(int(k.rsplit("_",1)[1]) in (0,2,3) and n>0 for k,n in row["counts"].items()),key)


def readers(rows):
    elapsed=defaultdict(lambda:defaultdict(int))
    for i,turn,_,key,stage,stats in rows:
        if stage==1:
            elapsed[key][i,turn]+=stats[0]
    result={}
    for a,b in PAIRS:
        x,y=elapsed[a],elapsed[b]
        need(set(x)==set(y) and len(x) in (12,24),"paired readers")
        ratios=[x[t]/y[t] for t in x]
        result[a+"/"+b]=dict(passes=len(x),ratio=round(median(ratios),6),wins=sum(v<1 for v in ratios),
                             saved_ms=round(median(y[t]-x[t] for t in x)/1e6,3))
    return result


def analyze(records,flow,repeat=False):
    raw=(records/"matched.json").read_bytes()
    data=json.loads(raw)
    old=validate(data,records,flow,repeat)
    validate_controls(json.loads((records/"verified.json").read_bytes()),data,digest(raw))
    pin(flow/"analyze_flow.py",old["ANALYSIS"])
    base=runpy.run_path(str(flow/"analyze_flow.py"))
    runner=REP["load"](NATIVE) if repeat else N
    block=bind(base["block"],F=runner["instance"](flow))
    summarize=bind(base["summarize"],PAIRS=PAIRS)
    def observe(rows):
        return dict(summarize(rows),reader_pairs=readers(rows))
    x,y=[block(records,i,data) for i in (0,1)]
    return dict(blocks=[observe(x),observe(y)],pooled=observe(x+y))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--records",type=Path,default=HERE)
    p.add_argument("--repeat",action="store_true")
    p.add_argument("--flow",type=Path,default=HERE.parent/"hia_records_flow")
    print(json.dumps(analyze(**vars(p.parse_args())),sort_keys=True,indent=2))
