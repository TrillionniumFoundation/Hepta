# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Check recorded metadata, exact paired schedule and summary without running HIA."""
from itertools import permutations
from pathlib import Path
import json
import math
import random
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from timing import analyze,need,pinned,digest,LABELS,BLOCKS,CALLS,NATIVE,SEED,MAC


def compare(a,b):
    need(type(a)==type(b),"value type")
    if isinstance(a,dict):
        need(a.keys()==b.keys(),"report fields")
        for k,v in a.items():
            compare(v,b[k])
    elif isinstance(a,list):
        need(len(a)==len(b),"list size")
        for x,y in zip(a,b):
            compare(x,y)
    elif isinstance(a,float):
        need(math.isclose(a,b,rel_tol=1e-12),"float result")
    else:
        need(a==b,"result")


def replay(report,seed,rows):
    need(report["bench"]==digest((HERE/"bench.c").read_bytes()),"benchmark C")
    need(report["seed"]==seed and report["blocks"]==BLOCKS and report["calls"]==CALLS,"settings")
    need(set(report["linked"])==set(LABELS),"linked roles")
    for role,slot,body,size in zip(LABELS,[0,2,3],[68,24,20],[424,376,376]):
        entry=report["linked"][role]
        need(entry["text_bytes"]==body and entry["object_bytes"]==size and
             entry["object"]==report["objects"][MAC][slot] and entry["direct_calls"]==17
             and entry["entry_mod64"]==32,"linked identity")
    rng=random.Random(seed)
    need(len(rows)==6*BLOCKS,"records")
    for block in range(BLOCKS):
        orders=list(permutations(LABELS))
        rng.shuffle(orders)
        for pos,order in enumerate(orders):
            row=rows[6*block+pos]
            need(row["order"]==list(order) and row["seed"]==rng.getrandbits(32) and
                 row["rev"]==(block+pos)%2 and row["block"]==block,"pair schedule")
            need(set(row["ns"])=={"1","8"},"modes")
            for mode in row["ns"].values():
                need(set(mode)==set(LABELS) and all(type(n) is int and n>0 for n in mode.values()),
                     "timing data")
    compare(analyze(rows),report["results"])


def main():
    native=json.loads((HERE/"native.json").read_bytes())
    need(native["mobile"]["sha256"]==NATIVE,"native tool")
    sdk=json.loads(pinned(HERE/"sdk.json","f96a60f6e078d7d26fd6b7e6a4214929e376c6d20a861469c09e7ded4b5a1e0c"))
    need(sdk["packet"]==native["replay"]["sdk_packet"],"SDK packet")
    identity=None
    for label,seed in [("timing",SEED),("holdout",271828)]:
        report=json.loads((HERE/(label+".json")).read_bytes())
        raw=pinned(HERE/(label+".jsonl"),report["raw_sha256"])
        rows=[json.loads(r) for r in raw.splitlines()]
        replay(report,seed,rows)
        fixed={k:report[k] for k in ("bench","caller","objects","linked","cpu","clang")}
        if identity is None:
            identity=fixed
        compare(identity,fixed)
        for mode in ("1","8"):
            stats=report["results"][mode]
            ns=[round(stats["ns_per_call"][k]["median"],6) for k in LABELS]
            ratio=stats["paired_elapsed_ratio"]["mul_over_add"]
            print(label,mode,"median ns",ns,"mul/add",ratio["median"],"interval",ratio["ci95"])


if __name__=="__main__":
    main()
