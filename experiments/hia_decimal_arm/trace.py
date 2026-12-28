"""Independent whole-corpus execution census for the local Arm fixtures."""
from argparse import ArgumentParser
from base64 import b64decode
from pathlib import Path
from collections import Counter
import ctypes as ct
import subprocess
import tempfile
import json
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from validate import Arm,corpus,LIMIT,digest,require,body
from manifest import snapshot
from decode import decode
import unicorn


class Counters(ct.Structure):
    _fields_=[("at",ct.c_uint64*4096)]
    _fields_+=[(key,ct.c_uint64) for key in ("read_stack","write_stack","read_src","read_spans","write_out","entries")]
    _fields_+=[(key,ct.c_uint8*LIMIT) for key in ("src","spans","out")]


def hooks(tmp):
    path=Path(unicorn.__file__).resolve().parent
    so=tmp/"hooks.so"
    subprocess.run(["gcc","-Wall","-Wextra","-Werror","-O3","-std=c11","-shared","-fPIC","-I",path/"include",
                    HERE/"hooks.c",path/"lib/libunicorn.so.2","-o",so],check=True)
    lib=ct.CDLL(str(so))
    lib.attach.argtypes=[ct.c_void_p,ct.POINTER(Counters)]
    lib.verify.argtypes=[ct.POINTER(Counters),ct.c_void_p,ct.c_uint,ct.c_int]
    return lib


def audit(tmp,raw):
    snapshot(tmp)
    lib=hooks(tmp)
    ref=json.loads((HERE/"results/verified.json").read_bytes())
    require(digest(raw)==ref["objects_sha256"],"changed object set")
    entries={}
    for name,record in json.loads(raw)["objects"].items():
        if not name.startswith("hia_"):
            continue
        code=body(b64decode(record["elf"],validate=True),name)
        cpu=Arm(code)
        stat=Counters()
        require(lib.attach(cpu.m._uch,ct.byref(stat))==0,"instrumentation failed")
        entries[name]=cpu,stat,code
    def check(src,spans,out,index):
        for name,(cpu,stat,_) in entries.items():
            cpu.check(src,spans,len(out),out,len(out)//12,False)
            require(lib.verify(ct.byref(stat),spans,len(spans),name=="hia_stock")==0,
                    f"read or write coverage mismatch {name}/{index}")
    results=corpus(check)
    require(results==ref["corpus"],"source inventory drift")
    checked={}
    for name,(cpu,stat,code) in entries.items():
        opcodes=Counter()
        instructions=list(decode(code))
        require(not any(stat.at[len(instructions):]),"execution beyond text")
        for i,op in enumerate(instructions):
            if stat.at[i]:
                opcodes[op.split()[0]]+=stat.at[i]
        checked[name]={key:getattr(stat,key) for key,_ in Counters._fields_[1:7]}
        metrics=checked[name]
        expected=results["digits"]+(results["rows"] if name=="hia_stock" else 0)
        require(metrics["entries"]==411 and metrics["read_src"]==expected and metrics["read_spans"]==8*results["rows"]
                and metrics["write_out"]==12*results["rows"],"wrong aggregate data access")
        metrics.update(text=digest(code),instructions=sum(opcodes.values()),opcodes=opcodes)
    return dict(guests=checked,oracle_sha256=results["sha256"],unicorn=unicorn.__version__,device_run=False)


if __name__=="__main__":
    p=ArgumentParser()
    p.add_argument("--objects",required=True,type=Path)
    with tempfile.TemporaryDirectory() as tmp:
        print(json.dumps(audit(Path(tmp),p.parse_args().objects.read_bytes()),indent=2,sort_keys=True))
