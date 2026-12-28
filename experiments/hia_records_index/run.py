"""Bind the prior command and reader studies to inlined HIA reader variants."""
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
    "digits":("685975530c3c26dfe1022b539931169963fd87d983ff1ead03f2373aba215b16",
            "65e6e0b3a60ff01b29b0fbe9808c6a8b99bf7132343d35c1ae14ee34f4014efd"),
    "index":("b1a7aa9b892f6401ce463b8209126f3b7b8c3c2be24fbbd946c4c9ff73592f7a",
            "9a78a8675e5b05413ad1fc24e2403a9f0a1886843e69e2329b0db3f2e92e088c"),
    "inline":("ccc6919dbc2b5753cad2f66416d07696756a470f684dbec4241b97ae50d330b4",
            "2aecc0ebf9b358f44d6d9d5093f36533463f04db0f6bab8668a24cc87dcb61b3"),
    "lines":("fcb45f572a9dff9345a873b624071a8bd794b3229486db83efb6c2edad0f2efc",
            "655f75f5fc3551d008bfe4d3973e42b045d4d8a5e7b60457c557f47c8b3c9893"),
    "combo":("6ea76a7c739706bd355dff8f5711f2ff257265c6032fc94df3419ec9e2e47150",
            "a9c579fcc659a36b357aeeda87775808dc7179906b8d13dc25f966315f286a0d"),
}
PINS={"types":("76011b1b5fab7a014737f68f567c5d137f40f056af154b78e5308cb6d205561d",
                "5734ee3b0aeccb95af991d0496917bb7f61a4a10fa627996658e8370fe3f96c5"),**NEW}
ROUTES={name:("plan_fused",name,"lanes_short","writer_opt")
        for name in ("types","index","inline","combo")}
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
