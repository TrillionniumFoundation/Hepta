# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Rebuild a transient Runtime index using the fixed compiler and source trees."""
from concurrent.futures import ProcessPoolExecutor
import json
from multiprocessing import get_context
from pathlib import Path
import sys


def sources(cold,root):
    tree = root/"experiments"
    base = cold.pin(tree/"hia_runtime_corpus/sources.jsonl",cold.BASE)
    extra = cold.pin(tree/"hia_arm64_runtime_objects/extra.json",cold.EXTRA)
    result = [(p,key) for p,key,kind in map(json.loads,base.splitlines())]
    cold.need(len(result) == 791,"base")
    result += [(p,key) for p,key in json.loads(extra)]
    cold.need(len(result) == 796,"all")
    return result


def checked(cold,root,raw):
    expected = sources(cold,root)
    if cold.digest(raw) == cold.RUNTIME:
        records = list(map(json.loads,raw.splitlines()))
        cold.need([(r["path"],r["source"]) for r in records] == expected,"order")
        raw = "".join(r.get("object","-")+"\n" for r in records).encode()
    cold.need(cold.digest(raw) == cold.ORDERED,"ordered Runtime hashes")
    hashes = raw.decode("ascii").splitlines()
    cold.need([i for i,k in enumerate(hashes) if k == "-"] == [237,241],"fragments")
    return [(p,src,obj) for (p,src),obj in zip(expected,hashes,strict=True)]


if __name__ == "__main__":
    h,r,x,g3 = (Path(arg).resolve(strict=True) for arg in sys.argv[1:])
    sys.path.insert(0,str(h/"experiments/hia_arm64_cold_start"))
    import verify as cold
    cold.pin(g3,cold.IMAGE)
    work = [(g3,(r if i<791 else x)/path,src,"-" if i in (237,241) else None,None)
            for i,(path,src) in enumerate(sources(cold,h))]
    with ProcessPoolExecutor(max_workers=3,mp_context=get_context("fork")) as pool:
        index = "".join(k+"\n" for k,n in pool.map(cold.one,work)).encode("ascii")
    checked(cold,h,index)
    sys.stdout.buffer.write(index)
