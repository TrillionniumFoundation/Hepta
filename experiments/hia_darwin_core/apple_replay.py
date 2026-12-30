# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Apple Silicon replay, including actual local calls and three self-rebuilds."""
from collections import Counter
from hashlib import sha256
import json
import lzma
import os
from pathlib import Path
import platform
from struct import pack_into,unpack_from
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import identities as pins
from identities import read,need,digest
from check_entries import HOST,CROSS


def linked(image,role,controller,other):
    def fields(fmt,at):
        return unpack_from("<"+fmt,image,at)
    cpu=fields("4I",0)
    need(cpu==(0xfeedfacf,0x100000c,0,2),"native Mach-O")
    cmds={}
    pos=32
    for _ in range(fields("I",16)[0]):
        tag,n=fields("II",pos)
        if tag==25 and image[pos+8:pos+15]==b"__TEXT\0":
            need(image[pos+72:pos+79]==b"__text\0","text")
            va,size,offset=fields("QQI",pos+104)
        cmds[tag]=pos
        pos+=n
    need(fields("II",cmds[50]+8)==(1,13<<16) and 0x1b in cmds and 0x1d in cmds,
         "deployment, UUID and platform linker signature command")
    table,n,strings,_=fields("4I",cmds[2]+8)
    symbols={}
    for i in range(n):
        key,kind,sec,_,value=fields("IBBHQ",table+16*i)
        if sec==1 and kind==15 and va<=value<va+size:
            label=image[strings+key:].split(b"\0",1)[0].decode("ascii")
            symbols[label]=value-va+offset
    entry=symbols["_hia_entry"]
    modules=HOST if role=="host" else CROSS
    # The object has only these external BL relocations. Everything else,
    # including all internal HIA call offsets, should stay identical.
    extent=unpack_from("<Q",controller,144)[0]
    body=bytearray(controller[320:320+extent])
    start=extent-136*len(modules)
    for i,(name,*_) in enumerate(modules):
        pos=start+136*i+100
        distance=symbols["_hia_"+name]-entry-pos
        need(distance%4==0 and -(1<<27)<=distance<(1<<27),"BL distance")
        pack_into("<I",body,pos,0x94000000|((distance>>2)&0x3ffffff))
    need(image[entry:entry+extent]==body,"linked controller and BL offsets")
    core=symbols["_hia_compiler" if role=="host" else "_hia_route"]
    used=unpack_from("<Q",other,144)[0]
    need(image[core:core+used]==other[320:320+used],"linked HIA components")
    first=symbols["_main"]
    end=min(address for address in symbols.values() if address>first)
    calls=[]
    for pc in range(first,end,4):
        word,=fields("I",pc)
        if word>>26==0b100101:
            calls.append(pc+4*(((word&0x3ffffff)^0x2000000)-0x2000000))
    need([dest for dest in calls if dest in symbols.values() and dest>=entry]==[entry],
         "one direct call from main")
    return dict(main_calls=1,component_calls=len(modules),linked_bytes=extent+used,
                controller_bytes=extent,sha256=digest(image))


def replay_modules(invoke,hia,manifest,corpus):
    rows=[json.loads(r) for r in read(manifest,pins.MANIFEST).splitlines()]
    dec=lzma.LZMADecompressor(memlimit=128<<20)
    buf=dec.decompress(corpus.read_bytes(),max_length=80<<20)
    need(dec.eof and not dec.unused_data and digest(buf)==pins.BULK and len(rows)==604,"fixed cases")
    at=0
    ledger=sha256()
    totals=Counter()
    for row in rows:
        size,=unpack_from("<I",buf,at)
        src=buf[at+4:at+4+size]
        at+=size+4
        need(digest(src)==row["source"],row["path"])
        status={0:0,75:2}[row["new"]]
        data=invoke(hia,src,status)
        if not status:
            need(len(data)==row["image_bytes"] and digest(data)==row["image"] and
                 digest(data[8192:8192+row["text_bytes"]])==row["text"],row["path"])
        totals[row["group"]+("/refused" if status else "/new" if row["old"] else "/unchanged")]+=1
        ledger.update(sha256(src).digest()+bytes([status])+sha256(data).digest())
    need(at==len(buf) and ledger.hexdigest()=="d35c6f2a20a47ec794be7095be27c10b652b627d3be184f108dc0aa45e1c6993",
         "Linux and native host image ledger")
    return dict(counts=totals,ledger=ledger.hexdigest(),executes_applications=False)


