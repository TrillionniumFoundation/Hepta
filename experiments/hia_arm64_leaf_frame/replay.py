# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Generate and check Lean theorems using extracted code, never executable user input."""
import json
from pathlib import Path
from struct import pack
import subprocess
import sys

HERE = Path(__file__).resolve().parent
D = HERE.parent/"hia_arm64_reg_diagnostics"
sys.path[:0] = [str(HERE),str(D)]
from certify import HEADER,inspect,need,pin,prove,sha,statement


def cases(runtime):
    pin(D/"check.py","5eeb23757f70016a4d6fc328865c422d0eec3c5e0eee157bbfba03b0f3a4830e")
    import check
    for plan in check.examples():
        yield plan
    for pkg,stamp in (("hia_arm64_leaf_mcp","5e6df42af3a20796ae48146bb40af050ac292db0280d50a6ad0c3c7d581cc0d5"),
                      ("hia_arm64_shift_mcp","d0ebb3a8eb6158bd69f49e645b58f584bc467618d57009891f837823048feb71")):
        data = pin(runtime/"experiments"/pkg/"mac_plans.json",stamp)
        for plan in json.loads(data).values():
            yield plan.encode("ascii")
    for v in [65535,65536,65537,4294901760,4294901761,196607]:
        yield f"HIAREG02 1 lit{v}\nlit w0 {v}\nret\n".encode("ascii")
    yield b"HIAREG02 6 six\nadd w9 w4 w5\ncmp w9 w0\nsel.hi w0 w9 w1\nret\n"


def controls():
    ret = 0xd65f03c0
    add = 0x0b010000
    compare = 0x6b01001f
    even = 0x7200001f
    select = 0x1a810000
    return {
        "empty":(1,[]),"zero":(0,[ret]),"seven":(7,[ret]),
        "extra":(1,[ret,ret]),"missing":(2,[add]),
        "length":(2,[add]*257+[ret]),"undefined_operand":(1,[add,ret]),
        "undefined_test":(1,[compare,ret]),"uninitialized_split_literal":(2,[0x72a00009,ret]),
        "outside_destination":(2,[add+10,ret]),"missing_flags":(2,[select,ret]),
        "carry_after_test":(2,[compare,even,select+0x2000,ret]),
        "unsupported_condition":(2,[compare,select+0x4000,ret]),
        "unknown_word":(2,[0,ret]),"wrong_shift":(2,[add+0x8000,ret]),
        "unsupported_operand":(2,[0x110003e0,ret])
    }


def replay(lean,kit,runtime):
    rows = {}
    goals = [HEADER]
    objects = set()
    seen = {}
    seq = list(cases(runtime))
    need(len(seq)==80)
    assembler = kit/"hia-leaf"
    pin(assembler,"44bcfc9d2f71e64486380cfc5f2c03bea7c0e49381adc240a0488f8dc27c9b49")
    targets = ("aarch64-unknown-linux-gnu","aarch64-linux-android","arm64-apple-macos13",
               "arm64-apple-ios16.0","aarch64-pc-windows-msvc")
    for j,raw in enumerate(seq):
        group = []
        for i,name in enumerate(targets):
            p = subprocess.run(["/usr/bin/qemu-aarch64",assembler],input=name.encode()+b"\n"+raw,
                               capture_output=True,timeout=12,check=True)
            need(not p.stderr)
            n,text,meta = inspect(kit,i,raw.decode("ascii"),p.stdout)
            need(meta["target"]==name)
            if (n,text) not in seen:
                goals.append(statement(n,text,len(seen)))
                seen[n,text] = len(seen)
            objects.add(meta["object"])
            group.append((meta["offset"],meta["object"]))
            if i==0:
                first = n,text
            need(first==(n,text))
        rows[j] = dict(plan=meta["plan"],arity=n,body=seen[n,text],export=meta["export"],
                       text=sha(text),words=len(text)//4,targets=group)
    for n,words in controls().values():
        goals.append(statement(n,b"".join(pack("<I",w) for w in words),negative=True))
    proof = prove(lean,"".join(goals).encode("ascii"),len(seen))
    return dict(proof=proof,targets=targets,distinct_objects=len(objects),objects=len(seq)*5,
                schedules=len(rows),bindings=rows,refusals=list(controls()))


if __name__=="__main__":
    print(json.dumps(replay(*(Path(p).resolve(strict=True) for p in sys.argv[1:])),sort_keys=True,indent=2))
