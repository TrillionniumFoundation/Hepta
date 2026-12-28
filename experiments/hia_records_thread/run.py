"""Bind the preceding producer, differential tests and isolated reader trial to new HIA images."""
import argparse
from hashlib import sha256
from pathlib import Path
import runpy
from types import FunctionType


HERE=Path(__file__).resolve().parent
FAST=HERE.parent/"hia_records_fast"
PREVIOUS={
    "measure_fast.py":"3aa1745fc211fd457bb6f44a82b22481338c5a9fad13c1edb53af6c969783859",
    "check_fast.py":"f6483395d6ee1c067bf22dc4ad53d37275791a4cb14ed783981591eee027d50a",
    "ablate.py":"6da348307fca24bc9e9e0df6ba7ed993fd49d74b3342fba0760601e2de259802",
    "analyze_fast.py":"a45fac00a7240f516970bdf343177cd64666095e484946fdba849b1df3b22816",
}
NEW={
    "thread":("9bd7fcb8412204bc22c0aa65e05f36d4f71c9974b4183e3914bb7f7cc0f8ab77",
              "24bf010d563cc3e902d17d9b4053513e2542a48d33e7311088a2ee9a301ee5d1"),
    "combined":("755914773cf863b3e144df541d97597ce1c9f5677e39173365fb40957cb95933",
                "445dd783f2d9b1e2bea21fa005b5f62077bd21eda6ba5f229b5a7600245ef499"),
    "window":("9dee48bba9be5621db30e60ab895d8456c2529588fdf57890d90436d782c8dfe",
              "47757cefc7d6ac4c58064503fd2937fa35f81dcdf47e78650e7d00406d4a1cd6"),
    "opcode_window":("6b2246b0c8b7ddc84c2c664ce841dd471e933f8941267c76afba6e3718c36508",
                     "2043581c53d062c8be2a31ac07898aa4766fb486fdac898fadece74d090a41fb"),
    "regular":("002ff61567c98aa745cd641c691a2742c23a6f4aab1e7240ebd7a44e4c664377",
               "f6e24aacdc54d5e8e493393091feac37da474da550e2115d3cc54a6723e9a022"),
}


def load(name):
    src=FAST/name
    if sha256(src.read_bytes()).hexdigest()!=PREVIOUS[name]:
        raise ValueError("changed driver "+name)
    return runpy.run_path(str(src))


def sources():
    return {k:sha256((HERE/k).read_bytes()).hexdigest() for k in
            ("thread.py","lexical.py","regular.py","generate.py","run.py")}


def bind(fn,**kwargs):
    return FunctionType(fn.__code__,dict(fn.__globals__,**kwargs))


M=load("measure_fast.py")
PINS={"fused":M["PINS"]["fused"],**NEW}
ROUTES={name:("plan_fused",name,"lanes_short","writer_opt")
        for name in ("fused","thread","opcode_window","regular")}
ROUTES.update({k:M["ROUTES"][k] for k in ("rust","cpp")})
M.update(ROUTES=ROUTES,PINS=PINS,sources=sources,load=bind(M["load"],ROUTES=ROUTES))
measure=bind(M["run"],HERE=HERE,PINS=PINS,ROUTES=ROUTES,sources=sources,load=M["load"])
C=load("check_fast.py")
verify=bind(C["verify"],M=dict(M,PINS=NEW))
A=load("ablate.py")
ablate=bind(A["run"],M=M,MODES=tuple(PINS))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest="command",required=True)
    drivers={"measure":measure,"verify":verify,"ablate":ablate}
    for task,extra in (("measure",("compare","originals","previous","scan","driver","baseline")),
                       ("verify",("scan","results","compiler","driver","agent")),("ablate",("results",))):
        child=sub.add_parser(task)
        for name in ("native","root","flow","output",*extra):
            child.add_argument("--"+name,type=Path,required=True)
        if task=="measure":
            child.add_argument("--cpus",type=int,nargs=2,required=True)
    args=vars(p.parse_args())
    drivers[args.pop("command")](**args)
