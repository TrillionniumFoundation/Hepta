# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Explicit language, number and data fixtures only. No request file is accepted."""
from hashlib import sha256
import json
from struct import pack,unpack_from

M = 1<<20
PRESET = bytes(48)+pack("<QQ",8192,64)
SOURCE = b'hia-asm.v1 hepta.hia.program.v9 test\nfn f0() -> (u32) effects() entry(b0)\nblock b0()\n  v0:u32 = const() {"value":1234}\n  ret(v0)\nend\n'


def need(ok,message):
    if not ok:
        raise ValueError(message)


def q(*values):
    return pack("<"+"Q"*len(values),*(v & ((1<<64)-1) for v in values))


def word(raw,offset):
    return unpack_from("<Q",raw,offset)[0]


def compact(doc):
    return json.dumps(doc,sort_keys=True,separators=(",",":")).encode()


def hepta(t):
    from hepta.hia_agent_assembly import assemble_program,render_assembly
    from hepta.hia_agent_data_json_native import materialize_data
    call = t.call
    for raw in [bytes(range(9)),b"!abcdefgh"]:
        n,o,w = call("h73","swap-"+raw.hex(),raw,16,16)
        need(n == 8 and o[:8] == raw[1:][::-1] and w[1:9] == raw[1:],"endian and edge swap")
    for raw in (b"a",bytes(range(23)),bytes(range(256))):
        n,o,w = call("h223",f"fold-{len(raw)}",raw,16,16)
        x = 5381
        for ch in raw:
            x = (x*33 ^ ch) & 0xffffffff
        need(n == x and o[0] == w[0] == x & 255,"u32 accumulator")
    for k in (2**64-1,2**64):
        n,o,_ = call("h155",str(k),b"HIAIDP01"+q(0)+str(k).encode(),24,0,negative=k==2**64)
        need(n == 24 and o == b"HIAIDR01"+q(int(k < 2**64),k),"decimal u64")
    n,o,_ = call("h152","parse",b"1.25",8,4096)
    need(n == 8 and o == pack("<d",1.25),"binary64 parse")
    n,o,_ = call("h153","format",pack("<d",1.25),32,8192)
    need(n == 4 and o[:n] == b"1.25","binary64 format")
    n,o,_ = call("h195","mov",b"HIAA6401"+q(2,1,2,0,0,0,0),40,8)
    need(n == 0 and o[:12] == q(4)+pack("<I",0xaa0203e1),"instruction as bytes")
    raw = b'{"samples":[1.25,42,true,null]}'
    n,o,_ = call("h154","json-decimal",raw,M,3*M,PRESET)
    need(materialize_data(o[:n],raw) == json.loads(raw),"data JSON")
    raw = b'{"b":[1,2,3],"a":true}'
    for i in (347,348,349):
        n,o,w = call("h"+str(i),"six-nodes",raw,M,3*M,PRESET)
        if i == 347:
            need(o[:n] == compact(json.loads(raw)),"canonical JSON")
        elif i == 348:
            need(n == 402 and word(o,8) == 6 and o[400:402] == b"ba","node count")
        else:
            need(n == 0 and word(w,0) == len(raw),"well-formed")
        n,o,w = call("h"+str(i),"duplicate-key",b'{"a":1,"a":2}',M,3*M,PRESET,True)
        need(n == (4 if i == 349 else 0xfffffffc),"duplicate key")
    raw = b'{"a":[7,true,null],"b":"abc"}'
    n,o,w = call("h438","typed-record",raw,M,3*M,b"HIANJQ01"+q(4300,0,0))
    array = q(3,2,1)+b"7"+q(1,1)+b"\x01"+q(0,0)
    obj = q(2,4,1)+b"a"+q(5,len(array))+array+q(4,1)+b"b"+q(4,3)+b"abc"
    need(o[:n] == q(6,len(obj))+obj and w[:48] == b"HIANJP01"+q(n,4300,0,0,len(raw)),"typed tree")
    core = assemble_program(SOURCE)
    for i in (202,262):
        n,o,_ = call("h"+str(i),"render",core.canonical_bytes,M,3*M,PRESET)
        need(o[:n] == render_assembly(core.as_dict()).encode(),"canonical rendering")
    for form in (SOURCE,SOURCE.replace(b".v1 ",b".v2 ").replace(b"block b0()",b"block b0(*)")):
        n,o,_ = call("h203",form[8:10].decode(),form,M,3*M)
        expected = SOURCE if form == SOURCE else SOURCE.replace(b"\n  ",b"\n")
        need(o[:n] == expected and assemble_program(o[:n]).canonical_bytes == core.canonical_bytes,
             "v1/v2 normalization")
    for i in (201,102,103,104,105,106,107,108,111,112,113,114,115):
        for name,doc in [("one",SOURCE),("changed",SOURCE.replace(b"1234",b"98765").replace(b"test",b"counter"))]:
            n,o,_ = call("h"+str(i),name,doc,M,3*M)
            need(0 < n <= len(o) and json.loads(o[:n]) == assemble_program(doc).as_dict(),"assembly to Core")
    two = SOURCE+SOURCE[SOURCE.index(b"fn "):].replace(b"f0(",b"f1(")
    functions = assemble_program(two).as_dict()["functions"]
    records = b'{"schema":"hepta.hia.program.v9","module":"test","functions":'+compact(functions)+b"}"
    expected = b"".join(q(len(compact(f)))+compact(f) for f in functions)
    for i in (100,101,109,110,116,117,118,564):
        n,o,_ = call("h"+str(i),"two-records",records,M,3*M)
        need(o[:n] == expected,"packed records")
    for i in (542,546,547):
        n,o,_ = call("h"+str(i),"two-functions",b"\2"+two,M,3*M)
        need(n == 108 and unpack_from("<3Q",o) == (2,2,2) and o[104:108] == bytes(4),"graph")
        for index in range(2):
            weight,start,end,component,owner = unpack_from("<5Q",o,24+index*40)
            need((weight,component,owner) == (1,1-index,1-index) and
                 two[start:end].startswith(b"fn f%d(" % index) and two[start:end].endswith(b"end\n"),"edge")


