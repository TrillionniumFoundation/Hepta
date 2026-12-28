"""Audit and summarize the retained four-way, four-stage observations offline."""
import argparse
from collections import defaultdict
from datetime import datetime
import json
from pathlib import Path
import runpy
from statistics import median

HERE = Path(__file__).resolve().parent
M = runpy.run_path(str(HERE/"measure.py"))
A, need, pin, digest = (M[k] for k in ("A", "need", "pin", "digest"))
STAGES = A["STAGES"]


def audit(doc):
    need(doc["schema"]=="hia.reader.native-pairs.v1" and doc["cpu"], "metadata")
    pin(HERE/"measure.py", doc["code"])
    first, second = doc["blocks"]
    need(len(second["cpus"])==2 and set(second["cpus"])<set(first["cpus"]), "affinity")
    siblings = [{int(token) for token in group.split(",")} for group in doc["siblings"]]
    need(len(siblings)==2 and siblings[0].isdisjoint(siblings[1]) and
         all(cpu in group for cpu,group in zip(second["cpus"], siblings)), "sibling sets")
    stop = None
    for i, record in enumerate(doc["blocks"]):
        start, end = (datetime.fromisoformat(record[k]) for k in ("start", "finish"))
        need(record["block"]==i and start.tzinfo and start<end and (not stop or stop<=start), "timing")
        need(sorted(set(record["cpus"]))==record["cpus"], "CPU list")
        need(all(len(record[k])==3 and min(record[k])>=0 for k in ("before", "after")), "load")
        stop = end


def summarize(rows):
    bases = ("full", "rust", "cpp")
    values = A["summarize"](rows, bases[0], ("combined",))
    pairs = {name:A["summarize"](rows, name, ("combined",))["paired"]["combined"] for name in bases}
    totals = defaultdict(lambda:[0,0])
    for block, turn, rank, route, stage, counters in rows:
        total = totals[block, turn, route, STAGES[stage]]
        total[0] += counters[0]
        total[1] += counters[1]+counters[2]
    for name, result in pairs.items():
        for stage in STAGES:
            runs = [(t, totals[b,i,name,s]) for (b,i,k,s),t in totals.items() if k=="combined" and s==stage]
            need(min(min(x) for pair in runs for x in pair)>0, "empty wall or CPU")
            wall = [a[0]/b[0] for a,b in runs]
            cpu = [a[1]/b[1] for a,b in runs]
            details = dict(ratio=round(median(wall),6), passes=len(wall), wins=sum(r<1 for r in wall),
                           saved_ms=round(median(b[0]-a[0] for a,b in runs)/1e6,3))
            if stage in ("reader","total"):
                need(details==result[stage], "paired aggregation")
            result[stage] = dict(details, cpu_ratio=round(median(cpu),6), cpu_wins=sum(r<1 for r in cpu))
    values["paired"] = pairs
    return values


def analyze(folder):
    doc = json.loads((folder/"pairs.json").read_bytes())
    audit(doc)
    build = json.loads(pin(folder/"build.json", doc["build"]))
    inventory, _ = M["validate"](build)
    blocks = []
    for i, record in enumerate(doc["blocks"]):
        csv = A["stream"](folder,i)
        need(digest(csv)==record["sha256"], "timing identity")
        blocks.append(M["read"](csv,i,inventory,None))
    return dict(blocks=[summarize(b) for b in blocks], pooled=summarize(blocks[0]+blocks[1]))


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--records", type=Path, default=HERE)
    print(json.dumps(analyze(parser.parse_args().records), sort_keys=True, indent=2))
