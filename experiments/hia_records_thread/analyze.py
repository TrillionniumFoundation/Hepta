"""Audit complete route timing and isolate branch and lexical effects on real assembly frames."""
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
PAIRS=(("thread","fused"),("opcode_window","thread"),("regular","opcode_window"),("regular","fused"),
       ("regular","thread"),("regular","rust"),("regular","cpp"),("fused","rust"),("fused","cpp"),("cpp","rust"))
ISOLATED=(("thread","fused"),("combined","thread"),("window","combined"),("opcode_window","window"),
          ("regular","opcode_window"),("regular","thread"),("regular","fused"))
validate=bind(OLD["validate"],M=M)
verify=bind(OLD["verify"],M=dict(M,PINS=R["NEW"]))
isolated=bind(OLD["isolated_rows"],A=A)
summarize=bind(OLD["summarize_isolated"],ABLATION=ISOLATED)


def verify_edges(data,validation,edges):
    src=HERE/"edges.py"
    need(edges["code"]==digest(src.read_bytes()) and edges["schema"]=="hia.workspace.reader-edges.v1","extra code")
    info=validation["images"]
    expected={"reader":info["base"]["seed"],"regular-seed":info["regular"]["seed"],
              "regular":info["regular"]["optimized"],"fused":data["images"]["fused"]["sha256"]}
    need(edges["images"]==expected,"command identity")
    need(edges["process"]["transcript"]=="06b2e9ee26e1825782f6f8532c61bd23a7b55f4bb5577a0382e316b82293926b"
         and edges["vm"]["transcript"]=="0f02111b973d574311cb5145ec58e9b97472c9733866f0230e94de0e82ed7346",
         "delimiter transcripts")
    e=runpy.run_path(str(src))
    simple=runpy.run_path(str(HERE.parent/"hia_records_scan/check_reader.py"))["BASE"]["SIMPLE"]
    cases=Counter(k for k,_ in e["controls"](simple))
    counts=Counter()
    for label,count in edges["process"]["counts"].items():
        k,code=label.rsplit("_",1)
        need(count>0 and code in ("0","2","3"),"status")
        counts[k]+=count
    need(cases==counts,"additional process controls")
    need(Counter(k for k,_ in e["focus"]() for _ in range(3))==edges["vm"]["counts"],"additional VM")


def analyze(records,flow):
    manifest=records/"fast.json"
    data=json.loads(manifest.read_bytes())
    native=validate(data,flow)
    pin(HERE/"regular.hepta",M["PINS"]["regular"][0])
    controls=json.loads((records/"controls.json").read_bytes())
    validation=json.loads(pin(records/"validation.json",controls["base"]))
    verify(data,validation,controls)
    verify_edges(data,validation,json.loads((records/"edges.json").read_bytes()))
    meta=json.loads((records/"ablation.json").read_bytes())
    expected={k:data["images"][k]["sha256"] for k in ("full",*A["MODES"])}
    need(meta["schema"]=="hia.workspace.reader-pass.v1" and meta["code"]==R["PREVIOUS"]["ablate.py"]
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
