# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Compare all 791 original paths to the published Runtime ledger."""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import runpy
import struct
import sys

D = Path(__file__).resolve().parent
H,ROOT,BIN,LEDGER = [Path(x).resolve(strict=True) for x in sys.argv[1:]]
EXP = H/"experiments"
sys.path[:0] = [str(H),str(EXP/"hia_x64_allocator"),str(D)]
sys.path.insert(0,str(EXP/"hia_block36"))
from behavior import TESTS, require, pin
NEW = "157b4221e22b411d0df81b7f4ab3eddfadf8fad10c9379257bdabfd001b5493e"
WIDE = {
    "experiments/weight/hia_live_admission_gate_20261221_0b80/source/admission_gate.hepta":
        "243add10a0b9841c1bb1f75a46139c30d0465fce18b0b0341419b1e8e5ae9453",
    "experiments/weight/hia_live_scalar_a_20261221_0b80/selector.hepta":
        "e75f0c0510c6dca1a29de96b5fccb77b3f7a06c5f55edb750aaa180f553587f5",
}
FLOAT = "experiments/weight/hia_newlp_f64_native_20261221_0b80/source/residual85.hepta"
from hepta.hia_agent_assembly import assemble_program

pin(BIN,NEW)
pin(EXP/"hia_x64_allocator/limits.py",
    "f44e1ad2bca8dc41041061dc075e94f9d4421b20d329438b5b9df031eb6d0c26")
from limits import limited
helper = runpy.run_path(str(EXP/"hia_complete_nominal/batch.py"))
shorten = helper["load_shorten"](EXP/"hia_v2_corpus/replay.py")


def examine(ref):
    path = ref["path"]
    data = pin(ROOT/path,ref["source"])
    key = ref["route"]
    header = b"HBR1" if key=="bounded" else b""
    if key.startswith("exports("):
        header = b"HBE1"+struct.pack("<I",65535)+key.encode()+b"\n"
    group = "same"
    expected = ref.get("output")
    if path in WIDE:
        header,expected,group = b"HBW1",WIDE[path],"wide"
    if path==FLOAT:
        header,expected,group = b"HBF1","22dde01c209fd59a41ec9eca5b2686caba75d10935fcb3dee03ae21177fccedd","research"
    if group in ("wide","research"):
        for head in (b"", b"HBF1" if group=="wide" else b"HBW1"):
            child = limited(BIN,head+data,build=True,mib=128)
            require(child.returncode==2 and not child.stdout and not child.stderr, path)
    if expected is None:
        for name,file,original,out in TESTS:
            if path==file and original==ref["source"]:
                header = b"HBE1"+struct.pack("<I",1<<20)+b"exports("+name.encode()+b")\n"
                expected,group = out,"added"
                break
        else:
            child = limited(BIN,data,build=True,mib=128)
            require(child.returncode==2 and not child.stdout and not child.stderr,path)
            require(key=="fragment" and (ROOT/ref["containing_path"]).read_bytes().startswith(data),path)
            return "fragment",0,None
    texts = [data]
    if group!="research" and data.startswith(b"hia-asm.v1 "):
        short = shorten(data)[0]
        if group=="same":
            require(sha256(short).hexdigest()==ref["short"],path)
        else:
            require(sha256(assemble_program(short).canonical_bytes).hexdigest()==ref["core"],path)
        texts.append(short)
    for body in texts:
        child = limited(BIN,header+body,build=True,mib=128)
        require(child.returncode==0 and not child.stderr and
                sha256(child.stdout).hexdigest()==expected,path)
    return group,len(texts),expected


def main():
    original = json.loads((EXP/"hia_runtime_corpus/result.json").read_text())
    raw = pin(LEDGER,original["ledger"])
    refs = list(map(json.loads,raw.splitlines()))
    require([r["path"] for r in refs] ==
            sorted(str(q.relative_to(ROOT)) for q in ROOT.rglob("*.hepta")),"inventory")
    counts = Counter()
    n = 0
    h = sha256()
    with ProcessPoolExecutor(max_workers=3) as pool:
        for k,(group,runs,output) in enumerate(pool.map(examine,refs),1):
            counts[group]+=1
            n+=runs
            if output:
                h.update(bytes.fromhex(output))
            if k%100==0:
                print(k,file=sys.stderr,flush=True)
    require(counts==Counter(same=784,added=2,wide=2,research=1,fragment=2) and n==1574,"coverage")
    print(json.dumps(dict(counts=counts,successful_assemblies=n,sha256=h.hexdigest(),
                          ledger=original["ledger"]),sort_keys=True,indent=2))


if __name__ == "__main__":
    main()
