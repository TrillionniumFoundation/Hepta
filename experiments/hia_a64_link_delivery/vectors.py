"""Independent evaluation of the fixed Core integer workload as little-endian vectors."""
from struct import pack


def vectors():
    for bits in (8,32,64):
        mask=(1<<bits)-1
        numbers=range(256) if bits==8 else (0,1,2,3,127,128,255,256,mask//3,mask//3+1,
                                             mask//2,mask//2+1,mask-2,mask-1,mask)
        request=b"".join(pack("<6Q",v,0,0,0,0,0) for v in numbers)
        for i,tag in enumerate(("added","multiplied","subtracted")):
            name=f"hia_portable_u{bits}_{tag}"
            result=b"".join(pack("<Q",((v-1,(v-1)*3,(v-1)*3-1)[i]) & mask) for v in numbers)
            yield name,request,result
    maximum=(1<<64)-1
    rows=[[0]*6,[1,2,3,4,5,6],[maximum]*6]+[
        [maximum if i==j else 0 for i in range(6)] for j in range(6)]
    request=b"".join(pack("<6Q",*row) for row in rows)
    result=b"".join(pack("<Q",sum(v*17**(5-i) for i,v in enumerate(row)) & maximum) for row in rows)
    yield "hia_portable_six_u64",request,result
    yield "hia_portable_constant_u64",bytes(48),pack("<Q",0xfedcba9876543210)
