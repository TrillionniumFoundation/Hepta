# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Limit the extra Mac transfer to the 38 new programs and small controls."""
import json
from pathlib import Path
from struct import pack
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from fixed import PROBES,DELTA,digest,check,pinned,cases


def prepare(root,region,out):
    pinned(region/"exercises.py","a28ae4a3cd7f7b7f3dbf8019da7dcdbfa02edaf7cbca33affc8567317535a1b2")
    sys.path.insert(0,str(region))
    from exercises import examples
    out.mkdir(mode=0o700)
    delta=bytearray()
    for row in cases(region):
        if row["old"]!=row["new"]:
            raw=pinned(root/row["path"],row["source"])
            delta.extend(pack("<I",len(raw))+raw)
    check(digest(delta)==DELTA,"new examples")
    (out/"delta.bin").write_bytes(delta)
    rows=[json.loads(r) for r in pinned(region/"probes.jsonl",PROBES).splitlines()]
    probes=bytearray()
    for i,(tag,raw,expected) in enumerate(examples()):
        row=rows[i]
        check(row["case"]==i and row["category"]==tag and row["source"]==digest(raw),i)
        check((expected is None)==(row["status"]==86) and row["stdout"]==digest(expected or b""),i)
        probes.extend(pack("<I",len(raw))+raw)
    check(i+1==len(rows)==97,"probe count")
    (out/"probes.bin").write_bytes(probes)
    print(digest(delta),digest(probes))


if __name__=="__main__":
    prepare(*(Path(arg).resolve() for arg in sys.argv[1:]))
