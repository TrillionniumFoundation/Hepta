"""Exact integer oracle and edge grid from public x64 #1404 source.
Original qualify.py blob 00e8a78d954e3b36f8d4363d91b4f33ef756d86d;
source SHA256 2f38991ec41e8e3c319f724d497b15f3c3e2539a389aa16191702c7405593b19.
Subset only random/cancellation loop denominators reduced for bounded physical output.
"""
import random

MASK=(1<<52)-1
SIGN=1<<63
INF=0x7ff<<52

def require(ok,reason):
    if not ok:raise RuntimeError(reason)

def oracle(a,b):
    """Exact independent integer oracle in units of 2^-1074; no host float ops."""
    def magnitude(x):
        exponent=(x>>52)&0x7ff
        if exponent==0x7ff:return None
        frac=x&MASK
        n=frac if exponent==0 else ((1<<52)|frac)<<(exponent-1)
        return -n if x&SIGN else n
    x,y=magnitude(a),magnitude(b)
    if x is None or y is None:return 1,0
    value=x+y
    if value==0:return 0,SIGN if a==b==SIGN else 0
    sign=SIGN if value<0 else 0
    n=abs(value)
    if n<1<<52:return 0,sign|n
    shift=max(0,n.bit_length()-53)
    q,r=divmod(n,1<<shift)
    if shift:
        half=1<<(shift-1)
        if r>half or r==half and q&1:q+=1
    if q==1<<53:q>>=1;shift+=1
    exp=shift+1
    if exp>=0x7ff:return 0,sign|INF
    return 0,sign|(exp<<52)|(q&MASK)


def literal_oracle_controls():
    # Independently specified IEEE edge results, not computed from the
    # integer oracle or a platform floating-point implementation.
    cases=[
        (0,SIGN,(0,0)),(SIGN,SIGN,(0,SIGN)),
        (0x3ff0000000000000,0xbff0000000000000,(0,0)),
        (1,1,(0,2)),(MASK,1,(0,1<<52)),
        (0x3ff0000000000000,0x3ca0000000000000,(0,0x3ff0000000000000)),
        (0x3ff0000000000001,0x3ca0000000000000,(0,0x3ff0000000000002)),
        (0x7fefffffffffffff,0x7c90000000000000,(0,INF)),
        (0x7fefffffffffffff,0x7c80000000000000,(0,0x7fefffffffffffff)),
        (0xffefffffffffffff,0xffefffffffffffff,(0,SIGN|INF)),
        (INF,0,(1,0)),(0,INF|1,(1,0)),(SIGN|INF|(1<<51),SIGN,(1,0)),
    ]
    for a,b,expected in cases:
        require(oracle(a,b)==expected,("literal oracle boundary",hex(a),hex(b),expected,oracle(a,b)))
    return cases


def vectors():
    important=[0,SIGN,1,SIGN|1,2,SIGN|2,MASK,SIGN|MASK,1<<52,SIGN|(1<<52),
               (1<<52)|1,SIGN|(1<<52)|1,0x3ff0000000000000,0xbff0000000000000,
               0x3ff0000000000001,0x3fefffffffffffff,0x3ca0000000000000,0xbca0000000000000,
               0x3c90000000000000,0x3cb0000000000000,0x7fefffffffffffff,0xffefffffffffffff,
               0x7feffffffffffffe,0xffeffffffffffffe,INF,SIGN|INF,
               INF|1,SIGN|INF|1,INF|(1<<51),SIGN|INF|(1<<51),INF|MASK,SIGN|INF|MASK]
    pairs=[(a,b) for a in important for b in important]
    rng=random.Random(20261224)
    pairs.extend((rng.getrandbits(64),rng.getrandbits(64)) for _ in range(64))
    # Force cancellation, sign/neighbor boundaries, and nonuniform exponents.
    for _ in range(32):
        exp=rng.randrange(0,0x7ff); bits=(rng.getrandbits(1)<<63)|(exp<<52)|rng.getrandbits(52)
        pairs.append((bits,bits^SIGN))
        pairs.append((bits,(bits^SIGN)^1))
    return pairs



def cases():
    # Retain all edge grid pairs and literal controls, deduplicate exact pairs.
    return list(dict.fromkeys(vectors()+[(x,y) for x,y,_ in literal_oracle_controls()]))

def modes():
    # Requested architectural fields (actual hardware readbacks are recorded;
    # unimplemented bits are not claimed tested).
    return [(0,0),(1<<22,1),(2<<22,0x9f),(3<<22,0x08000010),
            (1<<24,0x13),((1<<25)|(1<<22),0x08000002),
            ((1<<24)|(3<<22)|0x1f00,0x9f),
            ((2<<22)|0x9f03,0x0800009f)]
