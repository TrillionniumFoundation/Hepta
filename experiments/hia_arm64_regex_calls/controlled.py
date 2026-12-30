# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Only the fixed grammar and Unicode data modules. No external action dispatch."""
from struct import pack

M = 1<<20
DATA = "2f88dcfcd1f679869d98b1ef9aa6569da5a351505905d3e2cd2d805d36182ff0"
SIZE = 171683


def q(*nums):
    return pack("<"+"Q"*len(nums),*nums)


def call(t,i,label,src,output,work,limit=3_000_000,denied=False):
    from hepta.hia_program_runtime import HIAProgramBudgetExceeded,_Machine,_Owner,_View
    c = t.c
    c.need(src and len(src)+len(output)+len(work)+96 < 32*M,"bounded buffers")
    if i != t.active:
        c.need(i not in t.records,"order")
        t.program,source = t.load(i)
    inputs = [src,output,work]
    exhausted = False
    try:
        n,o,w,_,steps,peak = t.exec.reference(t.program,"r"+str(i),inputs)
    except HIAProgramBudgetExceeded as exc:
        c.need("E_HIA_BUDGET_STEPS" in str(exc) and 3_000_000 < limit <= 40_000_000,"low tier")
        exhausted = True
        machine = _Machine(t.program,limit,4*M-16,None,128)
        raw,o,w = data = [bytearray(s) for s in inputs]
        args = [_View(_Owner(-j-1,x),j != 0) for j,x in enumerate(data)]
        n, = machine.invoke(machine.functions["f0"],args)
        facts = machine.resources()
        c.need(raw == src and not any(v for k,v in facts.items() if k.startswith("live_")) and
               facts["owners_created"] == facts["owners_dropped"] and facts["loans_started"] == facts["loans_ended"]
               and facts["allocations"] == facts["frees"],"VM resources")
        steps,peak = machine.steps,facts["peak_bytes"]
        c.need(3_000_000 < steps <= limit,"extended budget")
        o,w = bytes(o),bytes(w)
    if i != t.active:
        t.package(i,source)
    image = t.tmp/"sample"
    c.pin(image,t.records[i]["linked"])
    request = t.a.packet(*inputs)
    got = c.guest(image,request)
    c.need(got == t.a.packet(src,o,w,n),"entire guest frame")
    t.records[i]["runs"].append(dict(label=label,denied=denied,steps=steps,exhausted=exhausted,limit=limit,
                                     peak=peak,request=c.digest(request),response=c.digest(got),status=n,size=len(got)))
    off = 64+len(src)
    return n,got[off:off+len(o)],got[off+len(o)+16:-16]


def table(t):
    n,o,_ = call(t,500,"table",b"HRGDAT01",bytes(2*M),bytes(2*M),40_000_000)
    t.c.need(n == SIZE and o[:16] == b"HRGSET01"+q(n) and t.c.digest(o[:n]) == DATA,"Unicode table")
    return o[:n]


def prepared(c,work,blob):
    c.need(work[:16] == b"HRGOWN01"+q(1) and work[256:264] == b"HRGDAT01","fixed data request")
    c.need(work[-256:-184] == b"HIACAL01"+q(1,11,2,256,8,2,8192,SIZE),"fixed Unicode table operation")
    c.need(len(blob) == SIZE and c.digest(blob) == DATA,"known response")
    state = bytearray(work)
    state[8192:8192+SIZE] = blob
    state[-184:-144] = q(0,SIZE,1,1,0)
    return bytes(state)
