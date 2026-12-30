# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Run two pinned Runtime functions on deterministic test data in fresh processes."""
from collections import Counter
from hashlib import sha256
import argparse
import ctypes as c
import json
from pathlib import Path
import random
import resource
import struct
import subprocess
import sys
import tempfile

R1 = "experiments/weight/hia_bounded_selector_20261222_a467/"
R2 = "experiments/weight/readout_preflight_20261221_a467/"
NEW = "4cc7618f19d810c6c7693d06bf2044a23f905d463a0c622206fc073f0f5883d2"
TESTS = [
    ("wsp_bounded_select_v1",R1+"selector.hepta",
     "882069c3a69df8ae427b079ede1f6eb6613eb64289adb2e890c01a8d18b2813d",
     "35848b697414833f8fb107b796d75aae793edf15d4074ca638541328ed5a015d"),
    ("wsp_readout_preflight_v1",R2+"readout_preflight.hepta",
     "b49455a4af1a8d54e43813b75cbd18a0a166c665ca183bd9502b7f001ebfbd2c",
     "828d6d239c18f3587da7aded1e2109262687cb63a1e4de264e403e71abbe314c"),
]


def require(ok, name):
    if not ok:
        raise ValueError(name)


def pin(p, identity):
    raw = p.read_bytes()
    require(sha256(raw).hexdigest() == identity, p)
    return raw


def groups(ref):
    rng = random.Random(467)
    for i in range(258):
        size = [1, 512][i] if i < 2 else rng.randint(1,20)
        width = [1, 128][i] if i < 2 else rng.randint(1,10)
        mask = rng.randrange(1,256)
        representation = [rng.getrandbits(64) for _ in range(width)]
        rows = []
        for j in range(size):
            best = 1 << rng.choice([k for k in range(8) if (mask>>k)&1])
            terms = [rng.randrange(1<<48) if ((mask^best)>>k)&1 else 0 for k in range(8)]
            rows.append(dict(state_id=j, legal_mask=mask, optimal_mask=best, support_flags=j%16,
                             representation_words=representation, regret_lower_terms=terms))
        raw = ref.pack_group(rows)
        yield raw,160
        if i == 1:
            yield raw,159
            yield raw[:-1],160
            for offset,val in [(0,0),(16,513),(64,0),(64+96+8*width+32,representation[0]^1),
                               (64+32+8*width,1<<48)]:
                tmp = bytearray(raw)
                struct.pack_into("<Q",tmp,offset,val)
                yield bytes(tmp),160


def vectors(k,ref):
    if k == 0:
        for row in ref.fixtures():
            yield row["raw"],row["extent"],row["expected_status"],row["expected"]
    else:
        for raw,extent in groups(ref):
            yield raw,extent,*ref.reference(raw,extent)


def exercise(so,k,refs):
    resource.setrlimit(resource.RLIMIT_CORE,(0,0))
    resource.setrlimit(resource.RLIMIT_CPU,(30,30))
    sys.path[:0] = [str(refs/R1),str(refs/R2)]
    if k == 0:
        import selector_reference as ref
    else:
        import preflight as ref
    name = TESTS[k][0]
    f = getattr(c.CDLL(str(so)),name)
    f.argtypes = [c.c_void_p,c.c_uint64,c.c_void_p,c.c_uint64]
    f.restype = c.c_uint64
    h = sha256()
    counts = Counter()
    m = [0,0]
    for i,(raw,n,expected,data) in enumerate(vectors(k,ref)):
        require(len(data)==n and max(n,len(raw)) <= 1<<20,(i,n,len(data)))
        prefix,suffix = bytes([83])*25,bytes([66])*37
        inp = c.create_string_buffer(prefix+raw+suffix)
        out = c.create_string_buffer(prefix+b"\xa5"*n+suffix)
        status = f(c.byref(inp,len(prefix)),len(raw),c.byref(out,len(prefix)),n)
        require(status == expected,(name,i,status,expected))
        require(out.raw == prefix+data+suffix+b"\0",(name,i,"output"))
        require(inp.raw == prefix+raw+suffix+b"\0",(name,i,"input"))
        h.update(struct.pack("<3Q",len(raw),n,status)+raw+data)
        counts[status]+=1
        m = [max(m[0],len(raw)),max(m[1],n)]
    require(counts[0]>0 and len(counts)>=4,name)
    return dict(symbol=name, calls=sum(counts.values()), statuses=counts, largest=m,
                digest=h.hexdigest(), object=TESTS[k][3])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ("tool","sources","refs"):
        parser.add_argument(field,type=lambda s:Path(s).resolve(strict=True))
    parser.add_argument("--worker",type=int,choices=(0,1))
    a = parser.parse_args()
    if a.worker is None:
        reports = []
        for k in range(2):
            cmd = [sys.executable,"-IB",Path(__file__).resolve(),a.tool,a.sources,a.refs,
                   "--worker",str(k)]
            reports.append(json.loads(subprocess.check_output(cmd,timeout=75)))
        print(json.dumps(dict(assembler=NEW,limit=1<<20,reports=reports),indent=2,sort_keys=True))
        return
    pin(a.tool,NEW)
    pin(a.refs/R1/"selector_reference.py","76b3e285beba6e2c520f74d52c63de9a7bc983cb35bf0b2dc63cb270236d450d")
    pin(a.refs/R1/"selector_codegen.py","61306876d3827a3297e5dd06a3c8cdd92089c20a1a87427abcdf547571b0d680")
    pin(a.refs/R2/"preflight.py","f40361a1b38cc72e7149d072c70de1506ce4002191203b08b7a18d6f8c3a93ac")
    name,path,identity,out = TESTS[a.worker]
    header = b"HBE1"+struct.pack("<I",1<<20)+b"exports("+name.encode()+b")\n"
    data = header + pin(a.sources/path,identity)
    with tempfile.TemporaryDirectory() as tmp:
        obj = Path(tmp)/"kernel.o"
        so = Path(tmp)/"kernel.so"
        obj.write_bytes(subprocess.check_output([a.tool],input=data,timeout=15))
        pin(obj,out)
        subprocess.run(["ld","-shared","--no-undefined","-z","noexecstack","-o",so,obj],
                       check=True,timeout=15)
        print(json.dumps(exercise(so,a.worker,a.refs)))


if __name__ == "__main__":
    main()
