# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Arithmetic at the boundary between unsigned A64 words and natural indices."""
import json
import z3 as z


def prove():
    if z.get_version()[:3]!=(4,15,4):
        raise ValueError(z.get_version_string())
    result={}
    def query(key,hyp,claim,status=z.unsat):
        solver=z.SolverFor("QF_BV")
        solver.set(timeout=30000)
        solver.add(hyp,z.Not(claim))
        response=solver.check()
        if response!=status:
            raise ValueError((key,solver.reason_unknown(),response))
        result[key]=str(response)
    a,n,b,i=z.BitVecs("a n b i",64)
    def wide(v):
        return z.ZeroExt(1,v)
    def guard(cap,off,size):
        return z.And(z.ULE(off,cap),z.ULE(size,cap-off))
    fit=z.ULE(wide(a)+wide(n),wide(b))
    query("capacity",True,guard(b,a,n)==fit)
    query("cursor",z.And(guard(b,a,n),z.ULE(i,n)),
          z.And(wide(a+i)==wide(a)+wide(i),z.ULE(a+i,b)))
    for k in (1,8):
        query(f"chunk_{k}",z.And(guard(b,a,n),z.ULE(i,n),z.UGE(n-i,k)),
              z.And(z.ULE(a+i+k,b),z.UGT(a+i+k,a+i),z.ULT(n-i-k,n-i)))
    query("backwards",z.And(guard(b,a,n),n!=0),
          z.And(z.UGE(a+n-1,a),z.ULT(a+n-1,b),z.ULT(n-1,n)))
    def reverse(w):
        return z.Concat(*(z.Extract(j+7,j,w) for j in range(0,64,8)))
    query("rev_involution",True,reverse(reverse(a))==a)
    octets=[z.BitVec(f"b{j}",8) for j in range(8)]
    query("load_be",True,reverse(z.Concat(*reversed(octets)))==z.Concat(*octets))
    query("store_be",True,z.And(*(z.Extract(8*j+7,8*j,reverse(a))==
                                   z.Extract(63-8*j,56-8*j,a) for j in range(8))))
    query("control_offset",True,z.ULE(n,b-a)==fit,z.sat)
    query("control_reversal",True,a==reverse(a),z.sat)
    print(json.dumps({"checks":result,"version":z.get_version_string()},sort_keys=True,indent=2))


if __name__=="__main__":
    prove()
