# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Compose extended readers and tests from pinned sources, without editing the originals."""
from hashlib import sha256
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
SOURCE = "d3305ce40826059be99dd0d04f71fa4b39ac72f78483126294c641bee5ca4b49"
IMAGE = "44bcfc9d2f71e64486380cfc5f2c03bea7c0e49381adc240a0488f8dc27c9b49"
PRIOR = "8335876c722482106cc1ae7b41e8350c871e3ad478c0fd684422146d3b60db8d"
OLD = "aba57e2b0f6991e563999158cb726a168882142b699ba2b6f9177a3552db4ed0"
PINS = {
    "check.py":"5128e025e50d8922470f72d3b7ec338378cd5ce35eea6dc1fb25f1dfac9affe2",
    "leaf.py":"af56c2e7033683fa903a114ef26c226e5ed523323fb358f7c6aaaf943fdbf7ca",
    "values.py":"d82502138c9c5e2eee319b4d2c5a699318c75b955390663806a41d44848a0541",
    "calls.py":"1d4a1c53cf907b3b9cfaaac733ccbfe708c6538b1f5cf93046a1dd4e6cffc495",
}
READ = """
        elif fixed in (0x0a200000,0x2a200000,0x4a200000):
            op,reads = ("bic","orn","eon")[word>>29&3],(n,m)
        elif fixed&0xfffff000 == 0x1ac02000:
            op,reads = ("lslv","lsrv","asrv","rorv")[word>>10&3],(n,m)
"""
EVAL = """
        elif op=="bic":
            out = inputs[0]&~inputs[1]
        elif op=="orn":
            out = inputs[0]|~inputs[1]
        elif op=="eon":
            out = inputs[0]^~inputs[1]
        elif op in ("lslv","lsrv","asrv","rorv"):
            x,count = inputs
            k = count&31
            if op=="lslv":
                out = x<<k
            elif op=="lsrv":
                out = z.LShR(x,k) if symbolic else x>>k
            elif op=="asrv":
                out = x>>k if symbolic else (x-(1<<32) if x>=1<<31 else x)>>k
            else:
                out = z.RotateRight(x,k) if symbolic else (x>>k)|(x<<((32-k)&31))
"""
NEW = """
    for i,op in enumerate(("bic","orn","eon","lslv","lsrv","asrv","rorv")):
        yield f"HIAREG02 2 op{i}x\\n{op} w0 w0 w1\\nret\\n"
        for j in range(8):
            lines = [f"HIAREG02 2 mix{i}_{j}","mov w8 w0","mov w9 w1"]
            for k in range(32):
                d = k%8
                reg = 8 if k==0 else (k-1)%8
                lines += [f"lit w9 {((j<<28)+k)&0xffffffff}",f"{op} w{d} w{reg} w9",
                          f"eor w{d} w{d} w1"]
            lines += ["mov w0 w7","ret",""]
            yield "\\n".join(lines)
"""

def pin(path,key):
    raw = path.read_bytes()
    if sha256(raw).hexdigest()!=key:
        raise ValueError(path)
    return raw


def change(text,old,new):
    if text.count(old)!=1:
        raise ValueError(old)
    return text.replace(old,new)


def extended(base):
    data = {k:pin(base/k,v).decode() for k,v in PINS.items()}
    text = change(change(data["leaf.py"],PRIOR,SOURCE),OLD,IMAGE)
    anchor = "        elif word&0xffe00000 in"
    data["leaf.py"] = change(text,anchor,READ.lstrip("\n")+anchor)
    anchor = '        elif op=="lsl":'
    data["values.py"] = change(data["values.py"],anchor,EVAL.lstrip("\n")+anchor)
    anchor = "def invalid():"
    text = change(data["check.py"],anchor,NEW.strip("\n")+"\n\n\n"+anchor)
    text = change(text,anchor,anchor+"\n    for op in ('bic','orn','eon','lslv','lsrv','asrv','rorv'):\n"
                  "        yield f'HIAREG02 2 bad\\n{op} w8 w1 w8\\nret\\n'")
    data["check.py"] = text
    data["calls.py"] = change(data["calls.py"],
            "for i in range(72)]", 'for i in range(72)]+[s for i in range(7) for s in '
            '([f"op{i}x"]+[f"mix{i}_{j}" for j in range(8)])]')
    data["calls.py"] = change(data["calls.py"],
            "abeaecfb4d8861016bb2c8fd91ce38b6ea70a6d1b990c62b8316696e2c67deaa",
            "20f454b66b5f2cad20c6f306685a2ed5563203efa98aac9b70d115c04bc15f04")
    return data


def materialize(base,out):
    texts = extended(base)
    src = pin(HERE/"shift.hepta.inc",SOURCE)
    out.mkdir(mode=0o700)
    for name,s in texts.items():
        with (out/name).open("xb") as f:
            f.write(s.encode())
    with (out/"leaf.hepta.inc").open("xb") as f:
        f.write(src)


if __name__=="__main__":
    materialize(Path(sys.argv[1]).resolve(strict=True),Path(sys.argv[2]))
