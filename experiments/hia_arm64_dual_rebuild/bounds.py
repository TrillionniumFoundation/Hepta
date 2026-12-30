# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Optional integer proof of local invariants, plus readback of static BL targets."""
import json
from pathlib import Path
from struct import unpack_from
import sys

import z3 as z

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from check_dual import SELF,CROSS,pinned,check,digest


def calls(image,details,names):
    raw=pinned(image,details["sha256"])
    first=8192
    symbols={}
    for row in details["modules"]:
        n=row["text_bytes"]
        check(0<n<=786432 and n%4==0,"function extent")
        check(digest(raw[first:first+n])==row["text_sha256"],"module body")
        symbols[first]=row["module"]
        first+=n
    check(unpack_from("<Q",raw,96)[0]==first and len(raw)==(first+65535)//65536*65536,"file extent")
    found=[]
    for pos in range(4096,4096+details["entry_bytes"],4):
        insn,=unpack_from("<I",raw,pos)
        if insn>>26==37:
            imm=insn&0x3ffffff
            rel=imm-(1<<26) if imm&(1<<25) else imm
            target=pos+4*rel
            found.append(symbols[target])
    check(found==names,"call order")
    return found


def prove():
    check(z.get_version_string()=="4.15.4","solver version")
    outcomes={}
    def query(name,conditions,failure,expected=z.unsat):
        solver=z.Solver()
        solver.set(timeout=5000)
        solver.add(*conditions,failure)
        result=solver.check()
        check(result==expected,(name,result))
        outcomes[name]=str(result)
    m=1<<20
    n,at,size,count,i,j,used,span,pc=z.Ints("n at size count i j used span pc")
    before=[8<=n,n<=8*m,8<=at,at<=n,n-at>=8]
    query("size_read",before,z.Or(at+8>n,at+8>=1<<64))
    after=before+[8<=size,size<=m,size<=n-(at+8)]
    nxt=at+8+size
    query("source_interval",after,z.Or(nxt<=at,nxt>n,nxt>=1<<64))
    step=[z.Or(count==3,count==16),0<=i,i<count]
    query("table",step,z.Or(16*i+16>256,256+8*i+8>384))
    query("disjoint",step+[i<j,j<count],z.Or(16*i+16>16*j,256+8*i+8>256+8*j))
    # used counts the 8 KiB prefix plus the already extracted bodies.
    base=step+[8192<=used,used<=8192+i*786432,used%4==0]
    advance=base+[4<=span,span<=786432,span%4==0]
    query("extraction_view",base,12*m+used+m>26*m)
    query("next_chunk",advance,z.Or(used+span<=used,used+span>8192+(i+1)*786432,
                                    (used+span)%4!=0,used+span>=1<<64))
    end=used+span
    pad=((end+65535)/65536)*65536
    query("final_mapping",advance,z.Or(pad<end,pad-end>=65536,pad>13*m,12*m+pad>26*m,
                                       0x400000+pad>=0x2000000))
    # AArch64 BL: PC-relative, four-byte alignment, signed 26-bit word count.
    branches=base+[4096<=pc,pc<8192,pc%4==0]
    off=(used-pc)/4
    query("BL",branches,z.Or(off<0,off>=1<<25,pc+4*off!=used))
    query("control_extra_descriptor",[0<=i,i<17],16*i+16>256,z.sat)
    query("control_large_body",step+[used==8192+i*m],12*m+used+m>26*m,z.sat)
    return outcomes


def main(work):
    record=json.loads((HERE/"verified.json").read_bytes())
    check(record["self"]["sha256"]==SELF and record["cross"]["sha256"]==CROSS,"commands")
    pinned(HERE/"plan.hepta.inc","248dda6581237b608e953e7327030bfbcdcf20f481bd3ac4f269ad8a76aa1f1e")
    pinned(HERE/"join.hepta.inc","82bd1efaa2a862107d165b0dd804a62d059da8425341a16bcd440ead80b62318")
    host=calls(work/"hia",record["self"],["plan","compiler","join","join"])
    cross=calls(work/"hia-cross",record["cross"],[r["module"] for r in record["cross"]["modules"]])
    print(json.dumps(dict(z3=z.get_version_string(),self_calls=host,cross_calls=cross,
                          arithmetic=prove()),sort_keys=True,indent=2))


if __name__=="__main__":
    main(Path(sys.argv[1]).resolve(strict=True))
