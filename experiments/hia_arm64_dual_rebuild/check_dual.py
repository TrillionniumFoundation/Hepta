# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Only execute known bootstrap images. Never run variants or generated applications."""
from hashlib import sha256
import json
from pathlib import Path
import platform
from struct import pack
import subprocess
import sys
import tempfile

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from dual_entry import MODULES
from model_entry import layout

SELF="26e94bd3c456c1d64376abdbdde97ffe87d853f3d4e11261893463bfa683ec0e"
CROSS="7a696b52fc78a7f51c7f86280ebc16e1e56f8d92d623a5b253f2fabeb682d6a3"
SOURCE="e87c06d54a7dce061ee7ec46bb9ebf9a42da7d1c602b695a6dc22a403ce4b383"
TARGETS="0e61cdfd6e765f11be9b1851d5330914aae798fb175b0b1150f933ffd914784a"
BOOT="5b8e1d174f3c24238b06e318f2d1cc8b27d71cffc4517753acd80445d25f89ed"


def check(condition,detail):
    if not condition:
        raise ValueError(detail)


def digest(data):
    return sha256(data).hexdigest()


def pinned(path,expected):
    raw=path.read_bytes()
    check(not path.is_symlink() and digest(raw)==expected,path.name)
    return raw


def command(tool,data,status=0,args=()):
    arch=platform.machine()
    check(platform.system()=="Linux" and arch in ("x86_64","aarch64","arm64"),"host")
    prefix=["qemu-aarch64"] if arch=="x86_64" else []
    result=subprocess.run([*prefix,tool,*args],input=data,capture_output=True,timeout=60,
                          env={"PATH":"/usr/bin:/bin","LC_ALL":"C"})
    check(result.returncode==status and not result.stderr and bool(result.stdout)==(status==0),
          (tool.name,len(data),data[:32],result.returncode,len(result.stdout),result.stderr[:128]))
    return result.stdout


def frame(tag,sources):
    return tag+b"".join(pack("<Q",len(src))+src for src in sources)


def refusal_tests(tool,own,other):
    invalid={
        "empty":b"", "short":b"HIAARM0", "unknown":b"HIAARM00"+own[8:],
        "x86-tag":b"HIACRS04"+other[8:], "self-tag-only":own[:8], "cross-tag-only":other[:8],
        "truncated-length":own[:15], "zero-length":own[:8]+bytes(8)+own[16:],
        "short-length":own[:8]+pack("<Q",7)+own[16:],
        "oversize-length":own[:8]+pack("<Q",1048577)+own[16:],
        "missing-final-self-byte":own[:-1], "missing-final-cross-byte":other[:-1],
        "extra-self-byte":own+b"!", "extra-cross-byte":other+b"!",
        "wrong-count-self":own[:8]+other[8:], "wrong-count-cross":other[:8]+own[8:],
        "unsupported-header":own[:16]+b"hepta-hi"+own[24:],
        "early-compile-error":own.replace(b"hia-asm.v1",b"hia-asm.v2",1),
        "late-compile-error":b"hia-asm.v2".join(own.rsplit(b"hia-asm.v1",1)),
        "late-cross-error":b"hia-asm.v2".join(other.rsplit(b"hia-asm.v1",1)),
        "raw-limit":b"hia-asm."+bytes(1048577-8),
        "bundle-limit":own.ljust(8388609,b"\0"),
    }
    for command_name,data in invalid.items():
        check(data not in (own,other),command_name)
        command(tool,data,status=2)
    command(tool,own,status=64,args=("--extra",))
    return sorted([*invalid,"extra-argument"])


