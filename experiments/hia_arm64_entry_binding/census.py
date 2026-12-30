# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Corpus eligibility check. Bind one transient test alias per candidate, in memory only."""
from concurrent.futures import ProcessPoolExecutor
from collections import Counter
from multiprocessing import get_context
import json
from pathlib import Path
import re
from struct import unpack_from
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import binding
import build


def one(item):
    import verify as cold
    compiler,binder,path,src,expected = item
    data = cold.pin(path,src)
    obj = cold.guest(compiler,data)
    if cold.digest(obj) != expected:
        raise ValueError((path,"original object"))
    # Identify any already exported function by the actual symbol table.
    table = len(obj)-320
    size, = unpack_from("<Q",obj,table+160)
    info, = unpack_from("<I",obj,table+172)
    public = size//24-info
    sym, = unpack_from("<Q",obj,table+152)
    cold.need(unpack_from("<Q",obj,40)[0] == table and unpack_from("<H",obj,60)[0] == 5,"ELF")
    cold.need(public == sum(unpack_from("<I",obj,sym+pos+4)[0] == 0x10012
                            for pos in range(0,size,24)),"global function count")
    kind = binding.profile(data)
    if public:
        cold.need(not kind,"pre-existing export")
        return "public",0,0,"",public,0,0,0
    if not kind:
        header = data.partition(b"\n")[2].partition(b"\n")[0]
        if re.match(rb"fn \w+\(\w+:readbuf,\w+:mutbuf,\w+:mutbuf\) -> \(u32\)",header):
            return "other-name",0,0,"",public,0,0,0
        return "other-abi",0,0,"",public,0,0,0
    out,stack = binding.bind(cold,binder,{(src,expected)},data,obj,b"hia_test_entry","f0",binding.STACK)
    return kind,len(obj),len(out),binding.digest(out),0,stack,info-1,unpack_from("<Q",obj,table+96)[0]//4


def table(cold,compiler,binder,root,base,extra,region,single,ledger):
    cold.pin(compiler,cold.IMAGE)
    cold.pin(binder,binding.TOOL)
    prior = json.loads(cold.pin(single,cold.TREE))["cases"]
    hepta = [(root/r["path"],r["source"],prior[r["path"]]["object"])
             for r in map(json.loads,cold.pin(region,cold.REGION).splitlines()) if r["group"] == "tree"]
    rows = binding.runtime_index.checked(cold,root,binding.read(ledger))
    runtime = [((base if i<791 else extra)/p,s,o) for i,(p,s,o) in enumerate(rows) if o != "-"]
    cold.need((len(hepta),len(runtime)) == (570,794),"manifest")
    result = {}
    with ProcessPoolExecutor(max_workers=3,mp_context=get_context("fork")) as pool:
        for name,inputs in [("hepta",hepta),("runtime",runtime)]:
            work = [(compiler,binder,*r) for r in inputs]
            outcomes = list(pool.map(one,work))
            counts = Counter(row[0] for row in outcomes)
            held = [(item[1],item[2],o[0],o[3]) for item,o in zip(inputs,outcomes,strict=True)]
            result[name] = dict(groups=dict(counts),checked=len(outcomes),eligible=counts["direct"]+counts["owned"],
                                original_bytes=sum(o[1] for o in outcomes),derived_bytes=sum(o[2] for o in outcomes),
                                existing_exports=sum(o[4] for o in outcomes),
                                checked_functions=sum(o[6] for o in outcomes),checked_words=sum(o[7] for o in outcomes),
                                stack_bytes={k:dict(Counter(str(o[5]) for o in outcomes if o[0] == k))
                                             for k in ["direct","owned"]},
                                distinct_alias_objects=len({o[3] for o in outcomes if o[3]}),
                                ordered=binding.digest(json.dumps(held,separators=(",",":")).encode()))
    return result


if __name__ == "__main__":
    root,base,extra,compiler,ledger = (Path(s).resolve(strict=True) for s in sys.argv[1:])
    exp = root/"experiments"
    sys.path.insert(0,str(exp/"hia_arm64_cold_start"))
    import verify as cold
    with TemporaryDirectory() as tmp:
        exe = Path(tmp)/"binder"
        build.build(cold,compiler,cold.assemble(root),exe)
        result = table(cold,compiler,exe,root,base,extra,exp/"hia_arm64_regions/result.jsonl",
                       exp/"hia_arm64_source_single/results.json",ledger)
    print(json.dumps(result,sort_keys=True,indent=2))
