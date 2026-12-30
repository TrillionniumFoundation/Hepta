# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Bind positive test inputs to full Linux images, then exact Mach-O groups."""
from pathlib import Path
from struct import pack,unpack_from
import json
import sys
import tempfile

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import fixed as k

CONTROL="8bef283b46a53c37d241daa3ce2bd7db67e1691198decfd959e68ae575d79be9"


def records(data):
    at=0
    while at<len(data):
        size,=unpack_from("<I",data,at)
        yield data[at+4:at+4+size]
        at+=4+size
    k.check(at==len(data),"framing")


def positive(inputs,region,compile_image):
    rows=[json.loads(x) for x in k.pinned(region/"probes.jsonl",k.PROBES).splitlines()]
    samples=list(records(k.pinned(inputs/"probes.bin",CONTROL)))
    k.check(len(rows)==len(samples)==97,"fixed probes")
    ok=[]
    for r,s in zip(rows,samples):
        k.check(k.digest(s)==r["source"],r["case"])
        image=compile_image(s)
        k.check(k.digest(image)==r["image"],("Linux sample",r["case"]))
        if r["status"]==0:
            end,=unpack_from("<Q",image,96)
            k.check(8192<end<=len(image),"text length")
            ok.append((s,image[8192:end],r))
        else:
            k.check(r["status"]==86,"invalid sample status")
    k.check(len(ok)==70,"only normal calls")
    return ok


def groups(samples):
    for start in range(0,len(samples),16):
        batch=samples[start:start+16]
        items=batch+[batch[-1]]*(16-len(batch))
        packet=b"HIAMAC02"+b"".join(pack("<Q",len(s))+s for s,_,_ in items)
        yield packet,[text for _,text,_ in items],[row for _,_,row in batch]


def reference(dual,darwin,inputs,region,tool):
    sys.path[:0]=[str(dual),str(darwin)]
    from check_dual import command
    from prepare import reference as mach,verify_registers
    from author_darwin import CROSS
    k.pinned(tool,k.HIA)
    samples=positive(inputs,region,lambda s:command(tool,s))
    cases=[]
    with tempfile.TemporaryDirectory() as tmp:
        tmp=Path(tmp)
        for packet,bodies,rows in groups(samples):
            obj=mach(CROSS,bodies)
            (tmp/"batch.o").write_bytes(obj)
            verify_registers(tmp/"batch.o",CROSS)
            cases.append(dict(request=k.digest(packet),object=k.digest(obj),
                              cases=[r["case"] for r in rows]))
    print(json.dumps(cases,indent=2,sort_keys=True))


if __name__=="__main__":
    reference(*(Path(arg).resolve() for arg in sys.argv[1:]))
