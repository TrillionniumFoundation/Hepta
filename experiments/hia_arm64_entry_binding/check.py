# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Use a reviewed arithmetic probe only. Negative packets are never executed."""
import json
from pathlib import Path
from struct import pack,unpack_from
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import binding as b
import build

BOUND = "caf0f720eabd498734066043ef90998083a932cdc724108149bbb96e83deee5e"
CALLER = "079bf6717e3bcd719f3c81808cc8f4106734589c4a6636e7afe17ac224c10a56"
LINK = "d69ff5795687aaf5fb48fdc1b3bc7b639d0ae23ec5c807df95e0e1a413785522"


def change(data,pos):
    return data[:pos]+bytes([data[pos]^1])+data[pos+1:]


def controls(cold,tool,approved,src,obj,alias,derived):
    prefix = 40+len(alias)
    good,_,_ = b.proposal(src,obj,alias,"f0",b.STACK)
    table = len(obj)-320
    sym, = unpack_from("<Q",obj,table+152)
    result = {}
    for key,pos in {"magic":0,"other_selection":8,"type":16,"alias":40,"elf":prefix,
                    "machine":prefix+18,"section_count":prefix+60,
                    "arg_register":prefix+80,"symbol":prefix+sym+28,
                    "extent":prefix+sym+40,"section":prefix+table+64,
                    "visibility":prefix+table+172}.items():
        result[key] = change(good,pos)
    result.update(empty=b"",short=good[:-1],no_stack=good[:24]+bytes(8)+good[32:],
                  zero_name=good[:32]+bytes(8)+good[40:],already_bound=good[:prefix]+derived)
    for payload in result.values():
        cold.guest(tool,payload,75)
    ok = []
    for key,source,object_,name,symbol,stack in [
        ("source",src+b"\n",obj,alias,"f0",b.STACK),
        ("other-object",src,change(obj,80),alias,"f0",b.STACK),
        ("already-global",src,derived,alias,"f0",b.STACK),
        ("wrong-selection",src,obj,alias,"f1",b.STACK),
        ("alias",src,obj,b"f1","f0",b.STACK),
        ("long",src,obj,b"hia_"+60*b"z","f0",b.STACK),
        ("insufficient",src,obj,alias,"f0",b.STACK-1)]:
        try:
            b.bind(cold,tool,approved,source,object_,name,symbol,stack)
        except ValueError:
            ok.append(key)
        else:
            raise ValueError(key)
    # Inspect only. Keep the original metadata, function sizes and f0
    # signature. No changed instruction sequence goes to an executable.
    sym, = unpack_from("<Q",obj,table+152)
    first, = unpack_from("<Q",obj,sym+40)
    helper = 64+first
    checks = {"callee_saved":(helper+12,0xd2800013),"bad_frame":(helper+8,0xd10007ff),
              "unbalanced_return":(helper+12,0xd65f03c0),"side_entry":(helper+12,0x17fffffd),
              "no_restore":(helper+unpack_from("<Q",obj,sym+64)[0]-12,0xd2800001)}
    for key,(p,word) in checks.items():
        trial = obj[:p]+pack("<I",word)+obj[p+4:]
        try:
            b.proposal(src,trial,alias,"f0",b.STACK)
        except ValueError:
            pass
        else:
            raise ValueError(key)
    return dict(native=sorted(result),policy=ok,abi=sorted(checks))


def run(cold,assembler,stream,approved,tmp):
    tool = tmp/"binder"
    build.build(cold,assembler,stream,tool)
    probe = cold.pin(HERE/"probe.hepta.inc",b.PROBE)
    obj = cold.guest(assembler,probe)
    b.need(b.digest(obj) == b.TEST_OBJECT,"fixed object")
    body = cold.seed.encode(cold.seed.parse(probe))
    b.need(obj[64:64+len(body)] == body,"probe instruction model")
    alias = b"hia_probe"
    derived,stack = b.bind(cold,tool,approved,probe,obj,alias,"f0",b.STACK)
    b.need(b.digest(derived) == BOUND,"fixed public object")
    negative = controls(cold,tool,approved,probe,obj,alias,derived)
    for name in [b"hia_x",b"hia_"+59*b"y"]:
        b.bind(cold,tool,approved,probe,obj,name,"f0",b.STACK)
    local = tmp/"local.o"
    local.write_bytes(obj)
    public = tmp/"public.o"
    public.write_bytes(derived)
    decl = b'#include "hia_f0.h"\nextern hia_f0_fn hia_probe;\n'
    subprocess.run(["clang-21","-target","aarch64-linux-gnu","-ffreestanding","-fsyntax-only",
                    "-I",HERE,"-x","c","-"],input=decl,check=True,timeout=12)
    caller = tmp/"caller.o"
    cold.pin(HERE/"caller.S",CALLER)
    subprocess.run(["clang-21","-target","aarch64-linux-gnu","-x","assembler","-c",HERE/"caller.S","-o",caller],
                   timeout=12,check=True)
    command = ["ld.lld-21","-m","aarch64elf","-static","-z","noexecstack","--build-id=none","-e","_start",caller]
    denial = subprocess.run(command+[local,"-o",tmp/"missing"],timeout=12,capture_output=True)
    b.need(denial.returncode and alias in denial.stderr,"private symbol should not link")
    exe = tmp/"check"
    subprocess.run(command+[public,"-o",exe],timeout=12,check=True)
    image = cold.pin(exe,LINK)
    b.need(image.count(body) == 1,"linked code")
    got = cold.guest(exe,b"")
    expected = pack("<II5Q",8 | 16<<8 | 24<<16,0x5aa55aa5,3,23,(1<<64)-19,37,41)
    b.need(got == expected and b.digest(local.read_bytes()) == b.TEST_OBJECT,"readback")
    return dict(source=b.PROBE,object=b.TEST_OBJECT,bound=BOUND,caller=CALLER,
                linked=LINK,stack=stack,test_bytes=got.hex(),controls=negative)


if __name__ == "__main__":
    root,assembler = (Path(p).resolve(strict=True) for p in sys.argv[1:])
    sys.path.insert(0,str(root/"experiments/hia_arm64_cold_start"))
    import verify as cold
    with TemporaryDirectory() as tmp:
        answer = run(cold,assembler,cold.assemble(root),b.trusted(cold,root,None),Path(tmp))
    print(json.dumps(answer,indent=2,sort_keys=True))
