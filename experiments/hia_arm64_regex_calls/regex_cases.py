# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Finite grammar corpus only. The automaton is data, no program is loaded."""
from struct import unpack_from
import re
from controlled import M,DATA,SIZE,table,prepared,call,q

PATTERNS = {
    "abc":("qabcq","abc","axc","abcde"),
    "a+":("a","aaaa","b","aba"),
    "x|y":("x","y","xy","z"),
    "雪":("雪","λ","字λ","!"),
    "(λ|字)+":("雪","λ","字λ","!")
}
REQUEST = 0xffffffe0


def sequence(t,i,items,blob):
    """The first request initializes tables. Later inputs share actual phase-2 scratch."""
    work = bytes(2*M)
    results = []
    for j,(label,packet,denied) in enumerate(items):
        n,out,work = call(t,i,label,packet,bytes(2*M),work,denied=denied)
        if j == 0:
            t.c.need(n == REQUEST and not denied,"first handoff")
            work = prepared(t.c,work,blob)
            n,out,work = call(t,i,label+"-resume",packet,out,work,40_000_000)
        t.c.need(work[:16] == b"HRGOWN01"+q(2),"shared table state")
        if denied:
            t.c.need(n == 0xfffffffd,"unclosed group")
        else:
            t.c.need(0 < n <= len(out),(i,label,"product length"))
            results.append(out[:n])
    return results


def nfa(t,hir):
    insufficient = b"HRGNFI01"+q(0,10485760,1)+hir[0]
    n,_,_ = call(t,495,"oversized-budget",insufficient,bytes(2*M),bytes(2*M),denied=True)
    t.c.need(n == 0xfffffffe,"scratch refusal")
    results = []
    # The smaller compilation budget fits in two MiB. Request the body,
    # not just the size. The only returned format is an automaton table.
    for j,intermediate in enumerate(hir):
        packet = b"HRGNFI01"+q(0,65536,1)+intermediate
        n,out,_ = call(t,495,"compile-"+str(j),packet,bytes(2*M),bytes(2*M))
        count, = unpack_from("<Q",out,8)
        t.c.need(out[:8] == b"HRGNFA01" and 0 < count <= 64 and
                 64+count*64 <= n <= 2048 and (n-64-count*64)%24 == 0,"state and edge extents")
        results.append(out[:n])
    return results


def literal(c,ast,hir,graph):
    c.need(len(ast) == 576 and ast[:16] == b"HRGTRE01"+q(8),"literal syntax")
    c.need(len(hir) == 451 and hir[:16] == b"HRGHIR01"+q(4) and hir[-3:] == b"abc","literal span")
    c.need(len(graph) == 640 and graph[:64] == b"HRGNFA01"+q(9,0,288,1,0,8,0),"literal automaton")
    for j,ch in enumerate(b"abc"):
        c.need(unpack_from("<3Q",ast,320+64*j) == (2,0,ch),"literal node")
        c.need(unpack_from("<5Q",graph,256+64*j) == (1,ch,ch,4+j,640),"literal transition")


def exercise(t,controller):
    c = t.c
    raw = c.pin(t.root/controller["path"],controller["source"])
    c.need(b'v5:u64 = const() {"value":268435456}\n  v6:bool = compare.lt(v4,v5)' in raw[:360],
           "controller outside request cap")
    blob = table(t)
    parse = []
    for label in (*PATTERNS,"("):
        data = label.encode()
        parse.append(("pattern-"+label,b"HRGAST01"+q(1,len(data))+data,label == "("))
    try:
        re.compile("(")
    except re.error as exc:
        c.need(exc.pos == 0,"malformed reference")
    else:
        raise ValueError("bad group accepted")
    ast = sequence(t,497,parse,blob)
    for raw in ast:
        c.need(raw[:8] == b"HRGTRE01" and len(raw) == 64*(1+unpack_from("<Q",raw,8)[0]),"tree")
    hir = sequence(t,492,[("lower-"+str(i),data,False) for i,data in enumerate(ast)],blob)
    c.need(all(x[:8] == b"HRGHIR01" for x in hir),"HIR")
    graphs = nfa(t,hir)
    literal(c,ast[0],hir[0],graphs[0])
    streams = []
    requests = []
    expected = []
    for j,((pattern,inputs),tree,intermediate,graph) in enumerate(zip(PATTERNS.items(),ast,hir,graphs,strict=True)):
        outcomes = []
        for text in inputs:
            data = text.encode()
            requests.append(("match-"+str(len(requests)),b"HRGMAT01"+q(len(graph),len(data))+graph+data,False))
            result = re.fullmatch(pattern,text) is not None
            expected.append(q(int(result)))
            outcomes.append([text,result])
        streams.append(dict(pattern=pattern,lengths=list(map(len,(tree,intermediate,graph))),matches=outcomes,
                            products=list(map(c.digest,(tree,intermediate,graph)))))
    answers = sequence(t,494,requests,blob)
    c.need(expected == answers,"full matches and non-matches")
    symbols = ("A","a","1","λ")
    cases = [("fold-"+s,b"HRGUNI01"+q(4,8,0,ord(s)),False) for s in symbols]
    outputs = sequence(t,499,cases,blob)
    for s,answer in zip(symbols,outputs,strict=True):
        other = s.swapcase()
        c.need(answer == (q(0) if other == s else q(1,ord(other))),"fixed case pairs")
    return dict(table=DATA,table_bytes=SIZE,streams=streams,case_pairs={s:s.swapcase() for s in symbols},
                controller=controller["source"],controller_work_min=256*M)
