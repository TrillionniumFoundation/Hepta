# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Prepare a reviewed seed, two macOS and two Linux input bundles offline."""
import hashlib
from pathlib import Path
import re
from struct import pack
import subprocess
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from author_darwin import HOST,CROSS


def need(cond,why):
    if not cond:
        raise ValueError(why)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def pinned(file,key):
    raw=file.read_bytes()
    need(sha(raw)==key,file.name)
    return raw


def bundle(tag,parts):
    return tag+b"".join(pack("<Q",len(src))+src for src in parts)


def reference(names,bodies):
    # Construct a separate complete Mach-O for comparison only.
    code=b"".join(bodies)
    n=len(code)
    aligned=(n+7)//8*8
    count=len(names)
    symbols=b""
    strings=b"\0"
    at=0
    for name,body in zip(names,bodies,strict=True):
        symbols+=pack("<IBBHQ",len(strings),15,1,0,at)
        strings+=b"_hia_"+name.encode()+b"\0"
        at+=len(body)
    start=320+aligned
    header=pack("<8I",0xfeedfacf,0x0100000c,0,1,4,280,0,0)
    header+=pack("<II16s4Q4I",25,152,b"",0,n,320,n,7,7,1,0)
    header+=pack("<16s16s2Q8I",b"__text",b"__TEXT",0,n,320,4,start,0,0x80000400,0,0,0)
    header+=pack("<6I",50,24,1,13<<16,0,0)
    header+=pack("<6I",2,24,start,count,start+len(symbols),len(strings))
    header+=pack("<20I",11,80,0,0,0,count,count,*([0]*13))
    return header.ljust(320,b"\0")+code.ljust(aligned,b"\0")+symbols+strings


def verify_registers(file,names):
    info=subprocess.check_output(["llvm-readobj-21","--symbols",file],timeout=25)
    for name in names:
        need(b"Name: _hia_"+name.encode()+b" (" in info,"missing symbol "+name)
    # Apple reserves x18 even for leaf functions.
    with subprocess.Popen(["llvm-objdump-21","-d","--no-show-raw-insn",file],
                          stdout=subprocess.PIPE) as dump:
        use=re.compile(rb"\b[wx]18\b|<unknown>")
        lines=0
        bad=[]
        for line in dump.stdout:
            if use.search(line):
                bad.append(line[:100])
            lines+=1
        need(dump.wait()==0 and lines>100 and not bad,("architecture",len(bad),bad[:2]))


def prepare(root,host,dual,source,linux,out):
    sys.path[:0]=[str(host)]
    from census import argv
    from host_model import model
    product=model(root)
    out.mkdir(mode=0o700)
    seed=linux/"hia"
    extract=linux/"join.elf"
    pinned(seed,"26e94bd3c456c1d64376abdbdde97ffe87d853f3d4e11261893463bfa683ec0e")
    pinned(extract,"295b0cbe43651774e43738ac882b1d7f0f41f19657c18bf65402fb4fd13909aa")
    arm=pinned(source/"self.bundle","e87c06d54a7dce061ee7ec46bb9ebf9a42da7d1c602b695a6dc22a403ce4b383")
    armcross=pinned(source/"cross.bundle","0e61cdfd6e765f11be9b1851d5330914aae798fb175b0b1150f933ffd914784a")
    parts=[(source/"src"/(s+".hepta")).read_bytes() for s in ("compiler","join","plan")]
    targets=[(source/"targets"/(s+".hepta")).read_bytes() for s in CROSS]
    need(bundle(b"HIAARM01",parts)==arm and bundle(b"HIACRA01",targets)==armcross,"Linux source")
    for mode,name in (("pack","darwin.hepta.inc"),("route","route.patch")):
        actual=subprocess.check_output([sys.executable,"-IBS",HERE/"author_darwin.py",root,dual,mode],timeout=50)
        need(actual==(HERE/name).read_bytes(),name)
    parts[-1]=pinned(HERE/"darwin.hepta.inc","bb0d4209f3e4912cd7a45840e2ee74366488bb3f286a97cefa91c54fb57d8935")
    org=root/"experiments/hia_cross_native/route.hepta"
    targets[0]=subprocess.check_output(["patch","--fuzz=0","--batch","--silent","-o","-",org],
                                       input=(HERE/"route.patch").read_bytes(),timeout=20)
    need(sha(targets[0])=="700536e56bfbc0575bf8590f5e3756f9a34bd017612aafe02f7a419ae3728f38","Darwin router")
    def run(tool,data):
        return subprocess.check_output(argv(tool),input=data,timeout=50)
    darwin=out/"darwin"
    elf=run(seed,parts[-1])
    need(sha(elf)=="43586931b071db33f293b42d9d65538b7486b3027b9634160b19aebcbeb74e37","packer")
    darwin.write_bytes(elf)
    darwin.chmod(0o500)
    for names,sources,kind in ((HOST,parts,"self"),(CROSS,targets,"cross")):
        bodies=[]
        for name,raw in zip(names,sources,strict=True):
            check,body=product(raw)
            actual=run(seed,raw)
            need(actual==check,name)
            text=run(extract,actual)
            need(text==body,name)
            bodies.append(text)
        lengths=b"HIAMETA1"+b"".join(pack("<Q",len(b)) for b in bodies)
        packet=run(darwin,lengths)
        obj=packet[:320]+b"".join(bodies)+packet[320:]
        need(obj==reference(names,bodies),"whole "+kind+" object")
        file=out/(kind+".o")
        file.write_bytes(obj)
        verify_registers(file,names)
        print(file.name,len(obj),sha(obj),flush=True)
    for name,data in (("mac.self",bundle(b"HIAMAC01",parts)),("mac.cross",bundle(b"HIAMAC02",targets)),
                      ("linux.self",arm),("linux.cross",armcross)):
        (out/name).write_bytes(data)
        print(name,len(data),sha(data))


if __name__=="__main__":
    *paths,output=[Path(s).resolve() for s in sys.argv[1:]]
    prepare(*paths,output)
