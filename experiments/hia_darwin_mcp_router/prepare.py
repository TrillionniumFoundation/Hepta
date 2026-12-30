# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Make a private source-only tool kit from the self-building six-target compiler and three HIA files."""
from hashlib import sha256
from pathlib import Path
import json
import re
from struct import pack
import sys

HERE = Path(__file__).resolve().parent
FRAME = "4974d998d1f61ab4cd57ecfc35218bb5060644407a7dfde8861c38186520d401"
IMAGE = "0ab37e00ed82e626a7eab02f5d28e33b6bc969586f4dd3fa0eb90d50591f92f8"
SIGNED = "f4f1009b4b2d4ac52a25144e3806ece5635647a2ea74bb8eb5d8d9b41ed7a9fe"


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
    bridge = json.loads(read(HERE/"entry.json","5ed106507985ef93845d7e9624140946bdd0c88d60ede916e2a9b3dc29a0ff2c"))
    split = re.compile(rb"(?<=\n)(?=hia-asm\.v1 )").split
    components = split(front)
    raw = writer.program(components[8],bridge)
    before,after = (str(int.from_bytes(a,"little")).encode() for a in (b"HIASIX06",b"HIAJSL08"))
    raw = writer.change(raw,before,after)
    head,tail = raw.split(b"\nfn f2(",1)
    # Change frame arity in f0 and f1 only. Module 19 remains a call destination.
    output = writer.change(head,b'{"value":19}',b'{"value":22}',3)+b"\nfn f2("+tail
    mobile = read(source/"mobile.inc","a484941d2c099c50a2859aa8654babefdb288e623c0bdb3bcd891dd7a4647b7b")
    check = read(source/"check.inc","2a301ba35abacf3e4c1405357e55a882c53197ef16cbf6e2af6d1b8b82f37ae3")
    router = read(HERE/"router.hepta.inc","b2e568450e690eab6149e2788287c2a445402a67988dd1a2656d0cfe912a5e43")
    parts = split(cross)+[components[7],output,mobile,check,router]
    frame = b"HIAJSL08"+b"".join(pack("<Q",len(p))+p for p in parts)
    if len(parts) != 22 or sha256(frame).hexdigest() != FRAME:
        raise ValueError("22 HIA inputs")
    prior = read(six/"build.py","b5d1e2b0e779ec4aef6777923d5c89e92ffbb42bd9a116f7ac4e3ce14bef253a")
    import build
    code = prior.decode()
    for a,b,n in (("19 HIA sources","22 HIA sources",1),("16384+133*4","16384+240*4",1),
                  ("HIASIX06","HIAJSL08",2),("len(out) == 19","len(out) == 22",1),
                  ("len(raw)-160","len(raw)-184",1),("hia-self-cross","hia-wire",1),
                  ("six.stream","wire.stream",1),(build.FRAME,FRAME,1),
                  (build.IMAGE,IMAGE,1),(build.SIGNED,SIGNED,1)):
        code = writer.change(code,a,b,n)
    out.mkdir(mode=0o700)
    (out/"wire.stream").write_bytes(b"".join(parts))
    (out/"build.py").write_text(code)
    (out/"bootstrap.py").write_bytes(read(source/"bootstrap.py",build.BOOTSTRAP))
    (out/"seed.py").write_bytes(read(source/"seed.py",
        "1803f8c4f58de534baa7380369a55f3c7ed494dd5f0e8a560e8c85d9dd100ebf"))


if __name__ == "__main__":
    prepare(*(Path(s).resolve() for s in sys.argv[1:]))
