# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Offline trusted fixtures only. No command line parameter takes a payload."""
from hashlib import sha256
import json
from pathlib import Path
from struct import unpack_from
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import adapter

VM = "db118314608168799a0d2c1210cec04ba38981a329e8da6cf4debcd07b267aa0"
OPS = set("""bit.and bit.or bit.xor bool.and bool.or borrow.mut borrow.read
buffer.copy buffer.copy_range buffer.fill_range buffer.len buffer.load buffer.load.u64.le
buffer.load.u64.be buffer.store.u64.be buffer.move_within buffer.store buffer.store.u64.le
buffer.try_new call compare.eq compare.ge compare.gt compare.le compare.lt compare.ne
const int.add.wrap int.cast int.mul.wrap int.shl.checked int.shr.checked int.sub.wrap
loan.end owner.drop select int.div.checked int.rem.checked""".split())


def need(ok,message):
    if not ok:
        raise ValueError(message)


def digest(data):
    return sha256(data).hexdigest()


def inspect(prog):
    for fn in prog.as_dict()["functions"]:
        need(set(fn["effects"]) <= {"read","write","trap","alloc"},"effects")
        for block in fn["blocks"]:
            need(block["term"]["op"] in {"jump","branch","trap","ret"},"exit")
            need(all(op["op"] in OPS for op in block["ops"]),"integer and buffer operations")


def reference(program,idx,inputs):
    from hepta.hia_program_runtime import _Machine,_Owner,_View,_underlying
    middle = None

    class Checked(_Machine):
        def invoke(self,fn,args,depth=0):
            nonlocal middle
            if idx == "r247" and depth and fn["name"] == "f20":
                value = bytes(_underlying(args[0]).data)
                need(value.startswith(b"HSRP0001") and unpack_from("<Q",value,16)[0] == len(value) <= 4096,"map")
                middle = value
            return super().invoke(fn,args,depth)

    m = Checked(program,3_000_000,(4<<20)-16,None,128)
    data = [bytearray(buf) for buf in inputs]
    args = [_View(_Owner(-i-1,buf),i != 0) for i,buf in enumerate(data)]
    n, = m.invoke(m.functions["f0"],args)
    facts = m.resources()
    need(data[0] == inputs[0] and 0 <= n < 1<<32,"read-only input and u32")
    need(not any(v for k,v in facts.items() if k.startswith("live_")),"live owners")
    need(facts["owners_created"] == facts["owners_dropped"] and
         facts["loans_started"] == facts["loans_ended"] and
         facts["allocations"] == facts["frees"],"lifetimes")
    return n,bytes(data[1]),bytes(data[2]),middle,m.steps,facts["peak_bytes"]


class Engine:
    def __init__(self,c,b,rows,assembler,binder,tmp):
        self.c,self.b,self.rows,self.exe,self.tool,self.tmp = c,b,rows,assembler,binder,tmp
        self.active,self.records = None,{}
        c.pin(assembler,c.IMAGE)
        c.pin(binder,b.TOOL)
        adapter.build(c,tmp)

    def call(self,idx,name,raw,o=65536,w=65536,initial=b"",negative=False):
        from hepta.hia_agent_assembly import assemble_program
        need(raw and len(initial) <= w and 96+len(raw)+o+w < 8<<20,"frame sizes")
        path,src,obj = self.rows[idx]
        if self.active != idx:
            self.raw = self.c.pin(path,src)
            self.program = assemble_program(self.raw)
            inspect(self.program)
            self.active = idx
            self.ready = False
        given = [raw,bytes(o),initial.ljust(w,b"\0")]
        n,a,b,self.middle,steps,peak = reference(self.program,idx,given)
        request = adapter.packet(*given)
        response = adapter.packet(raw,a,b,n)
        if not self.ready:
            info = adapter.link(
                self.c,self.b,self.exe,self.tool,self.tmp,self.raw,src,obj)
            self.ready = True
            self.records.setdefault(idx,dict(**info,core=digest(self.program.canonical_bytes),runs=[]))
        row = self.records[idx]
        answer = adapter.run(self.c,self.tmp,row,request,response)
        row["runs"].append(dict(name=name,status=n,negative=negative,framesize=len(request),inbytes=len(raw),
                                 before=digest(request),after=answer,steps=steps,peak=peak))
        return n,a,b


def selected(c,b,h,r,x,ledger):
    e = h/"experiments"
    cases = json.loads(c.pin(e/"hia_arm64_source_single/results.json",c.TREE))["cases"]
    original = list(map(json.loads,c.pin(e/"hia_arm64_regions/result.jsonl",c.REGION).splitlines()))
    original = [(a["path"],a["source"],cases[a["path"]]["object"]) for a in original if a["group"] == "tree"]
    runtime = b.runtime_index.checked(c,h,b.read(ledger))
    # Only the integer, buffer and JSON programs considered below.
    keys = [73,*range(100,119),152,153,154,155,195,201,202,203,223,262,334,337,
            341,347,348,349,380,401,425,438,542,546,547,564]
    tests = [43,62,84,107,126,147,*range(224,237),*range(238,241),*range(242,249),
             366,382,481,523,544,545,564,601,673,753,768,771]
    rows = {}
    for tag,manifest,ids in (("h",original,keys),("r",runtime,tests)):
        for i in ids:
            path,key,obj = manifest[i]
            tree = h if tag == "h" else r if i < 791 else x
            rows[tag+str(i)] = (tree/path,key,obj)
    return rows


def summary(records):
    def count(items):
        rows = [r for entry in items for r in entry["runs"]]
        return dict(paths=len(items),objects=len({e["object"] for e in items}),
                    calls=len(rows),positive=sum(not r["negative"] for r in rows),
                    negative=sum(r["negative"] for r in rows),input_bytes=sum(r["inbytes"] for r in rows),
                    verified_bytes=sum(r["framesize"] for r in rows),
                    steps=sum(r["steps"] for r in rows),max_vm_peak=max(r["peak"] for r in rows))
    def group(prefix):
        return count([v for k,v in records.items() if k.startswith(prefix)])
    return dict(hepta=group("h"),runtime=group("r"),both=group(""),
                source_map=count([records["r"+str(i)] for i in range(224,249) if i not in (237,241)]),
                owned=count([records["r"+str(i)] for i in (238,242,247,564)]),
                digests={k:digest(json.dumps(value,separators=(",",":"),sort_keys=True).encode())
                         for k,value in records.items()})


def replay(h,r,x,g3,binder,ledger):
    sys.path[:0] = [str(h/"experiments/hia_arm64_entry_binding"),str(h/"experiments/hia_arm64_cold_start"),str(h)]
    import binding
    import verify as cold
    import fixtures
    cold.pin(h/"hepta/hia_program_runtime.py",VM)
    rows = selected(cold,binding,h,r,x,ledger)
    with TemporaryDirectory() as td:
        engine = Engine(cold,binding,rows,g3,binder,Path(td))
        for group in (fixtures.hepta,fixtures.runtime,fixtures.maps,fixtures.json_spans):
            group(engine)
        need(rows.keys() == engine.records.keys() and all(
            any(not r["negative"] for r in row["runs"]) for row in engine.records.values()),"positive coverage")
        return engine.records


if __name__ == "__main__":
    details = sys.argv[1:2] == ["--details"]
    paths = (Path(p).resolve(strict=True) for p in sys.argv[1+int(details):])
    records = replay(*paths)
    print(json.dumps(records if details else summary(records),sort_keys=True,indent=2))
