# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Read all fixed arithmetic bodies back from native ELF, Mach-O and COFF in memory."""
import json
from pathlib import Path
import re
from struct import pack,unpack_from
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from cold import SIGNED,digest,need,invoke
from compare import TARGETS,PREFIX,checked,text


def body(data):
    if data.startswith(b"\x7fELF"):
        return text(data)
    if data.startswith(b"\xcf\xfa\xed\xfe"):
        n,offset = unpack_from("<QI",data,144)
        need(data[104:110] == b"__text","Mach section")
    elif data.startswith(b"\x64\xaa"):
        n,offset = unpack_from("<II",data,36)
        need(data[20:25] == b".text","COFF section")
    else:
        raise ValueError("unrecognized fixed format")
    need(len(data) >= n+offset,"section bounds")
    return data[offset:offset+n]


def inspect(host):
    checked(host,SIGNED)
    programs = json.loads((HERE/"demo.json").read_bytes())["programs"]
    example = (HERE/"add.hia.inc").read_bytes()
    rows = {}
    for opcode,receipt in programs.items():
        raw = example.replace(b"int.add.wrap",opcode.encode())
        core = invoke(host,b"to-core\n"+raw)
        need(digest(raw) == receipt["v2"] and digest(core) == receipt["core"],"program")
        for i,target in enumerate(TARGETS):
            obj = invoke(host,PREFIX+target.encode()+b"\n"+core)
            need(digest(obj) == receipt["objects"][target],"object identity")
            code = body(obj)
            rows[(opcode,i)] = code
    return rows


def verify(host):
    models = (HERE/"Arithmetic.lean").read_text()
    groups = {}
    for name,words in re.findall(r"^def (\w+) : List Nat := \[(.+?)\]$",models,re.M):
        groups[name] = [int(w,0) for w in words.split(",")]
    ops = dict(zip(("int.add.wrap","int.sub.wrap","bit.xor"),groups["opcodes"]))
    raw = inspect(host)
    need(len(raw) == 15,"body count")
    summary = {}
    for (op,i),code in raw.items():
        abi = ("linux","framed","framed","framed","windows")[i]
        expected = (groups[abi+"Head"]+groups["inputs"]+[ops[op]]+
                    groups["output"]+groups[abi+"Tail"])
        need(code == pack("<%dI"%len(expected),*expected),("body",op,i))
        summary.setdefault(abi,{})[op] = digest(code)
    return dict(forms=summary,bodies=len(raw),words=sum(map(len,raw.values()))//4,
                distinct=len(set(raw.values())),proof=digest(models.encode()),executions=0)


if __name__ == "__main__":
    print(json.dumps(verify(Path(sys.argv[1]).resolve(strict=True)),indent=2,sort_keys=True))
