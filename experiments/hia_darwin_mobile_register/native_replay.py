# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Native macOS arm64 build, 340-plan replay, and byte-checked SDK cases."""
from hashlib import sha256
import json
import lzma
import os
from pathlib import Path
import platform
from struct import pack,unpack_from
import subprocess
import sys

HERE=Path(__file__).resolve().parent
MAC="arm64-apple-macos13"
IOS="arm64-apple-ios16.0"
ANDROID="aarch64-linux-android"
LINUX="aarch64-unknown-linux-gnu"
FLAGS=["clang","-arch","arm64","-mmacosx-version-min=13.0","-std=c11","-Wall","-Wextra","-Werror"]
CTRL="0ef0d5d3f9037a7a2e80d86233c8b3d83a75c11eae27c469ecfa751e0ce6cd1c"
OBJECT="2d0ae4c028fa0290c5dd831ec7b18f1961759436b864d45e34f6c68009d61827"
BODY="a6ed06939bd1307e25c700633f471c556637ef9629d46fbdd5d1194662d4ec22"
CORPUS="491bfd65f102f65e44965e4f0197270f55df4a13cc8261e481ab40fc84667d10"


def need(cond,why):
    if not cond:
        raise ValueError(why)


def digest(data):
    return sha256(data).hexdigest()


def pinned(path,key):
    raw=path.read_bytes()
    need(digest(raw)==key,path.name)
    return raw


def run(argv,data=b"",status=0):
    r=subprocess.run(argv,input=data,capture_output=True,timeout=90)
    need(r.returncode==status and not (status and r.stdout),
         (Path(argv[0]).name,r.returncode,r.stderr[:500],len(data)))
    return r.stdout


def host(core,mobile,portable,local,out):
    need(platform.system()=="Darwin" and platform.machine()=="arm64","Apple Silicon required")
    for path,key in (
        (core/"stdio.c","968da46cadf3cbb59affffefd1731ddbde71b6b7098f3662cf615aab64a62063"),
        (mobile/"mobile_check.py","addc6977cc9f0679c1ec6b5851922b50c19381ddce781b2d7ccf4276e86cd23a"),
        (portable/"verify.py","6a33ec385d447cfa0746b744bae6fc28274e727dce400397c95c7fd9a77459d7"),
        (portable/"driver.py","7f77e2c10e20321378b45581146f539e9237cd07e8b718837b7fc4a30412b449"),
        (portable/"android_elf.py","9ee19f9b93dc907d8ed68495973848dea47d4ed1f3c3808a8efb62d6f4aee3b7"),
    ):
        pinned(path,key)
    sys.path[:0]=[str(core),str(mobile),str(portable)]
    report=json.loads(pinned(core/"apple.json","6530d7a40445ad512778c3a92d74661c336126a5e153e70d6d12344b135552e7"))
    for f in ("hia","hia-cross"):
        pinned(local/f,report["linked"][-1][f]["sha256"])
    out.mkdir(mode=0o700)
    os.environ.update(PATH="/usr/bin:/bin:/usr/sbin:/sbin",TMPDIR=str(out),
                      CLANG_MODULE_CACHE_PATH=str(out/"cache"),LC_ALL="C")


def build(core,mobile,local,packet,out):
    from apple_replay import linked
    from verify import inspect
    hia=local/"hia"
    inc=pinned(HERE/"single.hepta.inc","1b87a13a978cbdea9855ef80beda34372999f23b239ad043190d1434f209771e")
    raw=pinned(mobile/"mobile.hepta.inc","a484941d2c099c50a2859aa8654babefdb288e623c0bdb3bcd891dd7a4647b7b")
    host_input=pinned(packet,"aa84137fe5b2ae8d603bb03f55088ad5d52a7366d62b5e48b590b7707dff4e4d")
    modules=run([hia],host_input)
    ctrl=run([hia],b"HIARUN01"+inc)
    need(digest(ctrl)==CTRL and
         digest(modules)=="37ed51795ff5ec9a0969f53f175f061c55ba00998ca8f71cf3e1267b86c8c19c",
         "bootstrap objects")
    (out/"ctrl.o").write_bytes(ctrl)
    (out/"modules.o").write_bytes(modules)
    run(FLAGS+["-O2","-c",core/"stdio.c","-o",out/"stdio.o"])
    single=out/"hia-object"
    run(FLAGS+["-O2",out/"stdio.o",out/"ctrl.o",out/"modules.o","-o",single])
    controller=linked(single.read_bytes(),"host",ctrl,modules)
    # Direct object, independent raw compiler mode and original three-module path.
    obj=run([single],raw)
    need(digest(obj)==OBJECT,"mobile object")
    syms,_=inspect(obj,"macosx",1)
    need(set(syms)=={"_hia_entry"} and digest(syms["_hia_entry"])==BODY,"single export")
    body=syms["_hia_entry"]
    elf=run([hia],raw)
    n=unpack_from("<Q",elf,96)[0]
    need(elf[8192:n]==body,"raw emitter")
    a=unpack_from("<Q",host_input,8)[0]
    triple=run([hia],host_input[:8]+pack("<Q",len(raw))+raw+host_input[16+a:])
    stop=unpack_from("<Q",triple,144)[0]+320
    prior=unpack_from("<Q",modules,144)[0]+320
    offsets=unpack_from("<I",modules,216)[0]
    rest=320+unpack_from("<Q",modules,offsets+24)[0]
    need(triple[320:stop]==body+modules[rest:prior],"original HIAMAC01 compiler path")
    (out/"mobile.o").write_bytes(obj)
    tool=out/"mobile-reg"
    run(FLAGS+["-O2",out/"stdio.o",out/"mobile.o","-o",tool])
    symbols,metadata=inspect(tool.read_bytes(),"macosx",2)
    need(symbols["_hia_entry"].startswith(body) and metadata["has_signature_command"],"linked tool")
    for malformed in (b"",b"HIARUN01"+inc,raw[:-17],raw.ljust(1048577,b"\0")):
        run([single],malformed,2)
    return dict(controller=controller,entry_object=CTRL,mobile_object=OBJECT,body=BODY,
                body_bytes=len(body),object_bytes=len(obj),direct_triple=digest(triple),
                raw=digest(elf),mobile=metadata,object_refusals=4)


