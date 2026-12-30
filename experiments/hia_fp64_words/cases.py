# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Synthetic qualification only. No learned weights or frozen worlds."""
from fractions import Fraction
import math
import random
from struct import pack

INPUT = int.from_bytes(b"HWSPGAT1","little")
OUTPUT = int.from_bytes(b"HWSPGAO1","little")
UNTOUCHED = b"\xa5"*1504


def mul(a,b):
    if not a or not b:
        return math.copysign(0.,math.copysign(1.,a)*math.copysign(1.,b))
    return float(Fraction(a)*Fraction(b))


def add(a,b):
    if not a and not b and all(math.copysign(1.,x)<0 for x in (a,b)):
        return -0.
    return float(Fraction(a)+Fraction(b))


def pad(items,count):
    return list(items)+[0.]*(count-len(items))


def valid(weights, rows):
    """Round each exact rational separately. Encode every product and partial sum."""
    d = pad(weights,86)
    wire = bytearray(pack("<8Q87d",INPUT,1,len(rows),696,736,1440,85,0,*d,1.))
    out = bytearray()
    active = 0
    for features, q0, mask in rows:
        x = pad(features,85)
        wire.extend(pack("<91dQ",*x,*q0,mask))
        acc = 0.
        trace = []
        for a,b in zip(d[:85],x,strict=True):
            p = mul(a,b)
            acc = add(acc,p)
            trace.extend((p,acc))
        acc = add(acc,d[85])
        trace.append(acc)
        q = list(q0)
        if acc > 0:
            q[1] = add(q[1],mul(1.,acc))
            active += 1
        choice = max((i for i in range(6) if mask>>i & 1), key=q.__getitem__)
        out.extend(pack("<7dQQ171d",*q,acc,choice,int(acc>0),*trace))
    return bytes(wire), pack("<8Q",OUTPUT,1,len(rows),1440,active,85,171,1)+out, 0


def change(data,offset,value):
    return data[:offset]+pack("<Q",value)+data[offset+8:]


def cases():
    # Match the four tiny rows and six negative inputs of prepare_inputs.py.
    rows = [([2.**53,1.,-2.**53],[-0.,-.5,0.,-2.,-.25,0.],38)]
    base = valid(pad([1.,1.,1.],85)+[.5],rows)
    yield "ordered_cancellation",base
    qs = [-0.,0.,-1.,-2.,-3.,-4.]
    yield "gradual_subnormal",valid([.5],[([2.**-1022],[0.,-0.,-1.,-2.,-3.,-4.],63)])
    yield "inactive_signed_zero",valid([-1.],[([1.],qs,3)])
    yield "zero_dot_first_tie",valid(pad([-0.],85)+[-0.],[([1.],qs,3)])
    seed = base[0]
    yield "reject_nan_parameter",(change(seed,64,0x7ff8000000000001),UNTOUCHED,4)
    yield "reject_alpha_zero",(change(seed,752,0),UNTOUCHED,5)
    yield "reject_infinite_input",(change(seed,760,0x7ff0000000000000),UNTOUCHED,6)
    yield "reject_empty_mask",(change(seed,1488,0),UNTOUCHED,7)
    yield "reject_short_wire",(seed[:-1],UNTOUCHED,1)
    bad = change(change(seed,64,0x7fefffffffffffff),760,0x4000000000000000)
    partial = pack("<8Q",OUTPUT,1,1,1440,0,85,171,0)+b"\xa5"*1440
    yield "reject_product_overflow",(bad,partial,8)

    yield "reject_magic",(change(seed,0,0),UNTOUCHED,2)
    yield "reject_zero_count",(change(seed,16,0),UNTOUCHED,3)
    yield "reject_count_limit",(change(seed,16,513),UNTOUCHED,3)
    yield "reject_mask_limit",(change(seed,1488,64),UNTOUCHED,7)
    yield "reject_short_output",(seed,UNTOUCHED[:-1],1)
    yield "reject_excess_extent",(seed,UNTOUCHED+b"\xa5",1)
    yield "reject_signalling_nan",(change(seed,64,0x7ff0000000000001),UNTOUCHED,4)
    yield "subnormal_ties",valid([.5], [([i*2.**-1074],qs,63) for i in (1,3,-1,-3)])
    # A fused multiply-add would yield -2^-54 at the second accumulation.
    yield "unfused",valid([-1.,1.+2.**-27],[([1.,1.-2.**-27],qs,63)])
    rng = random.Random(709364)
    def sample(n):
        return [math.ldexp(rng.randint(-1048576,1048576),rng.randint(-96,85)) for _ in range(n)]
    yield "full_512",valid(sample(86),[(sample(85),sample(6),1+i%63) for i in range(512)])


def stream():
    records = list(cases())
    out = bytearray(pack("<I",len(records)))
    for _, (wire, expected, rc) in records:
        out.extend(pack("<3Q",len(wire),len(expected),rc)+wire+expected)
    return records,bytes(out)


if __name__ == "__main__":
    import sys
    sys.stdout.buffer.write(stream()[1])
