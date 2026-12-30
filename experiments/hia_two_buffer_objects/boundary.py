# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Generate fixed checked arithmetic examples. No supplied programs are run."""
from collections import Counter
from pathlib import Path
from struct import pack
import subprocess
import sys
import json
from tempfile import TemporaryDirectory

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from fixtures import test,object_from,link
from tw_reference import check,reference,digest

START="""hia-asm.v1 hepta.hia.program.v9 checked
fn probe(x:readbuf,y:mutbuf) -> (u32) effects(read,write,trap) entry(entry)
block entry(x:readbuf,y:mutbuf)
"""


def lit(label,ty,v):
    return '  %s:%s = const() {"value":%d}\n'%(label,ty,v)


def examples():
    for ty,bits in (("u8",8),("u32",32),("u64",64),("usize",64)):
        limit=(1<<bits)-1
        half=1<<(bits//2)
        for tag,op,pairs in [
            ("add",lambda x,y:x+y,[(0,0),(limit-1,1),(limit,1),(limit,limit)]),
            ("sub",lambda x,y:x-y,[(0,0),(limit,1),(0,1),(limit-1,limit)]),
            ("mul",lambda x,y:x*y,[(limit,0),(limit,1),(half-1,half+1),(half,half),(limit,2),(limit,limit)])]:
            for a,b in pairs:
                s=START+lit("a",ty,a)+lit("b",ty,b)
                s+=f"  v:{ty} = int.{tag}.checked(a,b)\n"
                if ty!="u64":
                    s+='  wide:u64 = int.cast(v) {"mode":"wrap"}\n'
                s+=lit("pos","usize",0)
                s+="  _ = buffer.store.u64.le(y,pos,"+("v" if ty=="u64" else "wide")+")\n"
                s+=lit("status","u32",0)+"  ret(status)\nend\n"
                value=op(a,b)
                yield ty,tag,s.encode(),(0,pack("<Q",value)) if 0<=value<=limit else None
    lo,hi=-(1<<63),(1<<63)-1
    for a,b in ((lo,hi),(hi,lo),(lo,lo),(lo,-1),(0,-1),(-1,1),(-1,-1),(hi,hi)):
        for tag,value in [("le",a<=b),("lt",a<b),("ge",a>=b),("gt",a>b)]:
            s=START+lit("a","i64",a)+lit("b","i64",b)
            s+=f"  cond:bool = compare.{tag}(a,b)\n  inverse:bool = bool.not(cond)\n"
            s+=lit("left","u32",7)+lit("right","u32",2)
            s+="  status:u32 = select(inverse,left,right)\n  ret(status)\nend\n"
            yield "i64",tag,s.encode(),(2 if value else 7,b"\xa5"*8)


def main(root,region,tool):
    model=reference(root,region,tool)
    counts=Counter()
    records=[]
    with TemporaryDirectory() as temp:
        folder=Path(temp)
        subprocess.run(["clang-21","--target=aarch64-linux-gnu","-O2","-ffreestanding","-fno-stack-protector",
                        "-c",HERE/"call.c","-o",folder/"call.o"],check=True,timeout=15)
        for ty,tag,raw,expect in examples():
            image,program=object_from(tool,raw,model)
            exe=link(folder,image)
            receipt=test(exe,program,b"\0",8,expect)
            mode="normal" if expect is not None else "overflow"
            counts[ty+"_"+mode]+=1
            records.append(dict(source=digest(raw),object=digest(image),type=ty,op=tag,result=mode,
                                receipt=receipt))
    tiny=next(examples())[2]
    impossible=[
        tiny.replace(b"y:mutbuf",b"y:readbuf"),
        tiny.replace(b"x:readbuf",b"x:mutbuf"),
        tiny.replace(b",y:mutbuf",b",y:mutbuf,z:mutbuf"),
        tiny.replace(b"u8",b"i64"),
        tiny.replace(b"u8",b"i32"),
        tiny.replace(b"value\":0",b"value\":-1",1),
        tiny.replace(b"value\":0",b"value\":18446744073709551616",1),
        tiny.replace(b" -> (u32)",b" -> (u64)"),
        tiny+tiny[tiny.index(b"fn probe"):]]
    refused=[]
    for raw in impossible:
        p=subprocess.run(["qemu-aarch64",tool],input=raw,capture_output=True,timeout=10)
        check(p.returncode in (2,75) and not p.stdout and not p.stderr,("control",len(refused),p.returncode))
        twin=subprocess.run([tool.with_name("objects-x64")],input=raw,capture_output=True,timeout=10)
        check(twin.returncode and not twin.stdout and not twin.stderr,("x86 control",len(refused)))
        refused.append(digest(raw))
    print(json.dumps(dict(test=records,counts=counts,refused=refused),indent=2,sort_keys=True))


if __name__=="__main__":
    main(*(Path(p).resolve(strict=True) for p in sys.argv[1:]))