def request(app,target,text,ok=True):
    return run([app],("reg "+target+"\n"+text).encode("ascii"),0 if ok else 2)


def replay(mobile,local,inputs,out):
    import android_elf
    from mobile_check import leaf,mach
    expected=json.loads(pinned(mobile/"replay.json","482a9111f22bb00891bb149316f2ec5939d94cfbab5aadae40342b1bd181e90f"))
    decoder=lzma.LZMADecompressor(memlimit=64<<20)
    raw=decoder.decompress(inputs.read_bytes(),max_length=2<<20)
    need(decoder.eof and not decoder.unused_data and digest(raw)==CORPUS,"test vectors")
    data=json.loads(raw)
    tool=out/"mobile-reg"
    assembler=local/"hia-cross"
    streams={k:sha256() for k in [LINUX,MAC,IOS,ANDROID]}
    payload=bytearray(b"HIAREGM1"+bytes.fromhex(data["inputs"]))
    texts=sha256()
    for i,plan in enumerate(data["plans"]):
        header,ops=plan.split("\n",1)
        _,count,name=header.split()
        alias="hiaMobile%03d"%i
        alt=f"HIAREG01 {count} {alias}\n{ops}"
        elf=request(assembler,LINUX,plan)
        streams[LINUX].update(elf)
        body=android_elf.parse(elf,[name])[0][name]
        leaf(body,int(count))
        texts.update(body)
        payload+=pack("<BH",int(count),len(body))+body
        for t in (MAC,IOS,ANDROID):
            original=request(tool,t,plan)
            streams[t].update(original)
            named=request(tool,t,alt)
            if t==ANDROID:
                need(original==elf and android_elf.parse(named,[alias])[0][alias]==body,i)
            else:
                need(mach(name,body,t)==original and mach(alias,body,t)==named,i)
            payload+=pack("<H",len(named))+named
    bad=0
    for plan in data["bad"]:
        for t in (MAC,IOS,ANDROID):
            request(tool,t,plan,False)
            bad+=1
    control=[]
    first=data["plans"][0]
    for t in (LINUX,"x86_64-unknown-linux-gnu","arm64-apple-ios16.0-simulator",
              "arm64-apple-macos13 ",MAC.upper(),MAC+"\r",""):
        control.append(("reg "+t+"\n"+first).encode("ascii"))
    for request_bytes in control:
        run([tool],request_bytes,2)
    payload+=bytes.fromhex(data["results"])
    produced={key:h.hexdigest() for key,h in streams.items()}
    need(len(data["plans"])==340 and bad==135,"plan counts")
    need(produced==expected["original"] and texts.hexdigest()==expected["text"],"all object streams")
    need(digest(payload)==expected["packet"],"SDK corpus")
    (out/"sdk.xz").write_bytes(lzma.compress(payload))
    return dict(plans=len(data["plans"]),plan_refusals=bad,extra_refusals=len(control),
                sdk_packet=digest(payload),streams=produced,text=texts.hexdigest())


def main(core,mobile,portable,local,packet,inputs,out):
    host(core,mobile,portable,local,out)
    result=build(core,mobile,local,packet,out)
    result["replay"]=replay(mobile,local,inputs,out)
    print(json.dumps(result,indent=2,sort_keys=True))


if __name__=="__main__":
    main(*(Path(v).resolve() for v in sys.argv[1:]))
