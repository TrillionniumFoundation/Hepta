# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Bootstrap from the previous Linux AArch64 HIA and the older Darwin seed files."""
import json
import lzma
from pathlib import Path
import sys
from struct import pack,unpack_from

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import identities as pins
from identities import digest,read,need
from check_entries import envelope


def start(root,host,dual,darwin,regions,old,built,out):
    sys.path[:0]=[str(host),str(dual),str(darwin),str(regions)]
    import fixed as k
    from host_model import model
    from prepare import verify_registers,reference
    from author_darwin import HOST
    from check_dual import command
    product=model(root)
    tool=built/"hia"
    read(tool,pins.PRODUCTION["linux.self"])
    out.mkdir(mode=0o700)

    # Only the first generation needs the separate HIA binding command.
    record={}
    for name in ("seed","host","cross"):
        raw=read(HERE/(name+".hepta.inc"),pins.SOURCE[name])
        image,text=product(raw)
        need(command(tool,raw)==image and digest(image)==pins.RAW[name],name)
        if name=="seed":
            binder=out/"bind"
            binder.write_bytes(image)
            binder.chmod(0o500)
            continue
        obj=command(binder,pins.TAGS[name]+image)
        need(obj==envelope(name,text) and digest(obj)==pins.OBJECT[name+".o"],"whole Mach-O")
        target=out/(name+".o")
        target.write_bytes(obj)
        verify_registers(target,["entry"])
        # An unknown tag, changed marker or an incomplete ELF must fail.
        for data in (pins.TAGS[name]+image[:8192],pins.TAGS[name]+image[:8192+len(text)-4],
                     pins.TAGS[name]+image[:8192+len(text)-8]+bytes(8)+image[8192+len(text):],
                     b"HIARUN00"+image):
            command(binder,data,75)
        record[name]=dict(text=len(text),object_bytes=len(obj),binder_rejections=4)

    # The unchanged target object is already produced by Darwin's HIA seed
    # preparation on Linux. Recreate the upgraded three-module object here.
    compiler=read(built/"compiler.hepta",k.SOURCE)
    packet=k.replace(read(old/"mac.self",k.OLD_MAC_SELF),compiler,k.MAC_SELF)
    (out/"mac.self").write_bytes(packet)
    (out/"linux.self").write_bytes(read(built/"self.bundle",k.SELF))
    (out/"targets.o").write_bytes(read(old/"cross.o",pins.OBJECT["targets.o"]))
    bodies=[]
    at=8
    for name in HOST:
        size,=unpack_from("<Q",packet,at)
        raw=packet[at+8:at+8+size]
        at+=8+size
        elf,body=product(raw)
        need(command(tool,raw)==elf,name)
        bodies.append(body)
    need(at==len(packet),"host frame")
    read(old/"darwin",digest(elf))
    metadata=command(old/"darwin",b"HIAMETA1"+pack("<3Q",*map(len,bodies)))
    obj=metadata[:320]+b"".join(bodies)+metadata[320:]
    need(obj==reference(HOST,bodies) and digest(obj)==pins.OBJECT["modules.o"],"modules")
    (out/"modules.o").write_bytes(obj)
    verify_registers(out/"modules.o",HOST)
    print(json.dumps(dict(sources=pins.SOURCE,unbound=pins.RAW,objects=pins.OBJECT,results=record),
                     sort_keys=True,indent=2))


def corpus(root,extra,manifest,out):
    folders={"tree":root,"dual/src":extra/"src","dual/targets":extra/"targets"}
    rows=read(manifest,pins.MANIFEST).splitlines()
    need(len(rows)==604,"fixed cases")
    buf=bytearray()
    for line in rows:
        row=json.loads(line)
        raw=read(folders[row["group"]]/row["path"],row["source"])
        buf.extend(pack("<I",len(raw))+raw)
    need(digest(buf)==pins.BULK,"corpus")
    with out.open("xb") as f:
        f.write(lzma.compress(buf,preset=7))
    print(digest(buf))


if __name__=="__main__":
    action={"start":start,"corpus":corpus}[sys.argv[1]]
    action(*(Path(s).resolve() for s in sys.argv[2:]))
