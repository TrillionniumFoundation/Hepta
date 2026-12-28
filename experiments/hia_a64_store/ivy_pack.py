"""Rebuild the retained Linux service and pack only public request fixtures for a second CPU."""
import argparse
import hashlib
import json
import lzma
from pathlib import Path
from struct import pack
import sys
import tempfile
HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import store_x86 as linux
import store_cases as cases
from store_cases import need,pin

LINUX = "579a24ee843a68941614affbeccdd0ee353ebd84c65f27ca9ce7cddf51af6d77"


def bundle(root,service):
    def part(raw):
        return pack("<I",len(raw))+raw
    out = [part(service)]
    for key,data in cases.files(root).items():
        out.extend((part(cases.filename(key).encode()),part(data)))
    for label,wire,_,_ in cases.cases_for(root):
        out.extend((part(label.encode()),part(wire)))
    return b"".join(out)


def produce(root,compiler,agent,target):
    sys.path.insert(0,str(root))
    doc = (HERE/"linux.json").read_bytes()
    need(pin(doc)==LINUX,"pinned first Linux run")
    doc = json.loads(doc)
    build = {}
    with tempfile.TemporaryDirectory(dir=target.parent) as tmp:
        exe,_ = linux.build(root,Path(tmp),compiler,agent,doc["plan"],build)
        need(all(doc[k]==v for k,v in build.items()),"exact original production")
        body = bundle(root,exe.read_bytes())
    raw = lzma.compress(body,preset=6)
    with target.open("xb") as f:
        f.write(raw)
    print("bundle",len(body),pin(body),"xz",len(raw),pin(raw),flush=True)


if __name__=="__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("root","compiler","agent","target"):
        p.add_argument("--"+name,type=Path,required=True)
    produce(*(x.resolve() for x in vars(p.parse_args()).values()))
