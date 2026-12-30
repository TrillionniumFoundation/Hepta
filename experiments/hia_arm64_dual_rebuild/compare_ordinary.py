# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Compare ordinary mode to the frozen 570 and optional 34 source records."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from check_dual import SELF,pinned,check,command


def verify(root,host,tool,dual=None):
    pinned(tool,SELF)
    groups={"tree":root}
    ledgers=[("corpus.jsonl","a3665b51d634c56474ff28809d5af3b1e5759a01aae2a4a17b72cc3c4a833c29")]
    if dual:
        groups.update({"dual/src":dual/"src","dual/targets":dual/"targets"})
        ledgers.append(("dual.jsonl","78423b462ee7bf7bdd7654e85a715a914783488a66dcc386c3df4171a81a4e41"))
    counts=Counter()
    seen=set()
    ledger=sha256()
    for name,key in ledgers:
        for line in pinned(host/name,key).splitlines():
            row=json.loads(line)
            group,path=row["group"],row["path"]
            check((group,path) not in seen,path)
            seen.add((group,path))
            source=pinned(groups[group]/path,row["source"])
            status={0:0,75:2}[row["new"]]
            output=command(tool,source,status)
            check(not status or not output,path)
            if output:
                check(sha256(output).hexdigest()==row["image"] and len(output)==row["image_bytes"],path)
            counts[group+("/accepted" if not status else "/refused")]+=1
            ledger.update(sha256(source).digest()+bytes([status])+sha256(output).digest())
    print(json.dumps(dict(command=SELF,cases=len(seen),counts=counts,ledger=ledger.hexdigest(),
                          executes_applications=False),sort_keys=True,indent=2))


if __name__=="__main__":
    verify(*(Path(arg).resolve(strict=True) for arg in sys.argv[1:]))
