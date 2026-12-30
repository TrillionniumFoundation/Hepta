# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Finite controller schedules only. Every component runs checked HIA bytes."""
import re
from struct import unpack_from
from controlled import M,call,prepared,q,table
from regex_cases import literal
from stream_frame import observe,widen

REQUEST = 0xffffffe0
FIXTURES = (
    ("compile",1,"abc",""),
    ("same",2,"abc","abc"),
    ("other",2,"abc","axc"),
    ("repeat",2,"a+","aaaa"),
    ("unicode",2,"雪","雪"),
    ("choice",2,"(λ|字)+","字λ"),
    ("syntax",1,"(",""),
)


def issue(t,label,packet,out,work,step,expected,extent):
    c = t.c
    k,op,at,to,cap = step
    n,o,w = observe(t,label+"-"+str(k),packet,out,work)
    c.need(n == REQUEST and o == bytes(32) and w[:24] == b"HRGCTL01"+q(k,k),"controller state")
    desc = b"HIACAL01"+q(k,op,2,at,len(expected),2,to,cap)
    c.need(w[-256:-184] == desc and w[-184:-136] == bytes(48),"fixed request")
    request = bytes(w[at:at+len(expected)])
    c.need(request == expected and 0 < extent <= cap and to+cap <= len(w)-256,"request bytes")
    return o,w,request


def accept(work,step,answer,status):
    k,op,at,to,cap = step
    if len(answer) > cap or not (len(answer) == status or (status == 0xfffffffd and not answer)):
        raise ValueError("stage status")
    work[to:to+len(answer)] = answer
    work[-184:-144] = q(0,status,k,1,0)


def module(t,i,states,blob,label,packet,syntax=False):
    # These three pure modules may request only r500's verified table.
    t.c.need(i in (497,492,494),"fixed data stage")
    first = i not in states
    scratch = bytes(2*M) if first else states[i]
    n,o,w = call(t,i,label,packet,bytes(2*M),scratch,denied=syntax)
    if first:
        t.c.need(n == REQUEST and not syntax,"table setup")
        w = prepared(t.c,w,blob)
        n,o,w = call(t,i,label+"-resume",packet,o,w,40_000_000)
    t.c.need(w[:16] == b"HRGOWN01"+q(2),"table state")
    states[i] = w
    if syntax:
        t.c.need(n == 0xfffffffd,"syntax diagnostic")
        return b"",n
    t.c.need(0 < n <= 4096,"bounded response")
    return o[:n],n


def drive(tools,states,blob,products,fixture):
    t = tools[491]
    c = t.c
    label,mode,pattern,text = fixture
    p,h = pattern.encode(),text.encode()
    packet = b"HRGEX001"+q(mode,len(p),len(h))+p+h
    out,work = bytes(32),bytearray(256*M)
    step = (1,10,128*M,65536,128*M-65536)
    out,work,req = issue(t,label,packet,out,work,step,b"HRGAST01"+q(1,len(p))+p,1024)
    tree,n = module(tools[497],497,states,blob,label,req,pattern == "(")
    accept(work,step,tree,n)
    record = dict(label=label,mode=mode,pattern=pattern,text=text)
    if pattern == "(":
        try:
            re.compile(pattern)
        except re.error as exc:
            c.need(exc.pos == 0,"syntax model")
        else:
            raise ValueError("invalid expression")
        n,out,work = observe(t,label+"-final",packet,out,work)
        c.need(n == 32 and out == b"HRGREX01"+q(1,0,0),"controller grammar diagnostic")
        return dict(**record,error="syntax")
    step = (2,12,65536,128*M+32,128*M-288)
    out,work,req = issue(t,label,packet,out,work,step,tree,1024)
    hir,n = module(tools[492],492,states,blob,label,req)
    groups = re.compile(pattern).groups
    c.need(hir[16:24] == q(groups),(label,"capture count",hir[:24]))
    accept(work,step,hir,n)
    step = (3,13,128*M,65560,128*M-65560)
    out,work,req = issue(t,label,packet,out,work,step,b"HRGNFI01"+q(0,10*M,1)+hir,2048)
    n,g,_ = call(tools[495],495,label+"-nfa",req,bytes(2*M),bytes(22*M))
    c.need(64 <= n <= 2048 and g[:8] == b"HRGNFA01","NFA")
    graph = g[:n]
    accept(work,step,graph,n)
    digests = list(map(c.digest,(tree,hir,graph)))
    c.need(digests == products[pattern],"same stage products")
    if pattern == "abc":
        literal(c,tree,hir,graph)
    step = (4,13,128*M,2048,64)
    out,work,req = issue(t,label,packet,out,work,step,b"HRGNFI01"+q(1,10*M,0)+hir,64)
    n,plan,_ = call(tools[495],495,label+"-plan",req,bytes(64),bytes(22*M))
    c.need(n == 64 and plan[:8] == b"HRGNFA01" and plan[-8:] == q(1),"reverse header")
    if pattern == "abc":
        c.need(plan == b"HRGNFA01"+q(7,0,224,1,0,6,1),"literal reverse header")
    accept(work,step,plan,n)
    result = False
    if mode == 2:
        step = (5,14,65536,2048,8)
        out,work,req = issue(t,label,packet,out,work,step,b"HRGMAT01"+q(len(graph),len(h))+graph+h,8)
        matched,n = module(tools[494],494,states,blob,label,req)
        result = re.fullmatch(pattern,text) is not None
        c.need(matched == q(int(result)),"independent match")
        accept(work,step,matched,n)
    n,out,work = observe(t,label+"-final",packet,out,work)
    c.need(n == 32 and out == b"HRGREX01"+q(0,groups+1,int(result)),(label,"controller result",out))
    return dict(**record,captures=groups,match=result if mode == 2 else None,plan=c.digest(plan),products=digests)


def run(tools,products):
    t = tools[491]
    t.program,src = t.load(491)
    t.package(491,src)
    widen(t)
    t.c.need(t.records[491]["wide"] == "4c0a91a7eee319812c4d2dac604250e47ce49737cc378de87dc8a74db0ff89f5",
             "fixed enlarged caller")
    for label,mode,length,expect in (("short",2,256*M-1,0xfffffffe),("shape",1,256*M,0xffffffff)):
        packet = b"HRGEX001"+q(mode,3,3)+b"abcabc"
        n,o,w = observe(t,label,packet,bytes(32),bytearray(length))
        t.c.need(n == expect and o == bytes(32) and not any(w),"early refusal")
        del w
    blob = table(tools[500])
    states = {}
    return [drive(tools,states,blob,products,x) for x in FIXTURES]
