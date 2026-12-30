# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Build and verify the fixed Darwin arm64 tools. No application path accepted."""
from collections import Counter
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
from struct import unpack_from
import subprocess
import sys

HERE=Path(__file__).resolve().parent
PINS={
    "self.o":"c50fbb9a21aae8cfdb5d8339e24c7144043c068e37ef61ad2e257517b9e3f621",
    "mac.self":"932f4cfc5d7523708692c27101f7733c10f21e2d51a246e8e76d9b520c7910cc",
    "mac.cross":"61fe9aee3be61ea65dc38ec0edb9b00aec3ad7a37e99fbe20051153d5b6dc5a9",
    "linux.self":"e87c06d54a7dce061ee7ec46bb9ebf9a42da7d1c602b695a6dc22a403ce4b383",
    "linux.cross":"0e61cdfd6e765f11be9b1851d5330914aae798fb175b0b1150f933ffd914784a",
}
OUTPUT={
    "mac.self":PINS["self.o"],
    "mac.cross":"de2f60ad7921ce483f86524e51b41d8d60d1d404c48f7fbafe7e6df9797eb395",
    "linux.self":"26e94bd3c456c1d64376abdbdde97ffe87d853f3d4e11261893463bfa683ec0e",
    "linux.cross":"7a696b52fc78a7f51c7f86280ebc16e1e56f8d92d623a5b253f2fabeb682d6a3",
}
SAMPLES={
    "mix":"1d5f8b0bc1eb2b08c183011556e4afd5979f7d7713cb48929fb836eac0ef1fd3",
    "loop":"0c1e2e7ea222d82c84b890d7661d38d7dbbb5bb713cce478afd0e09a5e3faa5d",
    "late":"c36fd6a96d13847d759cb27c153d40595c2fe1f4aed4f0390a1175d219e50470",
}
REQUESTS="c068c8461b5401bb67c96e925d2ec26a895dfd73e506344f02dc321d84404f63"
FLAGS=["clang","-arch","arm64","-mmacosx-version-min=13.0","-O2","-std=c11","-Wall","-Wextra","-Werror"]


def check(condition,detail):
    if not condition:
        raise ValueError(detail)


def digest(raw):
    return sha256(raw).hexdigest()


def pinned(path,key):
    data=path.read_bytes()
    check(digest(data)==key,path.name)
    return data


def call(argv,data=b"",status=0):
    result=subprocess.run(argv,input=data,capture_output=True,timeout=60)
    check(result.returncode==status and (status==0 or not result.stdout),
          (str(argv[0]),result.returncode,result.stderr[:240],len(data)))
    return result.stdout


def invoke(tool,data,status=0):
    output=call([tool],data,status)
    check(bool(output)==(status==0),"output length")
    return output


