# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Assemble a source stream. Rebase local names and turn one tail call into a loop."""
import json
import re
from wrapper import Wrapper

TARGETS = "e002d4b9803731a735f962b4e4e77e247708eddf9c9c24bb056de64c0319c85e"


def compose(root,c,*,recursive=False):
    table = list(map(json.loads,c.pin(root/"experiments/hia_arm64_runtime_targets/hepta.jsonl",TARGETS).splitlines()))
    offset = 1
    blocks,entry = [],[]
    for idx in (450,451,313):
        row = table[idx]
        source = c.pin(root/row["path"],row["source"])
        header,code = source.split(b"\n",1)
        c.need(header.startswith(b"hia-asm.v1 hepta.hia.program.v8 "),"schema")
        names = re.findall(rb"(?m)^fn (\w+)\(",code)
        remap = {key:b"f"+str(i+offset).encode() for i,key in enumerate(names)}
        c.need(len(remap) == len(names) and names[0] == b"f0","function table")
        entry.append(remap[b"f0"].decode())
        blocks.append(re.sub(rb'(?m)(^fn |"function":")(\w+)',lambda m:m[1]+remap[m[2]],code))
        offset += len(names)
    header = b"hia-asm.v1 hepta.hia.program.v9 selfhost_elf\n"
    body = Wrapper(entry).make()
    merged = header+body+b"".join(blocks)
    return merged if recursive else tail(c,merged)


def tail(c,stream):
    start = stream.index(b"\nfn f106(")
    end = stream.index(b"\nend\n",start)
    old = stream[start:end]
    pos = old.index(b"\n  v4:u64")
    close = old.index(b"\nblock b1(")
    params = b"\n  jump b17(v0,v1,v2,v3)\nblock b17(v149:mutbuf,v150:mutbuf,v151:u64,v152:u64)"
    head = re.sub(rb"\bv([0-3])\b",lambda m:b"v"+str(149+int(m[1])).encode(),old[pos:close])
    call = b'  v148:u64 = call(v79,v80,v145,v147) {"function":"f106"}\n  ret(v148)'
    c.need(old.count(call) == 1,"tail call")
    loop = old[:pos]+params+head+old[close:].replace(call,b"  jump b17(v79,v80,v145,v147)")
    return stream[:start]+loop+stream[end:]
