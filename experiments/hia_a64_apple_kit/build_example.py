"""Build the fixed a+b XCFramework from the verified HIA ARM paths and recheck the ZIP client links."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from struct import pack, unpack_from
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import verify_example as kit
from qualify_apple import (checked, pin, REPORT, LEAF, SEEDS, TOOLS, PINS, arm_tools, invoke,
                           need, source, proof, bridge, check, compile_client, link, record, tool)


def objc(paths,target,work,lib,code):
    """Check a Clang @import turn as a second client. Compare only the
    final __text and platform, excluding ObjC metadata from proof claims."""
    triple = check.TARGETS[target][1]
    source_m = checked(HERE/"client.m","4046b4f2c2b373cae3a4f2598a7bc11833d437296e677bdc2b8311da49b00477")
    (work/"client.m").write_bytes(source_m)
    tool([paths["clang"],"-target",triple,"-nostdinc","-ffreestanding","-fno-optimize-sibling-calls",
          "-fno-stack-protector","-O2","-Werror","-fmodules","-fmodules-cache-path=mod-cache",
          "-I.","-c","client.m","-o","objc.o"],work)
    caller = (work/"objc.o").read_bytes()
    binary = link(work,paths["ld64"],target,caller,lib,True)
    need(unpack_from("<4I",binary)==(0xfeedfacf,0x0100000c,0,6),"linked Objective-C probe")
    count,size = unpack_from("<2I",binary,16)
    pos,texts,versions = 32,[],[]
    for _ in range(count):
        cmd,extent = unpack_from("<2I",binary,pos)
        need(extent>=8 and pos+extent<=32+size and cmd!=0x1d,"bounded unsigned probe")
        if cmd==0x32:
            versions.append(unpack_from("<3I",binary,pos+8))
        if cmd==25:
            seg = unpack_from("<II16sQQQQiiII",binary,pos)
            need(not (seg[8]&2 and seg[8]&4),"no writable executable segment")
            for i in range(seg[9]):
                section = unpack_from("<16s16sQQIIIIIIII",binary,pos+72+i*80)
                if section[:2]==(check.SECTION,check.TEXT):
                    need(seg[8]==5 and section[2]==section[4] and section[7]==0,"linked RX text")
                    texts.append(binary[section[4]:section[4]+section[3]])
        pos += extent
    v = check.TARGETS[target][2]<<16
    need(pos==32+size and versions==[(target,v,v)] and texts==[code],"same Objective-C and C code")
    return dict(client=pin(caller),image=pin(binary),text=pin(code),source=pin(source_m))


def build(args,work):
    paths = {name:getattr(args,name).absolute() for name in ("qemu","clang","ld64")}
    for key,path in paths.items():
        checked(path,TOOLS[key])
    seed = checked(args.status,SEEDS["status"])
    prior = json.loads(checked(LEAF/"observation.json",REPORT))["rows"][0]
    emitter,producer = arm_tools(seed,paths["qemu"],work)
    raw = source()
    obj = invoke(producer,paths["qemu"],b"a+b:combine",work)
    need(pin(obj)==prior["fold"]["object_sha256"],"sum plan object")
    libs = {t:invoke(emitter,paths["qemu"],pack("<QQ",t,1)+obj,work) for t in kit.TARGETS}
    headers = {k:checked(HERE/k,PINS[k]) for k in kit.HEADERS}
    blob = kit.build(libs,headers)
    decoded,public = kit.verify(blob)
    need(decoded==libs and public==headers,"archive round trip")
    for name,body in public.items():
        (work/name).write_bytes(body)
    c = checked(HERE/"client.c",PINS["client.c"])
    (work/"client.c").write_bytes(c)
    (work/"client-module.c").write_bytes(c.replace(b"#include <HIACombine.h>",
                                                  b"#pragma clang module import HIACombine"))
    sample = {}
    for target,lib in decoded.items():
        member,body = check.read_library(lib,target)
        caller = compile_client(work,paths["clang"],target)
        need(compile_client(work,paths["clang"],target,True)==caller,"client module")
        result = link(work,paths["ld64"],target,caller,lib,True)
        need(link(work,paths["ld64"],target,caller,member,False)==result,"indexed library")
        code,info = check.probe(result,target,2,body)
        q = proof.prove(raw,body,"fold")
        extra = bridge(raw,body,"fold")
        need(q["queries"]==prior["fold"]["queries"] and all(r["result"]=="unsat"
             for r in q["queries"]+extra),"source, code and client checks")
        sample[target] = dict(info,object=pin(member),library=pin(lib),caller_object=pin(caller),image=pin(result),
                              caller_and_leaf=pin(code),objc=objc(paths,target,work,lib,code))
    for dst in libs:
        for src in libs:
            if src==dst:
                continue
            try:
                kit.build(libs | {dst:libs[src]},headers)
            except ValueError:
                pass
            else:
                raise AssertionError("wrong slice accepted")
    return blob,dict(status="PASS",example=record(blob),input=record(raw),core=prior["core"],
                     targets=sample,leaf=q,abi=extra,rejected_swaps=6,
                     clang_modules=True,clients={k:pin((HERE/k).read_bytes()) for k in ("client.c","client.m","client.swift")},
                     apple_execution=False,apple_sdk=False,swift_compiled=False,
                     scripts={k:pin((HERE/k).read_bytes()) for k in
                              ("apple_check.py","build_example.py","verify_example.py","qualify_apple.py")})


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("status","qemu","clang","ld64","output","report"):
        parser.add_argument(key,type=Path)
    args = parser.parse_args()
    with TemporaryDirectory(prefix="hia-apple-example-") as folder:
        data,result = build(args,Path(folder))
    with args.output.open("xb") as out:
        out.write(data)
    with args.report.open("xb") as out:
        out.write(json.dumps(result,sort_keys=True,indent=2).encode()+b"\n")
    print(pin(data),len(data))
