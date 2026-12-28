"""Validate the four-reader test against the original and independent native inventories."""
import argparse
import base64
from collections import Counter, defaultdict
import csv
from datetime import datetime
from io import StringIO
import json
import lzma
from pathlib import Path
import runpy
from statistics import median

HERE = Path(__file__).resolve().parent
M = runpy.run_path(str(HERE/"measure.py"))
need, digest, pin = (M[k] for k in ("need", "digest", "pin"))
ROUTES = M["ROUTES"]
STAGES = M["F"]["STAGES"] + ("total",)
NATIVE = "94055463dcc23ce5e78048ed491f1a2b76b60e13afa6f59a223ca9c7682415ce"
LISTS = "414a6d9c75e665fd0577937a2b0a190dcf0c713313f37b290e06bc20ab1e74fa"
VM = "a0656a3e502ee7bdc17f85bb82b39bc33cefb31ba95ecc5180583e361ac6c24b"


def validate(r):
    build = json.loads(pin(M["FLOW"]/"build.json", M["BUILD"]))
    stock = json.loads(pin(M["FLOW"]/"flow.json", M["STUDY"]))
    pin(M["FLOW"]/"flow.py", stock["code"])
    pin(M["FLOW"]/"build.py", build["code"])
    need(r["schema"]=="hia.workspace.compact-lists.v1" and r["build"]==M["BUILD"]
         and r["study"]==M["STUDY"] and r["source"]==build["head"]
         and r["driver"]==build["driver"] and r["code"]==M["sources"](), "build inputs")
    need(r["routes"]=={k:list(v) for k,v in ROUTES.items()} and
         r["pins"]=={k:list(v) for k,v in M["PINS"].items()}, "routes")
    images = r["images"]
    need(set(images)==set(M["REQUIRED"]) | set(ROUTES), "tool set")
    need(all(images[k]==build["images"][k] for k in M["REQUIRED"]), "non-reader images")
    need(all(images[k]["sha256"]==v[1] and images[k]["static_exec"] and images[k]["bytes"]>0
             for k,v in M["PINS"].items()), "reader images")
    native = json.loads(pin(HERE.parent/"hia_records_native/native.json", NATIVE))
    need(native["inventory"] == stock["inventory"] and native["routes"]["hia"] == r["routes"]["full"],
         "native input and output digests")
    need(all(native["images"][k] == images[k] for k in r["routes"]["full"]), "native HIA baseline")
    check, controls = M["CHECK"], r["controls"]
    for name, sha, counts in (("syntax", check["SYNTAX"], {"0":1051,"2":5299}),
                               ("limits", check["LIMITS"], {"0":18,"2":18,"3":44}),
                               ("vm", check["DIRTY"], {"full":10,"limit":84,"short_scratch":3}),
                               ("lists", LISTS, {"0":76,"2":35})):
        need(controls[name] == dict(counts=counts, transcript=sha), name)
    need(controls["list_vm"]==dict(cases=72,transcript=VM), "list scratch")
    first, second = r["blocks"]
    need(r["topology"] in ("sysfs","proc-cpuinfo") and len(set(r["siblings"]))==2 and
         len(set(second["cpus"]))==2 and set(second["cpus"]) < set(first["cpus"]) and
         datetime.fromisoformat(first["start"]) < datetime.fromisoformat(first["finish"])
         <= datetime.fromisoformat(second["start"]) < datetime.fromisoformat(second["finish"]), "affinity")
    return stock["inventory"]


def stream(folder, block):
    path = folder/(f"flow-{block}.csv" if block is not None else "times.csv")
    if path.exists():
        return path.read_bytes()
    wrapped = path.with_suffix(".csv.xz.b64").read_bytes()
    raw = base64.b64decode(b"".join(wrapped.splitlines()), validate=True)
    decoder = lzma.LZMADecompressor(format=lzma.FORMAT_XZ, memlimit=96 << 20)
    data = decoder.decompress(raw, max_length=3 << 20)
    need(decoder.eof and not decoder.unused_data, "compressed CSV")
    return data


def read(data, block, inventory, pair=None):
    rows = csv.reader(StringIO(data.decode("ascii")))
    need(tuple(next(rows)) == M["F"]["COLUMNS"], "columns")
    slots, pairs = Counter(), Counter()
    out = []
    schedule = M["schedule"](block) if pair is None else pair
    for turn, rank, names in schedule:
        stages = [req[0] for req in inventory[rank]["requests"]] + [4]
        for pos, route in enumerate(names):
            slots[rank,route,pos] += 1
            if pos:
                pairs[rank,names[pos-1],route] += 1
            launched = 0
            for i, stage in enumerate(stages):
                row = next(rows, None)
                need(row and len(row)==14 and row[:7]==list(map(str,(block,turn,rank,pos,route,stage,i))), "row")
                values = list(map(int,row[7:]))
                need(min(values)>=0 and values[0]>0, "counter")
                if stage == 4:
                    need(values[0]>=launched, "total time")
                else:
                    launched += values[0]
                out.append((block,turn,rank,route,stage,values))
    n, count = (4,3) if pair is None else (2,6)
    need(next(rows, None) is None and len(out)==522*12*n, "complete trial")
    need(len(slots)==62*n*n and len(pairs)==62*n*(n-1) and
         set(slots.values())==set(pairs.values())=={count}, "balance")
    return out


def summarize(rows, baseline="full", comparisons_to_run=("lists","scalar","combined")):
    passes = defaultdict(lambda: defaultdict(lambda:[0]*7))
    files = defaultdict(list)
    for block, turn, rank, route, stage, values in rows:
        record = passes[route,STAGES[stage]][block,turn]
        for i,v in enumerate(values):
            record[i] += v
        if stage == 4:
            files[route,rank].append(values[0])
    timing, comparisons = {}, {}
    for (name, stage), work in sorted(passes.items()):
        runs = list(work.values())
        timing.setdefault(name,{})[stage] = dict(wall_ms=round(median(r[0] for r in runs)/1e6,3),
            cpu_ms=round(median(r[1]+r[2] for r in runs)/1000,3), major_faults=sum(r[6] for r in runs))
    for name in comparisons_to_run:
        comparison = comparisons[name] = dict(files_faster=sum(median(files[name,k])<median(files[baseline,k])
                                                               for k in range(62)))
        for stage in ("reader","total"):
            a,b = passes[name,stage],passes[baseline,stage]
            ratios = [a[k][0]/b[k][0] for k in a]
            comparison[stage] = dict(ratio=round(median(ratios),6), passes=len(a), wins=sum(x<1 for x in ratios),
                                     saved_ms=round(median(b[k][0]-a[k][0] for k in a)/1e6,3))
    return dict(timing=timing, paired=comparisons, commands=sum(r[4]<4 for r in rows),
                workspaces=sum(r[4]==4 for r in rows))


def analyze(folder):
    doc = json.loads((folder/"results.json").read_bytes())
    inventory = validate(doc)
    blocks = []
    for n, row in enumerate(doc["blocks"]):
        data = stream(folder, n)
        need(row["block"]==n and digest(data)==row["sha256"], "CSV identity")
        blocks.append(read(data,n,inventory))
    return dict(blocks=[summarize(b) for b in blocks], pooled=summarize(blocks[0]+blocks[1]))


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--records", type=Path, default=HERE)
    print(json.dumps(analyze(parser.parse_args().records), sort_keys=True, indent=2))
