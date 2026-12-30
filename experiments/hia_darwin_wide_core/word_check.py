# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""One fixed research schema, no user-selected code execution."""
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from check import TARGETS

RAW = "fb1ebf6b20c72edef76240dd5058cc603719b0d653cb19fff1688af1e0e720aa"
SCHEMA = b"hepta.hia.program.fp64_words_research.v1"
PREVIOUS = "95256f3dcb015392e53dd678b4d9714ee6707d237f6aed7a66ae8819cfe8119d"


def check(exe,old,kit,prior,data):
    sys.path[:0] = [str(kit),str(prior)]
    import replay
    from cold import need,read,digest,invoke,SIGNED
    for path,pin in ((exe,SIGNED),(old,PREVIOUS)):
        read(path,pin)
        subprocess.run(["/usr/bin/codesign","--verify","--strict",path],check=True,timeout=30)
    samples = replay.corpus(data/"runtime.xz",replay.RUNTIME)
    raw, = [r for r in samples if digest(r) == RAW]
    need(raw.startswith(b"hia-asm.v1 "+SCHEMA+b" "),"research sample")
    invoke(old,b"to-core\n"+raw,75)
    core = invoke(exe,b"to-core\n"+raw)
    need(digest(core) == "29cbd9d0d8bdb14e6d8cfba3ff0525d0e0ed3e12476fd39643455bdef7a41419",
         "known representation")
    need(json.loads(core)["schema"].encode() == SCHEMA,"no schema change")
    need(invoke(exe,b"to-text\n"+core) == raw,"source spelling")
    for tag in [SCHEMA[:-1]+b"2",SCHEMA.replace(b"fp64",b"fp32"),SCHEMA+b"x"]:
        invoke(exe,b"to-core\n"+raw.replace(SCHEMA,tag),75)
        invoke(exe,b"to-text\n"+core.replace(SCHEMA,tag),75)
    invoke(exe,b"to-core\n"+raw.replace(b"hia-asm.v1",b"hia-asm.v2"),75)
    invoke(exe,b"to-core\n"+raw.ljust(65537,b" "),75)
    objects = {}
    for target in TARGETS:
        head = target.encode()+b"\n"
        reference = invoke(old,head+raw)
        need(invoke(exe,head+raw) == invoke(exe,b"core-v1 "+head+core) == reference,target)
        objects[target] = digest(reference)
        invoke(exe,b"core-v1 "+head+core.replace(SCHEMA,b"hepta.hia.program.v9"),75)
    return dict(source=RAW,core=digest(core),schema=SCHEMA.decode(),sizes=[len(raw),len(core)],
                unknown_variants_refused=8,v9_refused=5,objects=objects,applications_executed=0)


if __name__ == "__main__":
    print(json.dumps(check(*(Path(a).resolve(strict=True) for a in sys.argv[1:])),indent=2,sort_keys=True))
