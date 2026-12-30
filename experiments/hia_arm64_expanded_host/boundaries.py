# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Fixed byte-copy probes only. Check complete modeled ELF before QEMU."""
from collections import Counter
import json
from pathlib import Path
import sys
import tempfile

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from census import run,digest
from verify import check,inputs

COPY="""hia-asm.v1 hepta.hia.program.v9 copyByte
fn f0(v0:readbuf,v1:mutbuf,v2:mutbuf) -> (u32) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf)
  v3:usize = const() {"value":0}
  vHIGH:u8 = buffer.load(v0,v3)
  _ = buffer.store(v1,v3,vHIGH)
  v4:u32 = const() {"value":1}
  ret(v4)
end
"""

SPARSE="""hia-asm.v1 hepta.hia.program.v9 sparse_calls
fn f0(v0:readbuf,v1:mutbuf,v2:mutbuf) -> (u32) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf)
  v3:usize = const() {"value":0}
  v3519:u8 = buffer.load(v0,v3)
  v4:u8 = call(v3519) {"function":"f77"}
  jump b511(v1,v3,v4)
block b511(v5:mutbuf,v6:usize,v7:u8)
  _ = buffer.store(v5,v6,v7)
  v8:u32 = const() {"value":1}
  ret(v8)
end
fn f191(v0:u8) -> (u8) effects(read,write,trap) entry(b0)
block b0(v0:u8)
  v3519:u8 = const() {"value":1}
  v1:u8 = int.add.wrap(v0,v3519)
  ret(v1)
end
fn f77(v0:u8) -> (u8) effects(read,write,trap) entry(b0)
block b0(v0:u8)
  v3500:u8 = call(v0) {"function":"f191"}
  v3501:u8 = const() {"value":2}
  v3502:u8 = int.mul.wrap(v3500,v3501)
  ret(v3502)
end
"""

NAMED="""hia-asm.v1 hepta.hia.program.v9 named
fn rotate(src:readbuf,dst:mutbuf,work:mutbuf) -> (u32) effects(read,write,trap) entry(start)
block start(src:readbuf,dst:mutbuf,work:mutbuf)
  zero:usize = const() {"value":0}
  v:u8 = buffer.load(src,zero)
  jump move(dst,zero,v)
block move(output:mutbuf,off:usize,byte_in:u8)
  mask:u8 = const() {"value":128}
  byte_out:u8 = bit.xor(byte_in,mask)
  _ = buffer.store(output,off,byte_out)
  done:u32 = const() {"value":1}
  ret(done)
end
"""


def layout():
    last=1024
    pages=Counter()
    for slot in range(3520):
        address=16*(slot+64)
        size=8+max(0,1+((slot-1984)>>8))
        check(size==max(8,(address+16+4095)//4096),"reserve")
        check(last==address and address+16<=4096*size,"distinct")
        for offset in (address,address+8):
            origin=32768 if slot>=1984 else 0
            index=(offset-origin)//8
            check(0<=index<4096 and offset==origin+8*index,"load/store immediate")
        pages[size]+=1
        last=address+16
    check((14*4096+16)*128<8*1024*1024,"frame-only stack budget")
    return pages


def verify(root,old,work):
    product=inputs(root,old,work)
    tool=work/"stage3"
    slots=[5,1983,1984,2239,2240,2438,2495,2496,2702,2751,2752,3000,3007,3008,3263,3264,3290,3519]
    samples=[(str(i),COPY.replace("HIGH",str(i)),lambda v:v) for i in slots]
    samples.extend([("sparse",SPARSE,lambda v:((v+1)*2)&255),("named",NAMED,lambda v:v^128)])
    outcomes={}
    with tempfile.TemporaryDirectory() as tmp:
        for label,src,expect in samples:
            expected,body=product(src.encode())
            native=run(tool,src.encode())
            check(native==expected,label)
            out=Path(tmp)/label
            out.write_bytes(native)
            out.chmod(0o500)
            values=(0,1,42,127,128,254,255)
            for byte in values:
                check(run(out,bytes([byte]))==bytes([expect(byte)]),(label,byte))
            outcomes[label]=digest(body)
    controls={
        "high":COPY.replace("HIGH","3520"),
        "block":SPARSE.replace("b511","b512"),
        "declaration":SPARSE.replace("f191","f192"),
        "duplicate":SPARSE.replace("f191","f77"),
        "absent":SPARSE.replace('"f191"','"f7"'),
        "entry_call":SPARSE.replace('"f191"','"f0"'),
        "named_duplicate":NAMED.replace("byte_out","byte_in"),
        "undeclared":NAMED.replace("ret(done)","ret(missing)"),
        "long_name":NAMED.replace("rotate","t"*64),
        "mixed":SPARSE.replace("fn f77(","fn named(")
    }
    for label,src in controls.items():
        check(not run(tool,src.encode()),label)
    print(json.dumps(dict(pages=layout(),images=len(outcomes),calls=len(values)*len(outcomes),
                          controls=sorted(controls),texts=outcomes),sort_keys=True))


if __name__=="__main__":
    verify(*(Path(arg).resolve(strict=True) for arg in sys.argv[1:]))
