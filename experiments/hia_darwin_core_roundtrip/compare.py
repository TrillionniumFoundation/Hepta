# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Bounded differential of user-facing canonical Core, original source and legacy Core."""
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from cold import digest,read,need,invoke,split,SIGNED

BASE = "0d9651d25dd708e83332258259d49f26db650a33fa2145ed160863efb86535fb"
FRONT = "a1bd68d050ecb5b4ffd0116f900866c07d88716e44eff2ec1366088051d4138e"
TARGETS = ("aarch64-unknown-linux-gnu","aarch64-linux-android","arm64-apple-macos13",
           "arm64-apple-ios16.0","aarch64-pc-windows-msvc")
PREFIX = b"core-v1 "


def checked(path, pin):
    read(path,pin)
    subprocess.run(["/usr/bin/codesign","--verify","--strict",path],check=True,timeout=30)
    return path


def compare(exe, base, front, raw):
    core = invoke(exe,b"to-core\n"+raw)
    need(core == invoke(front,raw),"frontend compatibility")
    need(invoke(exe,b"to-text\n"+core) == raw,"exact rendering")
    item = dict(source=digest(raw),core=digest(core),bytes=[len(raw),len(core)],
                previous={},objects={})
    for target in TARGETS:
        head = target.encode()+b"\n"
        known = invoke(base,head+raw)
        need(invoke(exe,head+raw) == known,target+" source")
        before = subprocess.run([base],input=head+core,capture_output=True,timeout=90)
        need(not before.stderr and before.returncode in (0,75),"legacy status")
        if before.returncode:
            need(not before.stdout,"legacy partial output")
            old = 75
        else:
            old = digest(before.stdout)
            if target == TARGETS[0]:
                item["linux"] = explain(before.stdout,known)
        item["previous"][target] = old
        restored = invoke(exe,PREFIX+head+core)
        need(restored == known,target+" core")
        item["objects"][target] = digest(known)
    return item


def controls(exe, front, raw):
    head = TARGETS[2].encode()+b"\n"
    core = invoke(front,raw)
    tests = {"absent":head,"target":b"arm64-apple-macos13x\n"+core,
             "platform":b"arm64\n"+core,"raw":head+raw,
             "truncated":head+core[:len(core)//2],"whitespace":head+b"{ "+core[1:],
             "tail":head+core+b" ","duplicate":head+b'{"schema":"ignored",'+core[1:],
             "schema":head+core.replace(b"hepta.hia.program.v9",b"hepta.hia.program.v0",1),
             "object":head+b"{}","empty-array":head+b"[]",
             "missing":head+b'{"module":"missing"}',"oversize":head+b"{"*1048576}
    for label,data in tests.items():
        need(data != head+core,label)
        invoke(exe,PREFIX+data,75)
    for command in [b"to-core\n",b"to-text\n"]:
        invoke(exe,command,75)
    invoke(exe,b"to-text\n"+core+b" ",75)
    invoke(exe,b"to-core\n"+core,75)
    invoke(exe,b"to-text\n"+raw,75)
    return list(tests)+["empty-core","empty-text","padded-text","core-as-asm","asm-as-core"]

def text(raw):
    from struct import unpack_from
    e, = unpack_from("<Q",raw,40)
    fields = unpack_from("<IIQQQQIIQQ",raw,e+64)
    if not (fields[1] == 1 and fields[2] == 6):
        raise ValueError("ELF text")
    return raw[fields[4]:fields[4]+fields[5]]


def explain(old,new):
    a,b = text(old),text(new)
    first = next((i for i in range(0,min(len(a),len(b)),4) if a[i:i+4] != b[i:i+4]),
                 min(len(a),len(b)))
    return dict(previous_text=digest(a),restored_text=digest(b),sizes=[len(a),len(b)],
                same=a == b,common_prefix=first)


def changed(exe, base, front, raw):
    changed = raw.replace(b'{"value":8}',b'{"value":7}',1)
    need(changed != raw,"arithmetic mutation")
    updated = invoke(exe,b"to-core\n"+changed)
    need(updated == invoke(front,changed),"edited frontend")
    need(invoke(exe,b"to-text\n"+updated) == changed,"edited rendering")
    prior = invoke(front,raw)
    need(updated != prior,"Core change")
    items = {}
    for target in TARGETS:
        head = target.encode()+b"\n"
        original = invoke(base,head+raw)
        candidate = invoke(base,head+changed)
        need(candidate != original and invoke(exe,PREFIX+head+updated) == candidate,"propagation")
        items[target] = digest(candidate)
    return dict(raw=digest(changed),core=digest(updated),objects=items)


def run(host, baseline, path, renderer):
    exe = checked(host,SIGNED)
    base = checked(baseline/"hia-maker",BASE)
    front = checked(baseline/"frontend",FRONT)
    parts = split(read(path/"maker.stream","e6406e83629a6302402968ba1edead77ff4345d7636876112c85bb6ac723e30b"))
    inputs = {"frontend":parts[6],"driver":parts[9],
              "bind":read(path/"bind.inc","2e964a060c968b82d50db7a10ed7a8060ecbe60cfa427cd5548994a70f3214f5"),
              "coff":read(path/"coff.inc","6dd15f0b0a3d465923af9c6e198b0b64fa907db918430ec0b58de7166782bfca"),
              "check":read(path/"check.inc","2a301ba35abacf3e4c1405357e55a882c53197ef16cbf6e2af6d1b8b82f37ae3"),
              "renderer":read(renderer,"53ad69161318e508b2333947b459e1d7b3ce7675a2593e42c0f506a778fbb89e")}
    cases = {k:compare(exe,base,front,v) for k,v in inputs.items()}
    statuses = [v for row in cases.values() for v in row["previous"].values()]
    need(statuses.count(75) == 15 and all(stamp != row["objects"][k] for row in cases.values()
         for k,stamp in row["previous"].items()),"split baseline")
    return dict(cases=cases,old_rejections=15,old_differences=15,matched=len(statuses),
                changed=changed(exe,base,front,inputs["driver"]),
                refused=controls(exe,front,inputs["check"]),applications_run=0)


if __name__ == "__main__":
    print(json.dumps(run(*(Path(s).resolve(strict=True) for s in sys.argv[1:])),indent=2,sort_keys=True))
