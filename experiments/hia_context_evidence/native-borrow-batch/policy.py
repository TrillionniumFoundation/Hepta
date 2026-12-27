"""A finite four-vertex FIFO model independent of the implementation's group scan."""
from collections import Counter
from hashlib import sha256
from itertools import combinations,product
import random
import z3 as z
from machines import abstract,bv,full
from profile_v5 import bundle,require
from spec import descriptor,dual,expected,request,READ,WRITE,LIMIT,MAX

I=range(4)
EDGES=tuple(combinations(I,2))


def bitmask(items):
    return sum(1<<i for i in items)


def rows(valid,edges):
    return tuple((1<<i if valid>>i&1 else 0)|bitmask(j for j,k in edges if i==k) for i in I)


def enumerate_graphs():
    for valid in range(16):
        available=[(i,j) for i,j in EDGES if valid>>i&1 and valid>>j&1]
        for k in range(len(available)+1):
            for e in combinations(available,k):
                yield valid,e


def optimum(valid,edges):
    # Enumerate every contiguous partition of the surviving queue. Require
    # a simultaneous componentwise minimum of all feasible wave numbers.
    active=[i for i in I if valid>>i&1]
    candidates=[]
    for split in product((0,1),repeat=max(0,len(active)-1)):
        r=[0]*4
        for at,i in enumerate(active):
            r[i]=1+sum(split[:at])
        if all(r[i]!=r[j] for i,j in edges):
            candidates.append(tuple(r))
    best=tuple(min(v[i] for v in candidates) for i in I)
    require(best in candidates and max(best)==min(map(max,candidates)),"earliest FIFO partition")
    return best,len(candidates)


def pack(waves):
    return sum(w<<(4*i) for i,w in enumerate(waves))


def decisions(waves,busy):
    if busy>15:
        return (1<<32)-1
    valid=bitmask(i for i,w in enumerate(waves) if w)
    external=valid&busy
    start=[]
    for i,w in enumerate(waves):
        if not w:
            continue
        if w>1 or busy>>i&1:
            break
        start.append(i)
    ready=bitmask(start)
    return pack(waves)|(ready<<16)|((valid^ready)<<20)|((15^valid)<<24)|(external<<28)


def decode(code):
    if code==(1<<32)-1:
        return {"malformed_busy":True}
    digits=[code>>(i*4)&15 for i in range(8)]
    def ids(m):
        return [i for i in I if m>>i&1]
    groups=[[i for i in I if digits[i]==g] for g in range(1,1+max(digits[:4]))]
    return dict(groups=groups,ready=ids(digits[4]),pending=ids(digits[5]),
                invalid=ids(digits[6]),external_busy=ids(digits[7]))


