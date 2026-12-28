"""Rebuild all matched readers and repeat with reversed routes and a fresh shuffle."""
import argparse
from hashlib import sha256
from pathlib import Path
import runpy


HERE=Path(__file__).resolve().parent
M=runpy.run_path(str(HERE/"measure.py"))
OFFSET=23


def sources():
    return dict(M["sources"](),**{"repeat.py":sha256((HERE/"repeat.py").read_bytes()).hexdigest()})


def load(native):
    n=M["load"](native)
    original=n["bind"](n["instance"],ROUTES=dict(reversed(M["ROUTES"].items())))
    def instance(flow):
        f=original(flow)
        order=f["schedule"]
        f["schedule"]=lambda block:order(block+OFFSET)
        return f
    n["instance"]=instance
    return n


def repeat(native,**options):
    bind=load(native)["bind"]
    bind(M["run"],sources=sources,load=load)(native=native,**options)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for key in ("root","compare","flow","originals","previous","scan","driver","output","native","baseline"):
        p.add_argument("--"+key,type=Path,required=True)
    p.add_argument("--cpus",type=int,nargs=2,required=True)
    repeat(**vars(p.parse_args()))
