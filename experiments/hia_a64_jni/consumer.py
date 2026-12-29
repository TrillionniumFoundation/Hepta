"""Offline Android SDK consumer. Emit only a report. Never sign, install or launch."""
from __future__ import annotations

import argparse
from io import BytesIO
import json
import os
from pathlib import Path
from struct import pack,unpack_from
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile, ZipInfo, ZIP_STORED

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from android_reference import CLASS, LIBRARY, pin, need

AAR = "0c92d2a5d50f0748893a8b5808d7774f680059bec2b9fd4508876e4881e5d1c8"
IMAGE = "6b442c64f78e9b6958630781b7ce7bb2378060a94a4ac9388112bb75964d52ab"
BYTECODE = "46253636db959d470da05be3eb600aa85514c9bff2c59a14ee3e8959c72a46e1"
JNI = "Lorg/hepta/hia/HiaCombine;"
PROBE = "Lorg/hepta/demo/Probe;"
NATIVE = "lib/arm64-v8a/libhiacombine.so"


def dex_check(data):
    """Check the exact D8 method definitions and invocation indices in this fixture."""
    need(data.startswith(b"dex\n"),"DEX input")
    def read(fmt,at):
        return unpack_from("<"+fmt,data,at)
    def leb(pos):
        result = 0
        for n in range(5):
            b = data[pos+n]
            result |= (b&127) << (7*n)
            if b<128:
                return pos+n+1,result
        raise ValueError("LEB128 length")
    def table(at,size):
        count,base = read("II",at)
        need(count<2048 and base+count*size<=len(data),"table bounds")
        return (base+i*size for i in range(count))
    def string(at):
        start = leb(read("I",at)[0])[0]
        return data[start:data.index(0,start)].decode("ascii")
    strings = [string(at) for at in table(56,4)]
    types = [strings[read("I",at)[0]] for at in table(64,4)]
    descriptors = []
    for pos in table(72,12):
        _,ret,params = read("III",pos)
        count = read("I",params)[0] if params else 0
        need(count<32,"descriptor size")
        signature = "("+''.join(types[i] for i in read(f"{count}H",params+4))+")"+types[ret]
        descriptors.append(signature)
    methods = []
    for pos in table(88,8):
        cls,proto,name = read("HHI",pos)
        methods.append((types[cls],strings[name],descriptors[proto]))
    bodies = {}
    for pos in table(96,32):
        at = read("I",pos+24)[0]
        at,statics = leb(at)
        at,fields = leb(at)
        at,direct = leb(at)
        at,virtual = leb(at)
        need(statics==fields==0 and direct+virtual<=8,"simple consumer")
        for count in (direct,virtual):
            index = 0
            for _ in range(count):
                at,delta = leb(at)
                index += delta
                at,flags = leb(at)
                at,code = leb(at)
                length = read("I",code+12)[0] if code else 0
                need(length<128,"short methods only")
                words = read(f"{length}H",code+16) if length else ()
                bodies[methods[index]] = (flags,code,words)
    native = JNI,"combine","(II)I"
    need(bodies[native]==(0x109,0,()),"public static native combine(II)I")
    initializer = bodies[JNI,"<clinit>","()V"][2]
    calls = bodies[PROBE,"onCreate","()V"][2]
    load = methods.index(("Ljava/lang/System;","loadLibrary","(Ljava/lang/String;)V"))
    index = methods.index(native)
    need(strings.index("hiacombine") in initializer and
         any(a==0x1071 and b==load for a,b in zip(initializer,initializer[1:])),"loadLibrary call")
    need(sum(a==0x2071 and b==index for a,b in zip(calls,calls[1:]))==2,"two direct combine calls")
    return dict(sha256=pin(data),methods=len(methods),native="combine(II)I",load_library=True,
                consumer_invocations_encoded=2,initializer_words=list(initializer),on_create_words=list(calls))


