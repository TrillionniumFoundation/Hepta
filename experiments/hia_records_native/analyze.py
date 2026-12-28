"""Verify four distinct commands per language, real workloads, controls, timing and order."""
import argparse
from datetime import datetime
import json
from pathlib import Path
import runpy


HERE=Path(__file__).resolve().parent
M=runpy.run_path(str(HERE/"measure.py"))
V=runpy.run_path(str(HERE/"verify.py"))
pin,need,digest,bind=(M[k] for k in ("pin","need","digest","bind"))
RECORDED="097e14fc9400ee45e3ad9e4cb61263560d4a152574d3cc2eddf69f3425a85512"
ANALYSIS="3e83a0c1028e09e7e08f2cec2fdfdb8ee5eebcb5c91ddee98cfa389274c408a6"
PAIRS=[("hia","stock"),("hia","rust"),("hia","cpp"),("rust","stock"),("cpp","stock"),
       ("cpp","rust"),("hia","rust_shared"),("hia","cpp_shared"),
       ("rust","rust_shared"),("cpp","cpp_shared")]
BINARY={
    "reader_rust":"308877eff13b18873d623e039ddbc5aae7c5508f2f5146bcd6c9cb185f21ea32",
    "reader_cpp":"21067e5c80d77a52296c7a3a1107a1a6e094fd3d57115b188bcf2756b9ed8fb2",
    "writer_rust":"ac6e25e7bf9212ccb5050f9c8d6b07076c7a2cca814875fbb1dc08ce4ddaf1f2",
    "writer_cpp":"8d82514461e1c9a6f77484c64f8784662a01c40aadc2f886d00b688136c3850e",
    "full":M["FULL"],
}
CONTROLS="8f92611168d83421c4dd4013d25b4c0cc80e5936a4c20b69262e1748640bcb12"


def validate(data,controls,flow):
    old=json.loads(pin(flow/"flow.json",RECORDED))
    base=json.loads(pin(flow/"build.json",M["BUILD"]))
    need(data["schema"]=="hia.workspace.native.v1" and data["flow"]==M["FLOWS"]
         and data["build"]==M["BUILD"]==old["build"] and data["code"]==M["sources"](),"measurement")
    need(data["head"]==base["head"] and data["tree"]==base["tree"] and data["driver"]==base["driver"],
         "reference compiler")
    need(data["inventory"]==old["inventory"] and data["frames_before_measurement"]==327,
         "original source and reply frames")
    routes=data["routes"]
    need(routes=={k:list(v) for k,v in M["ROUTES"].items()},"unexpected implementation")
    images=data["images"]
    need(set(images)==set(base["images"])|set(BINARY) and
         all(images[k]==row for k,row in base["images"].items()) and
         all(images[k]["sha256"]==v and images[k]["static_exec"] and images[k]["bytes"]>0
             for k,v in BINARY.items()),"commands")
    language=[images[v]["sha256"] for key in ("hia","rust","cpp") for v in routes[key]]
    need(len(language)==len(set(language))==12,"mixed executable in a complete route")
    generated=data["generated"]
    need(set(generated)=={"reader.rs","reader.cpp","writer.rs","writer.cpp","full.hepta"},"generated sources")
    need(generated["full.hepta"]==runpy.run_path(str(HERE/"readers.py"))["FULL"],"program")
    for path in ("reader.rs","reader.cpp","writer.rs","writer.cpp"):
        pin(HERE/path,generated[path])
    need(controls["schema"]=="hia.workspace.native-controls.v1" and
         controls["code"]==digest((HERE/"verify.py").read_bytes()) and controls["generator"]==V["CHECKER"]
         and controls["reader"]["transcript"]==V["CONTROL"] and controls["limits"]["transcript"]==V["LIMITS"],
         "differential checks")
    required={"full","writer_opt","reader_cpp","reader_rust","writer_cpp","writer_rust"}
    need(controls["images"]=={k:images[k]["sha256"] for k in required} and
         [sum(controls[k]["counts"].values()) for k in ("reader","limits","writer")]==
         [6350,80,sum(1 for _ in V["frames"]())],"controlled profiles")
    expected=old["controls"]
    for language in ("cpp","rust"):
        key="writer_"+language
        expected["writer"][key]=dict(expected["writer"]["writer"],writer=images[key]["sha256"])
    need(data["controls"]==expected,"canonical controls")
    a,b=data["blocks"]
    need([a["block"],b["block"]]==[0,1] and set(b["cpus"])<set(a["cpus"]) and
         len(set(b["cpus"]))==len(set(data["siblings"]))==2 and
         datetime.fromisoformat(a["start"])<datetime.fromisoformat(a["finish"])
         <=datetime.fromisoformat(b["start"])<datetime.fromisoformat(b["finish"]),"timing blocks")


def analyze(records, flow):
    F=M["instance"](flow)
    pin(flow/"analyze_flow.py",ANALYSIS)
    old=runpy.run_path(str(flow/"analyze_flow.py"))
    block=bind(old["block"],F=F)
    summarize=bind(old["summarize"],PAIRS=PAIRS)
    data=json.loads((records/"native.json").read_bytes())
    validation=json.loads(pin(records/"controls.json",CONTROLS))
    validate(data,validation,flow)
    rows=[block(records,i,data) for i in (0,1)]
    return dict(blocks=[summarize(part) for part in rows],pooled=summarize(rows[0]+rows[1]))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--flow",type=Path,default=HERE.parent/"hia_records_flow")
    p.add_argument("--records",type=Path,default=HERE)
    print(json.dumps(analyze(**vars(p.parse_args())),sort_keys=True,indent=2))
