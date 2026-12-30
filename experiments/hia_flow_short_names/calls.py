# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Linux/QEMU checks of exactly the F and z objects recorded by regression.py."""
import json
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from regression import TARGETS,SEEDS,prepare,need,digest,run

HEAD="""
typedef unsigned char u8;
typedef unsigned long long u64;
"""
C={
    "flow":"""
extern unsigned F(unsigned,unsigned);
extern unsigned z(unsigned,unsigned);
int check_all(void){
    return F(3,7)!=21 || z(100,27)!=(100^27);
}
""",
    "buffer":"""
extern u64 F(const u8*,u64,unsigned,unsigned);
extern u64 z(const u8*,u64,unsigned,unsigned);
int check_all(void){
    const u8 src[]={2,7,19,223};
    return F(src,4,1,3)!=(((1*3+2)*3+7)*3+19)*3+223 || z(src,0,13,91)!=13;
}
""",
    "mutable":"""
extern u64 F(const u8*,u64,u8*,u64,unsigned,unsigned);
extern u64 z(const u8*,u64,u8*,u64,unsigned,unsigned);
int check_all(void){
    const u8 src[]={2,7,19,223};
    u8 dst[]={29,30,31,32,33};
    if(F(src,4,dst,5,1,3)!=3 || dst[0]!=29 || dst[1]!=7 || dst[2]!=19
       || dst[3]!=223 || dst[4]!=33) return 1;
    return z(src,4,dst,5,0,1)!=1 || dst[0]!=29 || dst[1]!=2 || dst[2]!=19
       || dst[3]!=223 || dst[4]!=33;
}
"""
}
START=b""".text
.globl _start
_start:
#ifdef __aarch64__
    bl check_all
    mov w8, #93
    svc #0
#else
    call check_all
    mov %eax, %edi
    mov $60, %eax
    syscall
#endif
"""


def test(root,seed):
    need(digest(seed.read_bytes()) in SEEDS,"seed")
    pins=json.loads((HERE/"pins.json").read_bytes())
    results=(HERE/"results.json").read_bytes()
    need(digest(results)=="a18ceb507b73fc6b7b4a6ab05493688cb5dcb9a1d08c2286e2a27e69c62b4815","test ledger")
    profiles=json.loads(results)["profiles"]
    sys.path[:0]=[str(root/"experiments/hia_portable_flow"),str(root)]
    from check import bind
    from hepta.hia_agent_assembly import assemble_program
    report={}
    for kind,stem,initial in (("flow","mix","flow_mix"),("buffer","sum","fold_bytes"),("mutable","slice","copy_slice")):
        prepare(root,kind,seed,pins[kind])
        src=(root/"experiments"/("hia_portable_"+kind)/(stem+".hepta")).read_bytes()
        record=profiles[kind]["single_letter"]
        report[kind]={}
        for target,tag in list(TARGETS.items())[:3]:
            for name in ("F","z"):
                raw=src.replace(("fn "+initial+"(").encode(),("fn "+name+"(").encode())
                raw=raw.replace(("exports("+initial+")").encode(),("exports("+name+")").encode())
                # This isolated test uses the canonical host document to drive
                # the patched backend and checks the entire earlier native object.
                doc=assemble_program(raw).as_dict()
                core=json.dumps(doc,separators=(",",":")).encode()
                obj=run(["fixed/"+kind],tag+core)
                checked=record[name][target]
                need(digest(obj)==checked["after"] and digest(bind(obj,target,name))==checked["text"],"object")
                Path(name+".o").write_bytes(obj)
            if target.endswith("android"):
                run(["ld.lld-21","-shared","--no-undefined","--build-id=none","-o","test.so","F.o","z.o"])
                symbols=run(["llvm-nm-21","--defined-only","--dynamic","test.so"]).decode()
                need(set(x.split()[-1] for x in symbols.splitlines())=={"F","z"},"Android symbols")
                report[kind][target]={"link_only":True,"sdk":False,"sha256":digest(Path("test.so").read_bytes())}
                continue
            cc=["clang-21","--target="+target,"-c","-ffreestanding","-fno-stack-protector","-fno-ident"]
            run([*cc,"-x","assembler-with-cpp","-","-o","start.o"],START)
            run([*cc,"-O2","-x","c","-","-o","test.o"],(HEAD+C[kind]).encode())
            run(["ld.lld-21","-static","--build-id=none","-z","noexecstack","-e","_start","-o",
                 "test","start.o","test.o","F.o","z.o"])
            image=Path("test").read_bytes()
            for name in ("F","z"):
                need(bind(Path(name+".o").read_bytes(),target,name) in image,"link changed code")
            arm=target.startswith("aarch64")
            args=["qemu-aarch64","./test"] if arm else ["./test"]
            need(not run(args),"unexpected test output")
            report[kind][target]={"calls":2,"exit":0,"mode":"qemu-user" if arm else "native",
                                  "sha256":digest(image)}
    return report


if __name__=="__main__":
    need(len(sys.argv)==3,"usage: python -IB calls.py HEPTA SEED")
    root,seed=[Path(x).resolve(strict=True) for x in sys.argv[1:]]
    cwd=Path.cwd()
    with TemporaryDirectory(dir=cwd) as tmp:
        try:
            os.chdir(tmp)
            report=test(root,seed)
        finally:
            os.chdir(cwd)
    print(json.dumps(report,indent=2,sort_keys=True))
