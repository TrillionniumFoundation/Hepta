# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Pure Unicode conversion, serialization and parser handoff records."""
import json
from support import q,need

FRONT = (28,29,190,211,216,219,426,427,429,432,445,449,450,454,459,464,469,471,478,484,524)


def text(t):
    sample = '{"name":"湖"}'
    wide = sample.encode("utf-32-le")
    for i in (686,717,735):
        for key,raw,kind in (("utf8",sample.encode(),1),("utf32",wide,4)):
            n,o,_ = t.call("r"+str(i),key,raw)
            want = b"HPYDER01"+q(0,kind,len(sample),0,0,0,len(wide))+wide
            need(n == len(want) and o[:n] == want,"Unicode content")
    data = '{"a":1}'
    wide = data.encode("utf-32-le")
    for i in (687,714,718,722,750):
        for kind in (1,2,3):
            raw = b"HPYJSQ01"+q(kind,len(data),0,64,64,0,len(wide))+wide
            n,o,_ = t.call("r"+str(i),"value-"+str(kind),raw,negative=kind==2)
            if kind == 1:
                expected = q(0,7,1,0,len(data),1,len(wide))+wide
            elif kind == 2:
                label = b"KeyError: ''"
                expected = q(3,13,0,0,0,2,len(label))+label
            else:
                normalized = json.dumps(json.loads(data)).encode()
                expected = q(1,7,1,0,len(normalized),2,len(normalized))+normalized
            need(n == 8+len(expected) and o[:n] == b"HPYJSR01"+expected,"scalar object")
    for i in (276,628,676,738,762):
        for code,label in ((1,b"ValueError"),(3,b"OSError")):
            raw = b"HBRDS001"+q(3,0,code,0,4,0,4)+b"demo"
            n,o,_ = t.call("r"+str(i),"label-"+str(code),raw)
            need(o[:n] == label+b": demo","error formatting")
    n,o,_ = t.call("h392","result",b'{"id":3,"result":{"ok":true}}',1<<20,3<<20)
    need(o[:n] == b'{"jsonrpc":"2.0","id":3,"result":{"ok":true}}\n',"envelope")


def decoding(t):
    # A JSON object with no method or action. The parser descriptor is not dispatched.
    raw = b'{"id":7,"samples":[1,2,3]}'
    request = b"HRJPRQ02"+q(0,len(raw),0)+raw
    for i in FRONT:
        idx = "r"+str(i)
        n,o,w = t.call(idx,"parse",raw,kind="parser")
        need(n == 0xfffffff0 and not any(o) and w[:48] == b"HRMCFS02"+q(1,1,len(raw),65536,65536)
             and w[256:272] == b"HRMCFA02"+q(1) and w[288:320] == q(4288,len(request),4096,192)
             and w[4288:4288+len(request)] == request,"first parser handoff")
        n,a,z = t.call(idx,"changed-length",raw+b"\n",initial=w,negative=True)
        need(n == 0xffffffff and z == w,"extent mismatch on resume")
