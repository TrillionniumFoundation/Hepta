# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Compare individual and assembled artifacts of both fixed HIA source streams."""
import json
from pathlib import Path
from struct import pack
import subprocess
import sys

HERE = Path(__file__).resolve().parent
OLD_SIGNED = "bb45396dedaa479fba0d901baa04ebdc059ff909807bbfe81adfe9f476fd7e8c"
CROSS = "8811ab5bf0c85d50a481885db7f6229defdf44612040db0bb3386b06049f75d8"
SIX = "0b38dc1964a26861a437e8f0cc9992bf8285ce41d9722ef0c356217abb05c177"
TARGETS = ("aarch64-unknown-linux-gnu","aarch64-linux-android","arm64-apple-macos13",
           "arm64-apple-ios16.0","aarch64-pc-windows-msvc")


def check(exe,old,src,bundle):
    sys.path.insert(0,str(src))
    from cold import digest,read,need,invoke,split,STREAM,IMAGE,SIGNED
    for host,stamp in ((old,OLD_SIGNED),(exe,SIGNED)):
        read(host,stamp)
        subprocess.run(["/usr/bin/codesign","--verify","--strict",host],check=True,timeout=30)
    parts = split(read(src/"round.stream",STREAM))
    support = split(bundle.read_bytes())

    def packet(items):
        return b"HIACRS05"+b"".join(pack("<Q",len(p))+p for p in items)

    need(len(parts) == 11 and len(support) == 17 and digest(packet(support)) == CROSS,"streams")
    texts,records = [],[]
    for i,data in enumerate(parts+support):
        request = b"to-core\n"+data
        core = invoke(exe,request)
        wide = len(core) > 1048576
        if not wide:
            need(core == invoke(old,request),"unchanged old Core")
        else:
            invoke(old,request,75)
        restored = invoke(exe,b"to-text\n"+core)
        need(restored == data,("exact raw",i))
        texts.append(restored)
        rows = []
        for target in TARGETS:
            head = target.encode()+b"\n"
            ref = invoke(old,head+data)
            direct = invoke(exe,head+data)
            via = invoke(exe,b"core-v1 "+head+core)
            need(ref == direct == via,("object",i,target))
            rows.append(digest(ref))
        records.append(dict(index=i,source=digest(data),size=len(data),core=digest(core),
                            core_size=len(core),extended=wide,objects=rows))
        print("checked",i,file=sys.stderr,flush=True)
    need(sum(r["extended"] for r in records) == 10,"prior cap")
    built = invoke(exe,b"".join(texts[:11]))
    six = invoke(exe,packet(texts[11:]))
    need(digest(built) == IMAGE and digest(six) == SIX,"reconstruction from Core")
    head = b"core-v1 "+TARGETS[0].encode()+b"\n"
    for n in [1048577,2097151,2097152,2097153]:
        invoke(exe,(head+b"{}").ljust(n,b" "),75)
        invoke(exe,b"to-text\n{}".ljust(n,b" "),75)
    invoke(exe,b"to-core\n".ljust(1048577,b" "),75)
    invoke(exe,b"to-core\n"+parts[0],0)
    invoke(exe,b"X"*(8388608+1),74)
    return dict(targets=TARGETS,records=records,boot=digest(built),cross=digest(six),
                objects=len(records)*len(TARGETS),refusals=10,application_executions=0)


if __name__ == "__main__":
    print(json.dumps(check(*(Path(a).resolve(strict=True) for a in sys.argv[1:])),indent=2))
