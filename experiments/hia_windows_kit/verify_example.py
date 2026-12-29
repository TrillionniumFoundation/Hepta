"""Read an unpacked Windows sample and verify the exact two libraries without executing them."""
from __future__ import annotations

import argparse
from hashlib import sha256
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from windows_check import read_library, need, X64, ARM64, TARGETS

MATERIAL = {
    "include/HIACombine.h":"d94b20804abcd47ee906c5669ce853d5cdad0859db64b0f32427be397b3e0371",
    "examples/client.c":"7924d0e26eb8008b8c37fa49985da287e6936146b0bd5761a02fd2cfe4054491",
    "examples/client.cpp":"9d7e262f48548456a7cfc9e5cfd3276fd1d8523fb338b676f9e841c635af10b5",
    "examples/sum.hepta":"9e0decfd4502c490cc746773baae2c32479d8832abf3b22020959cddfb6ca00d",
}
LIBRARIES = {
    X64:"5c90a33d449e486270b0e2160126bf2469e8e7ab0f3536fe07371feef6ae883c",
    ARM64:"842f5f410cf0c73d03ed909e552a0bdfa03b826e8e0e3bb2382047dfb8f7a162",
}
BODIES = {X64:bytes.fromhex("89c8 01d0 0fb6c0 c3"),ARM64:bytes.fromhex("0000018b 001c4092 c0035fd6")}


def validate(files):
    for name,digest in MATERIAL.items():
        need(sha256(files[name]).hexdigest()==digest,"example "+name)
    for machine,(part,_) in TARGETS.items():
        lib = files["lib/"+part+"/HIACombine.lib"]
        obj,body = read_library(lib,machine)
        need(obj==files["obj/"+part+"/combine.obj"] and body==BODIES[machine],"exact sum object")
        need(sha256(lib).hexdigest()==LIBRARIES[machine],"fixed library identity")


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder",nargs="?",type=Path,default=HERE)
    args = parser.parse_args()
    names = list(MATERIAL)
    for part,_ in TARGETS.values():
        names += ["lib/"+part+"/HIACombine.lib","obj/"+part+"/combine.obj"]
    validate({name:(args.folder/name).read_bytes() for name in names})
    for machine,digest in LIBRARIES.items():
        print(digest,TARGETS[machine][1])
