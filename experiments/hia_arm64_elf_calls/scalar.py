# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Fixed scalar source to Core to lowering packet to bytes to object."""
from struct import pack
import json


def q(*values):
    return pack("<"+"Q"*len(values),*values)


def formula(width,k,op):
    return f"""hia-asm.v2 hepta.hia.program.v8 sample
fn hia_portable_u{width}_{op}(x:u{width}) -> (u{width}) effects() entry(e)
block e(*)
  k:u{width} = const {k}
  y:u{width} = int.{op}.wrap(x,k)
  ret(y)
end
""".encode()


CASES = ((8,97,"add"),(32,65537,"sub"),(64,2**64-1,"mul"))


def modules(t):
    c = t.c
    for module,key in (
        ("android_arm64_scalar","d6509a26e58a873d8397f67613af8fa1d6361ba7634cd46d80033c348bf9cf1b"),
        ("arm64_scalar_lowering_native","32e335c6bff858d68398ca0a6d3a3ad5eaff9617dba6809012ab96a380b75689"),
        ("machine_aarch64_elf","5de61dd4d97d902708392a7916686b7ae02548c9b688ee20f07fa79f77fae30c")):
        c.pin(t.root/"hepta"/("hia_"+module+".py"),key)
    from hepta.hia_agent_assembly import assemble_program
    from hepta.hia_program_runtime import execute_program
    from hepta.hia_android_arm64_scalar import emit_android_arm64_scalar_object
    from hepta.hia_arm64_scalar_lowering_native import scalar_lowering_packet
    cases = []
    for width,k,op in CASES:
        raw = formula(width,k,op)
        model = assemble_program(raw)
        f, = model.as_dict()["functions"]
        name = f["name"]
        inputs = range(256) if width == 8 else (0,1,65535,65536,2**(width-1),2**width-1)
        for value in inputs:
            ans = execute_program(model,name,[value],max_steps=128)
            exact = {"add":value+k,"sub":value-k,"mul":value*k}[op]%(1<<width)
            c.need(ans["status"] == "returned" and ans["values"] == [exact],"source arithmetic")
        n,o,_ = t.call(201,name,raw,65536,131072)
        c.need(0 < n < len(o) and json.loads(o[:n]) == model.as_dict(),("front",name,n))
        cases.append(dict(name=name,source=c.digest(raw),vectors=len(inputs),core=o[:n],ref=emit_android_arm64_scalar_object(model),
                          plan=scalar_lowering_packet(f,f["blocks"][0])))
    for r in cases:
        n,o,_ = t.call(198,r["name"],r["core"],65536,131072)
        c.need(n == len(r["plan"]) and o[:n] == r["plan"],("packet",n))
        r["packet"] = o[:n]
    for r in cases:
        n,o,w = t.call(197,r["name"],r["packet"],2480,8)
        im = r["ref"]
        raw = q(len(im.text_bytes),im.frame_bytes)+im.text_bytes
        c.need(n == 0 and o.startswith(raw) and w == q(len(raw)),("text",n))
        r["code"] = o[16:len(raw)]
    for r in cases:
        name,text = r["name"].encode(),r["code"]
        request = b"HIAA64O1"+q(1,len(name),len(text),0,0,0,0)+name+text
        n,o,w = t.call(196,r["name"],request,4104,8)
        obj = r["ref"].object_bytes
        c.need(n == 0 and o.startswith(q(len(obj))+obj) and w == q(len(obj)+8),("writer",n))
        r["object"] = o[:len(obj)+8]
    return cases


def link(t,cases,expected):
    answers = []
    for r in cases:
        n,o,_ = t.call(481,r["name"],bytes(1)+r["object"],1<<20,1<<20)
        t.c.need(n == 65536 and o[:n] == expected(0,r["code"]),("scalar link",n))
        answers.append(dict(name=r["name"],source=r["source"],vectors=r["vectors"],elf=t.c.digest(o[:n]),
                            stages={k:t.c.digest(r[k]) for k in ("core","packet","code","object")}))
    return answers
