"""Two deterministic test streams for the interval kernel. Use explicit u64 words."""
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import random
from struct import pack, unpack

TASKS = ("edge","interior","wide","near_half","mixed")
MASK = (1<<64)-1
SIGN = 1<<63
HALF = 0x3fe0000000000000
ONE = 0x3ff0000000000000
SEEDS = (0xd2ed02f5,0xb759c1ba)
EDGE = "da9ec09db19082653d95e6ec28c45e0bdeea2a2ef06927ea3fc18eab58ce7b48"


def outcome(a,l,u):
    p,q = unpack("<dd",pack("<QQ",l,u))
    fp = (7 if a>5 else 6 if not (0<=p<=1 and 0<=q<=1) else 8 if p>q
          else a if a<4 else 5 if p>0.5 else 4 if q<0.5 else a)
    x,y = 0 if l==SIGN else l, 0 if u==SIGN else u
    bits = (7 if a>5 else 6 if max(x,y)>ONE else 8 if x>y
            else 4 if a==5 and y<HALF else 5 if a==4 and x>HALF else a)
    if fp!=bits:
        raise ValueError("oracle disagreement")
    return fp


def encode(stream,path):
    raw = Path(path).read_bytes()
    assert sha256(raw).hexdigest()==EDGE
    e = json.loads(raw)
    acts = [int(x,16) for x in e["actions_hex"]]
    endpoints = [int(x,16) for x in e["endpoint_words_hex"]]
    rng = random.Random(SEEDS[stream])
    def uniform():
        return unpack("<Q",pack("<d",rng.getrandbits(53)/(1<<53)))[0]
    def triple(task):
        if task=="interior":
            return rng.randrange(6),*sorted((uniform(),uniform()))
        if task=="wide":
            lo,hi = uniform(),uniform()
            return rng.randrange(4,6),min(lo,HALF),max(hi,HALF)
        if task=="near_half":
            return rng.randrange(4,6),*sorted((HALF+rng.randrange(-3,4),HALF+rng.randrange(-3,4)))
        assert task=="mixed"
        def endpoint():
            k = rng.randrange(4)
            return rng.choice(endpoints) if k<2 else uniform() if k==2 else rng.getrandbits(64)
        return rng.choice(acts),endpoint(),endpoint()
    data = bytearray()
    meta = []
    for task in TASKS:
        values = (list(product(acts,endpoints,endpoints)) if task=="edge"
                  else [triple(task) for _ in range(8192)])
        n = len(values)
        assert n==(4410 if task=="edge" else 8192)
        reps = (1<<19)//n
        rows = [(*args,outcome(*args)) for args in values]
        body = b"".join(pack("<4Q",*x) for x in rows)
        data += pack("<II",n,reps)+body
        meta.append(dict(task=task,n=n,reps=reps,calls=n*reps,total=reps*sum(x[3] for x in rows),
                         distinct=len(set(rows)),rows_sha256=sha256(body).hexdigest()))
    return bytes(data),meta
