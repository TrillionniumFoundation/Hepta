"""Assemble the two independent HIA programs, keeping all owner functions pinned."""
import hashlib
import json
from pathlib import Path
import re
import runpy
from types import SimpleNamespace

HERE=Path(__file__).resolve().parent
SOURCE="ed140cc9e010c0d7c6628367947f09cbeefaa27ddbab5fb5ae19d7ed44553c1d"
UPSTREAM={
    "assembly_core_frontend":("645052056e0678a871a88e35fe2423c7ab06530bb4a30e95668e7445fd08fc2e",
                              "04a3d85a3a0224ec41f7375bbb5adf49d8b04848d886a2a59258309201b6c4e7",38),
    "core_workspace_materialize":("3b330686c996af4f5f9703f6f1a9a3cde2204213ed7c2961c509f94c77d7b79c",
                                  "3ba56f50830990423586a6a3d4602fe725d53ee5ea70e9097f9ee915dec5f5c2",84),
    "core_admission":("24feca81c641dadd527b09826e89d9f906386cadfdfe24d72ea5d4ccf5b5aab3",
                      "27d688bece6e02ac75d68480abb8ee1b577f0418b490d7052c5728ea15438103",76)}
ENTRIES=("source_pair","gated_pair")
def need(ok,label):
    if not ok:
        raise ValueError(label)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def load(args):
    root=args.source_dir.resolve(strict=True)
    pins=(root/"SHA256SUMS").read_bytes()
    need(sha(pins)==SOURCE,"source inventory")
    for line in pins.decode().splitlines():
        digest,name=line.split("  ")
        path=root/name
        need(path.resolve()==path and sha(path.read_bytes())==digest,"source identity")
    driver=SimpleNamespace(**{k:v for k,v in runpy.run_path(str(root/"run_source.py")).items() if not k.startswith("_")})
    return driver,driver.bind(args)


def nodes(x):
    if type(x) is dict:
        return 1+sum(nodes(v) for v in x.values())
    if type(x) is list:
        return 1+sum(nodes(v) for v in x)
    return 1


def build(stage,h,driver,pack):
    from hepta.hia_agent_assembly import _parse_assembly_document,assemble_program
    from hepta.hia_program import verify_program
    lib,fp,pp,local,examples,parent,*_=pack
    inherited=driver.assemble(h,pack).as_dict()["functions"]
    owners={}
    def component(name,prefix):
        pin,core,n=UPSTREAM[name]
        raw=parent.read(h/"examples"/"hia_bootstrap"/(name+".hepta"),pin)
        checked=assemble_program(raw)
        fns=checked.as_dict()["functions"]
        need(checked.sha256==core and len(fns)==n,"original component")
        owners[name]=dict(core=core,functions=n,nodes=nodes(checked.as_dict()))
        for fn in fns:
            fn["name"]=prefix+fn["name"]
            for block in fn["blocks"]:
                for op in block["ops"]:
                    if op["op"]=="call":
                        op["attrs"]["function"]=prefix+op["attrs"]["function"]
        return fns
    if stage==0:
        frame=fp["frame.hepta"].split(b"\nfn make_frames(",1)[0].split(b"\n",1)[1]
        equal=pp["pair.hepta"].split(b"\nfn equal_bytes(",1)[1].split(b"\nend\n",1)[0]
        raw=(HERE/"workspace.hepta").read_bytes()+b"\n"+(HERE/"fragments.hepta").read_bytes()
        glue=local["source.hepta"]+b"\n"+frame+b"\nfn equal_bytes("+equal+b"\nend\n"+raw.split(b"\n",1)[1]
        doc=_parse_assembly_document(glue)
        f=doc['functions']
        need(f[:5]==inherited[:5] and f[5:9]==inherited[26:30] and
             f[9]==next(x for x in inherited if x["name"]=="equal_bytes"),"inherited prefix")
        f.extend(inherited[5:26])
        f.extend(component("assembly_core_frontend","parse_"))
        f.extend(component("core_workspace_materialize","materialize_"))
    else:
        from hepta.hia_core_admission_native import scratch_sizes
        need(scratch_sizes(16376)==(1933080,475024),"scratch sizes")
        doc=_parse_assembly_document((HERE/"gate.hepta").read_bytes())
        f=doc["functions"]
        f.extend(component("core_admission","admit_"))
        f.extend(inherited)
    checked=verify_program(doc)
    need(f==checked.as_dict()["functions"],"whole identity")
    return checked,dict(functions=len(f),nodes=nodes(doc),sha256=checked.sha256,owners=owners,
                        source_controller=driver.CORE,entry=ENTRIES[stage])
