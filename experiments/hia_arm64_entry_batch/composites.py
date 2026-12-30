# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""A separate, bounded, offline Core VM retry for the fixed composite documents."""
import json
from support import need

EXAMPLES = {
    493:("hia_recursive_chain/composite_v2","3acb9f0f58e8074db0a3fb1f3348ba3aa273d44e267c28bc5df8d59b0a541d95"),
    510:("hia_program/cooperative_task","dad759d0798266bbdb8238a861197b41bc841ccf5832eeb9b532db40541c367d"),
    512:("hia_program/partial_record","9c9f18f21e7d202ba9f3a75c7fb23df41e53aa1df85989ec87d50d6289d5558d"),
    535:("hia_program/generic_owned_enum","c798851110ea65ab48a04ee8e92bbb3abe007058af87f6fb35f92031e31788b1"),
}
I = 1<<20
LIMITS = {"h535":4_000_000,"h552":8_000_000,"h510":22_000_000,"h493":32_000_000}


def retry(reference,program,idx,bufs):
    from hepta.hia_program_runtime import HIAProgramBudgetExceeded,_Machine,_Owner,_View
    need(idx in LIMITS and len(bufs[1]) == I and len(bufs[2]) == 3*I,"retry budget")
    try:
        reference(program,idx,bufs)
    except HIAProgramBudgetExceeded as e:
        need("E_HIA_BUDGET_STEPS" in str(e),"step limit")
    else:
        raise ValueError("expected initial budget refusal")
    m = _Machine(program,LIMITS[idx],4*I-16,None,128)
    data = list(map(bytearray,bufs))
    args = [_View(_Owner(-i-1,buf),i != 0) for i,buf in enumerate(data)]
    n, = m.invoke(m.functions["f0"],args)
    facts = m.resources()
    need(data[0] == bufs[0] and 0 < n <= I and 3_000_000 < m.steps <= LIMITS[idx],"bounded retry")
    need(not any(v for k,v in facts.items() if k.startswith("live_")),"live resources")
    need(facts["owners_created"] == facts["owners_dropped"] and
         facts["loans_started"] == facts["loans_ended"] and
         facts["allocations"] == facts["frees"],"resource balance")
    return n,bytes(data[1]),bytes(data[2]),None,m.steps,facts["peak_bytes"]


def lower(t):
    from hepta.hia_program import verify_program
    from hepta.hia_program_composite import _Elaborator
    for i in (512,535,552,510,493):
        name,key = EXAMPLES[510 if i == 552 else i]
        raw = t.c.pin(t.root/"examples"/(name+".hepta"),key)
        doc = json.loads(raw)
        idx = "h"+str(i)
        if i == 552:
            task = next(item for item in doc["types"] if item["kind"] == "task")
            oracle = _Elaborator(doc)
            oracle.serial = 0
            oracle._reference_helper(oracle.types.resolve(task["name"]),"start")
            raw = json.dumps(dict(document=doc,op="start",serial="0"),separators=(",",":")).encode()
        if idx in LIMITS:
            n,o,w = t.initialized(idx,name,raw,bytes(I),bytes(3*I),False,extended=True)
        else:
            n,o,w = t.call(idx,name,raw,I,3*I)
        if i == 552:
            need(json.loads(o[:n]) == dict(serial=oracle.serial,helper=oracle.helpers[-1]),"task helpers")
        else:
            need(n <= I and o[:n] == verify_program(doc).canonical_bytes,"canonical Core")
        n,_,_ = t.call(idx,"missing-schema",b"{}",I,3*I,negative=True)
        need(n == 0xffffffff,"missing schema")
