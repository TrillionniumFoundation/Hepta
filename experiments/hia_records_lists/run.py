"""Bind the prior command and reader studies to HIA compact list variants."""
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
    "types":("76011b1b5fab7a014737f68f567c5d137f40f056af154b78e5308cb6d205561d",
            "5734ee3b0aeccb95af991d0496917bb7f61a4a10fa627996658e8370fe3f96c5"),
    "suffix":("c41f9a9c5c9b2fdd7814190912b1e78fee173c41b096a1ef71a34d9ef137f967",
            "01599e1e71f47f08ab8cc0e8e02c080debf88289bdb78170b28bb8e5a64aaad2"),
    "tokens":("1d348f4451dec29393b5067e3c2859a13f76226d5c1945905632376c67625705",
            "7b5ceae7539fbf5317a3c83ad9b66a26507cd1c98ed55558671ef2a0451725ea"),
    "join":("e83b91ca845790c3b8fe18b34174892c68d288b1c0a13aa3d0205a1f1714f01b",
            "80c1a08308aa3baf0609c2dec6e84dec4b3f649076e63d132859c0e519a3ae67"),
    "aligned":("d8bb3cee2251dc3b149f5deafc5b8bc605c8a4d7c5bd84eea5be394543714473",
            "c4b733f98038bd8eef8cfb53daa2a664e4426be4a20501cea1645e9dbcfce090"),
}
PINS={"paired":("11fe2739202652d88903888b4436198d1044cb9ed9600e855eb3931e0dce1e7b",
                "6abb1f665b460efd08fc1f74b40645378fa98289b435fe5c178189d176df2d8d"),**NEW}
ROUTES={name:("plan_fused",name,"lanes_short","writer_opt")
        for name in ("paired","types","suffix","join")}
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
