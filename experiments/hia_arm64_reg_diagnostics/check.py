# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Differential checks against the unmodified HIA assembler and independent re-reader."""
from hashlib import sha256
from pathlib import Path
from collections import Counter
import json
from random import Random
from struct import pack
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from errors import malformed,parse

IMAGE = "d9910c9651e9fa8dd3950f1a81790197b3e5cebf15e3b3aeaa622209482bbc43"


APPLE = "754d7e6355d99f4dd856945fcf291b3a27b32502c1f58709de45f5f1637aff04"
SHIFT = "842070ee94a88929a8618d8fdec16b25b8996fcd686ac46dfdd1baaadbdf0602"


def need(ok,label):
    if not ok:
        raise ValueError(label)


def examples():
    lines = ["lit w0 0","lit w0 4294967295","lit w0 305419896",
             "add.i w1 w0 4095","sub.i w1 w0 4095","lsl w0 w1 0","lsl w0 w1 31",
             "add.lsl w0 w1 w0 31","sub.lsl w0 w1 w0 31","madd w0 w0 w1 w0"]
    for op in "mov not neg".split():
        lines.append(f"{op} w0 w1")
    for op in "add sub mul and orr eor bic orn eon lslv lsrv asrv rorv".split():
        lines.append(f"{op} w0 w1 w0")
    for op in "eq ne hs lo hi ls".split():
        lines.append(f"cmp w0 w1\nsel.{op} w0 w0 w1")
    lines.extend(["tst.1 w0\nsel.eq w0 w1 w0","tst.1 w0\nsel.ne w0 w1 w0",
                  "\n".join(["lit w9 305419896"]*128)])
    for i,op in enumerate(lines):
        yield f"HIAREG02 2 u{i}\n{op}\nret\n".encode()
    for arity in range(1,7):
        yield ("HIAREG02 "+str(arity)+" "+"a"*63+"\nret\n").encode()


def main(tool,kit,rt):
    mac = sys.platform=="darwin"
    need(sha256(tool.read_bytes()).hexdigest()==(APPLE if mac else IMAGE),"diagnostic")
    need(sha256((kit/"leaf.py").read_bytes()).hexdigest()=="5fd7faad554355d19873288c98b9fa0f0f2d26c210eadb51c2e8c41df5a7db2f","reader")
    sys.path.insert(0,str(kit))
    import leaf
    assembler = kit/("hia-shift" if mac else "hia-leaf")
    need(sha256(assembler.read_bytes()).hexdigest()==(SHIFT if mac else leaf.IMAGE),"assembler")
    if mac:
        for path in (tool,assembler):
            subprocess.run(["/usr/bin/codesign","--verify","--strict",path],check=True)
    log = sha256()
    stats = Counter()
    failures = Counter()
    def run(exe,wire):
        p = subprocess.run([exe] if mac else ["/usr/bin/qemu-aarch64",exe],input=wire,capture_output=True,timeout=20)
        need(p.returncode in (0,75) and not p.stderr,(p.returncode,p.stderr))
        log.update(pack("<III",len(wire),len(p.stdout),p.returncode)+wire+p.stdout)
        return p.returncode,p.stdout
    def test(plan,idx,tag,expected=None):
        status,raw = run(tool,plan)
        need(status==0,"diagnostic process")
        code,at,steps,defined,flags,detail,body = parse(raw)
        need(at<=len(plan),(at,plan))
        if expected is not None:
            need((code,at)==expected,(plan[:70],(code,at),expected))
        status,obj = run(assembler,leaf.TARGETS[idx].encode()+b"\n"+plan)
        need(bool(status)==bool(code),(tag,plan[:70],status,code))
        stats[tag] += 1
        if code:
            need(not obj and not body and tag!="valid","reject")
            failures[code] += 1
            return
        name,arity,_,text,ops = leaf.inspect(obj,idx,plan.decode("ascii"))
        need(at==len(plan) and steps==len(ops) and text==body,(name,steps))
        mask = (1<<arity)-1
        state = 0
        for op,dst,_,_ in ops:
            if dst is not None:
                mask |= 1<<dst
            if op=="cmp":
                state = 2
            if op=="tst.1":
                state = 1
        need((mask,state)==(defined,flags),name)
        stats["accepted"] += 1
    plans = list(examples())
    for pkg,stamp in (("hia_arm64_leaf_mcp","5e6df42af3a20796ae48146bb40af050ac292db0280d50a6ad0c3c7d581cc0d5"),
                      ("hia_arm64_shift_mcp","d0ebb3a8eb6158bd69f49e645b58f584bc467618d57009891f837823048feb71")):
        data = (rt/"experiments"/pkg/"mac_plans.json").read_bytes()
        need(sha256(data).hexdigest()==stamp,"plans")
        plans.extend(v.encode("ascii") for v in json.loads(data).values())
    for plan in plans:
        for i in range(5):
            test(plan,i,"valid")
    for i,(bad,code,pos) in enumerate(malformed()):
        test(bad,i%5,"fixed",(code,pos))
    rng = Random(6101722)
    for i in range(256):
        x = bytearray(rng.choice(plans))
        pos = rng.randrange(len(x))
        x[pos] = rng.choice(b" 09waX_\n\r\t\x00\xff")
        test(bytes(x),i%5,"edited")
    need(set(failures)==set(range(1,22)),"coverage")
    return dict(counts=stats,failures=dict(failures),images=[IMAGE,APPLE],transcript=log.hexdigest())


if __name__=="__main__":
    print(json.dumps(main(*(Path(p).resolve(strict=True) for p in sys.argv[1:])),sort_keys=True,indent=2))
