"""Re-emit every case reporting at least one instruction with an empty byte range."""
import json
from pathlib import Path
import sys
import re
import concurrent.futures as cf
from collections import Counter

here=Path(__file__).resolve().parent
sys.path.insert(0,str(here))
import explicit

assert __debug__ and sys.flags.isolated and sys.dont_write_bytecode

def visit(entry):
    result=[]
    def observe(source,sidecar):
        raw,meta=emit(source,sidecar)
        d=explicit.assemble_program(source).as_dict()
        for row in meta["mapping"]["nodes"]:
            if row["status"]=="mapped":
                continue
            assert row["status"]=="no_code" and row["locations"]==[]
            f,b,o=map(int,re.fullmatch(r"/functions/(\d+)/blocks/(\d+)/ops/(\d+)",row["path"]).groups())
            op=d["functions"][f]["blocks"][b]["ops"][o]["op"]
            result.append([f,b,o,op])
        return raw,meta
    emit=explicit.m.build
    explicit.m.build=observe
    try:
        current=explicit.visit(entry["path"])
        assert json.loads(json.dumps(current))==entry, (entry["path"],current.get("detail"))
        assert len(result)==entry["nodes"]-entry["mapped"]
        return entry["path"],result
    finally:
        explicit.m.build=emit

if __name__=="__main__":
    rows=[json.loads(x) for x in (here/"explicit.ndjson").read_bytes().splitlines()]
    cases=[r for r in rows if r["status"]=="PASS" and r["mapped"]<r["nodes"]]
    assert len(cases)==42
    with cf.ProcessPoolExecutor(max_workers=3) as pool:
        data=dict(pool.map(visit,cases))
    summary=Counter(x[-1] for v in data.values() for x in v)
    assert sum(summary.values())==292
    print(json.dumps(dict(instructions=data,counts=summary),sort_keys=True,indent=2))
