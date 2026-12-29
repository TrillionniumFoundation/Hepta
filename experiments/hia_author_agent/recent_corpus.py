# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Cross-check every native recent-result position across the frozen primitive HIA assembly corpus."""
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from recent import IMAGE, SOURCE, inspect
from rename import digest,pinned,require,wire
from rename_corpus import BASE,INDEX,inventory


def check(task):
    root,inputs,tool,record=task
    sys.path.insert(0,str(root))
    path,pin,surface=record[:3]
    raw=pinned(inputs/path,pin)
    try:
        result=inspect(tool,raw,pin)
    except Exception as exc:
        raise ValueError(path+" "+str(exc)) from exc
    return dict(path=path,surface=surface,sites=result["count"],source_bytes=len(raw),names=result["names"],
                output_bytes=result["native_bytes"],operations=result["operations"],proof=digest(wire(result)))


def run(root,inputs,refs,tool,jobs):
    pinned(tool,IMAGE)
    records=inventory(refs)
    rows=[]
    with ProcessPoolExecutor(max_workers=jobs) as pool:
        for row in pool.map(check,[(root,inputs,tool,r) for r in records]):
            rows.append(row)
            if len(rows)%50==0:
                print(len(rows),row["path"],row["sites"],file=sys.stderr,flush=True)
    pinned(tool,IMAGE)
    require([r["path"] for r in rows]==[r[0] for r in records],"source order")
    largest=max(rows,key=lambda r:r["sites"])
    return dict(schema="hepta.experimental.hia.recent-corpus.v1",revision=BASE,pinned_matrix=INDEX,
                native_reader=IMAGE,reader_source=SOURCE,sources=len(rows),source_bytes=sum(r["source_bytes"] for r in rows),
                native_output_bytes=sum(r["output_bytes"] for r in rows),names=sum(r["names"] for r in rows),
                checked_sites=sum(r["sites"] for r in rows),checked_offsets=sum(7*r["sites"] for r in rows),
                operations=sum((r["operations"] for r in rows),Counter()),
                nonempty=Counter(r["surface"] for r in rows if r["sites"]),
                expanded=sum(r["sites"]>16 for r in rows),largest=largest["path"],max_sites=largest["sites"],
                ordered_checks=digest(wire(rows)),inputs_executed=False,writes_sources=False,
                drivers={n:digest((HERE/n).read_bytes()) for n in
                         ("recent.py","recent_corpus.py","recent.hia.inc","commute.hepta","commute.py",
                          "commute_rules.py","size_batches.py","rename.py","rename_corpus.py","bridge.py")})


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root",type=Path)
    parser.add_argument("reader",type=Path)
    parser.add_argument("--inputs",type=Path)
    parser.add_argument("--references",type=Path,default=HERE.parent/"hia_agent_audit")
    parser.add_argument("--jobs",type=int,choices=range(1,5),default=2)
    arg=parser.parse_args()
    paths=arg.root,arg.inputs or arg.root,arg.references,arg.reader
    print(json.dumps(run(*(p.resolve(strict=True) for p in paths),arg.jobs),indent=2,sort_keys=True))