def flow(fns):
    # Symbolic facts connecting the four self checks and six unordered pairs.
    checks=[]
    words=[z.BitVec(k,64) for k in ("owner","capacity","a_start","a_descriptor","b_start","b_descriptor")]
    left=request(words[:4]+words[2:4])
    right=request(words[:2]+words[4:]+words[4:])
    cross=request(words)
    valid=z.And(left[1],right[1])
    checks.append(dual("pair_status_and_edge_domain",z.Or(
        (left[0]!=0)!=left[1],(right[0]!=0)!=right[1],(cross[0]!=0)!=valid,
        (cross[0]==2)!=z.And(valid,cross[2]))))
    checks.append(dual("witness_writable_self_conflict_still_valid",
                       z.And(left[0]==2,left[1]),"sat"))
    args=[z.BitVec("arg"+str(k),64) for k in range(11)]
    tokens=[z.BitVec("status"+str(k),32) for k in range(12)]
    answer,events=abstract(fns["borrow_batch"],args,tokens)
    index={}
    at=0
    for i in I:
        for j in (i,*range(i)):
            name,actual=events[at]
            want=args[:2]+args[2+2*j:4+2*j]+args[2+2*i:4+2*i]
            require(name=="borrow_pair" and all(z.eq(x,y) for x,y in zip(actual,want,strict=True)),"pair call data")
            index[j,i]=tokens[at]
            at+=1
    require(events[10][0]=="waves" and events[11][0]=="dispatch" and
            z.eq(events[11][1][0],full(tokens[10])) and z.eq(events[11][1][1],args[10])
            and z.eq(answer,tokens[11]),"batch results and busy")
    # Exact incoming row i: one own validity bit and one lower bit per conflict.
    wrong=[]
    for i in I:
        v=events[10][1][i]
        wrong.append(z.UGT(v,(1<<(i+1))-1))
        for j in range(i+1):
            wanted=(index[i,i]!=0) if j==i else (index[j,i]==2)
            wrong.append((z.Extract(j,j,v)==1)!=wanted)
    checks.append(dual("all_ten_return_words_to_rows",z.Or(*wrong)))
    # Even arbitrary stale upper bits of the busy argument cannot pass.
    plan,busy=z.BitVec("plan",32),z.BitVec("busy",64)
    result,_=abstract(fns["dispatch"],[plan,busy],[])
    valid=[z.Extract(4*i+3,4*i,plan)!=0 for i in I]
    waiting=[z.And(valid[i],z.Extract(i,i,busy)==1) for i in I]
    ready=[z.And(z.Extract(4*i+3,4*i,plan)==1,z.Not(z.Or(*waiting[:i+1]))) for i in I]
    bad=[]
    for i in I:
        for start,pred in ((16,ready[i]),(20,z.And(valid[i],z.Not(ready[i]))),
                           (24,z.Not(valid[i])),(28,waiting[i])):
            bad.append((z.Extract(start+i,start+i,result)==1)!=pred)
    bad.append(z.Extract(15,0,result)!=z.Extract(15,0,plan))
    checks.append(dual("dispatch_mask_partition_and_no_overtaking",
                       z.And(z.ULE(plan,65535),z.ULE(busy,15),z.Or(*bad))))
    checks.append(dual("reject_high_busy_bits",z.And(z.UGT(busy,15),result!=bv(-1))))
    checks.append(dual("witness_busy_stops_younger_without_invalidating",
                       z.And(plan==0x1111,busy==2,result==0x20e11111),"sat"))
    checks.append(dual("witness_expired_busy_is_not_a_barrier",
                       z.And(plan==0x2101,busy==2,result==0x02852101),"sat"))
    return checks


def vm(program,name,values,steps):
    from hepta.hia_program_runtime import execute_program
    r=execute_program(program,name,list(values),max_steps=steps,max_heap_bytes=0)
    require(r["status"]=="returned" and r["program_sha256"]==program.sha256 and r["steps"]==steps
            and not any(r["resources"].values()),"bounded VM")
    return r["result"]


