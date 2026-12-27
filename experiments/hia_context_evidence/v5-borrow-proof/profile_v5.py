"""Fixed v5 source/ABI contracts. Standard-library helpers only."""
from hashlib import sha256
import json
import os
from pathlib import Path
import runpy
import sys

HERE = Path(__file__).resolve().parent
HEAD = "1f4cca1f35bd5ee2b93d5c3d8b9e92b676192636"
TREE = "d575e448f791cbcc9763efabc61051bbc4a50575"
INVENTORY = "a3bf4a400aa24c16c18a28a8d0a6bc3b28d27b84a433bc065cdf0754c38e81de"
HELPER = "24d88246cac15b63ec93203cf8789742cd801f7dc12c335aba81becddbbd1a87"
SOURCES = {
    "length":"16409b5d254114c53e040ff101c2e090194215c5518fa56aea4715b3d07089de",
    "read_byte":"2f3f7eb3fcd2b35be7faa56f49ae4892fc8eeb4ff996ec19efa52a23c0086635",
    "lookup":"b4c430282a9d79449f309520b51f719fffe32052e67c4482f8ef76e885af0b19",
    "update_byte":"17538523181617e00a8b04b049471d111903e7606b818764cefb54cf4c28bbe3",
    "word_access":"9645aed1bcfb05cc3c3e0716a8f1057721c6dfff3bbd9b222b00c815a6b9fe91"}
# extent, supplied-ELF Safe Core profile, optional r8 placement
CASES = {"length":(1024,3,"n"),"read_byte":(64,2,"index"),"lookup":(64,3,"index"),
         "update_byte":(4096,2,"index"),"word_access":(32,3,None)}


def require(value,reason):
    if not value:
        raise ValueError(reason)


def digest(raw):
    return sha256(raw).hexdigest()


def read(path,pin=None):
    require(path.is_file() and not path.is_symlink() and path.stat().st_size<=2**20,"fixed regular file")
    raw = path.read_bytes()
    require(0<len(raw)<=2**20 and (not pin or digest(raw)==pin),"file identity: "+path.name)
    return raw


def source(name):
    return read(HERE/(name+".hepta"),SOURCES[name])


def bundle(obj):
    return (json.dumps(obj,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()


def decode(data):
    obj = json.loads(data)
    require(bundle(obj)==data,"canonical report")
    return obj


def scripts(*names):
    return {name:digest(read(HERE/name)) for name in names}


def setup(args):
    require(sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode and __debug__,"use -I -B -S")
    require(not any(v and k.startswith(("HEPTA_","HIA_")) for k,v in os.environ.items()),"unset selectors")
    for k in list(os.environ):
        if k.startswith("GIT_"):
            del os.environ[k]
    os.environ.update(GIT_OPTIONAL_LOCKS="0",GIT_NO_LAZY_FETCH="1",GIT_ALLOW_PROTOCOL="",
                      GIT_NO_REPLACE_OBJECTS="1",LC_ALL="C",PATH="/usr/bin:/bin")
    root = args.checkout.resolve(strict=True)
    helper = root/"tools"/"hia_core_source_identity.py"
    read(helper,HELPER)
    state = runpy.run_path(str(helper))["_source_state"]
    def guard():
        live = state()
        table = json.dumps(live["files"],sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()
        require(live["head"]==HEAD and live["tree"]==TREE and not live["status"]
                and len(live["files"])==4611 and digest(table)==INVENTORY,"clean checkout and inventory")
    guard()
    sys.path.insert(0,str(root))
    sys.path.append(str(args.solver_dir.resolve(strict=True)))
    from tools import hia_plan_text as m
    require(Path(m.__file__)==root/"tools"/"hia_plan_text.py","tool identity")
    return m,guard


def edited(data,var,alignment=1):
    new = (data.replace(b"r10 r11",b"r11 r10").replace(b"movabs",b"mov32_if_exact")
           .replace(b"imm32",b"imm8_if_exact").replace(b"select branch",b"select cmov_scalar")
           .replace(b"align 1\n",f"align {alignment}\n".encode()))
    if var:
        old = f"place {var} stack\n".encode()
        require(new.count(old)==1,"placement")
        new = new.replace(old,f"place {var} r8\n".encode())
    return new