def build(seed,out):
    check(platform.system()=="Darwin" and platform.machine()=="arm64","requires Apple Silicon")
    files={name:pinned(seed/name,key) for name,key in PINS.items()}
    out.mkdir(mode=0o700)
    os.environ.update(PATH="/usr/bin:/bin:/usr/sbin:/sbin",LC_ALL="C",TMPDIR=str(out),
                      CLANG_MODULE_CACHE_PATH=str(out/"cache"))
    for name in ("driver","cross"):
        call(FLAGS+["-c",HERE/(name+".c"),"-o",out/(name+".o")])
    previous=files["self.o"]
    generations=[]
    for step in range(1,4):
        directory=out/str(step)
        directory.mkdir(mode=0o700)
        def link(driver,tool,raw,expected):
            check(digest(raw)==expected,"HIA object")
            blob=directory/(tool+".o")
            blob.write_bytes(raw)
            program=directory/tool
            call(FLAGS+[out/(driver+".o"),blob,"-o",program])
            header=unpack_from("<4I",program.read_bytes())
            check(header==(0xfeedfacf,0x100000c,0,2),"arm64 MH_EXECUTE")
            return program
        hia=link("driver","hia",previous,PINS["self.o"])
        images={}
        for name,key in OUTPUT.items():
            obj=invoke(hia,files[name])
            check(digest(obj)==key,(step,name,digest(obj)))
            images[name]=obj
        check(previous==images["mac.self"],"self bytes")
        previous=images["mac.self"]
        if step>1:
            check(images["mac.cross"]==first,"cross bytes")
        else:
            first=images["mac.cross"]
        cross=link("cross","hia-cross",images["mac.cross"],OUTPUT["mac.cross"])
        catalog=json.loads(invoke(cross,b"targets"))
        check(catalog["host"]=="arm64-apple-macos13","catalog")
        generations.append({"hia":digest(hia.read_bytes()),"hia-cross":digest(cross.read_bytes())})
    for bad in [b"",b"HIAMAC01",b"HIAMAC02",b"HIAMAC00"+files["mac.self"][8:],
                files["mac.self"][:-1],files["mac.self"]+b"x",files["mac.cross"][:-1],
                files["mac.cross"]+b"x",files["mac.self"].replace(b"hia-asm.v1",b"hia-asm.v2",1),
                b"hia-asm.v2".join(files["mac.cross"].rsplit(b"hia-asm.v1",1)),
                files["mac.self"].ljust(8388609,b"\0")]:
        invoke(hia,bad,2)
    call([hia,"extra"],b"",64)
    return dict(platform=platform.mac_ver()[0],arch=platform.machine(),
                clang=call(["clang","--version"]).splitlines()[0].decode(),
                sdk=call(["xcrun","--sdk","macosx","--show-sdk-version"]).decode().strip(),
                linked=generations,same_executables=all(r==generations[0] for r in generations),
                verified_output_sha256=OUTPUT,rebuild_refusals=12),cross


def replay(tool,requests,out):
    corpus=pinned(requests,REQUESTS)
    ledger=sha256()
    actual=sha256()
    counts=Counter()
    fixtures={}
    at=0
    while at<len(corpus):
        n,status=unpack_from("<II",corpus,at)
        expected=corpus[at+8:at+40]
        request=corpus[at+40:at+40+n]
        at+=40+n
        data=invoke(tool,request,status)
        counts["accepted" if status==0 else "refused"]+=1
        if status==0 and request.startswith((b"flow ",b"buffer ",b"mutable ",b"rollback ",b"reg ")):
            counts["objects"]+=1
        normalized=data
        if request in (b"targets",b"targets\n"):
            check(json.loads(data)["host"]=="arm64-apple-macos13","Darwin target")
            normalized=data.replace(b'"host":"arm64-apple-macos13"',b'"host":"aarch64-unknown-linux-gnu"',1)
        check(sha256(normalized).digest()==expected,("reference",at,request[:80]))
        for record,value in ((ledger,normalized),(actual,data)):
            record.update(sha256(request).digest()+bytes([status])+sha256(value).digest())
        for name,key in SAMPLES.items():
            if digest(data)==key and request.startswith(b"flow arm64-apple-macos13\n"):
                if name in fixtures:
                    check(data==fixtures[name],"spelling")
                fixtures[name]=data
                counts["sample_spellings"]+=1
    check(at==len(corpus) and ledger.hexdigest()=="04da4f028917c8ad9f10554dceccde9d132396e6bd957d7d52833f8b0c1cd4fd",
          "Linux request ledger")
    check(counts=={"accepted":715,"refused":23,"objects":651,"sample_spellings":6},counts)
    objects=[]
    for name,key in SAMPLES.items():
        check(digest(fixtures[name])==key,name)
        f=out/(name+".o")
        f.write_bytes(fixtures[name])
        objects.append(f)
    call(FLAGS+[HERE/"sample.c",*objects,"-o",out/"sample"])
    response=call([out/"sample"])
    check(response==b"12288 f4feae49200c8e5f\n","native arithmetic")
    return dict(requests=counts,linux_ledger=ledger.hexdigest(),darwin_ledger=actual.hexdigest(),
                native_samples=SAMPLES,native_calls=12288,native_checksum="f4feae49200c8e5f")


if __name__=="__main__":
    folder,requests,output=[Path(s).resolve() for s in sys.argv[1:]]
    report,tool=build(folder,output)
    report.update(replay(tool,requests,output))
    print(json.dumps(report,indent=2,sort_keys=True))