def runtime(t):
    call = t.call
    for i in ("r366","r673"):
        for k,want in enumerate((3.,-1.,2.,.5)):
            n,o,_ = call(i,str(k),pack("<Qdd",k,1.,2.))
            need(n == 8 and o[:n] == pack("<d",want),"finite arithmetic")
        n,o,_ = call(i,"unsupported",pack("<Qdd",5,1.,2.),negative=True)
        need(n == 0xffffffff and not any(o),"opcode refusal")
    for raw in (b"abc",b"ABC",bytes([1,2,3])):
        n,o,_ = call("r523",raw.hex(),b"HRTKERN1"+q(1,0,0,0)+raw)
        x = 2166136261
        for ch in raw:
            x = (x ^ ch)*16777619 & 0xffffffff
        v = 0
        for octet in x.to_bytes(4,"little"):
            v ^= octet
        need(n == 2 and o[:2] == f"{v:02x}".encode(),"byte fold")
    for idx,magic in [("r382",b"HPRPQ001"),("r481",b"SVCPJ001")]:
        for raw in (b'{"a":1}',b'{"id":7,"rows":[true,null]}'):
            n,o,_ = call(idx,f"indent-{len(raw)}",magic+q(1,len(raw))+raw)
            pretty = json.dumps(json.loads(raw),indent=2).encode()
            if idx == "r481":
                need(n == 32 and o[:32] == b"HRCFGM01"+q(0,0,len(pretty)),"text header")
                o = o[32:]
            else:
                need(n == len(pretty),"text size")
            need(o[:len(pretty)] == pretty,"indentation")
    for idx in ("r601","r768"):
        for flag in (0,1):
            n,o,_ = call(idx,str(flag),b"HRTCRQ01"+q(1,flag,0,7,0,0,0)+b'"hello"')
            size = word(o,40)
            expected = dict(resultType="complete",content=[dict(type="text",text='"hello"')],isError=bool(flag))
            need(n == 64 and o[:64] == b"HRTCRS01"+q(0,flag,0,64,size,0,0)
                 and json.loads(o[64:64+size]) == expected,"text record")
    for mode in (1,2):
        n,o,_ = call("r564",str(mode),b"HSHOUT01"+q(mode)+bytes(96))
        fields = (0,0,0,0) if mode == 1 else (0,357,1,14)
        need(n == 40 and o[:n] == b"HSHOUR01"+q(*fields),"result serialization")


