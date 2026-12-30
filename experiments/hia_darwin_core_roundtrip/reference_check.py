# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Reassemble only the host stub with Clang for an independent layout differential."""
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from cold import need,read,seed_build,STREAM,IMAGE,digest


def compare(src,old,previous):
    sys.path[:0] = [str(old),str(previous)]
    import layout
    import reference
    mach = layout.layout(old,0x3c0000,172 << 20)
    reference.STUBS = mach.STUBS
    reference.HERE = HERE
    bridge = reference.reference()
    need(bridge == json.loads((HERE/"entry.json").read_bytes()),"entry words")
    raw = read(src/"round.stream",STREAM)
    image,parts = seed_build(src,raw)
    isolated = reference.assembly(list(map(len,parts)))
    size = 4*len(bridge)
    need(image[16384:16384+size] == isolated[:size],"direct BL targets")
    need(image == mach.image(bridge,parts),"Mach-O layout")
    return dict(front_words=len(bridge),text_bytes=sum(map(len,parts)),unsigned=digest(image),
                source=STREAM,parts=list(map(len,parts)),padded=sum((len(p)+8192+65535)&-65536 for p in parts))


if __name__ == "__main__":
    print(json.dumps(compare(*(Path(s).resolve(strict=True) for s in sys.argv[1:])),indent=2,sort_keys=True))
