"""CPU-independent public and synthetic terminal selector tables."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import random
from struct import pack,unpack

TASKS=("public","valid","nonterminal","terminal","mixed")
SEEDS=(0x5a172590,0xc06577a3)
N=8192
BLOCK=1<<19
MASK=(1<<64)-1
SIGN=1<<63
HALF=0x3fe0000000000000
ONE=0x3ff0000000000000
INF=0x7ff0000000000000
SPECIAL=(0,SIGN,1,SIGN+1,(1<<52)-1,1<<52,HALF-1,HALF,HALF+1,ONE-1,ONE,ONE+1,
         INF-1,INF,INF+1,INF+(1<<51),SIGN+INF,SIGN+INF+1,SIGN+INF+(1<<51),MASK)
PUBLIC="9d002723eaf78aaf6fc5c156f3123a330eeff94f91722f71c8e0c1fffdcf9607"


def oracle(a,b):
    assert type(a) is type(b) is int and 0<=a<=MASK and 0<=b<=MASK
    p=unpack("<d",pack("<Q",b))[0]
    numeric=(7 if a>5 else 6 if not 0<=p<=1 else a if a<4 else 4+int(p>0.5))
    word=(7 if a>5 else 6 if b>ONE and b!=SIGN else a if a<4 else 4+int(HALF<b<=ONE))
    assert numeric==word
    return word


def workload(path=None):
    raw=(Path(path) if path else Path(__file__).with_name("WORKLOAD.json")).read_bytes()
    assert sha256(raw).hexdigest()==PUBLIC
    rows=[]
    for case in json.loads(raw)["cases"]:
        assert case["function"]=="wsp_terminal_majority"
        a,b=case["arguments"]
        result=oracle(a,b)
        assert case["expected"]=={"status":"returned","values":[result]}
        rows.append((a,b,result))
    assert len(rows)==210
    return rows


def tables(stream,path=None):
    rng=random.Random(SEEDS[stream])
    def uniform():
        return unpack("<Q",pack("<d",rng.getrandbits(53)/(1<<53)))[0]
    def row(task):
        if task=="valid":
            a,b=rng.randrange(6),uniform()
        elif task=="nonterminal":
            a,b=rng.randrange(4),uniform()
        elif task=="terminal":
            a,b=rng.randrange(4,6),HALF+rng.randrange(-2,3)
        else:
            assert task=="mixed"
            a=rng.choice((0,1,2,3,4,5,4,5,6,7,SIGN,MASK))
            mode=rng.randrange(4)
            b=uniform() if mode==0 else rng.getrandbits(64) if mode==1 else rng.choice(SPECIAL)
        return a,b,oracle(a,b)
    return [workload(path)]+[[row(t) for _ in range(N)] for t in TASKS[1:]]


def encode(stream,path=None):
    data=bytearray()
    meta=[]
    for task,rows in zip(TASKS,tables(stream,path)):
        n=len(rows)
        reps=BLOCK//n
        counts=Counter(str(v) for a,b,v in rows)
        raw=b"".join(pack("<QQQ",a,b,v) for a,b,v in rows)
        data+=pack("<II",n,reps)+raw
        meta.append(dict(task=task,n=n,reps=reps,calls=n*reps,distinct=len(set(rows)),
                         total=reps*sum(v for a,b,v in rows),counts=counts,
                         rows_sha256=sha256(raw).hexdigest()))
    return bytes(data),meta


if __name__=="__main__":
    for i in range(2):
        data,meta=encode(i)
        print(i,len(data),sha256(data).hexdigest(),[m["calls"] for m in meta])
