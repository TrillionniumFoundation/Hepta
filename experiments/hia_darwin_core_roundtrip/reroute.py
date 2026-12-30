# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Compose the original HIA ABI driver and the trusted HIA Core renderer."""
from hashlib import sha256
import re

DRIVER = "ebbe9b1493311e5628d0f08ac367b8f775c3565e8aff13ae6dbada1d213ec9b0"
RENDERER = "53ad69161318e508b2333947b459e1d7b3ce7675a2593e42c0f506a778fbb89e"
ENTRY = b"""hia-asm.v1 hepta.hia.program.v9 selfhost_exec
fn f0(v0:readbuf,v1:mutbuf,v2:mutbuf) -> (u32) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf)
  v3:usize = buffer.len(v1)
  v4:u64 = int.cast(v3) {"mode":"wrap"}
  v5:u64 = const() {"value":33554432}
  v6:bool = compare.eq(v4,v5)
  branch v6 b1(v0,v1,v2) b2(v0,v1,v2)
block b1(v7:readbuf,v8:mutbuf,v9:mutbuf)
  v10:u32 = call(v7,v8,v9) {"function":"f14"}
  ret(v10)
block b2(v11:readbuf,v12:mutbuf,v13:mutbuf)
  v14:u32 = call(v11,v12,v13) {"function":"f1"}
  ret(v14)
end
"""


def join(original, renderer):
    def body(raw, offset, expected, pin):
        if sha256(raw).hexdigest() != pin:
            raise ValueError("input identity")
        definitions = re.findall(rb"^fn f(\d+)\(", raw, re.M)
        if list(map(int,definitions)) != list(range(expected)):
            raise ValueError("function numbering")
        return re.sub(rb"\bf(\d+)\b",lambda m:b"f"+str(offset+int(m[1])).encode(),raw.split(b"\n",1)[1])

    return ENTRY+body(original,1,13,DRIVER)+body(renderer,14,40,RENDERER)
