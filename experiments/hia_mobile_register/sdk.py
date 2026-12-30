# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Apple Silicon native calls and device SDK links for the fixed HIAREG01 corpus."""
from hashlib import sha256
import json
import lzma
from pathlib import Path
import platform
from struct import unpack_from
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from mobile_check import MAC,IOS,mach,leaf,need

PACKET="dca166ccee1770e2bc066f37b29b77b46f66fa1d99385545d895fe2d92de6ee4"
ANSWER="b9ee7b30dd9d6d8624e04a161185b692e09f9e37c60b9375798a9b6cda192bda"


def digest(data):
    return sha256(data).hexdigest()


def source(arities,inputs):
    # Keep exactly the u32 signature of every plan. Store each in u64
    # output slots to compare to the prior Linux ARM64 QEMU ledger.
    lines=["#include <stdint.h>","#include <stdio.h>",
           "#ifdef __cplusplus",'extern "C" {',"#endif"]
    for name,n in arities.items():
        lines.append("uint32_t "+name+"("+",".join(["uint32_t"]*n)+");")
    lines.append("static const uint32_t inputs[64][6]={")
    for row in inputs:
        lines.append("{"+",".join(str(x)+"u" for x in row)+"},")
    lines.append("};")
    lines.append("void kit_example(uint64_t *out){")
    lines.append("    for(unsigned j=0;j<64;j++){")
    lines.append("        const uint32_t *v=inputs[j];")
    for i,(name,n) in enumerate(arities.items()):
        args=",".join("v[%d]"%a for a in range(n))
        lines.append("        out[%d+j]=%s(%s);"%(64*i,name,args))
    lines.extend(["    }","}","#ifdef __cplusplus","}","#endif",
                  "#ifdef HIA_LOCAL_MAIN","int main(void){",
                  "    static uint64_t out[21760];","    kit_example(out);",
                  "    return fwrite(out,1,sizeof out,stdout)==sizeof out?0:3;",
                  "}","#endif",""])
    return "\n".join(lines)


def prepare(raw,out,android):
    need(digest(raw)==PACKET and raw[:8]==b"HIAREGM1","only fixed HIAREG01 corpus")
    rows=[unpack_from("<6I",raw,8+i*24) for i in range(64)]
    at=8+64*24
    arities={}
    files={}
    code={}
    for i in range(340):
        n,size=unpack_from("<BH",raw,at)
        at+=3
        name="hiaMobile%03d"%i
        arities[name]=n
        body=raw[at:at+size]
        at+=size
        leaf(body,n)
        code[name]=body
        for sdk in ("macosx","iphoneos","android"):
            length,=unpack_from("<H",raw,at)
            obj=raw[at+2:at+2+length]
            at+=2+length
            if sdk=="android":
                need(android.parse(obj,[name])[0]=={name:body},name)
            else:
                need(obj==mach(name,body,MAC if sdk=="macosx" else IOS),name)
            files[sdk+"-"+name+".o"]=obj
    answer=raw[at:]
    need(len(answer)==21760*8 and digest(answer)==ANSWER,"return vector")
    for name,obj in files.items():
        (out/name).write_bytes(obj)
    (out/"caller.c").write_text(source(arities,rows))
    return code,files,answer


def link_static(ndk,run,out):
    cc=ndk/"toolchains/llvm/prebuilt/darwin-x86_64/bin/aarch64-linux-android24-clang"
    run(cc,"-static","-Wl,--build-id=none,--strip-debug,--gc-sections,-z,max-page-size=16384",
        "-fno-builtin","-std=c11","-O2","-DHIA_LOCAL_MAIN",
        "-Wall","-Wextra","-Werror","caller.c","libhia_example.a","-o","ndk-static")
    image=(out/"ndk-static").read_bytes()
    need(image[:7]==b"\x7fELF\x02\x01\x01" and unpack_from("<HH",image,16)==(2,183),"AArch64 ELF")
    (out/"ndk-static.xz").write_bytes(lzma.compress(image))
    return dict(bytes=len(image),sha256=digest(image))


def main(portable,ndk,packet,out):
    need(platform.system()=="Darwin" and platform.machine()=="arm64","Apple Silicon required")
    for f,key in {"verify.py":"6a33ec385d447cfa0746b744bae6fc28274e727dce400397c95c7fd9a77459d7",
                  "driver.py":"7f77e2c10e20321378b45581146f539e9237cd07e8b718837b7fc4a30412b449",
                  "android_elf.py":"9ee19f9b93dc907d8ed68495973848dea47d4ed1f3c3808a8efb62d6f4aee3b7"}.items():
        need(digest((portable/f).read_bytes())==key,"SDK helper "+f)
    sys.path.insert(0,str(portable))
    import verify as sdk
    import android_elf
    out.mkdir(mode=0o700)
    payload=lzma.LZMADecompressor(memlimit=64<<20).decompress(packet.read_bytes(),max_length=2<<20)
    code,files,answer=prepare(payload,out,android_elf)
    run=sdk.runner(out)
    report={"host":platform.mac_ver()[0],"arch":platform.machine(),"packet":PACKET}
    for target in ("macosx","iphoneos"):
        report[target]=sdk.check_apple(out,target,code,run)
        if target=="macosx":
            actual=run(out/"example")
            need(actual==answer,"macOS returns")
            report[target]["execution"]={"calls":21760,"sha256":digest(actual)}
    android=sdk.check_android(ndk,out,files,run,tuple(code))
    android.pop("text_sha256")
    android["static"]=link_static(ndk,run,out)
    report["android"]=android
    print(json.dumps(report,sort_keys=True,indent=2))


if __name__=="__main__":
    main(*(Path(arg).resolve() for arg in sys.argv[1:]))
