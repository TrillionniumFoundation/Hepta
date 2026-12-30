# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Run just the fixed NDK test linked against bionic, using Linux qemu-user."""
from pathlib import Path
from struct import unpack_from
import json
import lzma
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from sdk import digest,need,PACKET,ANSWER
from mobile_check import leaf

IMAGE="c6087d3967102a598b88c3a5608325a30b765bc8aab8a3a47eed7093e04a3389"


def expected(raw):
    need(digest(raw)==PACKET,"packet")
    at=8+64*24
    bodies={}
    for i in range(340):
        n,size=unpack_from("<BH",raw,at)
        at+=3
        body=raw[at:at+size]
        leaf(body,n)
        bodies["hiaMobile%03d"%i]=body
        at+=size
        for _ in range(3):
            at+=2+unpack_from("<H",raw,at)[0]
    need(digest(raw[at:])==ANSWER,"expected calls")
    return bodies,raw[at:]


def inspect(data,bodies):
    def read(fmt,off):
        return unpack_from("<"+fmt,data,off)
    need(data[:7]==b"\x7fELF\2\1\1" and read("HHI",16)==(2,183,1),"static AArch64")
    entry,ph,sh=read("QQQ",24)
    ps,pn,ss,sn,names=read("5H",54)
    need(ps==56 and ss==64,"program headers")
    loads=[]
    for i in range(pn):
        kind,flags,off,va,_,length,_,align=read("II6Q",ph+i*ps)
        need(kind not in (2,3),"no interpreter or dynamic segment")
        if kind==1:
            need(align>=16384 and flags&3!=3 and (va-off)%align==0,"segment")
            loads.append((flags,va,off,length))
    rows=[read("IIQQQQIIQQ",sh+i*ss) for i in range(sn)]
    def contents(row):
        return data[row[4]:row[4]+row[5]]
    pool=contents(rows[names])
    labels={pool[r[0]:pool.index(0,r[0])]:i for i,r in enumerate(rows)}
    note=contents(rows[labels[b".note.android.ident"]])
    need(note[12:20]==b"Android\0" and unpack_from("<I",note,20)==(24,) and
         note[24:29]==b"r28b\0" and note[88:97]==b"13356709\0","NDK API 24")
    idx=labels[b".text"]
    code=rows[idx]
    base=code[3]
    raw=contents(code)
    need(any(flags==5 and base>=va and base+len(raw)<=va+length and base-va==code[4]-off
             for flags,va,off,length in loads),"text mapping")
    table=rows[labels[b".symtab"]]
    strings=contents(rows[table[6]])
    functions={}
    required=set(bodies)|{"_start","main","kit_example","__libc_init","fwrite"}
    for i in range(table[5]//24):
        k,typ,_,section,addr,size=read("IBBHQQ",table[4]+i*24)
        name=strings[k:strings.index(0,k)].decode()
        if name in required and section==idx:
            need(typ&15==2 and name not in functions and base<=addr<=addr+size<=base+len(raw),name)
            functions[name]=addr-base,size
    need(set(functions)==required,("missing symbols",sorted(required-set(functions))))
    need(entry==base+functions["_start"][0],"entry")
    for name,body in bodies.items():
        begin,size=functions[name]
        need(raw[begin:begin+size]==body,name)
    def calls(name):
        off,size=functions[name]
        for pc in range(off,off+size,4):
            op,=unpack_from("<I",raw,pc)
            if op>>26==0b100101:
                yield pc+4*(((op&0x3ffffff)^0x2000000)-0x2000000)
    main=set(calls("main"))
    need(all(functions[s][0] in main for s in ("kit_example","fwrite")),"main calls")
    runner=set(calls("kit_example"))
    need(all(functions[s][0] in runner for s in bodies),"C to HIA")
    return len(bodies)


def decode(file,maximum):
    decoder=lzma.LZMADecompressor(memlimit=64<<20)
    data=decoder.decompress(file.read_bytes(),max_length=maximum)
    need(decoder.eof and not decoder.unused_data,"archive")
    return data


def main(packet,archive):
    bodies,answers=expected(decode(packet,2<<20))
    image=decode(archive,1<<20)
    need(digest(image)==IMAGE,"exact NDK image")
    checked=inspect(image,bodies)
    qemu=shutil.which("qemu-aarch64")
    need(qemu and sys.platform=="linux","Linux and qemu-user required")
    with TemporaryDirectory() as tmp:
        work=Path(tmp)
        (work/"empty").mkdir()
        exe=work/"ndk"
        exe.write_bytes(image)
        exe.chmod(0o500)
        run=subprocess.run([qemu,"-L",work/"empty",exe],input=b"",cwd=work,
                           capture_output=True,timeout=25,env=dict(PATH="",HOME=tmp,TMPDIR=tmp,LC_ALL="C"))
        need(run.returncode==0 and run.stdout==answers and not run.stderr,
             ("test output",run.returncode,len(run.stdout),run.stderr[:128]))
    version=subprocess.check_output([qemu,"--version"],timeout=5).decode().splitlines()[0]
    print(json.dumps(dict(qemu=version,image=IMAGE,sha256=ANSWER,calls=len(answers)//8,
                          linked_functions=checked,api=24,ndk="r28b",on_android=False),
                     sort_keys=True,indent=2))


if __name__=="__main__":
    main(*(Path(s).resolve() for s in sys.argv[1:]))
