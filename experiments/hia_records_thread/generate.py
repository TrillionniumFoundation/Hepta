"""Render the verified HIA assembly variants used by the reader comparison."""
import argparse
from hashlib import sha256
from pathlib import Path
import runpy
import sys


HERE=Path(__file__).resolve().parent
FAST=HERE.parent/"hia_records_fast"


def generate(root,previous,scan,mode):
    t=runpy.run_path(str(HERE/"thread.py"))
    path=FAST/"fused.hepta"
    if sha256(path.read_bytes()).hexdigest()!=t["BASE"]:
        raise ValueError("previous assembly")
    if mode=="fused":
        return path.read_bytes()
    if mode in ("thread","combined"):
        return t["generate"](root,path,mode)
    return runpy.run_path(str(HERE/"lexical.py"))["generate"](root,previous,scan,FAST,mode)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for flag in ("root","previous","scan"):
        p.add_argument("--"+flag,type=Path,required=True)
    p.add_argument("mode",choices=("fused","thread","combined","window","opcode_window","regular"))
    sys.stdout.buffer.write(generate(**vars(p.parse_args())))
