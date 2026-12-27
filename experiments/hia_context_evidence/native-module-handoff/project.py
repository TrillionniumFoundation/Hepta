"""Pin the two original HIA objects and build two checked supervisor projections."""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import runpy
from types import SimpleNamespace

HERE=Path(__file__).resolve().parent
PINS="909938283569e87c670b9f9c69c01dcd802d574c13e4a2559b63f60fbb133f0c"
SUPERVISOR="110bdf502379f60b84fc1eb925f95f19af00facc8ae41070bb08b71e906e08ca"
CONTRACT="2711fef5fc93e90028a217a5cb351ee9c1bef772d90d1c11145e33790103a4b3"


def sha(b):
    return sha256(b).hexdigest()


def need(ok,why):
    if not ok:
        raise ValueError(why)


def wire(obj):
    return json.dumps(obj,sort_keys=True,separators=(",",":"),allow_nan=False).encode()


def support(args):
    root=args.admit_dir.resolve(strict=True)
    raw=(root/"SHA256SUMS").read_bytes()
    need(sha(raw)==PINS and sha((HERE/"handoff.hepta").read_bytes())==SUPERVISOR,"pinned inventory")
    for line in raw.decode().splitlines():
        pin,name=line.split("  ")
        p=root/name
        need(p.resolve()==p and sha(p.read_bytes())==pin,"pinned dependency")
    readback=SimpleNamespace(**{k:v for k,v in runpy.run_path(str(root/"review.py")).items() if not k.startswith("_")})
    return readback.boot(args)


def project(args,h,info,stage):
    from hepta.hia_agent_assembly import assemble_program
    from hepta.hia_program import verify_program
    from hepta.hia_program_native import emit_program_machine
    trial,engine,driver,pack,*_=info
    actual,old=engine.build(stage,h,driver,pack)
    name=old["entry"]
    need(actual.sha256==trial.IDENTITIES[stage],"stage identity")
    evidence=json.loads((args.admit_dir/"reviewed.json").read_bytes())["native_builds"][stage]
    def emitted(program,entry):
        machine=emit_program_machine(program,foreign_buffer_exports=((entry,16384),))
        need(machine.core_sha256==program.sha256 and machine.implementation_sha256==evidence["implementation_sha256"]
             and machine.machine_plan_sha256 is None and machine.foreign_buffer_exports==((entry,16384),)
             and sha(machine.object_bytes)==machine.sha256,"emission")
        return machine
    original=emitted(actual,name)
    need(original.sha256==evidence["object_sha256"] and sha(original.text_bytes)==evidence["machine_text_sha256"],
         "unchanged stage object")
    contract=assemble_program((HERE/"handoff.hepta").read_bytes())
    need(contract.sha256==CONTRACT,"interface")
    doc=contract.as_dict()
    defs=doc["functions"]
    interface=defs[stage+1]
    owner=actual.as_dict()["functions"]
    need(len(owner)==(161,211)[stage] and owner[0]["name"]==name and
         {k:v for k,v in owner[0].items() if k not in {"name","blocks"}}==
         {k:v for k,v in interface.items() if k not in {"name","blocks"}},"matched signature and effect set")
    need(all(op["attrs"]["function"]!=name for f in owner for b in f["blocks"] for op in b["ops"]
             if op["op"]=="call"),"entry not reentrant")
    doc["module"]=("check_materialization","check_admission")[stage]
    defs[stage+1]=dict(owner[0],name=interface["name"])
    defs.extend(owner[1:])
    checked=verify_program(doc)
    need(checked.as_dict()==doc and defs[0]==contract.as_dict()["functions"][0],"projection")
    projection=emitted(checked,"handoff")
    need(projection.function_frames[stage+1][1]==original.function_frames[0][1] and
         projection.function_frames[3:]==original.function_frames[1:],"owner frame identity")
    meta=dict(stage=stage,owner_functions=len(owner),owner_core=actual.sha256,entry=name,
              projection_core=checked.sha256,projection_nodes=engine.nodes(doc),
              owner_object=original.sha256,projection_object=projection.sha256,
              implementation=original.implementation_sha256,contract=contract.sha256,supervisor_source=SUPERVISOR,
              owner_text=sha(original.text_bytes),projection_text=sha(projection.text_bytes),
              supervisor_function=sha(wire(defs[0])),owner_exports=original.exports,projection_exports=projection.exports,
              abi=[p["type"] for p in owner[0]["params"]],return_types=owner[0]["returns"],effects=owner[0]["effects"])
    return original.object_bytes,projection.object_bytes,meta


def paths(parser):
    for key,name in (("source","native-module-source"),("frame","native-module-frame"),
                     ("pair","native-link-pair"),("admit","native-module-admit")):
        parser.add_argument("--"+key+"-dir",type=Path,default=HERE.parent/name)
    parser.add_argument("--checkout",type=Path,required=True)
    return parser
