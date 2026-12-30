# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Differential test for the actual HIA source module and its chunk, delimiter and EOF protocol."""
from hashlib import sha256
import json
from pathlib import Path
from struct import pack,unpack
import sys

HERE = Path(__file__).resolve().parent
SOURCE = "397a936aed5e62b4f53081ead377be62179a05d0d16c27ab292cdbd906e45b0b"


def require(ok,why):
    if not ok:
        raise ValueError(why)


def expected(data,state):
    pos,carry,phase,ended = state
    if len(data) > 65536 or pos > len(data) or carry > 262145 or phase > 2 or ended:
        return 0xffffffff, state, []
    n = carry or 1
    changes = [] if carry else [(0,phase)]
    available = data[pos:pos+262146-n]
    count = available.find(b"\n")+1
    part = available[:count] if count else available
    changes.extend((n+i,val) for i,val in enumerate(part))
    n += len(part)
    if count or n == 262146:
        return n,(pos+len(part),0,phase,int(n == 262146)),changes
    if not data:
        return (n if n > 1 else 0),(pos,carry,phase,1),changes
    return 0,(0,n,phase,0),changes


def test(kit):
    sys.path.insert(0,str(kit))
    from build import BOOTSTRAP,frame,stages
    require(sha256((kit/"bootstrap.py").read_bytes()).hexdigest() == BOOTSTRAP,"bootstrap")
    import bootstrap
    seed = bootstrap.load(kit)
    source = (HERE/"scanner.hepta.inc").read_bytes()
    require(source == stages(frame(kit))[-1] and sha256(source).hexdigest() == SOURCE,"scanner")
    run = seed.evaluator(seed.parse(source))
    digest = sha256()
    cases = passed = refused = emitted = 0
    chunk = b"*"*65532+b"\nZ10"
    for raw in (b"",b"a",b"\n",b"ab\n",b"a\nb\n",b"wxyz",chunk,b"!"*65537):
        for i in sorted({0,len(raw),len(raw)+1,max(0,len(raw)-1),max(0,len(raw)-3)}):
            if len(raw) == 65536 and i == 0:
                continue
            for carry in (0,1,2,65536,262142,262143,262144,262145,262146):
                for phase,stop in ((0,0),(1,0),(2,0),(3,0),(2,1)):
                    state = (i,carry,phase,stop)
                    w = bytearray(pack("<4Q",*state))
                    o = bytearray(b"!"*262160)
                    model = bytearray(o)
                    ret,after,updates = expected(raw,state)
                    for pos,b in updates:
                        model[pos] = b
                    value = run("f0",[raw,o,w])
                    require(value == ret and unpack("<4Q",w) == after and o == model,
                            (len(raw),state,ret,value))
                    cases += 1
                    refused += ret == 0xffffffff
                    passed += ret == 0
                    emitted += 0 < ret < 0xffffffff
                    digest.update(pack("<6Q",len(raw),*state,value)+w+sha256(o).digest())
    for olen,wlen in ((262145,32),(262146,31),(262146,32)):
        got = run("f0",[b"\n",bytearray(olen),bytearray(wlen)])
        require(got == (2 if olen == 262146 and wlen == 32 else 0xffffffff),"borrow bound")
    return dict(source=SOURCE,tested=cases,no_frame=passed,emitted=emitted,refused=refused,
                borrow_limits=3,transcript=digest.hexdigest())


if __name__ == "__main__":
    print(json.dumps(test(Path(sys.argv[1]).resolve(strict=True)),sort_keys=True,indent=2))
