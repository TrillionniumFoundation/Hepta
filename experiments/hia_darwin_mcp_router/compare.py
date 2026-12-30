# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Compile a distinct change in each source. No variant is signed or run."""
import json
from pathlib import Path
import re
from struct import pack
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import check as verify

PREVIOUS = "0c4f9dab5777283fb5bc483af15809f20cbaa6a7446035956319eaa634950861"
TARGETS = ("aarch64-unknown-linux-gnu","aarch64-linux-android","arm64-apple-macos13",
           "arm64-apple-ios16.0","x86_64-unknown-linux-gnu","x86_64-pc-windows-msvc")


def compare(exe,kit,older,core,previous,six,before):
    import subprocess
    sys.path.insert(0,str(kit))
    from build import checked,digest,frame,invoke,need,pack_frame,stages,M
    checked(exe)
    need(digest(before.read_bytes()) == PREVIOUS,"previous")
    subprocess.run(["/usr/bin/codesign","--verify","--strict",before],timeout=30,check=True)
    stream = frame(kit)
    image,codes,machine,adapter,bridge = verify.reference(kit,older,core,previous,six)
    import bootstrap
    seed = bootstrap.load(kit)
    texts = stages(stream)
    demo = invoke(exe,b"demo")
    need(demo == invoke(before,b"demo"),"demo")
    need(invoke(exe,b"targets") == invoke(before,b"targets"),"target list")
    objects = {}
    for target in TARGETS:
        req = b"flow "+target.encode()+b"\n"+demo
        obj = invoke(exe,req)
        need(obj == invoke(before,req),target)
        objects[target] = digest(obj)
    negative = [stream[:-1],stream+b"\n",stream[:16]+b"Z"+stream[17:],
                stream[:8]+pack("<Q",31)+stream[16:],stream[:8]+pack("<Q",M+1)+stream[16:],
                stream[:8]+pack("<Q",2**64-1)+stream[16:],stream[:-1]+b" ",
                pack_frame(texts[:-1]),stream[:8]]
    for request in negative:
        invoke(exe,request,75)
    invoke(exe,b"X"*(M+1),74)
    invoke(exe,b"X"*(8*M+1),74)
    invoke(before,stream,74)

    rows = []
    for index,data in enumerate(texts):
        match = re.search(rb':u64 = const\(\) \{"value":([0-9]+)\}',data)
        need(match,("constant",index))
        start,end = match.span(1)
        v = int(match[1]) ^ 1
        changed = data[:start]+str(v).encode()+data[end:]
        inputs,variant = texts.copy(),codes.copy()
        inputs[index] = changed
        variant[index] = bootstrap.safe_host_code(seed.encode(seed.parse(changed)))
        request = pack_frame(inputs)
        expected = verify.model(machine,adapter,bridge,variant)
        need(expected != image,("ineffective",index))
        result = invoke(exe,request)
        need(result == expected,("differential",index))
        rows.append(dict(module=index,offset=start,updated=v,source=digest(changed),
                         unsigned=digest(result),bytes_different=sum(a!=b for a,b in zip(image,result))))
    return dict(objects=objects,changed=rows,controls=len(negative)+2,
                previous_rejected=True,application_executions=0,executed_variants=0)


if __name__ == "__main__":
    print(json.dumps(compare(*(Path(s).resolve(strict=True) for s in sys.argv[1:])),
                     sort_keys=True,indent=2))
