"""Rebuild direct and compiler controls. Reuse the fixed differential inputs and prior profile."""
import argparse
from base64 import b64encode
from pathlib import Path
import ctypes
import json
import subprocess
import sys
import tempfile

HERE=Path(__file__).resolve().parent
OLD=HERE.parent/"hia_read_arm"
sys.path[:0]=[str(HERE),str(OLD)]
import table_probe as old
from images import body,digest,require
from build import fixtures
from generate import ANDROID
import a64rust


def make(tmp,rustc):
    text,hia,plan=old.emit(tmp)
    trial=json.loads((OLD/"results/table.json").read_bytes())
    require(trial["object"]==digest(hia) and trial["text"]==digest(text),"different HIA profile")
    previous=fixtures()
    data=json.loads((ANDROID/"objects.json").read_bytes())
    for k in ("hia_scalar","rust_scalar"):
        del data["objects"][k]
    rust,profile=a64rust.build(tmp,rustc)
    for k,obj,info in (("hia_table",hia,{"plan":plan}),("rust_table",rust,{"rust":profile})):
        data["objects"][k]={"elf":b64encode(obj).decode(),"sha256":digest(obj),
                           "text_sha256":digest(body(obj,k)),**info}
    for key in ("hia_neon","rust_swar"):
        require(data["objects"][key]["sha256"]==digest(previous[key]),"changed control")
    raw=(json.dumps(data,sort_keys=True,indent=2)+"\n").encode()
    return raw,rust,profile


class Controls:
    def __init__(self,tmp,rustc,text):
        from emulate import Machine
        self.cpu=Machine(text)
        subprocess.run([rustc,*a64rust.COMMON,"--emit=obj","rust_table.rs","-o",tmp/"host.o"],
                       cwd=HERE,check=True)
        link=tmp/"peers.so"
        subprocess.run(["g++","-std=c++17","-O3","-march=x86-64","-fPIC","-shared","-Wl,-z,defs",
                        HERE/"cpp_table.cc",tmp/"host.o","-o",link],check=True)
        self.dll=ctypes.CDLL(str(link))
        self.peers=[self.dll.rust_table,self.dll.cpp_table]
        for fn in self.peers:
            fn.argtypes=[ctypes.c_void_p,ctypes.c_uint64]
            fn.restype=ctypes.c_uint64

    def guards(self):
        limit=1<<20
        status=self.cpu.guards()
        for fn in self.peers:
            values=[fn(0,0),fn(0,1),fn(0,limit+1),fn(0,-1),fn(-1,1),fn(-limit,limit)]
            require(values==status,"control guards")
        return status

    def call(self,b,right):
        actual=self.cpu.call(b,right)
        for fn in self.peers:
            require(fn(b,len(b))==actual,"host mismatch")
        return actual

    def preserved(self):
        self.cpu.preserved()


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--rustc",type=Path,required=True)
    p.add_argument("--runtime",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True)
    args=p.parse_args()
    with tempfile.TemporaryDirectory(dir=HERE) as work:
        tmp=Path(work)
        raw,rust,info=make(tmp,args.rustc.resolve())
        c=Controls(tmp,args.rustc.resolve(),body(rust,"rust_table"))
        res={"profile":info,"guards":c.guards(),"objects_sha256":digest(raw),
             "cpp_source_sha256":digest((HERE/"cpp_table.cc").read_bytes())}
        res["groups"]=old.stream([c],json.loads((OLD/"results/verified.json").read_bytes()))
        res["runtime"]=old.cross(c,args.runtime)
        with args.output.open("xb") as f:
            f.write(raw)
        print(json.dumps(res,sort_keys=True,indent=2))


if __name__=="__main__":
    main()
