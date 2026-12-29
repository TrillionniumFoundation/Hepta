"""Test oracle. Integer arithmetic until the final round to binary64, with canonical NaNs."""
import random
from itertools import product
from struct import pack,unpack

SIGN=1<<63
INF=0x7ff0000000000000
NAN=0x7ff8000000000000
HIDDEN=1<<52


def split(x):
    high=(x>>52)&2047
    low=x&(HIDDEN-1)
    return (-1 if x&SIGN else 1)*(low+(HIDDEN if high else 0)),max(high,1)-1075


def rounded(value,power,sign):
    if not value:
        return sign
    # Minimum grid is the least subnormal. Evaluate the remainder on the original grid once.
    shift=max(value.bit_length()-53,-1074-power)
    if shift>0:
        a,b=divmod(value,1<<shift)
        midpoint=1<<(shift-1)
        a+=int(b>midpoint or (b==midpoint and a%2))
    else:
        a=value<<(-shift)
    power+=shift
    if a==2*HIDDEN:
        a>>=1
        power+=1
    if a<HIDDEN:
        if power!=-1074:
            raise ValueError('subnormal scale')
        return sign|a
    field=power+1075
    if field>=2047:
        return sign|INF
    return sign|(field<<52)|(a-HIDDEN)


def exact(x,y,multiply):
    u=x&(SIGN-1)
    v=y&(SIGN-1)
    negative=(x^y)&SIGN
    if u>INF or v>INF:
        return NAN
    if max(u,v)==INF:
        if multiply:
            return NAN if min(u,v)==0 else negative|INF
        return NAN if u==v and negative else (x if u==INF else y)
    a,p=split(x)
    b,q=split(y)
    if multiply:
        return rounded(abs(a*b),p+q,negative)
    base=min(p,q)
    total=(a<<(p-base))+(b<<(q-base))
    if not total:
        return x&y&SIGN
    return rounded(abs(total),base,SIGN if total<0 else 0)


def pairs():
    edges=[0,1,2,3,HIDDEN//2-1,HIDDEN//2,HIDDEN-1,HIDDEN,HIDDEN+1,INF-1,INF,INF+1,NAN,NAN+42]
    for e in [1,2,52,969,970,971,1022,1023,1024,1075,1076,1534,1535,2045,2046]:
        for tail in [-1,0,1,2,HIDDEN//2,HIDDEN-1]:
            edges.append((e<<52)+tail)
    values=sorted({s|x for x in edges for s in [0,SIGN]})
    yield from product(values,repeat=2)
    rng=random.Random(395618)
    for _ in range(65536):
        yield rng.getrandbits(64),rng.getrandbits(64)
    for i in range(2047):
        a=(i<<52)|rng.getrandbits(52)
        yield a,a^SIGN
        yield a,(a+1)^SIGN
        yield a,(max(0,i-53)<<52)


def lifted(v):
    if v&0x7f800000==0x7f800000:
        raise ValueError('nonfinite')
    return unpack('<Q',pack('<d',unpack('<f',pack('<I',v))[0]))[0]


def matrix(n):
    rng=random.Random(0x4536+n)
    edges=[0,1,0x80000000,0x807fffff,0x00800000,0x7f7fffff,0xff7fffff,0x3f800000,0xbf800000]
    def vector(count):
        return [lifted(rng.choice(edges) if i%17==0 else rng.randrange(0x7f800000)|(rng.randrange(2)<<31))
                for i in range(count)]
    a=vector(256)
    b=vector(n*128)
    out=[]
    for row in (0,1):
        for j in range(n):
            total=0
            for k in range(128):
                product=exact(a[128*row+k],b[128*j+k],True)
                total=exact(total,product,False)
            out.append(total)
    return a,b,out
