# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Check every object against the prior SDK and linker campaign without invoking user code."""
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context
from pathlib import Path
import json
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import forge

TARGETS = ("aarch64-unknown-linux-gnu","aarch64-linux-android","arm64-apple-macos13",
           "arm64-apple-ios16.0","aarch64-pc-windows-msvc")
GROUPS = {"hepta":"e002d4b9803731a735f962b4e4e77e247708eddf9c9c24bb056de64c0319c85e",
          "runtime":"9f6032ea5a4a2f01d22feaae050e218c36cb0d1418fcf1add5b9e622300daa1a"}


def check(pair):
    import verify as cold
    path,row = pair
    src = start.pin(path,row["source"])
    import binding
    sizes = []
    alias = ""
    for j,t in enumerate(TARGETS):
        wire = t.encode()+b"\n"+src
        start.need(len(wire) <= 1<<20,"source budget")
        out = cold.guest(tool,wire)
        start.need(start.digest(out) == row["objects"][j] and len(out) == row["sizes"][j],
                   (path,t,"object"))
        if j == 0:
            if row["exports"]:
                kind = "public"
            else:
                kind = binding.profile(src)
                if not kind:
                    import re
                    header = src.partition(b"\n")[2].partition(b"\n")[0]
                    kind = ("other-name" if re.match(rb"fn \w+\(\w+:readbuf,\w+:mutbuf,\w+:mutbuf\) -> \(u32\)",header)
                            else "other-abi")
                else:
                    allow = {(row["source"],row["objects"][0])}
                    derived,_ = binding.bind(cold,binder,allow,src,out,b"hia_test_entry","f0",binding.STACK)
                    alias = start.digest(derived)
        sizes.append(len(out))
    return sizes,(row["source"],row["objects"][0],kind,alias)


def locations(h,r,x):
    import verify as cold
    d = h/"experiments"
    first = start.pin(d/"hia_runtime_corpus/sources.jsonl",cold.BASE)
    second = start.pin(d/"hia_arm64_runtime_objects/extra.json",cold.EXTRA)
    places = {path:(r,key) for path,key,_ in map(json.loads,first.splitlines())}
    places.update({path:(x,key) for path,key in json.loads(second)})
    start.need(len(places) == 796,"inputs")
    return places


def main(h,r,x,kit):
    global tool,binder,start
    b = h/"experiments/hia_arm64_entry_binding"
    start,_ = forge.load(h)
    sys.path.insert(0,str(b))
    import verify as cold
    tool,binder = kit/"hia-target",kit/"hia-bind"
    start.pin(tool,forge.IMAGE)
    start.pin(binder,forge.TOOL)
    known = json.loads(start.pin(b/"results.json","4d14707ccc0fd3b27b54cc7e2e97fe796d6132814592820f5bd602a8149a9829"))
    start.need(cold.guest(tool,b"targets\n") == "".join(t+"\n" for t in TARGETS).encode(),"targets")
    places = locations(h,r,x)
    e = h/"experiments/hia_arm64_runtime_targets"
    group_results = {}
    distinct = set()
    with ProcessPoolExecutor(max_workers=4,mp_context=get_context("fork")) as pool:
        for key,stamp in GROUPS.items():
            rows = list(map(json.loads,start.pin(e/(key+".jsonl"),stamp).splitlines()))
            inputs = []
            for row in rows:
                p = row["path"]
                if key == "hepta":
                    where = h
                else:
                    where,sha = places[p]
                    start.need(sha == row["source"],p)
                inputs.append((where/p,row))
                distinct.add(row["source"])
            totals,bindings = zip(*pool.map(check,inputs),strict=True)
            ordered = start.digest(json.dumps(bindings,separators=(",",":")).encode())
            eligible = sum(bool(a) for _,_,_,a in bindings)
            start.need(ordered == known[key]["ordered"] and eligible == known[key]["eligible"],key)
            group_results[key] = dict(programs=len(rows),objects=len(rows)*5,
                                      bytes=[sum(a) for a in zip(*totals,strict=True)],
                                      source_bytes=sum(path.stat().st_size for path,_ in inputs),
                                      ledger=stamp,aliases=eligible,binding_digest=ordered)
    for i in (237,241):
        path,(where,key) = list(places.items())[i]
        for t in TARGETS:
            cold.guest(tool,t.encode()+b"\n"+start.pin(where/path,key),75)
    start.need(len(distinct) == 1145,"input identities")
    print(json.dumps(dict(groups=group_results,targets=TARGETS,distinct=len(distinct),
                          assembler=forge.IMAGE,binder=forge.TOOL,rejected_fragments=10,executed_corpus=False),
                     sort_keys=True,indent=2))


if __name__ == "__main__":
    main(*(Path(x).resolve(strict=True) for x in sys.argv[1:]))
