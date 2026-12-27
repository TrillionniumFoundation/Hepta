"""Read-only binding of the compiler, previous experiments and HIA source."""
import argparse
import json
import os
import sys
from hashlib import sha256
from pathlib import Path

HERE=Path(__file__).resolve().parent
VM_LIMIT=10_000_000
HEAP_LIMIT=16<<20
PAGE=1<<20
ENTRY="resume_pages"
BASE="1efbe7c5c30a7445ddff79848d430e2fa9f8d24110bd4399190bb8a72df65286"
CORE="80f0658911db4678800308f4a5fb54e8907e51869ba76423aa17808de0c436e7"
ADAPTER="56755717acafe877b315d5b5ab63d1e7ceb4a7160b5cece77e73b571d8f1c6f1"
COMPILER=dict(head='0785eef9cebb818efdf88cfb31617acaeb839466',tree='cf26f75b1d3b3946e9583a62af6a685a739868b2',
              files=4611,file_inventory_sha256='34eb1ee7f889a242effa1b5461b7be4f476e551b4ad2d4b217e2cfd778aa61af')
PINS=dict(resume="b8501dab9d15362fe3b3152704cbe056b91d258c3b36e17462418c7bff421c6d",
          facts="60a3c361c52bdd26a2cf8087c4018345b3db68faf4d6c8c4e13f7efe4a9fdf9a",
          partition="54665fc1d910e1dd11061c8deabea19048b52ccf6d3c6544773f084b78595810",
          composition="1486a560433974bc243c750f90e9b380e776d5bfc27407366bb4b2a46bd2b2dc",
          handoff="02746b61461f63cf7e45387ce41a11cbb558564389b6db3d139f26baef6d3d50",
          **{"composed-link":"f69663b789392146cbb498972f0864ad8dd14fde44338cb55f8a194a23f3211e"})

def need(ok,why):
    if not ok:
        raise ValueError(why)

def sha(data):
    return sha256(data).hexdigest()

def checked(raw,pin,label):
    need(sha(raw)==pin,label)
    return raw

def folder(base,k):
    return base/("native-module-"+k)

def bind(root):
    need(sys.flags.isolated and sys.dont_write_bytecode and __debug__,"use -I -B")
    need(not any(k.startswith(('HIA_', 'HEPTA_')) for k in os.environ),"clean compiler settings")
    os.environ.update(PATH="/usr/bin:/bin",LC_ALL="C",GIT_NO_LAZY_FETCH="1",GIT_OPTIONAL_LOCKS="0",GIT_NO_REPLACE_OBJECTS="1")
    root=root.resolve(strict=True)
    for k,d in PINS.items():
        parent=folder(root,k)
        inv=checked((parent/"SHA256SUMS").read_bytes(),d,k)
        for line in inv.decode().splitlines():
            digest,name=line.split("  ")
            child=parent/name
            need(child.resolve()==child and child.parent==parent,"flat inventory")
            checked(child.read_bytes(),digest,k+" "+name)
    return root

def verify():
    from tools.qualify_hia_capability_trace import checkout_identity
    sources=('hepta/hia_program_native.py','hepta/hia_native_byte_abi.py','hepta/hia_program_runtime.py',
             'hepta/hia_program.py','hepta/hia_agent_assembly.py')
    need(checkout_identity(COMPILER["head"],required_sources=sources)==COMPILER,"pinned clean backend")

def parser():
    p=argparse.ArgumentParser()
    p.add_argument("--checkout",type=Path,required=True)
    p.add_argument("--evidence-root",type=Path,default=HERE.parent)
    return p

def setup(args):
    e=bind(args.evidence_root)
    sys.path.insert(0,str(args.checkout.resolve(strict=True)))
    verify()
    for name in ("resume","partition","composition","composed-link","handoff"):
        sys.path.insert(1,str(folder(e,name)))
    from hepta.hia_agent_assembly import assemble_program
    from hepta.hia_program import verify_program
    initial=(folder(e,"resume")/"resume.hepta").read_bytes()
    for k in ("facts","partition"):
        initial+=(folder(e,k)/(k+".hepta")).read_bytes().split(b"\n",1)[1]
    original=assemble_program(initial)
    need(original.sha256==BASE,"unwrapped controller")
    source=initial.replace(b"hia-asm.v1",b"hia-asm.v2",1)+checked((HERE/"adapter.hepta").read_bytes(),ADAPTER,"adapter")
    controller=assemble_program(source)
    need(controller.sha256==CORE==verify_program(controller.canonical_bytes).sha256,"unmodified Core verifier")
    f=controller.as_dict()["functions"]
    need(f[:46]==original.as_dict()["functions"] and [x["name"] for x in f[46:]]==[ENTRY,"place_chunk"],"prefix")
    return e,original,controller,source
