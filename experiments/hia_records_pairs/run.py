"""Bind the prior command and reader studies to whole-word Core variants."""
import argparse
from hashlib import sha256
from pathlib import Path
import runpy


HERE=Path(__file__).resolve().parent
PRIOR=HERE.parent/"hia_records_thread"
RUNNER="f12ede4ac8e64aa0994e0a318a01c6e996e866c8884ee9d5a5c736bd8373c672"
if sha256((PRIOR/"run.py").read_bytes()).hexdigest()!=RUNNER:
    raise ValueError("reader runner")
R=runpy.run_path(str(PRIOR/"run.py"))
bind,load=R["bind"],R["load"]
NEW={
    "paren":("23b0122718554f9f3b49fc635cd398cd6fa5e540572acef82ab6c937d9b366a0",
            "631d50bc2d014f7daa232b1d8eb7ec56bb43f59a82b45b04b2d90d293e80838f"),
    "names":("e760840a4f9cb755823559183a87cdc68c8e6445b58f84da0a34bd36fda44b33",
            "90d8d397ef93b4ed7e475b31ab6223a0fdd76cb74b9f7a2de6fe96cbfc868f99"),
    "paired":("11fe2739202652d88903888b4436198d1044cb9ed9600e855eb3931e0dce1e7b",
            "6abb1f665b460efd08fc1f74b40645378fa98289b435fe5c178189d176df2d8d"),
    "short":("42b483020fc3faac899122b2e36ce988e2fe7da43e6055f8c08c7a6cda411858",
            "de5b5729ec0481018a135045a3bf2f05332be1c2f4a1beb642dc2b6a7c17dd8a"),
    "both":("442d029f028c5d9422d35d5716685f1e47aa5f8af9f53c0e83bff0a265c6973c",
            "04a53ae503f6de67214e8b1f6ef27aa089763bf635aff4484571a4da370ad993"),
}
PINS={"regular":R["NEW"]["regular"],**NEW}
ROUTES={name:("plan_fused",name,"lanes_short","writer_opt")
        for name in ("regular","paren","paired","both")}
ROUTES.update({k:R["ROUTES"][k] for k in ("rust","cpp")})


def sources():
    return {k:sha256((HERE/k).read_bytes()).hexdigest() for k in ("generate.py","run.py")}


M=load("measure_fast.py")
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
