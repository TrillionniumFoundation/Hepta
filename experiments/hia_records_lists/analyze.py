"""Audit complete route timing and isolate compact list parsing costs on real assembly frames."""
import argparse
from collections import Counter
from datetime import datetime
import json
from pathlib import Path
import runpy


HERE=Path(__file__).resolve().parent
R=runpy.run_path(str(HERE/"run.py"))
OLD=R["load"]("analyze_fast.py")
M,C,bind=(R[k] for k in ("M","C","bind"))
N=M["load"](HERE.parent/"hia_records_native")
A=dict(R["A"],MODES=tuple(M["PINS"]))
pin,digest,need=(N[k] for k in ("pin","digest","need"))
PAIRS=(("types","paired"),("suffix","paired"),("join","paired"),("suffix","types"),("join","suffix"),
       ("types","rust"),("types","cpp"),("suffix","rust"),("suffix","cpp"),("join","rust"),("join","cpp"),
       ("paired","rust"),("paired","cpp"))
ISOLATED=(("types","paired"),("suffix","paired"),("tokens","paired"),("join","paired"),
          ("aligned","paired"),("suffix","types"),("join","suffix"),("aligned","suffix"))
verify=bind(OLD["verify"],M=dict(M,PINS=R["NEW"]))
isolated=bind(OLD["isolated_rows"],A=A)
summarize=bind(OLD["summarize_isolated"],ABLATION=ISOLATED)


def validate(data,flow):
    native_dir=HERE.parent/"hia_records_native"
    pin(native_dir/"analyze.py",OLD["OLD"])
    native=runpy.run_path(str(native_dir/"analyze.py"))
    base=json.loads(pin(native_dir/"native.json",M["NATIVE"]))
    checks=json.loads(pin(native_dir/"controls.json",native["CONTROLS"]))
    native["validate"](base,checks,flow)
    need(data["schema"]=="hia.workspace.fast.v1" and data["code"]==M["sources"]() and
         data["runner"]==M["RUNNER"] and data["baseline"]==M["NATIVE"],"source")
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
    pin(HERE.parent/"hia_records_pairs"/"paired.hepta",M["PINS"]["paired"][0])
    for name in ("types","suffix","join"):
        pin(HERE/(name+".hepta"),M["PINS"][name][0])
    x,y=data["blocks"]
    need([x["block"],y["block"]]==[0,1] and set(y["cpus"])<set(x["cpus"]) and
         len(set(y["cpus"]))==len(set(data["siblings"]))==2 and
         datetime.fromisoformat(x["start"])<datetime.fromisoformat(x["finish"])
         <=datetime.fromisoformat(y["start"])<datetime.fromisoformat(y["finish"]),"measurement blocks")
    return native


def verify_edges(data,validation,edges):
    src=HERE/"edges.py"
    need(edges["code"]==digest(src.read_bytes()) and edges["schema"]=="hia.workspace.reader-lists.v1","extra code")
    expected={k:data["images"][k]["sha256"] for k in ("reader",*M["PINS"])}
    need(edges["images"]==expected and expected["reader"]==validation["images"]["base"]["seed"],"command identity")
    need(edges["process"]["transcript"]=="09d522c8de88ff5a7777b54c045764032537f4f264165156e769a1db57daf324" and
         edges["vm"]["transcript"]=="b8fe23aae8b0ff0fdcba281e2d3555a43f3e8b9bc54e3352eba5ed67326c7439","list transcripts")
    e=runpy.run_path(str(src))
    need(e["EDGES"]==edges["prior"],"previous boundaries")
    simple=runpy.run_path(str(HERE.parent/"hia_records_scan/check_reader.py"))["BASE"]["SIMPLE"]
    cases=Counter(k for k,_ in e["tests"](simple))
    counts=Counter()
    for label,count in edges["process"]["counts"].items():
        k,code=label.rsplit("_",1)
        need(count>0 and code in ("0","2","3"),"status")
        counts[k]+=count
    need(cases==counts,"additional process controls")
    width=sum(1 for _ in e["shapes"]())
    need(edges["vm"]["counts"]=={"256_0":width,"8192_0":width,"8192_1":width},"additional VM")


def analyze(records,flow):
    manifest=records/"fast.json"
    data=json.loads(manifest.read_bytes())
    native=validate(data,flow)
    controls=json.loads((records/"controls.json").read_bytes())
    validation=json.loads(pin(records/"validation.json",controls["base"]))
    verify(data,validation,controls)
    verify_edges(data,validation,json.loads((records/"edges.json").read_bytes()))
    meta=json.loads((records/"ablation.json").read_bytes())
    expected={k:data["images"][k]["sha256"] for k in ("full",*A["MODES"])}
    need(meta["schema"]=="hia.workspace.reader-pass.v1" and meta["code"]==R["R"]["PREVIOUS"]["ablate.py"]
         and meta["source"]==digest(manifest.read_bytes()) and meta["modes"]==list(A["MODES"])
         and meta["images"]==expected,"reader pass identity")
    x,y=meta["blocks"]
    need(datetime.fromisoformat(x["finish"])<=datetime.fromisoformat(y["start"]),"reader pass order")
    f=N["instance"](flow)
    pin(flow/"analyze_flow.py",native["ANALYSIS"])
    base=runpy.run_path(str(flow/"analyze_flow.py"))
    block=bind(base["block"],F=f)
    report=bind(base["summarize"],PAIRS=PAIRS)
    complete=[block(records,i,data) for i in (0,1)]
    readers=[isolated(records,meta,data,i,f) for i in (0,1)]
    return dict(blocks=[report(x) for x in complete],pooled=report(complete[0]+complete[1]),
                isolated=dict(blocks=[summarize(x) for x in readers],pooled=summarize(readers[0]+readers[1])))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--records",type=Path,default=HERE)
    p.add_argument("--flow",type=Path,default=HERE.parent/"hia_records_flow")
    print(json.dumps(analyze(**vars(p.parse_args())),sort_keys=True,indent=2))
