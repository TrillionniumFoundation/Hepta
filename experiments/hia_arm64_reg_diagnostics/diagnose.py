# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Generate an HIAREG02 diagnostic entry from the same authoring kernel as the five-target assembler."""
from hashlib import sha256
from pathlib import Path
import sys

INTRO = """
def explain(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    if length(o) < 4096:
        return 4294967295
    n = length(s)
    if n < 17 or n > 4096:
        return report(o,1,0,0,0,0,n)
    if load_word(s,0) != HEADER or byte(s,8) != 32:
        return report(o,2,0,0,0,0,0)
    arity = byte(s,9)
    if arity < 49 or arity > 54 or byte(s,10) != 32:
        return report(o,3,9,0,0,0,arity)
    i = 11
    while i < n and byte(s,i) != 10:
        ch = byte(s,i)
        if (ch < 65 or ch > 90) and (ch < 97 or ch > 122):
            if i == 11 or (ch != 95 and (ch < 48 or ch > 57)):
                return report(o,4,i,0,0,0,ch)
        i = i+1
    if i == 11 or i > 74 or i >= n:
        return report(o,5,i,0,0,0,i-11)
    return body(s,o,i+1,arity-48,56)

def report(o:mutbuf,code:u64,at:u64,steps:u64,defined:u64,flags:u64,detail:u64) -> u32:
    store_word(o,0,REPORT)
    store_word(o,8,code)
    store_word(o,16,at)
    store_word(o,24,steps)
    store_word(o,32,defined)
    store_word(o,40,flags)
    store_word(o,48,detail)
    if code == 0:
        return 56+detail
    return 56
"""

# Source coordinates are zero-based byte indices, with length denoting EOF.
FAILURES = [
    (6,"i","0"), (7,"i","128"), (8,"i","ch"), (9,"start","token"),
    (10,"i","k"), (11,"i+2","k"), (12,"i+1","r"), (13,"i","0"),
    (14,"i","digit"), (15,"first","0"), (16,"first","imm"), (17,"i","0"),
    (18,"first","imm"), (19,"first","imm"), (20,"start","opcode >> 12 & 15"),
    (19,"first","imm"), (21,"i","n-i")
]


def make(root):
    e = root/"experiments"
    base = e/"hia_arm64_leaf"
    if sha256((base/"generate.py").read_bytes()).hexdigest()!="94e77787c227a77c612b5b7f226b03519b71a00a9615ce584ef06e882733a2f6":
        raise ValueError("leaf generator")
    sys.path[:0] = [str(base),str(e/"hia_a64_self"),str(root)]
    import generate
    from author import source
    body = generate.MAIN[generate.MAIN.index("def body("):generate.MAIN.index("def coff(")]
    body = body.replace("pc:u64) -> u64","pc:u64) -> u32")
    # Publish register definitions only after all the operands have been accepted.
    update = "        if kind != 7 and kind != 8:\n            defined = defined | (1 << rd)\n"
    if body.count(update)!=1 or body.count("return 0")!=len(FAILURES):
        raise ValueError("body")
    body = body.replace(update,"").replace("    return 0\n\n",update+"    return 0\n\n")
    body = body.replace("        imm = 0\n","        imm = 0\n        first = 0\n")
    for code,pos,detail in FAILURES:
        steps = "steps" if code in (6,7,21) else "steps-1"
        body = body.replace("return 0",f"return report(o,{code},{pos},{steps},defined,flags,{detail})",1)
    body = body.replace("return pc+4","return report(o,0,n,steps,defined,flags,pc+4-56)")
    ops = dict(generate.OPS)
    for name,mask in dict(bic=0x0a200000,orn=0x2a200000,eon=0x4a200000,lslv=0x1ac02000,
                          lsrv=0x1ac02400,asrv=0x1ac02800,rorv=0x1ac02c00).items():
        ops[name] = (3,mask)
    text = INTRO.replace("HEADER",str(int.from_bytes(b"HIAREG02","little")))
    text = text.replace("REPORT",str(int.from_bytes(b"HIADIAG2","little")))
    text += "\n"+body+"\ndef lookup(token:u64) -> u64:\n"
    for key,(kind,mask) in ops.items():
        text += f"    if token == {int.from_bytes(key.encode(),'big')}:\n        return {(kind<<32)|mask}\n"
    text += "    return 0\n\n"
    import importlib.util
    spec = importlib.util.spec_from_file_location("reg01",e/"hia_register_arm64"/"generate.py")
    reg = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(reg)
    text += reg.BODY[reg.BODY.index("def literal("):reg.BODY.index("def binary(")]
    return source(text=text,module="selfhost_exec")


if __name__=="__main__":
    sys.stdout.buffer.write(make(Path(sys.argv[1]).resolve(strict=True)))