def finite(waves_program,dispatch_program):
    graphs={}
    partitions=0
    profiles=Counter()
    for valid,e in enumerate_graphs():
        g,count=optimum(valid,e)
        partitions+=count
        vector=rows(valid,e)
        check=vm(waves_program,"waves",vector,41)
        require(check==pack(g),"actual FIFO wave IDs")
        graphs[valid,e]=g
        profiles[str(max(g))]+=1
    require(len(graphs)==113,"complete finite four-task domain")
    # All distinct reachable plans and busy masks run in the official VM.
    cache={}
    for g in sorted(set(graphs.values())):
        for busy in (*range(16),16,1<<32,MAX):
            y=vm(dispatch_program,"dispatch",[pack(g),busy],64)
            require(y==decisions(g,busy),"exact dispatch and invalid-busy rejection")
            cache[g,busy]=y
    totals=Counter()
    summary=[]
    chain=sha256()
    for (valid,e),g in graphs.items():
        summary.append(dict(valid=valid,edges=e,rows=rows(valid,e),waves=g))
        for busy in range(16):
            value=cache[g,busy]
            d=decode(value)
            flattened=[i for group in d["groups"] for i in group]
            require(flattened==[i for i in I if valid>>i&1] and all(g[i]<g[j] for i,j in e),"FIFO coverage")
            require(d["ready"]==flattened[:len(d["ready"])] and
                    d["pending"]==flattened[len(d["ready"]):] and
                    d["invalid"]==[i for i in I if not valid>>i&1] and
                    d["external_busy"]==[i for i in I if valid&busy&(1<<i)],"exact task states")
            require(bool(d["ready"])==bool(flattened and not (busy>>flattened[0]&1)),"oldest eligible progresses")
            require(not set(d["ready"])&set(d["external_busy"]),"busy exclusion")
            totals["graph_busy_cases"]+=1
            totals["blocked_by_oldest"]+=int(bool(flattened) and not d["ready"])
            chain.update(bundle([valid,e,busy,value]))
        # Complete a group atomically, discard its rows and replay on survivors.
        active,edges,count=valid,e,0
        while active:
            current=graphs[active,edges]
            selected=bitmask(decode(cache[current,0])["ready"])
            require(selected and not selected&~active,"no stalled round")
            active^=selected
            edges=tuple((i,j) for i,j in edges if active>>i&1 and active>>j&1)
            require(graphs[active,edges]==tuple(max(0,v-1) for v in current),"survivor order")
            count+=1
        require(count==max(g)<=4,"finite progress")
    return dict(**totals,plans=len(set(graphs.values())),graphs=len(graphs),partitions=partitions,
                waves_vm=len(graphs),dispatch_vm=len(cache),round_histogram=dict(profiles),
                transcript_sha256=chain.hexdigest(),fields=summary)


def concrete(program):
    def r(start,n):
        return start,descriptor(1,n,READ)
    def w(start,n):
        return start,descriptor(1,n,WRITE)
    bad=(0,0)
    cases=[
        ("adjacent",0,[w(0,4),r(4,4),w(8,4),r(12,4)]),
        ("conflict_chain",0,[w(0,4),r(2,4),w(5,3),r(7,3)]),
        ("busy_middle",2,[w(0,4),r(4,4),w(8,4),r(12,4)]),
        ("oldest_busy",3,[w(0,4),r(4,4),w(8,4),r(12,4)]),
        ("invalid_busy",2,[r(0,4),bad,r(0,4),w(0,3)]),
        ("expired",0,[w(0,4),(0,descriptor(1,4,WRITE^1)),r(1,4),w(10,4)]),
        ("blocked_by_fifo",0,[w(0,4),r(1,2),w(8,2),r(3,1)]),
        ("no_requests",15,[bad]*4),
        ("bad_hint",16,[r(0,4)]*4),
        ("empty_middle",0,[w(0,16),w(8,0),r(1,2),r(0,2)]),
        ("wrap_and_identity",0,[(MAX,descriptor(1,2,READ)),(0,descriptor(2,4,READ)),w(0,8),w(7,9)])]
    seed=random.Random(419)
    for _ in range(64):
        tasks=[(seed.randrange(18),descriptor(1,seed.randrange(9),seed.choice([READ,WRITE,READ,WRITE,0])))
               for i in I]
        cases.append(("random",seed.randrange(16),tasks))
    h=sha256()
    output=[]
    for name,busy,tasks in cases:
        valid=bitmask(i for i in I if expected(1,16,*tasks[i],*tasks[i]))
        e=tuple((i,j) for i,j in EDGES if expected(1,16,*tasks[i],*tasks[j])==2)
        g,_=optimum(valid,e)
        args=[1,16,*[w for t in tasks for w in t],busy]
        actual=vm(program,"borrow_batch",args,780)
        require(actual==decisions(g,busy),"actual complete HIA kernel")
        h.update(bundle([args,actual]))
        if name!="random":
            output.append(dict(name=name,arguments=args,result_u32=actual,decision=decode(actual)))
    return dict(cases=len(cases),steps=780,examples=output,transcript_sha256=h.hexdigest())