def maps(t):
    call = t.call
    meta = dict(version=3,sources=["in.ts"],names=[],mappings="AAAA")
    simple = json.dumps(meta,separators=(",",":")).encode()
    nested = json.dumps(dict(version=3,sections=[dict(offset=dict(line=0,column=0),map=meta)]),
                        separators=(",",":")).encode()

    def request(src,query=1,limit=16):
        return b"HSRQ0001"+q(1,1,len(src),0,0,limit,0,0,query,query,0,0,0,0,0)+src

    frames = {}
    for src in (simple,nested):
        for query in (0,1):
            doc = dict(text=src.decode(),collection="summary",offset=0,limit=16)
            if query:
                doc["generated_position"] = dict(line=1,column=0)
            n,o,_ = call("r248",f"json-{len(src)}-{query}",compact(doc))
            expected = request(src,query)
            need(n == 0 and o[:len(expected)] == expected,"worker request serialization")
            frames[src,query] = o[:len(expected)]
    for idx in ("r231","r236","r240","r246"):
        n,o,_ = call(idx,"source",frames[simple,0])
        need(n == 0 and o[:128] == b"HSRO0001"+q(1,1,len(simple),0,0,16,0)+sha256(simple).hexdigest().encode(),
             "map input")
        n,o,_ = call(idx,"zero-limit",request(simple,0,0),negative=True)
        need(n == 17 and not any(o),"limit")

    def first(idx,src,tag):
        n,o,_ = call(idx,"previous",frames[simple,0])
        need(n == 0 and o[:8] == tag and word(o,16) > 640,"prior request")
        n,o,_ = call(idx,"locate",frames[src,1])
        end,base = word(o,16),word(o,64)
        need(n == 0 and o[:16] == tag+q(1) and 640 <= end < 4096 and not any(o[end:]),"stage")
        need(o[base:base+8] == b"HSRO0001" and o[base+64:base+128] == sha256(src).hexdigest().encode(),"origin")
        n,a,w = call(idx,"cut",request(src)[:127],negative=True)
        need(n == 14*65536+2 and not any(a) and w[:24] == b"HSPERR01"+q(14,2),"truncation")
        return o[:end]

    def report(idx,raw,src,indexed):
        n,o,_ = call(idx,"report",raw,w=65536 if idx == "r247" else 8192)
        length = word(o,16)
        need(n == 0 and o[:16] == b"HSRJ0001"+q(1) and 0 < length < len(o)-32,"report range")
        value = json.loads(o[32:32+length])
        need(value["map_sha256"] == sha256(src).hexdigest() and value["map_bytes"] == len(src),"source")
        query = value["query"]
        hit, = query["mappings"]
        need(value["indexed"] is indexed and value["counts"]["mappings"] == value["counts"]["sources"] == 1
             and value["counts"]["sections"] == int(indexed) and value["network_requests"] == 0
             and value["javascript_executed"] is False and query["requested"] == query["matched_generated_position"]
             == dict(line=1,column=0) and query["status"] == "mapped" and hit["mapped"]
             and hit["original"]["source"] == "in.ts" and hit["original"]["line"] == 1
             and hit["original"]["column"] == 0 and hit["section_pointer"] == ("/sections/0/map" if indexed else ""),
             "source-map answer")
        return o[:32+length]

    plain = first("r238",simple,b"HSRP0001")
    container = first("r242",nested,b"HSIX0001")
    report("r229",plain,simple,False)
    rendered = report("r247",container,nested,True)
    inner = t.middle
    for idx in ("r230","r245"):
        need(report(idx,inner,nested,True) == rendered,"projected report")
    for group,raw,o,w,frame,at in [
        ((224,232),b"SMADIN01"+q(1,len(simple),0,0,0,0,0)+simple,1442170,1327868,plain,80),
        ((226,239),b"SMIXIN01"+q(1,len(nested),0,0,0,0,0)+nested,61824,1471488,container,80),
        ((227,234),b"SMAPIN01"+q(1,2,1,0,0,0,0,0,0,4,0)+b"AAAA",80,304,plain,96),
        ((228,235,244),b"SMQIN001"+q(1,1,1,0,1,0,0,0,0,0,0,0,-1),112,64,plain,112)]:
        start,size = word(frame,at),word(frame,at+8)
        for i in group:
            n,a,_ = call("r"+str(i),"component",raw,o,w)
            need(n == size and size > 0 and a[:n] == frame[start:start+size],"component projection")

    for idx in ("r225","r233","r243"):
        payload = b"first line\nsecond"
        for base in (0,1):
            raw = b"HSMC0001"+q(1,len(payload),base,0,0,1,0)+payload
            n,o,_ = call(idx,"lines-"+str(base),raw)
            need(n == 0 and o[:96] == b"HSMI0001"+q(1,2,17,2+base,1,1,0,0,10,11,6),"two lines")


def json_spans(t):
    raw = b'{"b":[1,2,3],"a":true}'
    # These examples are standalone JSON decoders. They have no host dispatcher.
    for idx in ("h334","h337","h341","h380","h401","h425","r43","r62","r84","r107","r126","r147"):
        n,o,w = t.call(idx,"node-spans",raw,M,3*M,PRESET)
        need(n == 498 and o[:64] == q(5208772604367785521,6,496,498,498,len(raw),1,0)
             and o[496:498] == b"ba","node tree")
        for i,(tag,part) in enumerate(zip((6,5,3,3,3,2),(raw,b"[1,2,3]",b"1",b"2",b"3",b"true"),strict=True)):
            node = unpack_from("<9Q",o,64+72*i)
            start,size = node[7:9] if tag in (4,5,6) else node[3:5]
            need(node[0] == tag and raw[start:start+size] == part,"node type and raw range")
    for idx in ("r544","r545","r753","r771"):
        n,o,_ = t.call(idx,"serde",b"HSJVAL01"+q(1,len(raw))+raw)
        need(n == len(raw) and o[:n] == compact(json.loads(raw)),"canonical JSON")
        n,o,_ = t.call(idx,"plain-without-header",raw,negative=True)
        need(n == 0xffffffff and not any(o),"missing header")
