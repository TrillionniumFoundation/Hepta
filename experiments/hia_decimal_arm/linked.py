"""Decode the recorded PIE as inert data, independently checking all linked symbols."""
from argparse import ArgumentParser
from pathlib import Path
import json
import sys
from collections import Counter

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from manifest import digest,require
from inspect_link import inspect
from decode import decode


def review(image):
    build=json.loads((HERE/"results/decimal-411-1/build.json").read_bytes())
    require(build==json.loads((HERE/"results/decimal-411-2/build.json").read_bytes()),"different builds")
    _,_,symbols=inspect(image,build)
    evidence=json.loads((HERE/"results/verified.json").read_bytes())
    results={}
    for key,(pc,code) in symbols.items():
        if key in evidence["code"]:
            require(dict(bytes=len(code),sha256=digest(code))==evidence["code"][key],"object drift")
        rows=list(decode(code))
        ops=Counter(row.split()[0] for row in rows)
        require(not any(ops[k] for k in ("br","blr","adrp","adr")),"unexpected dispatch or table")
        if key=="hia_stock":
            stock=evidence["metadata"]["hia_stock"]
            require(digest(code[64:-4])==stock["arm_text"] and len(code)-68==stock["arm_bytes"] and
                    rows[0]==f'b #{stock["offset"]+64}' and rows[-1]=="brk #0","different official body")
            require(ops["strb"]==12 and ops["bl"] and ops["ldrb"],"missing output path")
        else:
            require(ops["str"] and ops["stur"] and ops["ldrb"] and ops["madd"] and not ops["bl"],
                    "missing conversion path or out-of-line helper")
        for i,row in enumerate(rows):
            if row.startswith(("b.","b ","bl ","cbz ","cbnz ","tbz ","tbnz ")):
                target=4*i+int(row.rsplit("#",1)[1])
                require(0<=target<len(code) and not target%4,"branch outside closed code")
        results[key]=dict(bytes=len(code),body_sha256=digest(code),opcodes=ops)
    return dict(sha256=build["sha256"],entries=results)


if __name__=="__main__":
    p=ArgumentParser()
    p.add_argument("--image",type=Path,required=True)
    print(json.dumps(review(p.parse_args().image),indent=2,sort_keys=True))
