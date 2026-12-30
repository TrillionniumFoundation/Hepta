# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Ten fixed in-memory language stages. Each transition requires a full match."""
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import json
import runpy
import sys

import stream
from stream import M

LEDGER = "9b1f0195372bb1c33fc13cd4446e14864d1fd290560c0356d38058588c25f434"
PLAN = "22b1772a3d10dcff2989573577b32fb11f9cd615ac7636d0a8a20b5a62e4ce28"
CORE = "cc5fbd9a04e09cfcce62685daa424520e6606d707ccd8c9d35e522e5dad14281"


def mirror(t,packet,out,work,limit):
    from hepta.hia_program_runtime import _Machine,_Owner,_View
    machine = _Machine(t.program,limit,4*M-16,None,128)
    s,o,w = bufs = [bytearray(v) for v in (packet,out,work)]
    args = [_View(_Owner(-j-1,buf),j != 0) for j,buf in enumerate(bufs)]
    n, = machine.invoke(machine.functions["f0"],args)
    facts = machine.resources()
    t.c.need(s == packet and not any(v for k,v in facts.items() if k.startswith("live_")) and
             facts["owners_created"] == facts["owners_dropped"] and facts["loans_started"] == facts["loans_ended"]
             and facts["allocations"] == facts["frees"] == 0,"reference state")
    return n,o,w,machine.steps


class Record:
    def __init__(self,c,tools,base):
        self.c = c
        self.tools = {Path(t.approved[i]["path"]).stem:t for i,t in tools.items()}
        self.calls = []
        self.expect = []
        for row in map(json.loads,c.pin(base/"observed.jsonl",LEDGER).splitlines()):
            if Path(row["path"]).stem in self.tools:
                self.expect.extend((x["facts"]["index"],Path(row["path"]).stem,x) for x in row["checks"])
        self.expect.sort()
        c.need(len(self.tools) == 10 and len(self.expect) == 188,"fixed record schedule")

    def probe(self,name,label,packet,o,w,*,buffers):
        from hepta.hia_program_runtime import HIAProgramBudgetExceeded
        c = self.c
        j = len(self.calls)
        if "--progress" in sys.argv and (j % 10 == 0 or j in (1,14,15,18,19,187)):
            print(j,name,"of",len(self.expect),file=sys.stderr,flush=True)
        order,key,previous = self.expect[j]
        t = self.tools[name]
        i = t.active
        initial_out,initial_work = buffers
        c.need(order == j == int(label) and name == key and previous["capacity"] == [o,w] and
               (len(initial_out),len(initial_work)) == (o,w) and len(packet) == previous["bytes"] and
               len(packet)+o+w+96 < stream.CAP and not previous["denied"],"schedule and capacity")
        c.need(c.digest(packet) == previous["packet"] and previous["initial"] ==
               list(map(c.digest,buffers)),"fixed input and initial state")
        limit = 3_000_000
        try:
            n,out,work,steps = mirror(t,packet,*buffers,limit)
        except HIAProgramBudgetExceeded as exc:
            c.need("E_HIA_BUDGET_STEPS" in str(exc) and i == 232 and
                   (not t.records[i]["runs"] or packet[:8] == b"HIAFNX01"),"admit scan only")
            limit += 4096*min(len(packet),8192)+256*2*(8192+262144)
            c.need(limit == previous["vm_budget"] <= 171_181_760,"bounded scan")
        if limit > 3_000_000:
            n,out,work,steps = mirror(t,packet,*buffers,limit)
        c.need(0 < n == previous["status"] <= o and steps == previous["vm_steps"] and
               c.digest(out) == previous["output"] and c.digest(work) == previous["work"],"VM and history")
        given = stream.frame(t.a,packet,initial_out,initial_work)
        expected = stream.frame(t.a,packet,out,work,n)
        receipt = stream.exchange(t,given,expected)
        # exchange compares every received byte. Only verified state crosses back.
        initial_out[:] = out
        initial_work[:] = work
        notes = dict(**receipt,index=j,vm_steps=steps,vm_limit=limit,status=n,input_bytes=len(packet))
        self.calls.append(notes)
        t.records[i]["runs"].append(notes)
        return n,out,work,notes

    def run(self,root,base):
        c = self.c
        c.pin(base/"nominal.py",PLAN)
        driver = SimpleNamespace(need=c.need,digest=c.digest,MIB=M,rs=SimpleNamespace(root=root,pin=c.pin))
        # Reuse only the pinned host's record protocol. There is no x86 adapter.
        with patch.dict(sys.modules,drive=driver,scaled=SimpleNamespace(probe=self.probe)):
            runpy.run_path(str(base/"nominal.py"))["record"]()
        c.need(len(self.calls) == len(self.expect),"complete record")
        for event,(_,_,entry) in zip(self.calls,self.expect,strict=True):
            c.need(event.pop("facts") == entry["facts"],"body, handoff and final Core")
        last = self.expect[-1][2]["facts"]
        c.need(last["canonical"] == CORE and last["canonical_size"] == 1312,"canonical result")
        return last
