"""Independent scalar call-graph oracle + deterministic bounded controls.
Preparation only; no actual native/VM evidence until owner executes.
"""
import struct
from hashlib import sha256

G=858368
R=874752
END=875776
LIMIT=1048576

class Bounds(Exception):pass

def reference(initial):
    """Original ordered byte scan and exact mutable-state prefixes.

    Models only the explicitly exercised check_calls closure. Full compiler
    comparison must use independent original native output, not this oracle.
    """
    w=bytearray(initial)
    def load(at,n):
        if at<0 or at+n>len(w):raise Bounds()
        return int.from_bytes(w[at:at+n],"little")
    def write_byte(at,value):
        if at<0 or at>=len(w):raise Bounds()
        w[at]=value&255
    def put(at,value):
        if at+8<=len(w):w[at:at+8]=value.to_bytes(8,"little")
        else:
            for i in range(8):write_byte(at+i,value>>(8*i))
    def put32(at,value):
        for i in range(4):write_byte(at+i,value>>(8*i))
    def get32(at):
        # state_get32 is four original sequential byte reads.
        return sum(load(at+i,1)<<(8*i) for i in range(4))
    def fail(code):
        if get32(40)==0:
            put32(40,code)
            put32(104,get32(24))
    try:
        n=load(64,1)
        for step in range(n):
            pending=0
            for f in range(n):
                if step==0 or load(R+f*8,8)==0:
                    ready=True
                    for t in range(128):
                        if load(G+f*128+t,1)!=0:
                            if t>=n:
                                fail(55)
                                return ("returned",0),bytes(w)
                            if load(R+t*8,8)==0:ready=False
                    if ready:put(R+f*8,1)
                if load(R+f*8,8)==0:pending+=1
            if pending==0:return ("returned",0),bytes(w)
        for f in range(n):
            if load(R+f*8,8)==0:
                fail(56);return ("returned",0),bytes(w)
        return ("returned",0),bytes(w)
    except Bounds:
        return ("trapped","bounds"),bytes(w)

def fixtures():
    """Each actual case is separate with intact dirty/short bytes."""
    def make(name,n,length=LIMIT,edges=(),marks=(),prior=0,cursor=0,dirty=False):
        w=bytearray(b"\xa5"*length if dirty else bytes(length))
        if 64<length:w[64]=n
        for at,value,size in ((40,prior,4),(24,cursor,4),(104,0x12345678,4)):
            raw=value.to_bytes(size,"little");w[at:min(at+size,length)]=raw[:max(0,min(size,length-at))]
        # Dirty graph/marks are explicit; zero selected actual private regions
        # only for fixtures that request structured graph construction.
        if not dirty:
            for f,t,value in edges:
                at=G+f*128+t
                if at<length:w[at]=value
            for f,value in marks:
                at=R+f*8;raw=value.to_bytes(8,"little")
                if at<length:w[at:min(at+8,length)]=raw[:min(8,length-at)]
        return name,bytes(w)
    for n in (0,1,7,8,9,127,128,129,255):
        # Malformed n>128 has exact fallback behavior; dirty graph makes
        # the negative bounded without inventing a new acceptance limit.
        yield make("count-"+str(n),n,edges=((0,0,1),) if n else (),marks=((0,1),) if n else ())
    for length in (0,1,40,43,64,65,G-1,G,G+1,G+7,G+8,G+127,G+128,
                   R-1,R,R+1,R+7,R+8,R+15,R+16,END-1,END,END+1,LIMIT):
        for edge in ((),((0,0,1),(1,0,2))):
            yield make(f"short-{length}-{bool(edge)}",2,length=length,edges=edge,cursor=711)
    # Invalid target at each exact graph byte position. n=target except
    # target0 uses n=1 with target1 separately: target0 cannot be invalid
    # during n>=1 row scanning. Preserve this structural fact.
    for target in range(1,128):
        for prior in (0,61):
            n=target
            yield make(f"invalid-{target}-prior-{prior}",n,edges=((0,target,0x80),),
                       marks=((0,2**63),),prior=prior,cursor=0x1234)
    for n in (1,7,8,9,16,127,128):
        yield make("empty-"+str(n),n)
        yield make("dirty-"+str(n),n,dirty=True)
        forward=tuple((f,f+1,0xff) for f in range(n-1))
        backward=tuple((f,f-1,0x80) for f in range(1,n))
        yield make("forward-chain-"+str(n),n,edges=forward)
        yield make("backward-chain-"+str(n),n,edges=backward)
        yield make("cycle-"+str(n),n,edges=tuple((f,(f+1)%n,1) for f in range(n)))
        yield make("premarked-cycle-"+str(n),n,edges=tuple((f,(f+1)%n,1) for f in range(n)),
                   marks=((0,2**64-1),))
    yield make("first-invalid-same-word",3,edges=((0,1,2),(0,3,0xff),(0,7,1)),cursor=0xabcdef)
    yield make("first-invalid-later-word",9,edges=((0,0,1),(0,8,2),(0,9,128),(0,127,0xff)),cursor=0x345)
    yield make("later-row-invalid-after-successful-write",4,edges=((2,7,1),),cursor=311)
    # After row0 writes mark, row1 accesses missing graph/readiness. Exact
    # fallback must preserve row0 prefix and trap, not preflight-refuse.
    yield make("late-short-prefix",2,length=R+8,edges=((1,0,1),))

def graph_word_activity(rows):
    """Static exact zero-word cost model; not a timing benchmark."""
    n=len(rows);marked=set();visits=[]
    for step in range(n):
        for f in range(n):
            if step==0 or f not in marked:
                visits.append(f)
                if rows[f] <= marked:marked.add(f)
        if len(marked)==n:break
    return {"rounds":step+1,"rows":len(visits),"old_byte_checks":128*len(visits),
            "word_reads":16*len(visits),
            "candidate_shift_iterations":sum(sum(max([t%8+1 for t in rows[f] if t//8==j],default=0)
                                                   for j in range(16)) for f in visits),
            "ordered_nonzero_visits":sum(len(rows[f]) for f in visits)}
