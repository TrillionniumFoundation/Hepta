"""Read-only statistical analysis of the two immutable #1978 timing ledgers.
No binary, source compiler, loader, or native HIA execution is involved.
"""
import collections
import gzip
import hashlib
import itertools
import json
import math
import pathlib
import statistics
import sys

PIN = {
    "output-report.json.gz": ("7351bfb9e8216cda6a8669083bbcb53d9ccc0e379b5bb13b21ac63041a1acf7b", "1ec2642734426b66889a8810377f08062bbbfaa9c764cb98a4a687892060195a"),
    "output-repeat-report.json.gz": ("8034f6c87ea63b7236df0177887f36c8487d8fa99ed04f6e9ad726d73291ff83", "1fccf8a4855e3746174daa6aa2a8a7fd90da17fec91e640f8f2a7572475948ee"),
    "output-samples.json.gz": ("fecd722b6c406be13fc6419316cd3bd2fdfbdd1ce91fc9f8ed83ccb7f7ee00bb", "413a8376f789b70690bf2b593575596c8a875a5e053dff6b1bd2c9c0c606ad16"),
    "output-repeat-samples.json.gz": ("26592127ced4ac0eea9c0d86fe65d52d5c2a02343d636becc8f732548833e7fe", "66b1b85f9a48ca440ee90c51055bb09c9ba359603daa2033065b9227af78cdc5"),
}
ARMS=("cpp","rust","spill")
PERMS=set(itertools.permutations(ARMS))
METRICS=("cpu_ns","wall_ns")

def require(cond, message):
    if not cond:
        raise ValueError(message)

def read(root, name):
    data=(root/name).read_bytes()
    raw=gzip.decompress(data)
    actual=(hashlib.sha256(data).hexdigest(), hashlib.sha256(raw).hexdigest())
    require(actual==PIN[name], f"identity mismatch: {name}")
    return json.loads(raw)

def gmean(v):
    return math.exp(statistics.mean(map(math.log,v)))

def campaign(report, samples):
    grouped=collections.defaultdict(list)
    require(len(samples)==2052, "sample count")
    require(report["actual_samples"]==len(samples), "report count")
    for row in samples:
        require(row["arm"] in ARMS and row["every_return_checked"] is True, "arm or return flag")
        require(type(row["round"]) is int and 0<=row["round"]<12, "round")
        require(row["timed_calls"]==131072 and all(type(row[m]) is int and row[m]>0 for m in METRICS), "timing")
        grouped[(row["name"],row["round"])].append(row)
    names=sorted({n for n,_ in grouped})
    require(len(names)==57 and set(names)==set(report["exact_symbol_sizes"]), "graph roster")
    require(len(grouped)==57*12, "paired groups")
    require(sum(r["timed_calls"] for r in samples)==report["actual_timed_calls"], "call count")
    metrics={m:{} for m in METRICS}
    for n in names:
        sequences=collections.Counter()
        for rd in range(12):
            rows=sorted(grouped[(n,rd)],key=lambda r:r["order"])
            order=tuple(r["arm"] for r in rows)
            require(order in PERMS and [r["order"] for r in rows]==[0,1,2], "order")
            sequences[order]+=1
            require(len({r["checksum"] for r in rows})==1 and len({r["warm_checksum"] for r in rows})==1, "checksums")
            require(all(r["graph_order"]==report["schedule"][rd].index(n) for r in rows), "graph schedule")
        require(set(sequences)==PERMS and set(sequences.values())=={2}, "permutation balance")
    for metric in METRICS:
        for ref in ARMS[:2]:
            by_graph={}
            for n in names:
                ratios=[]
                for rd in range(12):
                    values={r["arm"]:r[metric] for r in grouped[(n,rd)]}
                    ratios.append(values[ref]/values["spill"])
                orig=report["all57"][ref+"_over_spill"][metric]["per_graph"][n]
                require(ratios==orig["ratios"] and statistics.median(ratios)==orig["median_ratio"], "original ratio mismatch")
                by_graph[n]=statistics.median(ratios)
            metrics[metric][ref]=by_graph
    return metrics

