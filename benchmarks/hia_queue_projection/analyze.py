"""Read all balanced batches. No warmup or extreme-value samples are removed."""
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import sys

LABELS = ("hia_original", "hia_projected", "cpp", "rust")
SIZES = ("1","4","8","mixed_1_to_8")
COMP = ((0,1),(1,2),(1,3))
N = 4096


def require(ok,why):
    if not ok:
        raise ValueError(why)


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def numbers(values):
    ordered = sorted(values)
    n = len(values)
    return {"median":median(ordered),"min":ordered[0],"max":ordered[-1],
            "p10":ordered[(n-1)//10],"p90":ordered[9*(n-1)//10]}


def summary(d):
    raw = {}
    alternative = (d/"proof.json").is_file()
    labels = ("hia_projected","hia_select","hia_mask","cpp") if alternative else LABELS
    compare = ((0,1),(0,2),(1,2),(2,3)) if alternative else COMP
    seen = Counter()
    totals = defaultdict(set)
    machines = set()
    files = {}
    for run in range(4):
        path = d/("samples%d.csv"%run)
        files[path.name] = digest(path)
        for line in path.read_text().splitlines():
            r,j,g,position,arm,core,wall,cpu,answer = map(int,line.split(","))
            key = (r,j,g,arm)
            require(r==run and 0<=j<24 and 0<=g<4 and 0<=position<4 and 0<=arm<4
                    and key not in raw and min(cpu,wall)>0,"batch")
            order = ((0,1,3,2),(1,2,0,3),(2,3,1,0),(3,0,2,1))
            require(order[(r+j+g)%4][position]==arm,"order")
            machines.add(core)
            seen[(r,g,position,arm)] += 1
            totals[g].add(answer)
            raw[key] = (wall/N,cpu/N)
    require(len(raw)==4*24*4*4 and len(seen)==4**4 and set(seen.values())=={6},"balance")
    require(all(len(s)==1 for s in totals.values()) and len(machines)==1,"outputs and affinity")
    for f in ("sources.sha256","products.sha256","receipt.json","versions.txt"):
        files[f] = digest(d/f)
    if alternative:
        proof = json.loads((d/"proof.json").read_bytes())
        files["proof.json"] = digest(d/"proof.json")
        for kind in ("select","mask"):
            a = proof["rows"][kind]
            require(a["status"]==a["second_check"]=="proved" and
                    a["wrong_value"]==a["short_bound"]=="disproved" and
                    a["object"]+"  "+kind+".o" in (d/"products.sha256").read_text().splitlines(),
                    "candidate "+kind)
    receipt = json.loads((d/"receipt.json").read_bytes())
    require(receipt["max_before"]==25 and receipt["max_after"]==10 and
            receipt["machine_code_equivalence_proved"] is False,"projection")
    report = dict(samples=files,rounds_per_process=24,processes=4,core=next(iter(machines)),
                  timed_calls_per_arm=len(raw)*N//4,validation_calls_per_process_per_arm=4096+4*N,
                  calls_per_timed_batch=N,discarded_timed_batches=0,rows=[])
    for axis,metric in enumerate(("wall_ns","thread_cpu_ns")):
        for n,group in enumerate(SIZES):
            measurements = [[raw[run,i,n,l][axis] for run in range(4) for i in range(24)] for l in range(4)]
            row = dict(group=group,metric=metric,ns_per_call={},paired_time_ratios={})
            for label,cells in zip(labels,measurements):
                row["ns_per_call"][label]=numbers(cells)
            for left,right in compare:
                ratios = [a/b for a,b in zip(measurements[left],measurements[right],strict=True)]
                stats = numbers(ratios)
                stats["medians_by_process"] = [median(ratios[p:p+24]) for p in range(0,96,24)]
                stats["numerator_faster_batches"] = sum(r<1 for r in ratios)
                row["paired_time_ratios"][labels[left]+"_over_"+labels[right]] = stats
            report["rows"].append(row)
    return report


if __name__=="__main__":
    d = Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().parent/"evidence"
    out = summary(d)
    if len(sys.argv)>2:
        Path(sys.argv[2]).write_text(json.dumps(out,indent=2,sort_keys=True)+"\n")
    for row in out["rows"]:
        print(row["metric"],row["group"],*(round(r["median"],3)
                for k in ("ns_per_call","paired_time_ratios") for r in row[k].values()))
