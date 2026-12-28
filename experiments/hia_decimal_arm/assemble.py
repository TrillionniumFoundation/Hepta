"""Rebuild closed ELF objects and the host verification peers."""
from base64 import b64encode
from pathlib import Path
import json
import re
import subprocess
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import manifest as env
from manifest import body,digest,require,CORE,SOURCE
import rust_control
from a64rust import COMMON
from decode import decode


def rust(tmp,rustc,key):
    root=Path(subprocess.check_output([rustc,"--print","sysroot"],text=True).strip())
    lib,=(root/"lib").glob("libLLVM.so.*-rust-*")
    ll=tmp/(key+".ll")
    obj=tmp/(key+".o")
    cmd=[*COMMON,"--emit=llvm-ir",key+".rs"]
    subprocess.run([rustc,*cmd,"-o",ll],cwd=HERE,check=True)
    raw=ll.read_bytes()
    require(not any(x in raw for x in (b"@llvm.x86",b" asm ",b"target-features",b"panic_bounds",b'"target-cpu"="x86')),
            "target-specific IR")
    rust_control.produce(ll,obj,lib)
    require(not subprocess.check_output(["nm","-u",obj]).strip(),"nonempty Rust import list")
    original=obj.read_bytes()
    rows=list(decode(body(original,key)))
    require(not any(re.search(r"\b[wx]18\b",row) or row.startswith(("adrp ","blr ")) for row in rows),"bad addressing")
    return original,{"source_sha256":digest((HERE/(key+".rs")).read_bytes()),"ir_sha256":digest(raw),
                     "common_sha256":digest((HERE/"rust_common.rs").read_bytes()),
                     "rustc":subprocess.check_output([rustc,"--version"],text=True).strip(),"library":lib.name,"command":cmd}


def build(tmp,rustc,repo):
    env.snapshot(tmp)
    import direct
    p,src=env.program(repo)
    require(digest(src)==SOURCE and p.sha256==CORE,"unexpected HIA code")
    lib,stock,provenance=env.stock(tmp,p,rustc)
    generic,labels=direct.build(p)
    objects={}
    text={}
    def add(name,obj,**fields):
        code=text[name]=body(obj,name)
        objects[name]={"sha256":digest(obj),"text_sha256":digest(code),"elf":b64encode(obj).decode(),**fields}
    add("hia_stock",stock,plan=provenance)
    add("hia_decimal",generic,plan={"labels":labels})
    for key in ("rust_decimal","rust_checked"):
        obj,record=rust(tmp,rustc,key)
        add(key,obj,rust=record)
    data={"objects":objects,"core_sha256":CORE,"source_sha256":SOURCE,"revision":env.REV}
    raw=(json.dumps(data,sort_keys=True,indent=2)+"\n").encode()
    return lib,text,raw,src

if __name__=="__main__":
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        _,blobs,bundle,_=build(Path(tmp),Path(sys.argv[2]).resolve(),sys.argv[1])
        print(digest(bundle),{key:len(raw) for key,raw in blobs.items()})
        for pos,row in enumerate(decode(blobs["hia_decimal"])):
            print(pos*4,row)
