# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Only the synthetic arithmetic object and audited local driver enter a guest."""
from pathlib import Path
from struct import pack, pack_into, unpack_from, iter_unpack
import subprocess
from analysis import CAP, need
import sample

HERE = Path(__file__).resolve().parent
PAIRS = [
    (0,0),(CAP,0),(CAP,1),(CAP-1,1),(CAP-1,2),(CAP+1,CAP),
    ((1 << 64)-1,1),(CAP//2,CAP//2+1),(1,CAP-1),(1,CAP),
    (CAP,CAP),(2770356,1533696),
]
DEPTH = (1024+2)*4096


def caller(c):
    source = (HERE/"caller.S").read_text()
    source += f"    .quad {len(PAIRS)}\n"
    for a,b in PAIRS:
        source += f"    .quad {a}, {b}\n"
    source += "    .org 512\nprobe:\n"
    obj = subprocess.check_output(["clang-21","-target","aarch64-linux-gnu","-x","assembler",
                                   "-c","-","-o","-"],input=source.encode(),timeout=12)
    off, = unpack_from("<Q",obj,40)
    count, = unpack_from("<H",obj,60)
    sections = [unpack_from("<IIQQQQIIQQ",obj,off+64*i) for i in range(count)]
    need(not any(s[1] in (4,9) for s in sections),"no relocations")
    text, = [s for s in sections if s[1] == 1 and s[2] == 6]
    need(text[5] == 512,"driver size")
    result = obj[text[4]:text[4]+512]
    table = pack("<Q",len(PAIRS)) + b"".join(pack("<QQ",a,b) for a,b in PAIRS)
    need(result[256:256+len(table)] == table,"embedded cases")
    return result


def executable(prefix,text):
    base = 0x400000
    total = 4096+len(prefix)+len(text)
    image = bytearray(total)
    pack_into("<16sHHIQQQIHHHHHH",image,0,b"\x7fELF\x02\x01\x01",2,183,1,base+4096,64,0,0,64,56,2,0,0,0)
    pack_into("<II6Q",image,64,1,5,0,base,base,total,total,65536)
    pack_into("<II6Q",image,120,0x6474e551,6,0,0,0,0,0,16)
    image[4096:] = prefix+text
    return bytes(image)


def build(c,exe,model):
    from hepta.hia_agent_assembly import assemble_program
    c.pin(exe,"c8c8f5eb3def409014dc6efef27197edbcb49a79613101066304f57e9025b5b9")
    src = sample.source()
    need(c.digest(src) == "3ae01a74bd213805d23b11224577e5d2b674958752dbb4e88bd4e77eca76afae","sample")
    doc = assemble_program(src).as_dict()
    code,labels,symbols = model.statements(doc)
    text = model.clang_text(code,labels)
    obj = c.arm(exe,src)
    need(c.digest(obj) == "3e848e4d4697d3cb40ff2bd75f6f271bac4b6172e79b0b2fd322c006d7b7769a" and
         model.expected(text,symbols) == obj and obj[64:64+len(text)] == text,"probe object")
    need(symbols[:2] == [("probe",True,0,256),("attempt",False,256,176)],"probe entry and helper")
    entry = caller(c)
    return executable(entry,obj[64:64+len(text)]),c.digest(entry),c.digest(obj)


def measure(c,exe,model,folder):
    blob,entry,obj = build(c,exe,model)
    expected = "54e543aef3d1a539b3fff0f986860576c1d8cef09d348f7e1bf5f353e484b2dd"
    need(c.digest(blob) == expected and entry ==
         "fb6f7400fef7b8521af16e749e697a128744abba834315ab95fa39132b51cb33","fixed image")
    compiled = folder/"synthetic"
    c.save(compiled,blob)
    outputs = {}
    rows = []
    for mb in (6,8):
        c.pin(compiled,expected)
        receipt = subprocess.run(["qemu-aarch64","-s",str(mb << 20),compiled],cwd=folder,
                                 stdin=subprocess.DEVNULL,capture_output=True,timeout=12,preexec_fn=c.limits,
                                 env={"PATH":"/usr/bin:/bin","LC_ALL":"C"})
        need(receipt.returncode == 0 and not receipt.stderr and len(receipt.stdout) == 32*len(PAIRS),
             (mb,receipt.returncode,receipt.stderr[:128]))
        outputs[str(mb)] = c.digest(receipt.stdout)
        measures = list(iter_unpack("<4Q",receipt.stdout))
        for (a,b),(mask,used,touched,zero) in zip(PAIRS,measures,strict=True):
            first = a <= CAP
            amount = a if first else 0
            next_ok = b <= CAP-amount
            predicted = int(first)+2*int(next_ok)
            reclaim = int(first)+2*int(b <= CAP)
            need(mask == predicted and used == amount+(b if next_ok else 0) and touched == DEPTH and not zero,
                 (a,b,mask,used,touched,zero))
            if mb == 6:
                rows.append(dict(a=a,b=b,result=mask,used=used,if_reclaimed=reclaim))
    need(len(set(outputs.values())) == 1,"guest stack dependence")
    return dict(caller=entry,image=expected,object=obj,guest_mib=outputs,stack_high_water=DEPTH,
                capacity=CAP,rows=rows,reclaim_differences=sum(v["result"] != v["if_reclaimed"] for v in rows))