def family(n):
    for prefix in ("chain","pressure","cmp_dead_overwrite","dead_tail","right_reuse","signedness","v2_"):
        if n.startswith(prefix):
            return prefix
    raise ValueError(n)

def sign(v):
    return "win" if v>1 else "loss" if v<1 else "tie"

def compare(first,repeat,report1):
    names=sorted(first["cpu_ns"]["cpp"])
    result={}
    for metric in METRICS:
        out={}
        for ref in ARMS[:2]:
            a,b=first[metric][ref],repeat[metric][ref]
            transitions=collections.Counter((sign(a[n]),sign(b[n])) for n in names)
            out[ref]={
                "transition_counts": {x+"_"+y:c for (x,y),c in sorted(transitions.items())},
                "consistent_win": [n for n in names if a[n]>1 and b[n]>1],
                "consistent_loss": [n for n in names if a[n]<1 and b[n]<1],
                "geometric_mean_of_graph_medians": [gmean(a.values()),gmean(b.values())],
                "median_run_to_run_absolute_log_ratio_change": statistics.median(abs(math.log(a[n]/b[n])) for n in names),
            }
        def all_ratios(n):
            return [x[metric][r][n] for x in (first,repeat) for r in ARMS[:2]]
        out["both_references_both_runs"]={
            "wins": [n for n in names if min(all_ratios(n))>1],
            "losses": [n for n in names if max(all_ratios(n))<1],
            "mixed_or_tied": [n for n in names if min(all_ratios(n))<=1<=max(all_ratios(n))],
        }
        out["families"]={}
        for fam in sorted({family(n) for n in names}):
            ns=[n for n in names if family(n)==fam]
            out["families"][fam]={
                "count":len(ns),
                "both_comparators_both_runs_loss_count":sum(max(all_ratios(n))<1 for n in ns),
                "median_per_graph_ratio":{r:[statistics.median(x[metric][r][n] for n in ns) for x in (first,repeat)] for r in ARMS[:2]},
            }
        result[metric]=out
    result["graph_rows"]=[{
        "graph":n, "family":family(n), "reported_symbol_size_bytes":report1["exact_symbol_sizes"][n],
        "paired_median_ratio":{metric:{r:[first[metric][r][n],repeat[metric][r][n]] for r in ARMS[:2]} for metric in METRICS}
    } for n in names]
    return result

def main(root):
    r1,r2=(read(root,n) for n in ("output-report.json.gz","output-repeat-report.json.gz"))
    s1,s2=(read(root,n) for n in ("output-samples.json.gz","output-repeat-samples.json.gz"))
    require(r1["exact_symbol_sizes"]==r2["exact_symbol_sizes"],"symbol sizes changed")
    require(r1["compiler"]==r2["compiler"],"compiler identity changed")
    require(r1["native_input_corpus_sha256"]==r2["native_input_corpus_sha256"],"input identity changed")
    results=compare(campaign(r1,s1),campaign(r2,s2),r1)
    return {"source_commit":"c58d18731ec23383633a40832aecb19a8f9e9665", "source_pr":1978,
            "pinned_archive_and_raw_sha256":PIN, "scope":"read-only descriptive analysis, 2 fixed campaigns on one host; no new native execution or performance qualification",
            "n_graphs":57,"n_samples":len(s1)+len(s2),"n_timed_calls_original":sum(r["timed_calls"] for r in s1+s2),
            "comparative_ratio_direction":"reference elapsed / HIA elapsed; >1 favors HIA",
            **results}

if __name__=="__main__":
    print(json.dumps(main(pathlib.Path(sys.argv[1] if len(sys.argv)>1 else pathlib.Path(__file__).parent/"compact")),indent=2,sort_keys=True,allow_nan=False))
