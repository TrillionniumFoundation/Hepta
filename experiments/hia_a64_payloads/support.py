"""Prepare just the pinned entry and observer. No HIA program or executable is transferred."""
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys

STATIC=Path(__file__).resolve().parents[1]/"hia_a64_static"
PRIOR="43db552f2fc23b8a32fac4b6a7f525bf5a0017c436f8597d768e42b61fa4067b"


def pin(data):
    return sha256(data).hexdigest()


def require(ok,why):
    if not ok:
        raise ValueError(why)


def manifest():
    raw=(STATIC/"prepared.json").read_bytes()
    require(pin(raw)==PRIOR,"retained static build")
    return json.loads(raw)


def read(path):
    data=manifest()
    pair=[]
    for name in ("start.o","scalar.o"):
        obj=(path/name).read_bytes()
        require(pin(obj)==data["files"][name],"static support "+name)
        pair.append(obj)
    return tuple(pair)


def build(root,clang,out):
    require(sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize,"isolated")
    require(not out.is_relative_to(root) and not out.is_relative_to(STATIC.parent),"private output")
    os.umask(0o077)
    out.mkdir(mode=0o700)
    prior=manifest()
    require(pin(clang.read_bytes())==prior["tools"]["clang"],"original clang")
    sys.path[:0]=[str(STATIC),str(root)]
    import prepare
    prepare.link.initialize(root,out,{"clang":{"invocation_path":str(clang)}})
    code=prepare.source(True)
    require(pin(code)==prior["observers"]["scalar"],"observer implementation")
    (out/"scalar.c").write_bytes(code)
    subprocess.run([clang,*prior["runtime_commands"][1]],cwd=out,check=True,timeout=35)
    require(pin(clang.read_bytes())==prior["tools"]["clang"],"same clang")
    for obj in read(out):
        print(len(obj),pin(obj))


if __name__=="__main__":
    build(*(Path(arg).resolve() for arg in sys.argv[1:]))
