# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Verify full small/large Linux guest frames. Forward only actual matching replies."""
from struct import pack

M = 1<<20
DEFAULT = 3_000_000
STREAM = "fa4e74ed673539cdfefb889b2defbdf69d4e683c1c44ed5d142f573244bdef19"
SESSION = "fccaea4d137380a7f24462c6ab298c497128eb504af251f907ddd606eeda3ebf"


def q(*values):
    return pack("<"+"Q"*len(values),*values)


def record(data):
    return q(len(data))+data


def create(root,kit,tmp,c,ids):
    import native
    base = root/"experiments/hia_arm64_composite_calls"
    c.pin(base/"stream.py",STREAM)
    c.pin(base/"session.py",SESSION)
    import stream
    tools = {}
    for i in ids:
        scratch = tmp/str(i)
        scratch.mkdir()
        t = tools[i] = native.Native(root,kit,scratch,(i,))
        t.program,raw = t.load(i)
        t.package(i,raw)
        if i in (306,310):
            stream.widen(t)
    return tools


def call(t,label,src,o,w,*,error=0,profile=None):
    from hepta.hia_program_runtime import HIAProgramBudgetExceeded
    from session import mirror
    i,c = t.active,t.c
    row = t.records[i]
    span = len(src)+o+w+96
    c.need(src and 0 < o and 96 < span < row.get("packet",32*M),"packet size")
    cap = DEFAULT
    out,work = bytes(o),bytes(w)
    try:
        n,left,right,steps = mirror(t,src,out,work,cap)
    except HIAProgramBudgetExceeded as exc:
        c.need(i == 478 and profile and "E_HIA_BUDGET_STEPS" in str(exc),"baseline")
        cap += 32*len(src)
        c.need(cap == profile["scaled_budget"] < 60_000_000,"bounded scan")
    if profile:
        c.need(cap > DEFAULT and i == 478 and not error,"one low-budget denial")
        n,left,right,steps = mirror(t,src,out,work,cap)
        c.need(steps == profile["vm_steps"] and c.digest(left) == profile["output"] and
               c.digest(right) == profile["state"],"historical output and steps")
    c.need((n == error > o) if error else (0 < n <= o),(i,label,n,error))
    file,key = ("wide","wide") if "wide" in row else ("sample","linked")
    c.pin(t.tmp/file,row[key])
    request = t.a.packet(src,out,work)
    reply = c.guest(t.tmp/file,request)
    c.need(len(reply) == span and reply == t.a.packet(src,left,right,n),(i,label,"guest frame"))
    start = 64+len(src)
    value = b"" if error else reply[start:start+n]
    row["runs"].append(dict(test=label,input_bytes=len(src),input=c.digest(src),bytes=span,
                            request=c.digest(request),response=c.digest(reply),denied=bool(error),
                            status=n,returned=c.digest(value) if value else None,vm_steps=steps,vm_limit=cap))
    return value
