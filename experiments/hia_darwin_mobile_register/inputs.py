# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Prepare source text, test arguments and independent integer results only."""
from hashlib import sha256
from pathlib import Path
from struct import pack
import json
import lzma
import sys

import z3


def prepare(root,output):
    e=root/"experiments"
    sys.path[:0]=[str(e/"hia_register_arm64"),str(e/"hia_register_x64")]
    from verify import cases,invalid
    import check
    from oracle import examples,interpret
    words=[z3.BitVec("a%d"%i,64) for i in range(6)]
    valid=[]
    vectors=list(examples())
    args=b"".join(pack("<6I",*(x&0xffffffff for x in row)) for row in vectors)
    expected=bytearray()
    for ops,n,name,_,_ in cases(check,words):
        valid.append("\n".join([f"HIAREG01 {n} {name}",*ops,"ret",""]))
        for row in vectors:
            expected+=pack("<Q",interpret(ops,row[:n]))
    data=json.dumps(dict(plans=valid,bad=list(invalid(check)),inputs=args.hex(),
                         results=expected.hex()),sort_keys=True,separators=(",",":")).encode()
    print(sha256(data).hexdigest())
    with output.open("xb") as f:
        f.write(lzma.compress(data))


if __name__=="__main__":
    prepare(*(Path(s).resolve() for s in sys.argv[1:]))