def main(darwin,seed,previous,requests,manifest,corpus,out):
    need(platform.system()=="Darwin" and platform.machine()=="arm64","Apple Silicon")
    read(darwin/"mac_replay.py","34d29ddad28e37b68aab31c1a97e3e272cfc5df1da796faf94544c3cafebc87b")
    read(darwin/"sample.c","d1a07c10083e91e883b1c6f5eddfab1cbbd490bf90b913f7d7b4a4a18764f1ad")
    read(HERE/"stdio.c",pins.ADAPTER)
    sys.path.insert(0,str(darwin))
    import mac_replay as mac
    out.mkdir(mode=0o700)
    os.environ.update(PATH="/usr/bin:/bin:/usr/sbin:/sbin",LC_ALL="C",TMPDIR=str(out),
                      CLANG_MODULE_CACHE_PATH=str(out/"cache"))
    mac.call(mac.FLAGS+["-c",HERE/"stdio.c","-o",out/"stdio.o"])
    files={name:read((seed if name.endswith(".self") else previous)/name,key)
           for name,key in pins.PACKETS.items()}
    source={role:read(HERE/(role+".hepta.inc"),pins.SOURCE[role]) for role in pins.TAGS}
    objects={name:read(seed/name,key) for name,key in pins.OBJECT.items()}
    generations=[]
    for step in range(1,4):
        work=out/str(step)
        work.mkdir(mode=0o700)
        for name,blob in objects.items():
            need(digest(blob)==pins.OBJECT[name],name)
            (work/name).write_bytes(blob)
        hashes={}
        for role,name,module in (("host","hia","modules.o"),("cross","hia-cross","targets.o")):
            controller=role+".o"
            exe=work/name
            mac.call(mac.FLAGS+[out/"stdio.o",work/controller,work/module,"-o",exe])
            hashes[name]=linked(exe.read_bytes(),role,objects[controller],objects[module])
        hia,cross=work/"hia",work/"hia-cross"
        need(json.loads(mac.invoke(cross,b"targets"))["host"]=="arm64-apple-macos13","host")
        outputs={key:mac.invoke(hia,packet) for key,packet in files.items()}
        need({key:digest(raw) for key,raw in outputs.items()}==pins.PRODUCTION,"original products")
        for role,src in source.items():
            need(digest(mac.invoke(hia,src))==pins.RAW[role],"raw controller")
        rebuilt={role+".o":mac.invoke(hia,pins.TAGS[role]+src) for role,src in source.items()}
        rebuilt.update({"modules.o":outputs["mac.self"],"targets.o":outputs["mac.cross"]})
        need(rebuilt==objects,"all four self-rebuilt objects")
        objects=rebuilt
        generations.append(hashes)
    host=files["mac.self"]
    targets=files["mac.cross"]
    invalid=[b"",b"HIAMAC01",b"HIAMAC02",b"HIAMAC00"+host[8:],
             host[:-1],host+b"x",targets[:-1],targets+b"x",
             host.replace(b"hia-asm.v1",b"hia-asm.v2",1),
             b"hia-asm.v2".join(targets.rsplit(b"hia-asm.v1",1)),host.ljust(8388609,b"\0"),
             b"HIARUN00"+source["host"],b"HIARUN01",b"HIARUN02",b"HIARUN01"+source["cross"],
             b"HIARUN02"+source["host"],b"HIARUN01"+source["host"].replace(b"45056",b"45055",1),
             b"HIARUN02"+source["cross"].replace(b"45071",b"45072",1),
             b"HIARUN01"+source["host"].ljust(1048577,b" ")]
    for raw in invalid:
        mac.invoke(hia,raw,2)
    mac.call([hia,"extra"],b"",64)
    mac.call([cross,"extra"],b"",64)
    report=dict(platform=platform.mac_ver()[0],arch=platform.machine(),
                clang=mac.call(["clang","--version"]).splitlines()[0].decode(),
                sdk=mac.call(["xcrun","--sdk","macosx","--show-sdk-version"]).decode().strip(),
                linked=generations,same_executables=all(item==generations[0] for item in generations),
                products=pins.PRODUCTION,objects=pins.OBJECT,entry_refusals=len(invalid)+2)
    report.update(mac.replay(cross,requests,out))
    report["compiler"]=replay_modules(mac.invoke,hia,manifest,corpus)
    print(json.dumps(report,indent=2,sort_keys=True))


if __name__=="__main__":
    main(*(Path(s).resolve() for s in sys.argv[1:]))
