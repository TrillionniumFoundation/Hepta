# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Local controller arithmetic and three-buffer layouts, not implementation equivalence."""
import json
from pathlib import Path
import sys
import z3 as z

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import identities as pinned

M=1<<20


def prove():
    for name,pin in pinned.SOURCE.items():
        pinned.read(HERE/(name+".hepta.inc"),pin)
    pinned.read(HERE/"stdio.c",pinned.ADAPTER)
    answers={}

    def query(label,assumptions,property,expect=z.unsat):
        solver=z.Solver()
        solver.set(timeout=10000)
        solver.add(*assumptions,z.Not(property))
        answer=solver.check()
        pinned.need(answer==expect,(label,str(answer)))
        answers[label]=str(answer)

    # The emitted bridge compares unsigned arguments against a remaining
    # length. An equivalent 65-bit addition would keep all possible carries.
    offset,amount,end=z.BitVecs("offset amount end",64)
    checked=z.And(z.ULE(offset,end),z.ULE(amount,end-offset))
    fits=z.ULE(z.ZeroExt(1,offset)+z.ZeroExt(1,amount),z.ZeroExt(1,end))
    query("checked_u64_span",[],checked==fits)
    query("unchecked_addition",[],z.ULE(offset+amount,end)==fits,z.sat)

    n,at,k,cursor,section,i,total,meta=z.Ints("n at k cursor section i total meta")
    def separate(lhs,rhs):
        tag,a,b=lhs
        other,c,d=rhs
        return z.Or(tag!=other,a+b<=c,c+d<=a)

    def call(name,assumptions,source,destination,aux=M):
        # Intervals in the same allocation must be disjoint. The caller
        # provides three distinct full buffers. Lengths here are byte counts.
        spans=[source,(*destination,M),("w",0,aux)]
        caps={"s":n,"w":6*M,"o":14*M}
        valid=[z.And(a>=0,b>=0,a+b<=caps[tag]) for tag,a,b in spans]
        valid.extend(separate(s,t) for j,s in enumerate(spans) for t in spans[j+1:])
        query(name,assumptions,z.And(*valid))

    frame=[n>=8,n<=8*M]
    segment=frame+[at>=0,k>0,k<=M,at<=n,k<=n-at]
    count=[z.Or(total==3,total==16)]
    prefix=[z.Or(cursor==320,cursor==8192)]
    state=count+[0<=i,i<total,320<=cursor,cursor<=8192+786432*i]
    call("darwin_request",frame,("s",0,n),("w",M))
    call("compile_direct",segment,("s",at,k),("o",0))
    call("compile_staged",segment,("s",at,k),("w",2*M))
    call("extract_body",state+[k>0,k<=M],("w",2*M,k),("o",cursor))
    call("linux_prefix",count,("w",M+264,8*total),("o",0))
    call("darwin_metadata",count,("w",M+256,8+8*total),("w",3*M))
    query("source_and_size_tables",state,z.And(M+16*i+16<=M+256,M+264+8*i+8<=2*M))
    query("first_cursor",prefix,z.And(320<=cursor,cursor<=8192))
    query("accumulate_text",state+[section>0,section<=786432],
          z.And(cursor+M<=14*M,cursor+section<=8192+786432*(i+1)))
    query("metadata_tail",count+[cursor>=320,cursor<=8192+786432*total,meta>=320,meta<=1024],
          z.And(3*M+meta<=4*M,cursor+meta-320<=14*M))
    query("linux_alignment",count+[cursor>=8192,cursor<=8192+786432*total],
          ((cursor+65535)/65536)*65536<=14*M)
    query("undersized_output",state,cursor+M<=12*M,z.sat)

    call("cross_route",[n>=0,n<M],("s",0,n),("w",3*M))
    call("front_end",[16<=k,k<=M],("w",3*M+16,k-16),("w",4*M+8))
    call("register_or_help",[16<=k,k<=M],("w",3*M+16,k-16),("o",0),3*M)
    call("windows_untagged",[k>0,k<=M],("w",4*M+8,k),("o",0),3*M)
    call("tagged_core",[k>0,k<=M],("w",4*M,k+8),("o",0),3*M)
    query("undersized_scratch",[k>0,k<=M],4*M+k+8<=5*M,z.sat)
    # Bound fixed-size marker slots plus relocation, symbol and name tables.
    slots,size,imports,width=z.Ints("slots size imports width")
    layout=[z.Or(z.And(slots==5,imports==3),z.And(slots==16,imports==16)),
            size>136*slots,size<=786432,size%4==0,width>0,width<=256]
    last=(320+size+7)/8*8+8*slots+16*(imports+1)+width+7
    query("entry_tables",layout+[i>=0,i<slots],
          z.And(size-136*slots+136*i>=0,size-136*slots+136*i+136<=size,
                last<=size+2048,size+2048<=M))
    return dict(queries=answers,z3=z.get_version_string())


if __name__=="__main__":
    print(json.dumps(prove(),indent=2,sort_keys=True))
