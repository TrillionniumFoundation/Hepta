"""Bundle validated example files, the small offline checker and usage notes."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from verify_example import archive, digest, verify, need


def package(blob):
    verify(blob)
    sample = json.loads((HERE/"example.json").read_bytes())
    need(sample["example"]["sha256"]==digest(blob),"sample identity")
    files = {k:(HERE/k).read_bytes() for k in
             ("client.c","client.m","client.swift","verify_example.py","apple_check.py","example.json")}
    for name,check in sample["clients"].items():
        need(digest(files[name])==check,"same client")
    for name in ("verify_example.py","apple_check.py"):
        need(digest(files[name])==sample["scripts"][name],"same offline checker")
    files["HIACombine.xcframework.zip"] = blob
    files["sum.hepta"] = (HERE.parent/"hia_assembler_android/sum.hepta").read_bytes()
    need(digest(files["sum.hepta"])==sample["input"]["sha256"],"input")
    files["README.md"] = (HERE/"USAGE.md").read_bytes()
    return archive({"HIA-Apple-Combine/"+k:data for k,data in files.items()})


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("xcframework",type=Path)
    parser.add_argument("output",type=Path)
    args = parser.parse_args()
    with args.xcframework.open("rb") as f:
        data = package(f.read(65536))
    with args.output.open("xb") as f:
        f.write(data)
    print(digest(data),len(data))
