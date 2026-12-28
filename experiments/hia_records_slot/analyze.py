"""Validate code and retained controls, then recompute balanced workspace statistics."""
import argparse
from collections import Counter
from datetime import datetime
import json
from pathlib import Path
import runpy


HERE=Path(__file__).resolve().parent
M=runpy.run_path(str(HERE/"measure.py"))
Q=runpy.run_path(str(HERE/"qualify.py"))
C=runpy.run_path(str(HERE/"check.py"))
N=M["load"](HERE.parent/"hia_records_native")
pin,need,digest,bind=(N[k] for k in ("pin","need","digest","bind"))
PRIOR=HERE.parent/"hia_records_thread"
THREAD="9a852ddf590c9970bc519eb0c5deaf14f2c3a32cef8638e9d2e918308715a4bc"
HOLD="f1c624905e2cca23e430ddbf05ec0da5cad8330fff083186d44757a391ed0eef"
PAIRS=(("slots","lanes"),("read","lanes"),("others","lanes"),("slots","others"),
       ("slots","rust"),("slots","cpp"),("lanes","rust"),("lanes","cpp"),("cpp","rust"))


def validate(data,q,reader,flow):
    old=json.loads(pin(PRIOR/"fast.json",M["RECORDED"]))
    pin(PRIOR/"analyze.py",THREAD)
    prior=runpy.run_path(str(PRIOR/"analyze.py"))
    native=prior["validate"](old,flow)
    for field in ("head","tree","controls","flow","build","driver","inventory","frames_before_measurement"):
        need(old[field]==data[field],field)
    need(data["schema"]=="hia.workspace.slots.v1" and data["runner"]==M["RUNNER"]
         and data["baseline"]==M["RECORDED"] and data["candidate"]==M["DRIVER"]
         and data["code"]==M["sources"](),"provenance")
    build=json.loads(pin(flow/"build.json",data["build"]))
    sources=build["sources"]|{"regular":M["REGULAR"]}
    need(data["generated"]=={b+".hepta":sources[a] for a,b in zip(M["LANES"],M["SLOTS"],strict=True)},
         "unchanged four sources")
    images=data["images"]
    need(data["routes"]=={k:list(v) for k,v in M["ROUTES"].items()}
         and set(images)==set(old["images"])|set(M["SLOTS"])
         and all(images[k]==v for k,v in old["images"].items()),"identity")
    need(all(r["static_exec"] and r["bytes"]>0 and len(bytes.fromhex(r["sha256"]))==32 for r in images.values())
         and len({v["sha256"] for v in images.values()})==len(images),"distinct commands")
    extra=data["additional"]
    baseline=data["controls"]
    need(extra==dict(planner=baseline["planner"],records=baseline["records"],
                     writer=dict(baseline["writer"]["writer"],writer=images["slot_write"]["sha256"])),
         "additional checks")
    a,b=data["blocks"]
    need([a["block"],b["block"]]==[0,1] and set(b["cpus"])<set(a["cpus"]) and
         len(set(b["cpus"]))==len(set(data["siblings"]))==2 and
         datetime.fromisoformat(a["start"])<datetime.fromisoformat(a["finish"])
         <=datetime.fromisoformat(b["start"])<datetime.fromisoformat(b["finish"]),"timing blocks")
    need(reader["code"]==digest((HERE/"check.py").read_bytes()) and reader["generators"]==C["CODE"]
         and reader["images"]==C["IMAGES"]=={k:images[k]["sha256"] for k in C["IMAGES"]}
         and reader["schema"]=="hia.workspace.slots-reader.v1","reader identity")
    for label,samples in C["generators"](HERE.parent).items():
        observed=reader["controls"][label]
        totals=Counter()
        for key,v in observed["counts"].items():
            group,status=key.rsplit("_",1)
            need(type(v) is int and v>0 and status in ("0","2","3"),"status")
            totals[group]+=v
        need(totals==Counter(item[0] for item in samples)
             and observed["transcript"]==C["TRANSCRIPTS"][label],"reader controls")
    need(q["schema"]=="hia.workspace.slots-qualification.v1" and q["code"]==digest((HERE/"qualify.py").read_bytes())
         and q["authoring"]==data["code"] and q["head"]==old["head"] and q["tree"]==old["tree"]
         and q["changes"]==Q["CHANGES"] and q["prior"]==Q["PRIOR"] and q["seed"]==Q["SEED"],"compiler")
    cold=q["cold"]
    flat=cold["generations"][0]
    m=cold["modified_generations"]
    need(cold["checks"]==5157 and cold["cold_checks"]==11 and 0<cold["elapsed_ns"]<=180_000_000_000
         and cold["generations"]==[flat]*3 and len(m)==3 and m[0]!=m[1]==m[2]!=flat
         and q["cli"][0]!=q["cli"][1]==q["cli"][2] and q["cli"][2]["sha256"]==M["DRIVER"],"cold fixed point")
    hold=json.loads(pin(HERE/"hold.json",HOLD))
    expected={f"{kind}-multi-pair-loop-{i}-{mode}" for kind in ("original","modified")
              for i in (1,2,3) for mode in ("elf","flat")}
    need(hold["status"]=="HOLD" and hold["compiler"]!=flat and set(hold["failed"])==expected,"earlier HOLD")
    left,right=q["stock"],q["candidate"]
    need(set(left["products"])==set(right["products"])==set(q["counts"]) and len(q["counts"])==7
         and sum(q["counts"].values())==681 and left["tests"]==right["tests"]==26 and
         left["pending"]==right["pending"]==["agent_schema","agent_response_schema","agent_verify_response_schema"]
         and {k:v["pairs"] for k,v in q["compared"].items()}==dict(input=1206,output=1206),"controller")
    return native


def analyze(records,flow):
    data=json.loads((records/"slots.json").read_bytes())
    q=json.loads((records/"qualification.json").read_bytes())
    reader=json.loads((records/"reader.json").read_bytes())
    native=validate(data,q,reader,flow)
    pin(flow/"analyze_flow.py",native["ANALYSIS"])
    base=runpy.run_path(str(flow/"analyze_flow.py"))
    block=bind(base["block"],F=N["instance"](flow))
    report=bind(base["summarize"],PAIRS=PAIRS)
    rows=[block(records,i,data) for i in (0,1)]
    sizes={k:sum(data["images"][item]["bytes"] for item in data["routes"][k]) for k in ("lanes","slots")}
    return dict(blocks=[report(x) for x in rows],pooled=report(rows[0]+rows[1]),sizes=sizes)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--flow",type=Path,default=HERE.parent/"hia_records_flow")
    parser.add_argument("--records",type=Path,default=HERE)
    print(json.dumps(analyze(**vars(parser.parse_args())),sort_keys=True,indent=2))
