# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""A repeatable, closed set of integer and buffer fixtures. No caller input."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from support import need
import packets
import units_check
import text_cases
import language
import writers
import products
import composites

GROUPS = {"packers":packets.packers,"compiler":units_check.compiler,
          "text":text_cases.text,"parsers":text_cases.decoding,
          "programs":language.programs,"shapes":language.shapes,"writers":writers.writers,
          "arm":products.arm,"containers":products.containers,"register":products.register,
          "composites":composites.lower}
OLD = "b7652d7dbb928812e95246e2250aa0f18f1ab1c924a2a6f9016a6a5978e6ee46"


def source_rows(c,b,h,r,x,ledger):
    e = h/"experiments"
    prior = json.loads(c.pin(e/"hia_arm64_entry_calls/results.json",OLD))["digests"]
    tree = json.loads(c.pin(e/"hia_arm64_source_single/results.json",c.TREE))["cases"]
    raw = c.pin(e/"hia_arm64_regions/result.jsonl",c.REGION)
    hepta = [(d["path"],d["source"],tree[d["path"]]["object"]) for d in map(json.loads,raw.splitlines())
             if d["group"] == "tree"]
    runtime = b.runtime_index.checked(c,h,b.read(ledger))
    paths,rows,objects = {},{},set()
    for tag,group in (("h",hepta),("r",runtime)):
        for i,(p,src,obj) in enumerate(group):
            idx = tag+str(i)
            if idx in prior:
                objects.add(obj)
                continue
            if obj == "-":
                continue
            paths[idx] = p
            rows[idx] = ((h if tag == "h" else r if i < 791 else x)/p,src,obj)
    need(len(prior) == 85 and len(objects) == 64,"previous cohort")
    return paths,rows,objects


def exercise(h,r,x,g3,tool,ledger,groups):
    e = h/"experiments"
    sys.path[:0] = [str(e/("hia_arm64_"+d)) for d in ("entry_calls","entry_binding","cold_start")]+[str(h)]
    import binding as b
    import execute
    from execute import adapter
    import verify as c
    c.pin(h/"hepta/hia_program_runtime.py",execute.VM)
    paths,rows,prior = source_rows(c,b,h,r,x,ledger)

    class Trial(execute.Engine):
        root = h

        def tag(self,idx,kind):
            row = self.records[idx]
            need(row.setdefault("batch",self.group) == self.group,"disjoint batches")
            row["path"] = self.paths[idx]
            row["runs"][-1]["kind"] = kind

        def call(self,idx,name,raw,o=65536,w=65536,initial=b"",negative=False,kind="data"):
            if self.active != idx:
                path,key,_ = self.rows[idx]
                need(b.profile(c.pin(path,key)) == "direct",(idx,"direct profile"))
            result = super().call(idx,name,raw,o,w,initial,negative)
            self.tag(idx,"negative" if negative else kind)
            return result

        def empty(self,idx,extent):
            need(idx in {"h222","h259","h298","h322","h369"} and idx not in self.records,"constant pools only")
            return self.initialized(idx,"literal-pool",b"",bytes(extent),b"",False)

        def initialized(self,idx,name,raw,out,work,negative,*,extended=False):
            from hepta.hia_agent_assembly import assemble_program
            if extended:
                need(idx in composites.LIMITS and not negative and raw and not any(out) and not any(work),"fixed retry")
            elif raw:
                need(out and out == b"\xa5"*len(out),"seeded output")
            else:
                need(idx in {"h222","h259","h298","h322","h369"} and name == "literal-pool","nullary")
            need(96 < 96+len(raw)+len(out)+len(work) < 8<<20,"frame extent")
            if self.active != ("initialized",idx):
                path,key,obj = rows[idx]
                src = c.pin(path,key)
                need(b.profile(src) == "direct","initialized profile")
                self.program = assemble_program(src)
                execute.inspect(self.program)
            if extended:
                n,a,w,_,steps,peak = composites.retry(execute.reference,self.program,idx,[raw,out,work])
            else:
                n,a,w,_,steps,peak = execute.reference(self.program,idx,[raw,out,work])
            if self.active != ("initialized",idx):
                info = adapter.link(c,b,self.exe,self.tool,self.tmp,src,key,obj)
                self.records.setdefault(idx,dict(**info,core=c.digest(self.program.canonical_bytes),runs=[]))
                self.active = ("initialized",idx)
            info = self.records[idx]
            request = adapter.packet(raw,out,work)
            response = adapter.packet(raw,a,w,n)
            answer = adapter.run(c,self.tmp,info,request,response)
            event = dict(name=name,status=n,negative=negative,framesize=len(request),inbytes=len(raw),
                         before=c.digest(request),after=answer,steps=steps,peak=peak)
            if extended:
                event.update(initial_failure="E_HIA_BUDGET_STEPS",retry_limit=composites.LIMITS[idx])
            info["runs"].append(event)
            self.tag(idx,"negative" if negative else "extended" if extended else "data" if raw else "contract-empty")
            return n,a,w

    with TemporaryDirectory() as tmp:
        trial = Trial(c,b,rows,g3,tool,Path(tmp))
        trial.paths = paths
        for group in groups:
            trial.group = group
            GROUPS[group](trial)
        return trial.records,prior


def summary(records,prior):
    from hashlib import sha256

    def count(items):
        events = [event for item in items for event in item["runs"]]
        classes = Counter()
        for item in items:
            cases = {r["kind"] for r in item["runs"] if not r["negative"]}
            category = next((k for k in ("data","extended","mode","forward","parser","synthetic","contract-empty") if k in cases),None)
            need(category,"no positive case")
            classes[category] += 1
        objects = {r["object"] for r in items}
        return dict(paths=len(items),distinct_objects=len(objects),new_objects=len(objects-prior),
                    path_groups=dict(classes),calls=len(events),call_groups=dict(Counter(r["kind"] for r in events)),
                    input_bytes=sum(r["inbytes"] for r in events),verified_bytes=sum(r["framesize"] for r in events),
                    vm_steps=sum(r["steps"] for r in events))

    detail = {k:sha256(json.dumps(v,sort_keys=True,separators=(",",":")).encode()).hexdigest()
              for k,v in records.items()}
    return dict(total=count(records.values()),hepta=count([r for k,r in records.items() if k.startswith("h")]),
                runtime=count([r for k,r in records.items() if k.startswith("r")]),
                parts={g:count([r for r in records.values() if r["batch"] == g])
                       for g in {r["batch"] for r in records.values()}},digests=detail)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("hepta","runtime","extra","assembler","binder","ledger"):
        parser.add_argument(name,type=lambda s:Path(s).resolve(strict=True))
    parser.add_argument("--details",action="store_true")
    parser.add_argument("--batch",choices=GROUPS)
    args = parser.parse_args()
    selected = [args.batch] if args.batch else GROUPS
    data,prior = exercise(args.hepta,args.runtime,args.extra,args.assembler,args.binder,args.ledger,selected)
    report = summary(data,prior)
    print(json.dumps(data if args.details else report,sort_keys=True,indent=2))


if __name__ == "__main__":
    main()
