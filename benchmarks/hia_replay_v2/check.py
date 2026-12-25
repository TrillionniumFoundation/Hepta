"""Offline checks of evidence consistency. No target images are loaded."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
PIN = "8ebc0db8fc1f89b524b6f070c88f0a3582bbd04e"


def require(ok,label):
    if not ok:
        raise ValueError(label)


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def check(d):
    def read(name):
        return json.loads((d/(name+".json")).read_bytes())

    summary = read("replay394")
    require(summary["driver"]==digest(HERE/"replay.py") and summary["commit"]==PIN,"replay")
    for name,h in summary["references"].items():
        if name=="shared-raw.json":
            path = HERE.parent/"hia_context_comparison/evidence"/name
        elif name=="replay.json":
            path = HERE.parent/"hia_device_exec/evidence"/name
        else:
            require(Path(name).name==name,"reference path")
            path = d/name
        require(digest(path)==h,"reference "+name)
    rows = {r["path"]:r for r in summary["rows"]}
    prior = json.loads((HERE.parent/"hia_device_exec/evidence/replay.json").read_bytes())
    require(len(summary["rows"])==len(rows)==394,"inventory")
    counts = dict(Counter(r["route"] for r in rows.values()))
    require(counts==summary["counts"]=={"ordinary":353,"new-direct":3,"primitive-json":18,
            "primitive-assembly":6,"borrowed":2,"host-partition":6,"host-nominal":5,"wide-raw":1},
            "route totals")
    for ref in prior["rows"]:
        r = rows[ref["path"]]
        require(r["source"]==ref["input"],"input")
        if ref["group"]!="refused":
            require(r["artifact"]==ref["artifact"] and r["bytes"]==ref["size"],"unchanged output")
    for item,driver in (("lowering","nominal_run"),("selector_bundle","nominal_build"),
                        ("widecheck","compare_five"),("modules","module_summary")):
        require(read(item)["driver"]==digest(HERE/(driver+".py")), "driver "+driver)
    for k in ("modules","selector_bundle","lowering","borr6manifest","five6manifest","primitive6manifest"):
        x = read(k)
        require(x["cold"]==summary["cold"] and
                x.get("compiler",x.get("base_compiler"))==summary["compiler"],"compiler "+k)
    binaries = read("entries")
    require(binaries["driver"]==digest(HERE/"entries.py"),"entry reducer")
    for name in ("flat","elf"):
        ent = binaries[name]
        require(ent["compiler"]==summary["compiler"] and ent["cold"]==summary["cold"] and
                ent["executable"]["sha256"]==summary["entries"][name],"entry")
    primitive = read("primitive6manifest")["executables"]
    for name,key in (("syntax","hia-assembly-to-json"),("import","hia-import-primitive-elf")):
        require(summary["entries"][name]==primitive[key]["sha256"], "primitive")
    require(summary["entries"]["borrow"]==read("borr6manifest")["executables"]["hia-import-borrowed-elf"]["sha256"]
            and summary["entries"]["wide"]==read("five6manifest")["executable"]["sha256"],"native entries")
    fixed = read("five6manifest")["images"]
    require(fixed["W1"]!=fixed["W2"]==fixed["W3"]==fixed["W4"],"fixed point")
    mod = read("modules")
    require([q["calls"] for q in mod["chains"]]==[124,160] and mod["cold_check_count"]==5173 and mod["manifest_members"]==2115,"chains")
    require({r["path"] for r in mod["rows"]}=={p for p,r in rows.items() if r["route"]=="host-partition"},
            "large source set")
    for r in mod["rows"]:
        obs = rows[r["path"]]
        require(obs["source"]==r["source"] and obs["artifact"]==r["elf"] and
                obs["cold_member"]==r["cold_member"] is True and r["unchanged_bodies"] and
                len(r["objects"])==4 and r["compiler_calls"]==10,"module")
    lowered = read("lowering")
    require(lowered["bundle"]==digest(d/"selector_bundle.json") and len(lowered["rows"])==5 and
            len(lowered["selectors"])==5 and lowered["host_object_bridge"] and
            lowered["host_primitive_verification"] and not lowered["standalone_raw_nominal_entry"], "bridge")
    for r in lowered["rows"]:
        obs = rows[r["path"]]
        require((r["source"],r["core"],r["elf"])==(obs["source"],obs["core"],obs["artifact"]),"lowering")
    traces = read("widecheck")
    calls = Counter()
    exports = 0
    require(len(traces["rows"])==6,"comparison domain")
    for r in traces["rows"]:
        obs = rows[r["path"]]
        require((obs["source"],obs["core"],obs["artifact"],obs["execution"])==
                (r["source"],r["input"],r["object"],r["vector_trace_sha256"]),"execution")
        for values in r["counts"].values():
            calls.update(values)
            exports += 1
        require(r["projection"] is None and r["input"]==r["core"],"unmodified input")
        if obs["route"]=="wide-raw":
            require(obs["core"]==obs["source"] and obs["bytes"]==78568 and
                    obs["artifact"]=="3968eb0a362b63e1ff62216c37fec9a24668f151edab356c24c35d560a56c75d",
                    "raw queue object")
    require(exports==11 and calls==Counter(returned=455,trapped=51),"observations")
    print(len(rows),counts,dict(calls))


if __name__=="__main__":
    check(Path(sys.argv[1]).resolve() if len(sys.argv)>1 else HERE/"evidence")
