"""Rebuild frozen leaf objects from local HIA source and two Rust IR controls."""
from base64 import b64encode
from pathlib import Path
import argparse
import json
import subprocess
import sys
import tarfile
import tempfile
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
ANDROID=HERE/"android"
sys.path[:0]=[str(HERE),str(ANDROID)]
from images import require,body,digest,CORE,SOURCE
from pack import REV
import rust_control


def snapshot(tmp):
    with subprocess.Popen(["git","archive","--format=tar",REV,"hepta","pyproject.toml"],cwd=ROOT,stdout=subprocess.PIPE) as p:
        with tarfile.open(fileobj=p.stdout,mode="r|") as tar:
            for member in tar:
                if member.isfile():
                    tar.extract(member,tmp,filter="data")
        p.stdout.read()
        require(p.wait()==0,"snapshot failed")
    sys.path.insert(0,str(tmp))


def source():
    from hepta.hia_agent_assembly import assemble_program
    raw=(HERE.parent/"hia_read_leaf_length/masked.hepta").read_bytes()
    p=assemble_program(raw)
    require(digest(raw)==SOURCE and p.sha256==CORE,"different verified source")
    return p


def images(tmp,rustc):
    snapshot(tmp)
    import lower
    p=source()
    manifest={"source_sha256":SOURCE,"core_sha256":CORE,"objects":{},"revision":REV}
    items=manifest["objects"]
    for key in ("scalar","neon"):
        name="hia_"+key
        text,obj,plan=lower.compile_leaf(p,key)
        require(body(obj,name)==text,"body changed")
        items[name]={"plan":plan,"sha256":digest(obj),"text_sha256":digest(text),"elf":b64encode(obj).decode()}
    controls=rust_control.build(tmp,rustc)
    for key,control in controls.items():
        name="rust_"+key
        obj=(tmp/(name+".o")).read_bytes()
        items[name]={"rust":control,"sha256":digest(obj),"text_sha256":digest(body(obj,name)),"elf":b64encode(obj).decode()}
    return (json.dumps(manifest,sort_keys=True,indent=2)+"\n").encode()


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--rustc",type=Path,required=True)
    p.add_argument("--write",action="store_true")
    args=p.parse_args()
    with tempfile.TemporaryDirectory(dir=HERE) as work:
        raw=images(Path(work),args.rustc)
    dest=ANDROID/"objects.json"
    if args.write:
        with dest.open("xb") as f:
            f.write(raw)
    require(raw==dest.read_bytes(),"bundle mismatch")
    print(digest(raw))


if __name__=="__main__":
    main()
