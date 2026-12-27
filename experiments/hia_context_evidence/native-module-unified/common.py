"""Pin the prior two-stage experiments without running either endpoint."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import runpy
from types import SimpleNamespace

HERE=Path(__file__).resolve().parent
HAND="02746b61461f63cf7e45387ce41a11cbb558564389b6db3d139f26baef6d3d50"


def need(ok,why):
    if not ok:
        raise ValueError(why)


def sha(b):
    return sha256(b).hexdigest()


def compact(obj):
    return json.dumps(obj,allow_nan=False,sort_keys=True,separators=(",",":")).encode()


def pretty(doc):
    return (json.dumps(doc,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()


def cli(checkout=True):
    parser=argparse.ArgumentParser()
    parser.add_argument("--verbose",action="store_true")
    for key,name in (("source","native-module-source"),("frame","native-module-frame"),("pair","native-link-pair"),
                    ("admit","native-module-admit"),("hand","native-module-handoff")):
        parser.add_argument("--"+key+"-dir",type=Path,default=HERE.parent/name)
    if checkout:
        parser.add_argument("--checkout",type=Path,required=True)
    return parser


def load(path):
    return SimpleNamespace(**{k:v for k,v in runpy.run_path(str(path)).items() if not k.startswith("_")})


def support(args):
    root=args.hand_dir.resolve(strict=True)
    raw=(root/"SHA256SUMS").read_bytes()
    need(sha(raw)==HAND,"handoff inventory")
    for line in raw.decode().splitlines():
        pin,name=line.split("  ")
        p=root/name
        need(p.resolve()==p and sha(p.read_bytes())==pin,"pinned dependency")
    runner=load(root/"run.py")
    proj,_,_,trials,identity=runner.inputs()
    info=proj.support(args)
    return runner,proj,trials,identity,info


def setup(args):
    runner,proj,trials,identity,info=support(args)
    trial,engine,driver,pack,*_=info
    parent=pack[5]
    h=parent.setup(args)
    return SimpleNamespace(h=h,info=info,pack=pack,runner=runner,project=proj,trials=trials,identity=identity,
                           trial=trial,engine=engine,driver=driver,parent=parent)


def stage(ctx,index):
    program,meta=ctx.engine.build(index,ctx.h,ctx.driver,ctx.pack)
    need(program.sha256==ctx.identity["owner_cores"][index],"owner identity")
    return program.as_dict()
