# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Fixed in-memory transformations. Returned values stay ordinary byte strings."""
import base64
from struct import pack

TEXT = {262,268,329,345,347,394,395,599,600,613,614,647,654,775,777,778}
CODECS = {273,275,322,421,465,590,733,756,779}
BAD = (1<<32)-1


def q(*values):
    return pack("<"+"Q"*len(values),*values)


def link(i,name):
    if i in (329,775) and name == "from-extract":
        return 345,"to-editor"
    if i == 347:
        return 345,name
    if i == 600:
        return 599,name
    return None


def text(t,api):
    groups = {i:[] for i in TEXT}
    for name in ("edit","lines","diagnostic","matches","extract","diffs","render"):
        for item in api[name]():
            groups[item.index].append(item)
    outputs = {}
    for i in sorted(groups,key=lambda j:(j != 345,j)):
        items = groups[i]
        t.c.need(any(x.denied for x in items) and sum(not x.denied for x in items) >= 2,"fixture roles")
        for x in items:
            key = None if x.denied else link(i,x.label)
            packet = x.data
            if key:
                value = outputs[key]
                packet = packet[:-len(value)]+value
                t.c.need(value and packet == x.data,"actual text transfer")
            n,o,_ = t.call(i,x.label,packet,4096,65536,negative=x.denied)
            prefix = x.expected if type(x.expected) is bytes else b""
            status = (x.returned or len(prefix)) if prefix else BAD
            t.c.need(n == status and o == prefix.ljust(4096,b"\0"),(i,x.label,n,"text"))
            outputs[i,x.label] = o[:len(prefix)]
            info = t.records[i]["runs"][-1]
            info.update(upstream=key,result=t.c.digest(prefix),expected_bytes=len(prefix))


def numeric(t,api):
    def call(i,name,packet,expected,*,denied=False,raw_status=None,upstream=None):
        n,o,_ = t.call(i,name,packet,8192,32768,negative=denied)
        status = len(expected) if raw_status is None else raw_status
        t.c.need(n == status and o[:len(expected)] == expected,(i,name,n,status,"codec"))
        t.records[i]["runs"][-1].update(upstream=upstream,expected_bytes=len(expected),result=t.c.digest(expected))
        return o[:len(expected)]

    for bits,expected in ((0,b"0.0"),(0x3fc00000,b"1.5"),(0xbfc00000,b"-1.5"),(0x7fc00000,b"null")):
        call(273,"binary32-"+hex(bits),b"HJF32001"+q(bits),expected)
    source = {}
    for n in (1,2,3,4,5,63,64,127,256):
        raw = bytes(range(n))
        b64 = base64.b64encode(raw)
        source[n] = call(275,"encode-"+str(n),b"HRCODEC1"+q(7,0)+raw,b64)
        call(275,"decode-"+str(n),b"HRCODEC1"+q(8,0)+source[n],raw,upstream=(275,"encode-"+str(n)))
    call(275,"mode",b"HRCODEC1"+q(11,0)+b"abc",b"",denied=True,raw_status=BAD)
    for i in (421,733,756):
        for n,b64 in source.items():
            decoded = call(i,"from-275-"+str(n),b"HRCODEC1"+q(4,0)+b64,api["codec"](b64),
                           upstream=(275,"encode-"+str(n)))
            t.c.need(decoded[64:] == bytes(range(n)),"binary round trip")
        call(i,"short",b"HRCODEC1"+q(4,0)[:-1],b"",denied=True,raw_status=BAD)
    for i in (590,779):
        for n in (2,3,4,5,6,7,8,14,15,16,31,32,65,65535,65536,8388607,8388608,8388609):
            packet = b"HRTEXT01"+q(1,n,0,0,0,0,0)
            call(i,"size-"+str(n),packet,q((2*n+6)//7))
        call(i,"short",packet[:-1],b"",denied=True,raw_status=BAD)
    for i in (322,465):
        for code,message in api["CODES"].items():
            text = f"{message} (os error {code})".encode()
            packet = b"HMDERQ01"+q(code)
            call(i,"number-"+str(code),packet,b"HMDERR01"+q(code,len(text))+text)
        call(i,"short",packet[:-1],b"",denied=True,raw_status=BAD)
