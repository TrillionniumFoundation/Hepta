"""Independent NDK relink and javac signature audit in a disposable directory."""
from __future__ import annotations

import argparse
from hashlib import sha256
from io import BytesIO
import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from zipfile import ZIP_STORED, ZipFile, ZipInfo

HERE = Path(__file__).resolve().parent
FLAGS = ("-shared","-soname","libhiacombine.so","--hash-style=both","--build-id=none","--no-relax",
         "--no-undefined","-z","relro","-z","now","-z","noexecstack","-z","max-page-size=16384",
         "-z","common-page-size=16384","-s","-T","strip.ld","entry.o")
CLASS = "org/hepta/hia/HiaCombine.class"
HEADER = "org_hepta_hia_HiaCombine.h"
LIBRARY = "jni/arm64-v8a/libhiacombine.so"
SYMBOL = "Java_org_hepta_hia_HiaCombine_combine"
BASE = "ec92f346565d6dff531424f86f6c8129b1bf68bc98685ad63249a7175024bfa4"


def need(value,why):
    if not value:
        raise ValueError(why)


def pin(raw):
    return sha256(raw).hexdigest()


def java(n):
    raw = (HERE/"HiaCombine.java").read_bytes()
    need(pin(raw)==BASE and 2<=n<=6,"source or arity")
    params = ", ".join("int "+i for i in "abcdef"[:n])
    return raw.decode("ascii").replace("two-input",str(n)+"-input").replace("int a, int b",params).encode()


def classes(work,n,invoke,javac):
    source = java(n)
    (work/"HiaCombine.java").write_bytes(source)
    invoke(*javac,"-g:none","-d",".","-h",".","HiaCombine.java")
    result = (work/CLASS).read_bytes()
    head = (work/HEADER).read_text()
    signature = "("+"I"*n+")I"
    need("Signature: "+signature in head and
         "JNIEXPORT jint JNICALL "+SYMBOL+"\n  (JNIEnv *, jclass"+", jint"*n+");" in head,
         "unexpected Java native signature")
    need(result[:8]==b"\xca\xfe\xba\xbe\0\0\0\x34" and signature.encode() in result,
         "Java 8 class and method descriptor")
    return result,dict(java=pin(source),header=pin(head.encode()),bytecode=pin(result),signature=signature)


def archive(members):
    out = BytesIO()
    with ZipFile(out,"w",compression=ZIP_STORED) as z:
        for path,raw in sorted(members.items()):
            entry = ZipInfo(path,(1980,1,1,0,0,0))
            entry.create_system = 3
            entry.external_attr = 0o100644<<16
            z.writestr(entry,raw)
    data = out.getvalue()
    with ZipFile(BytesIO(data)) as z:
        need(z.namelist()==sorted(members) and all(z.read(k)==v for k,v in members.items()),"AAR or JAR contents")
    return data


def package(library,bytecode):
    return archive({"AndroidManifest.xml":(HERE/"AndroidManifest.xml").read_bytes(),
                    "classes.jar":archive({CLASS:bytecode}),LIBRARY:library,
                    "proguard.txt":(HERE/"proguard.txt").read_bytes(),"R.txt":b""})


def check_sdk(sdk,objects):
    ndk = sdk/"ndk/28.2.13676358/toolchains/llvm/prebuilt/darwin-x86_64/bin"
    cc = ndk/"aarch64-linux-android26-clang"
    linker = ndk/"ld.lld"
    d8 = sdk/"build-tools/34.0.0/d8"
    android = sdk/"platforms/android-34/android.jar"
    with TemporaryDirectory(prefix="hia-android-reference-") as tmp:
        work = Path(tmp)
        env = dict(os.environ,HOME=tmp,TMPDIR=tmp,ANDROID_USER_HOME=tmp,
                   GRADLE_USER_HOME=tmp,LC_ALL="C")
        def invoke(*argv):
            p = subprocess.run(argv,cwd=work,env=env,capture_output=True,stdin=subprocess.DEVNULL,timeout=30)
            need(not p.returncode and not p.stderr,"SDK invocation "+Path(argv[0]).name)
            return p.stdout.decode().strip()
        versions = {name:invoke(tool,"--version").splitlines()[0] for name,tool in
                    (("javac","/usr/bin/javac"),("lld",linker),("d8",d8))}
        for f in ("entry.S","strip.ld"):
            (work/f).write_bytes((HERE/f).read_bytes())
        invoke(cc,"-c","entry.S","-o","entry.o")
        types,compiled = {},{}
        for n in range(2,7):
            bytecode,desc = classes(work,n,invoke,["/usr/bin/javac","--release","8"])
            compiled[n] = bytecode
            out = work/("dex"+str(n))
            out.mkdir()
            invoke(d8,"--lib",android,"--min-api","26","--output",str(out),CLASS)
            dex = (out/"classes.dex").read_bytes()
            need(dex.startswith(b"dex\n") and b"Lorg/hepta/hia/HiaCombine;" in dex and b"combine\0" in dex,
                 "DEX class and method")
            types[str(n)] = dict(desc,dex=pin(dex))
        rows = []
        for row in objects:
            n = (len(row["plan"])+1)//2
            blob = bytes.fromhex(row["object"])
            (work/"combine.o").write_bytes(blob)
            invoke(linker,*FLAGS,"combine.o","-o","result.so")
            final = (work/"result.so").read_bytes()
            rows.append(dict(plan=row["plan"],mode=row["mode"],object=pin(blob),library=pin(final),
                             aar=pin(package(final,compiled[n]))))
        out = dict(schema="hia.experimental.aapcs64.ndk.v1",versions=versions,api=26,ndk="28.2.13676358",
                   entry_object=pin((work/"entry.o").read_bytes()),types=types,rows=rows,
                   script=pin(Path(__file__).read_bytes()),installed=False,device_used=False,signed=False)
    need(not work.exists(),"temporary files remain")
    return out


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("sdk",type=Path)
    cli.add_argument("objects",type=Path)
    args = cli.parse_args()
    print(json.dumps(check_sdk(args.sdk,json.loads(args.objects.read_bytes())),sort_keys=True,indent=2))
