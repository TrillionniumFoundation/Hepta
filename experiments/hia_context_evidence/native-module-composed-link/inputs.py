"""Only frozen Core pages, never a user-selected object or plan."""
from pathlib import Path
import argparse
from hashlib import sha256
import json
import sys

HERE=Path(__file__).resolve().parent
INV="1486a560433974bc243c750f90e9b380e776d5bfc27407366bb4b2a46bd2b2dc"


def need(ok,why):
    if not ok:
        raise ValueError(why)


def sha(raw):
    return sha256(raw).hexdigest()


def wire(doc):
    return json.dumps(doc,sort_keys=True,separators=(",",":"),allow_nan=False).encode()


def inventory(path):
    path=path.resolve(strict=True)
    raw=(path/"SHA256SUMS").read_bytes()
    need(sha(raw)==INV,"composition inventory")
    for line in raw.decode().splitlines():
        digest,key=line.split("  ")
        item=path/key
        need(item.resolve()==item and sha(item.read_bytes())==digest,"composition dependency")
    sys.path.insert(0,str(path))
    return json.loads((path/"audit.json").read_bytes())


def context():
    early=argparse.ArgumentParser(add_help=False)
    early.add_argument("--composition-dir",type=Path,default=HERE.parent/"native-module-composition")
    early.add_argument("--inventory-only",action="store_true")
    opts,rest=early.parse_known_args()
    prior=inventory(opts.composition_dir)
    import source
    args=source.cli().parse_args(rest)
    args.inventory_only=opts.inventory_only
    c=source.setup(args)
    need(prior["checkout"]==c.parent.CHECKOUT and not prior["combined_verified_program_issued"],"reference")
    import common
    c.elf=common.load(args.hand_dir/"combine.py")
    return args,c,prior


def cases(args,c,prior):
    import offline,compose,exercise,build
    raw,pages=offline.load()
    yield "general",raw,pages,(150,160),"handoff"
    owner,text=build.parts(c)
    checked,_=build.build(c,owner,text)
    need(checked.sha256==exercise.CORE,"compact control identity")
    pages=[wire(p) for p in compose.project(checked.as_dict(),(134,84))]
    yield "control",checked.canonical_bytes,pages,(134,84),"source_pair"


def replay(raw,pages,sizes,entry,reference):
    import compose
    from abi import Roots
    roots=Roots()
    observed,_,rows=compose.analyze(raw,pages,sizes,entry,[roots,roots])
    for k,v in observed.items():
        need(reference[k]==v,"independent composition "+k)
    docs=[compose.snapshot(p) for p in pages]
    return docs,rows,roots


def emit(raw,entry):
    from hepta.hia_program import verify_program
    from hepta.hia_program_native import emit_program_machine
    accepted=verify_program(raw)
    need(accepted.canonical_bytes==raw and accepted.structured_bytes is None,"admitted page")
    manifest=((entry,16384),) if entry else ()
    image=emit_program_machine(accepted,foreign_buffer_exports=manifest)
    need(image.sha256==sha(image.object_bytes) and image.core_sha256==sha(raw) and
         image.machine_plan_sha256 is None and image.foreign_buffer_exports==manifest,"direct object")
    return image
