# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Read-only differential for a small editable program. No object is executed."""
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from cold import SIGNED,digest,need,invoke
from compare import TARGETS,checked,PREFIX


def demo(exe):
    checked(exe,SIGNED)
    example = (HERE/"add.hia.inc").read_bytes()
    old = example.replace(b".v2 ",b".v1 ").replace(b"block b0(*)",b"block b0(v0:u32,v1:u32)")
    result = {}
    for opname in ("int.add.wrap","int.sub.wrap","bit.xor"):
        raw = example.replace(b"int.add.wrap",opname.encode())
        canonical = old.replace(b"int.add.wrap",opname.encode())
        core = invoke(exe,b"to-core\n"+raw)
        need(core == invoke(exe,b"to-core\n"+canonical),"Core canonicality")
        need(invoke(exe,b"to-text\n"+core) == canonical,"render")
        stamps = {}
        for target in TARGETS:
            head = target.encode()+b"\n"
            obj = invoke(exe,PREFIX+head+core)
            need(obj == invoke(exe,head+raw) == invoke(exe,head+canonical),"object equality")
            stamps[target] = digest(obj)
        result[opname] = dict(core=digest(core),v1=digest(canonical),v2=digest(raw),objects=stamps)
    for target in TARGETS:
        need(len({row["objects"][target] for row in result.values()}) == 3,"edits matter")
    wrong = example.replace(b"int.add.wrap",b"int.add")
    core = invoke(exe,b"to-core\n"+wrong)
    invoke(exe,b"to-text\n"+core)
    for target in TARGETS:
        head = target.encode()+b"\n"
        invoke(exe,head+wrong,75)
        invoke(exe,PREFIX+head+core,75)
    return dict(programs=result,unknown_opcode_roundtrips=True,unknown_opcode_refusals=10,
                applications_run=0)


if __name__ == "__main__":
    print(json.dumps(demo(Path(sys.argv[1]).resolve(strict=True)),indent=2,sort_keys=True))
