# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Linux reference for the upgraded Darwin tool object."""
from pathlib import Path
from struct import pack,unpack_from
from tempfile import TemporaryDirectory
import json
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import fixed as k


def reference(root,host,dual,darwin,seed,built):
    sys.path[:0]=[str(host),str(dual),str(darwin)]
    from check_dual import command
    from host_model import model
    from author_darwin import HOST
    from prepare import reference as object_bytes,verify_registers
    product=model(root)
    k.pinned(built/"hia",k.HIA)
    source=k.pinned(built/"compiler.hepta",k.SOURCE)
    bundle=k.replace(k.pinned(seed/"mac.self",k.OLD_MAC_SELF),source,k.MAC_SELF)
    bodies=[]
    at=8
    for name in HOST:
        size,=unpack_from("<Q",bundle,at)
        raw=bundle[at+8:at+8+size]
        at+=8+size
        image,text=product(raw)
        k.check(command(built/"hia",raw)==image,name)
        bodies.append(text)
    k.check(at==len(bundle),"frame length")
    obj=object_bytes(HOST,bodies)
    k.check(k.digest(obj)==k.MAC_OBJ,"Mach-O host body")
    k.check(HOST[-1]=="darwin","Darwin module order")
    k.pinned(seed/"darwin",k.digest(image))
    meta=command(seed/"darwin",b"HIAMETA1"+pack("<3Q",*map(len,bodies)))
    k.check(meta[:320]+b"".join(bodies)+meta[320:]==obj,"HIA metadata")
    with TemporaryDirectory() as directory:
        path=Path(directory)/"host.o"
        path.write_bytes(obj)
        verify_registers(path,HOST)
    print(json.dumps(dict(frame=k.MAC_SELF,object=k.MAC_OBJ,object_bytes=len(obj),
                          body_bytes=list(map(len,bodies))),indent=2,sort_keys=True))


if __name__=="__main__":
    reference(*(Path(s).resolve() for s in sys.argv[1:]))
