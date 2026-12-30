# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""CPU and wall-clock paired ratios across all 35 rounds."""
from collections import Counter
from hashlib import sha256
import csv
import json
from statistics import median,quantiles
import sys

raw=sys.stdin.buffer.read()
rows=[{k:int(v) for k,v in row.items()} for row in csv.DictReader(raw.decode().splitlines())]
if len(rows)!=6*35*5:
    raise ValueError("sample count")
names=("branch","select","cpp","rust","register")
out=dict(samples_sha256=sha256(raw).hexdigest(), calls_per_sample=1000000, profiles={})
for pc in (0,10,50,75,90,100):
    group=[r for r in rows if r["percent"]==pc]
    if (len(group)!=175 or len({r["checksum"] for r in group})!=1 or
            len({(r["round"],r["index"]) for r in group})!=175 or
            Counter((r["kind"],r["index"]) for r in group)!=Counter(
                {(k,i):7 for k in range(5) for i in range(5)})):
        raise ValueError("balance")
    this=out["profiles"][pc]={}
    for clock in ("cpu_ns","wall_ns"):
        t={(r["kind"],r["round"]):r[clock] for r in group}
        if min(t.values())<=0:
            raise ValueError("time")
        profile=this[clock]=dict(ns={name:median(t[k,r] for r in range(35))/1e6
                                     for k,name in enumerate(names)})
        for k,name in enumerate(names[:-1]):
            a=[t[4,r]/t[k,r] for r in range(35)]
            q=quantiles(a,n=10,method="inclusive")
            profile["register_over_"+name]=dict(median=round(median(a),6),
                  p10=round(q[0],6),p90=round(q[8],6),faster=sum(v<1 for v in a))
print(json.dumps(out,indent=2,sort_keys=True))
