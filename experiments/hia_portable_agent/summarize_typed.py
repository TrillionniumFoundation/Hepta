"""Recompute fixed-schedule comparisons. No executable or compiler is launched."""
import argparse
from collections import Counter
import gzip
import json
from pathlib import Path
from statistics import median
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import compare_typed as bench

need,pin = bench.need,bench.pin
PANEL,MODES = bench.PANEL,bench.MODES
TRIPLES = [(p,w) for _,w,p in bench.TRIPLES]


def load(path):
    with (gzip.open if path.suffix==".gz" else open)(path,"rb") as f:
        raw=f.read(8<<20)
    need(0<len(raw)<8<<20,"bounded raw report")
    report=json.loads(raw)
    need(report["driver"]==pin((HERE/"compare_typed.py").read_bytes())
         and report["helper"]==bench.HELPER and report["input_index"]==bench.INDEX,
         "changed driver, helper or product set")
    need(report["status"]=="PASS" and report["static"]["affine_checks"]==496,
         "successful checks required")
    return pin(raw),report


def balance(orders):
    need(len(orders)==14 and all(sorted(row)==list(range(7)) for row in orders),"permutation")
    slots=Counter((j,k) for row in orders for j,k in enumerate(row))
    edges=Counter((a,b) for row in orders for a,b in zip(row,row[1:]))
    need(len(slots)==49 and len(edges)==42 and set(slots.values())==set(edges.values())=={2},
         "missing counterbalance")


def verify(raw,expected,driver):
    timing=raw["timing"]
    need(timing and tuple(timing["panel"])==PANEL and timing["clock"]=="perf_counter_ns"
         and timing["samples"]==124*2*14*7 and timing["samples_per_cell"]==14 and
         timing["modeled_input_rows"]==bench.N and timing["table_sha256"]==driver,"workload")
    table={(r["plan"],r["width"]):r for r in timing["observations"]}
    need(len(timing["observations"])==len(table)==len(TRIPLES) and set(table)==set(TRIPLES),
         "missing plans")
    changes=0
    for key,row in table.items():
        for m,mode in enumerate(MODES):
            r=row[mode]
            need(r["checksum"]==expected[key][m],"different checksum "+str(key))
            balance(r["order"])
            need(len(r["ns"])==len(r["cpus"])==14,"sample count")
            for sample,cpus in zip(r["ns"],r["cpus"],strict=True):
                need(len(sample)==len(cpus)==7 and all(type(v) is int and v>0 for v in sample),
                     "nonpositive time or missing CPU")
                changes+=sum(a!=b for a,b in cpus)
    need(changes==timing["observed_cpu_changes"],"CPU transitions")
    return table


def ratio(panel,mode,k):
    # One profile, one independent process. Keep the denominator paired
    # within each of the fourteen counterbalanced rounds.
    return median(vals[0]/vals[k] for vals in panel[mode]["ns"])


def fold_summary(keys,mode,trials):
    stats={}
    for k,name in enumerate(PANEL[1:],1):
        grid=[[ratio(t[key],mode,k) for t in trials] for key in keys]
        center=[median(row) for row in grid]
        stats[name]=dict(
            hia_over_competitor=round(median(center),6),
            per_run=[round(median(row),6) for row in zip(*grid)],
            below_one_all_runs=sum(max(row)<1 for row in grid),
            above_one_all_runs=sum(min(row)>1 for row in grid),
            below_098_all_runs=sum(max(row)<0.98 for row in grid),
            above_102_all_runs=sum(min(row)>1.02 for row in grid))
    ns={}
    for k,name in enumerate(PANEL):
        values=[median(sample[k] for sample in t[key][mode]["ns"])/bench.N
                for key in keys for t in trials]
        ns[name]=round(median(values),6)
    return dict(profiles=len(keys),ratios=stats,median_ns_per_record=ns)


def run(paths):
    corpus=bench.data()
    expected={key:bench.expected(*key,corpus) for key in TRIPLES}
    identities=[]
    panels=[]
    saved=None
    for path in paths:
        identity,report=load(path)
        if saved is not None:
            need(saved["static"]==report["static"] and saved["compilation"]==report["compilation"],
                 "compiler, program or code drift")
        identity_record=dict(uncompressed_json_sha256=identity,
                             cpu_transitions=report["timing"]["observed_cpu_changes"])
        need(all(item["uncompressed_json_sha256"]!=identity for item in identities),
             "same observation supplied twice")
        panels.append(verify(report,expected,pin(corpus.tobytes())))
        identities.append(identity_record)
        saved=report
    linked={(r["plan"],r["width"]):r for r in saved["static"]["linked_leaves"]}
    need(set(linked)==set(TRIPLES),"static coverage")
    same={}
    for k in bench.COMPILERS:
        matching=[key for key in TRIPLES if linked[key]["code"]["hia"]==linked[key]["code"][k]]
        need(len(matching)==saved["static"]["comparisons"][k]["same_bytes"],"static equality count")
        control={}
        if matching:
            for mode in MODES:
                drift=[abs(ratio(t[key],mode,PANEL.index(k))-1) for key in matching for t in panels]
                control[mode]=dict(abs_ratio_minus_one_median=round(median(drift),6),
                                   abs_ratio_minus_one_max=round(max(drift),6))
        same[k]=dict(count=len(matching),identical_leaf_drift=control)
    groups={"all":TRIPLES}
    for w in (32,64):
        groups[f"u{w}"]=[key for key in TRIPLES if key[1]==w]
    for n in range(2,7):
        groups[f"arity_{n}"]=[key for key in TRIPLES if (len(key[0])+1)//2==n]
    cells={k:{m:fold_summary(keys,m,panels) for m in MODES} for k,keys in groups.items()}
    print(json.dumps(dict(
        schema="hepta.hia.typed-x86-paired-summary.v1",status="PASS",
        driver=saved["driver"],summary_driver=pin(Path(__file__).read_bytes()),
        index=saved["input_index"],profiles=len(TRIPLES),runs=identities,
        static=saved["static"]["comparisons"],exact_matches=same,
        samples=124*2*14*7*len(panels),compiler_identities=saved["compilation"],
        paired=cells,
        method=[
            "Ratios below one mean shorter HIA times. A median paired ratio is computed per profile per process.",
            "Aggregate first over processes, then profiles. No migration, schedule or outlier filtering.",
            "Every implementation occurs twice in every position, and each directed neighbor pair occurs twice.",
            "The descriptive two-percent band is not a test of statistical significance.",
            "Inline results span complete loops. HIA and all non-inline versions include the same indirect call.",
            "Only these x86-64 folds and this table were measured. Setup, verification and compile time are excluded."]),
        sort_keys=True,indent=2))


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reports",type=Path,nargs="+")
    run(parser.parse_args().reports)
