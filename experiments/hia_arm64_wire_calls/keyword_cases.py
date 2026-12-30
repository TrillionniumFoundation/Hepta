# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Synthetic three-buffer arithmetic as inert payloads for the keyword packer."""
from struct import pack_into,unpack_from
import subprocess

from frames import call,q,record

TEMPLATES = {"generate_hia_selfhost_keyword_modules":"f3b8595229ce941fd41d853d04e85037e8b1304e89b3b26622c31fcc28a934a5",
             "hia_selfhost_keyword_delivery":"2c1daf5a81dc869e2898dc2425f4b2b32bcad7401032b39b35053f8634ef5605"}
SOURCE = b'''hia-asm.v1 hepta.hia.program.v9 selfhost
fn f0(v0:readbuf,v1:mutbuf,v2:mutbuf) -> (u32) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf)
  v3:usize = buffer.len(v0)
  v4:u64 = int.cast(v3) {"mode":"wrap"}
  v5:u64 = const() {"value":K}
  v6:u64 = int.mul.wrap(v4,v5)
  v7:u64 = const() {"value":C}
  v8:u64 = int.add.wrap(v6,v7)
  v9:u32 = int.cast(v8) {"mode":"wrap"}
  ret(v9)
end
'''


def fixture(t,compiler,k):
    from hepta.hia_agent_assembly import assemble_program
    c = t.c
    raw = SOURCE.replace(b":K}",b":"+str(k).encode()+b"}").replace(b":C}",b":3}")
    model = assemble_program(raw)
    t.exec.inspect(model)
    for size in (0,1,17,4096,65537):
        n,o,w,_,_,_ = t.exec.reference(model,"fixture",[bytes(size),bytes(8),bytes(8)])
        c.need(n == (k*size+3) & 0xffffffff and o == w == bytes(8),"reference arithmetic")
    result = subprocess.run([compiler],input=raw,env={"PATH":"/usr/bin:/bin","LC_ALL":"C"},cwd=t.tmp,
                            check=True,preexec_fn=c.limits,timeout=12,capture_output=True)
    c.need(not result.stderr and 0 < len(result.stdout) < 4096,"flat payload")
    return result.stdout


def verify(tools,compiler):
    import components
    t = tools[351]
    c = t.c
    c.pin(compiler,components.COMPILER)
    for name,digest in TEMPLATES.items():
        c.pin(t.root/"tools"/(name+".py"),digest)
    from tools.generate_hia_selfhost_keyword_modules import adapter_template
    from tools.hia_selfhost_keyword_delivery import executable_template
    first,second = [fixture(t,compiler,k) for k in (37,73)]
    c.need(first != second,"changed arithmetic inputs")
    adapter,sites = adapter_template()
    start,location = executable_template()
    samples = []
    for j,(a,b) in enumerate(((first,second),(second,first))):
        body = a+b
        text = bytearray(adapter)+body
        for name,at in sites.items():
            target = len(adapter)+(len(a) if name == "semantic" else 0)
            pack_into("<I",text,at,target-at-4)
        exe = bytearray(start)+text
        pack_into("<2Q",exe,96,len(exe),len(exe))
        at = location["bundle"]
        pack_into("<I",exe,at,len(start)-at-4)
        result = []
        for mode in range(3):
            src = bytes([mode])+record(a)+b
            tag = f"{j}-{mode}"
            data = call(t,"frame-"+tag,src,16384,4096)
            expected = b"HIAKWB01"+q(len(a),len(b),1+(mode<<32))+body
            c.need(data == expected,"framing")
            image = call(tools[352],"emit-"+tag,data,16384,4096)
            if mode == 1:
                c.need(image[:6] == b"\x7fELF\2\1" and unpack_from("<HH",image,16) == (1,62)
                       and unpack_from("<Q",image,40)[0]+384 == len(image)
                       and image[64:64+len(text)] == text,"ET_REL body and header")
            else:
                c.need(image == (exe if mode == 2 else text),"flat or executable")
            result.append(c.digest(image))
        samples.append(result)
    c.need(all(a != b for a,b in zip(*samples,strict=True)),"payload order")
    call(t,"bad-mode",b"\x03"+src[1:],16384,4096,error=0xffffffff)
    call(tools[352],"truncated",data[:-1],16384,4096,error=0xffffffff)
    return dict(inputs=[c.digest(first),c.digest(second)],samples=samples,compiler=components.COMPILER)