def verify(root,host,source,work):
    sys.path[:0]=[str(host)]
    from host_model import model
    from verify_link import layout as cross_layout
    from entry import MODULES as TARGET_NAMES
    tool=work/"hia"
    executable=pinned(tool,SELF)
    cross=pinned(work/"hia-cross",CROSS)
    old=pinned(work/"compiler.elf",BOOT)
    check(pinned(work/"initial",SELF)==executable,"initial")
    own=pinned(source/"self.bundle",SOURCE)
    other=pinned(source/"cross.bundle",TARGETS)
    compilers=[(source/"src"/(m+".hepta")).read_bytes() for m in MODULES]
    targets=[(source/"targets"/(m+".hepta")).read_bytes() for m in TARGET_NAMES]
    check(own==frame(b"HIAARM01",compilers),"self framing")
    check(other==frame(b"HIACRA01",targets),"cross framing")
    for i,name in enumerate(MODULES[1:],1):
        generated=subprocess.check_output([sys.executable,"-IBS",HERE/"generate_dual.py",
                                           root,host,name],timeout=60)
        check(generated==compilers[i]==(HERE/(name+".hepta.inc")).read_bytes(),name)
    product=model(root)
    def image(chunks,target=False):
        sizes=list(map(len,chunks))
        if target:
            prefix,padded=cross_layout(sizes)
        else:
            prefix,padded,n=layout(sizes)
            check(n==512,"entry bytes")
        return (prefix+b"".join(chunks)).ljust(padded,b"\0")

    def checked(names,raws,target):
        chunks=[]
        items=[]
        for name,raw in zip(names,raws,strict=True):
            expected,text=product(raw)
            actual=command(tool,raw)
            check(actual==expected and actual[8192:8192+len(text)]==text,name)
            if not target:
                check((work/(name+".elf")).read_bytes()==actual,name+".elf")
                check((work/(name+".text")).read_bytes()==text,name+".text")
            items.append(dict(module=name,source=digest(raw),image=digest(actual),
                              text_sha256=digest(text),text_bytes=len(text)))
            chunks.append(text)
        return items,chunks

    host_data,host_chunks=checked(MODULES,compilers,False)
    cross_data,cross_chunks=checked(TARGET_NAMES,targets,True)
    check(executable==image(host_chunks),"host layout")
    check(cross==image(cross_chunks,True),"cross layout")

    # Execute each checked new generation in a fresh process and directory.
    with tempfile.TemporaryDirectory() as tmp:
        current=tool
        for i in range(1,4):
            nxt=command(current,own)
            check(nxt==executable,"self generation")
            check(command(current,other)==cross,"cross generation")
            current=Path(tmp)/f"stage{i}"
            current.write_bytes(nxt)
            current.chmod(0o500)
        check(command(current,compilers[0])==old,"third-generation raw mode")

    # A constant-only edit, plus a real code-length change in the first
    # module of each image. Recompute all branches. Never execute variants.
    controls=[]
    for target,position,marker,replacement in (
        (False,2,b'{"value":3544417922418035016}',b'{"value":3544417922418035017}'),
        (True,0,b'{"value":1048560}',b'{"value":1048559}'),
        (False,0,b"  v3:usize =",b'  v3519:u64 = const() {"value":123}\n  v3:usize ='),
        (True,0,b"  v3:usize =",b'  v3519:u64 = const() {"value":123}\n  v3:usize ='),
    ):
        chunks=list(cross_chunks if target else host_chunks)
        sources=list(targets if target else compilers)
        before=sources[position]
        old_body=chunks[position]
        sources[position]=before.replace(marker,replacement,1)
        check(sources[position]!=before,"source control")
        _,body=product(sources[position])
        check(body!=old_body,"source-sensitive text")
        chunks[position]=body
        actual=command(tool,frame(b"HIACRA01" if target else b"HIAARM01",sources))
        baseline=cross if target else executable
        check(actual!=baseline and actual==image(chunks,target),"source-sensitive image")
        moved=len(body)-len(old_body)
        prefix_changes=sum(a!=b for a,b in zip(actual[:8192],baseline[:8192]))
        if marker.startswith(b"  v3:"):
            check(moved>0 and prefix_changes>0,"changed call displacement")
        controls.append(dict(profile="cross" if target else "self",module=position,
                             text_delta=moved,prefix_changes=prefix_changes,
                             source=digest(sources[position]),image=digest(actual)))

    return dict(format="hia-arm64-dual.v1",self_bundle=SOURCE,cross_bundle=TARGETS,
                generations=3,system="Linux AArch64",executes_products=False,
                native_ordinary=BOOT,
                self=dict(bytes=len(executable),sha256=SELF,entry_bytes=512,
                          calls=4,prefix=digest(executable[:8192]),modules=host_data),
                cross=dict(bytes=len(cross),sha256=CROSS,entry_bytes=680,
                           calls=16,prefix=digest(cross[:8192]),modules=cross_data),
                refusals=refusal_tests(tool,own,other),controls=controls)


if __name__=="__main__":
    root,host,source,work=[Path(arg).resolve(strict=True) for arg in sys.argv[1:]]
    print(json.dumps(verify(root,host,source,work),sort_keys=True,indent=2))
