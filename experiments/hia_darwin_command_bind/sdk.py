# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Only link the exact arithmetic fixture. Run the locally signed desktop caller."""
from pathlib import Path
import json
import re
from struct import unpack_from
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from alias import TARGETS, FIXTURE, digest, invoke, named, need, original, pinned, tool

AUX = {
    "macosx": "5e7527d489f32c5c8b6752b53dc8cac03fba745d5dc9e1cd7b23da04a8437e3a",
    "iphoneos": "5f0a7fc1f83b701d319e00829039ab343e435fc9f0b2159047b597d6bb5dbee0",
}
LINUX = "caf0f720eabd498734066043ef90998083a932cdc724108149bbb96e83deee5e"
FRAME = "08101800a55aa55a03000000000000001700000000000000edffffffffffffff25000000000000002900000000000000"


def run(*argv):
    return subprocess.check_output(argv, timeout=90)


def segments(blob, desktop):
    header = unpack_from("<8I",blob)
    need(header[:4] == (0xfeedfacf,0x100000c,0,2 if desktop else 6), "Mach-O")
    platform, stack = 0, 0
    pos = 32
    for i in range(header[4]):
        kind,n = unpack_from("<II",blob,pos)
        if kind == 50:
            platform,minimum = unpack_from("<II",blob,pos+8)
        if kind == 0x80000028:
            stack, = unpack_from("<Q",blob,pos+16)
        pos += n
    need(platform == (1 if desktop else 2) and minimum == (13 if desktop else 16)<<16, "platform")
    need(not desktop or stack == 16<<20, "requested main stack")
    return stack


def controls(exe, raw):
    target = TARGETS[2]
    header = target+b" f0 8388608 hia_probe\n"
    invalid = {
        "stack": header.replace(b"8388608",b"8388607")+raw,
        "entry": header.replace(b" f0 ",b" f1 ")+raw,
        "uppercase": header.replace(b"hia_probe",b"hia_Probe")+raw,
        "short": header.replace(b"hia_probe",b"hia_")+raw,
        "long": header.replace(b"hia_probe",b"hia_"+60*b"x")+raw,
        "target": header.replace(target,TARGETS[1])+raw,
        "selector": target+b" f0 hia_probe\n"+raw,
        "name": header+raw.replace(b"fn f0(",b"fn test(",1),
        "duplicate": header+raw.replace(b"f1",b"hia_probe"),
        "wrong_type": header+raw.replace(b"v0:readbuf",b"v0:mutbuf",1),
        "exe_entry": target+b".cli\n"+raw.replace(b"fn f0(",b"fn test(",1),
        "unknown_cli": TARGETS[3]+b".cli\n"+raw,
    }
    for kind, src in invalid.items():
        invoke(exe,src,75)
    obj = original(exe,raw,target)
    for alias in (b"hia_a", b"hia_"+59*b"z"):
        named(exe,raw,target,alias,obj)
    return sorted(invalid)


def exercise(kit, directory):
    sys.path.insert(0,str(directory))
    import binding
    raw = pinned(directory/"probe.hepta.inc", FIXTURE[0])
    compiler = tool(kit, "hia-commands")
    elf = original(compiler,raw,TARGETS[0])
    need(digest(elf) == FIXTURE[1], "original ELF")
    alias = b"hia_probe"
    packet,want,demand = binding.proposal(raw,elf,alias,"f0",8388608)
    derived = invoke(tool(kit,"hia-bind"),packet)
    need(derived == want and digest(derived) == LINUX, "Linux CLI")
    rejected = controls(compiler,raw)
    runs = {}
    with TemporaryDirectory() as tmp:
        temp = Path(tmp)
        caller = HERE/"probe.c"
        pinned(caller, "78e006a5197ba5a1c7d18279fa2133fe3532c372b0fc8fd3bdfbd6c2e7a49ca7")
        for k, sdk in enumerate(("macosx","iphoneos"), 2):
            desktop = k == 2
            target = TARGETS[k]
            baseline = original(compiler,raw,target)
            need(digest(baseline) == FIXTURE[k], "original Mach-O")
            bound = named(compiler,raw,target,alias,baseline)
            need(digest(bound) == AUX[sdk], "bound fixture")
            unbound = temp/(sdk+".local.o")
            obj = temp/(sdk+".bound.o")
            linked = temp/(sdk+".linked")
            unbound.write_bytes(baseline)
            obj.write_bytes(bound)
            clang = ["xcrun","--sdk",sdk,"clang","-target",target.decode(),"-O2","-Wall","-Werror",
                     "-std=c11",caller]
            clang += ["-Wl,-stack_size,0x1000000"] if desktop else ["-dynamiclib"]
            fail = subprocess.run(clang+[unbound,"-o",temp/(sdk+".reject")],capture_output=True,timeout=90)
            need(fail.returncode != 0 and b"_hia_probe" in fail.stderr, "local symbol")
            run(*clang,obj,"-o",linked)
            image = linked.read_bytes()
            stack = segments(image,desktop)
            code = bound[320:320+unpack_from("<Q",bound,144)[0]]
            need(image.count(code) == 1, "intact code")
            names = run("/usr/bin/nm","-g",linked)
            need(re.search(rb" T _hia_probe$",names,re.M) and not re.search(rb" T _f[01]$",names,re.M),
                 "one approved HIA alias")
            if desktop:
                run("/usr/bin/codesign","--verify","--strict",linked)
                need(run(linked).hex() == FRAME,"Linux receipt")
            runs[sdk] = dict(object=AUX[sdk],module=digest(code),vectors=649 if desktop else 0,
                             sdk=run("xcrun","--sdk",sdk,"--show-sdk-version").decode().strip(),
                             stack_request=stack,original_link_rejected=True)
    return dict(linked=runs, packet=FRAME, elf=LINUX, linux_stack_bound=demand,
                rejected=rejected, alias_extremes=2, application_executions=0)


if __name__ == "__main__":
    print(json.dumps(exercise(*(Path(v).resolve(strict=True) for v in sys.argv[1:])),indent=2,sort_keys=True))