def sdk_consumer(aar,sdk):
    raw = aar.read_bytes()
    need(pin(raw)==AAR,"input AAR identity")
    with ZipFile(BytesIO(raw)) as z:
        classes = z.read("classes.jar")
        library = z.read(LIBRARY)
        need(pin(library)==IMAGE and b"uses-permission" not in z.read("AndroidManifest.xml"),"AAR library")
    with ZipFile(BytesIO(classes)) as z:
        need(z.namelist()==[CLASS] and pin(z.read(CLASS))==BYTECODE,"Java binding")
    build = sdk/"build-tools/34.0.0"
    jar = sdk/"platforms/android-34/android.jar"
    with TemporaryDirectory(prefix="hia-sdk-consumer-") as tmp:
        work = Path(tmp)
        env = dict(os.environ,HOME=tmp,TMPDIR=tmp,ANDROID_USER_HOME=tmp,GRADLE_USER_HOME=tmp,LC_ALL="C")
        def invoke(*argv):
            p = subprocess.run(argv,env=env,cwd=work,capture_output=True,stdin=subprocess.DEVNULL,timeout=45)
            need(not p.returncode and not p.stderr,"consumer tool "+Path(argv[0]).name)
            return p.stdout.decode()
        (work/"classes.jar").write_bytes(classes)
        sources = {}
        for name in ("Probe.java","AndroidManifest.xml"):
            src = (HERE/"consumer"/name).read_bytes()
            (work/name).write_bytes(src)
            sources[name] = pin(src)
        invoke("/usr/bin/javac","--release","8","-g:none","-classpath",str(jar)+":classes.jar","-d",".","Probe.java")
        invoke(build/"d8","--lib",jar,"--min-api","26","--output",".","classes.jar","org/hepta/demo/Probe.class")
        result = dex_check((work/"classes.dex").read_bytes())
        invoke(build/"aapt2","link","-I",jar,"--manifest","AndroidManifest.xml","-o","unsigned.apk")
        with ZipFile(work/"unsigned.apk","a") as z:
            z.writestr(ZipInfo("classes.dex"),(work/"classes.dex").read_bytes())
            info = ZipInfo(NATIVE)
            # Leave the native image uncompressed and aligned for 16 KiB pages.
            offset = z.fp.tell()+30+len(NATIVE)
            length = (-offset-4)%16384
            info.extra = pack("<HH",0xcafe,length)+bytes(length)
            z.writestr(info,library)
        container = (work/"unsigned.apk").read_bytes()
        with ZipFile(BytesIO(container)) as z:
            info = z.getinfo(NATIVE)
            need(info.compress_type==ZIP_STORED and not any(name.startswith("META-INF/") for name in z.namelist()),
                 "uncompressed and unsigned")
            base = info.header_offset+30+sum(unpack_from("<HH",container,info.header_offset+26))
            need(base%16384==0 and container[base:base+len(library)]==library==z.read(NATIVE),"aligned library")
            need(dex_check(z.read("classes.dex"))==result,"DEX identity")
        manifest = invoke(build/"aapt2","dump","badging","unsigned.apk")
        need("org.hepta.demo" in manifest and "arm64-v8a" in manifest and "uses-permission" not in manifest,
             "package metadata")
    need(not work.exists(),"consumer cleanup")
    return dict(schema="hia.experimental.android-consumer.v1",status="PASS",api=34,min_api=26,target="arm64-v8a",
                sources=sources,aar=pin(raw),library=pin(library),bytecode=BYTECODE,dex=result,
                native_file_offset=base,aligned_16384=True,uncompressed=True,temporary_apk_removed=True,
                unsigned=True,installed=False,launched=False,device_used=False,
                script=pin(Path(__file__).read_bytes()))


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("aar",type=Path)
    cli.add_argument("sdk",type=Path)
    args = cli.parse_args()
    print(json.dumps(sdk_consumer(args.aar,args.sdk),sort_keys=True,indent=2))
