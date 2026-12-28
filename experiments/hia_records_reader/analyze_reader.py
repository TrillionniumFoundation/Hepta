"""Verify every retained workspace invocation and recompute the paired comparisons."""
import argparse
from datetime import datetime
import json
from pathlib import Path
import runpy


HERE = Path(__file__).resolve().parent
C = runpy.run_path(str(HERE/"compare_reader.py"))
ORACLE = "097e14fc9400ee45e3ad9e4cb61263560d4a152574d3cc2eddf69f3425a85512"
ANALYSIS = "3e83a0c1028e09e7e08f2cec2fdfdb8ee5eebcb5c91ddee98cfa389274c408a6"
CONTROL = "07a2a529647214a43924af1462daa2c9887f25a145d4c202d5bafa62d047ba35"
PAIRS = [("both","base"),("ranges","base"),("words","base"),("both","ranges"),
         ("both","words"),("both","rust"),("both","cpp")]


def analyze(flow, records, controls):
    f = C["loaded"](flow)
    pin,need,digest = (f[k] for k in ("pin","need","digest"))
    pin(flow/"analyze_flow.py",ANALYSIS)
    old = runpy.run_path(str(flow/"analyze_flow.py"))
    block = C["bind"](old["block"],F=f)
    stats = C["bind"](old["summarize"], PAIRS=PAIRS)
    data = json.loads((records/"reader.json").read_bytes())
    review = json.loads(controls.read_bytes())
    base = json.loads(pin(flow/"flow.json",ORACLE))
    build = json.loads(pin(flow/"build.json",C["BUILD"]))
    need(data["schema"]=="hia.workspace.reader.v1" and data["flow"]==C["FLOW"] and
         data["code"]==digest((HERE/"compare_reader.py").read_bytes()) and
         data["author"]==digest((HERE/"reader.py").read_bytes()) and
         data["routes"]=={k:list(v) for k,v in C["ROUTES"].items()} and
         data["sources"]=={k:list(v) for k,v in C["PINS"].items()},"bindings")
    need(data["inventory"]==base["inventory"] and data["controls"]==base["controls"]
         and data["reader_frames"]==71 and data["reader_refusals"]==3,"reference and controls")
    need(data["build"]==base["build"]==C["BUILD"] and data["driver"]==build["driver"]==review["candidate"]
         and data["original"]==build["head"]==review["source"] and build["tree"]==review["tree"]
         and review["compiler"]==build["seed"] and review["schema"]=="hia.workspace.reader-control.v1"
         and review["code"]==digest((HERE/"check_reader.py").read_bytes())
         and review["agent"]==runpy.run_path(str(HERE/"check_reader.py"))["AGENT"],"rebuild")
    need(set(data["images"])==set(build["images"])|set(C["PINS"]) and
         all(data["images"][k]==v for k,v in build["images"].items()),"base commands")
    for name,(source,image) in C["PINS"].items():
        b=data["images"][name]
        v=review["images"][name]
        need(b["static_exec"] and b["bytes"]>0 and b["sha256"]==v["optimized"]==image and
             v["source"]==source,"candidate")
    need(review["images"]["base"]==dict(source=build["sources"]["reader_opt"],
            optimized=build["images"]["reader_opt"]["sha256"],seed=build["images"]["reader"]["sha256"])
         and review["frames"]==71,"original reader")
    expected=json.loads(pin(HERE/"validation.json",CONTROL))
    need(review==expected,"control transcript")
    a,b=data["blocks"]
    need(set(b["cpus"])<set(a["cpus"]) and len(set(b["cpus"]))==len(set(data["siblings"]))==2
         and [a["block"],b["block"]]==[0,1]
         and datetime.fromisoformat(a["start"])<datetime.fromisoformat(a["finish"])
         <=datetime.fromisoformat(b["start"])<datetime.fromisoformat(b["finish"]),"affinity")
    rows=[block(records,n,data) for n in (0,1)]
    return dict(blocks=[stats(item) for item in rows],pooled=stats(rows[0]+rows[1]))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--flow",type=Path,default=HERE.parent/"hia_records_flow")
    p.add_argument("--records",type=Path,default=HERE)
    p.add_argument("--controls",type=Path,default=HERE/"validation.json")
    print(json.dumps(analyze(**vars(p.parse_args())),sort_keys=True,indent=2))
