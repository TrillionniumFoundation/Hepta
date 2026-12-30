# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Make a private source-only tool kit from the self-building six-target compiler and four HIA files."""
from hashlib import sha256
from pathlib import Path
import json
import re
from struct import pack
import sys

HERE = Path(__file__).resolve().parent
FRAME = "ca4fdb89f69704991703c1931c7e66fc790c0a703d4a9ae4b54838fc6c9c4c10"
IMAGE = "729d4f65950c500223928ec120bc8a99284d9229d020a9eb5108af1a98673769"
SIGNED = "0f3c41a91f39da67f55e7652842a6f409635fe2c45e4f57ba3588bf058f17f28"


def read(file,key):
    data = file.read_bytes()
    if sha256(data).hexdigest() != key:
        raise ValueError(file.name)
    return data


def prepare(source,six,out):
    read(six/"writer.py","7dbc07d91feb1f5541889541c2115875dd9722ad13188fb38b934731603b0605")
    sys.path.insert(0,str(six))
    import writer
    front = read(source/"maker.stream","e6406e83629a6302402968ba1edead77ff4345d7636876112c85bb6ac723e30b")
    cross = read(source/"cross.stream","7f5fb6a21bfcffb618e54492df62b02872f7ec4151c522ec4aa02610b1ae0d75")
    bridge = json.loads(read(HERE/"entry.json","bbb6e5b3e7117b514277878841998d322122aa955e567b4d976e60585e8a5e17"))
    split = re.compile(rb"(?<=\n)(?=hia-asm\.v1 )").split
    components = split(front)
    raw = writer.program(components[8],bridge)
    before,after = (str(int.from_bytes(a,"little")).encode() for a in (b"HIASIX06",b"HIAPIP09"))
    raw = writer.change(raw,before,after)
    head,tail = raw.split(b"\nfn f2(",1)
    # Change frame arity in f0 and f1 only. Module 19 remains a call destination.
    output = writer.change(head,b'{"value":19}',b'{"value":23}',3)+b"\nfn f2("+tail
    mobile = read(source/"mobile.inc","a484941d2c099c50a2859aa8654babefdb288e623c0bdb3bcd891dd7a4647b7b")
    check = read(source/"check.inc","2a301ba35abacf3e4c1405357e55a882c53197ef16cbf6e2af6d1b8b82f37ae3")
    router = read(HERE.parent/"hia_darwin_mcp_router/router.hepta.inc","b2e568450e690eab6149e2788287c2a445402a67988dd1a2656d0cfe912a5e43")
    scanner = read(HERE/"scanner.hepta.inc","397a936aed5e62b4f53081ead377be62179a05d0d16c27ab292cdbd906e45b0b")
    parts = split(cross)+[components[7],output,mobile,check,router,scanner]
    frame = b"HIAPIP09"+b"".join(pack("<Q",len(p))+p for p in parts)
    if len(parts) != 23 or sha256(frame).hexdigest() != FRAME:
        raise ValueError("23 HIA inputs")
    prior = read(six/"build.py","b5d1e2b0e779ec4aef6777923d5c89e92ffbb42bd9a116f7ac4e3ce14bef253a")
    import build
    code = prior.decode()
    for a,b,n in (("19 HIA sources","23 HIA sources",1),("16384+133*4","16384+316*4",1),
                  ("HIASIX06","HIAPIP09",2),("len(out) == 19","len(out) == 23",1),
                  ("len(raw)-160","len(raw)-192",1),("hia-self-cross","hia-session",1),
                  ("six.stream","session.stream",1),(build.FRAME,FRAME,1),
                  (build.IMAGE,IMAGE,1),(build.SIGNED,SIGNED,1)):
        code = writer.change(code,a,b,n)
    out.mkdir(mode=0o700)
    (out/"session.stream").write_bytes(b"".join(parts))
    (out/"build.py").write_text(code)
    (out/"bootstrap.py").write_bytes(read(source/"bootstrap.py",build.BOOTSTRAP))
    (out/"seed.py").write_bytes(read(source/"seed.py",
        "1803f8c4f58de534baa7380369a55f3c7ed494dd5f0e8a560e8c85d9dd100ebf"))


if __name__ == "__main__":
    prepare(*(Path(s).resolve() for s in sys.argv[1:]))
