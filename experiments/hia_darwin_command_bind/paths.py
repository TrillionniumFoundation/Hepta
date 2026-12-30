# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Separate raw HIA and frontend-produced JSON paths. No generated code is run."""
from pathlib import Path
import json
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from alias import digest, invoke, need, pinned, tool, TARGETS
from collect import NEXT


def compare(kit, src):
    exe = tool(kit,"hia-commands")
    front = tool(kit,"hia-frontend")
    parts = re.split(rb"(?<=\n)(?=hia-asm\.v1 )", pinned(src/"stream",NEXT))
    files = {"frontend":parts[6],"driver":parts[9]}
    files.update({key:(src/(key+".inc")).read_bytes() for key in ("bind","coff","check")})
    report = {}
    for name, raw in files.items():
        core = invoke(front,raw)
        need(json.loads(core)["schema"] == "hepta.hia.program.v9", "Core schema")
        rc = 75 if name in ("frontend","driver") else 0
        targets = {}
        for key in (TARGETS[0],TARGETS[2]):
            direct = invoke(exe,key+b"\n"+raw)
            via = invoke(exe,key+b"\n"+core,rc)
            targets[key.decode()] = dict(raw_object=digest(direct),raw_size=len(direct), via_core_status=rc,
                                         via_core_object=digest(via) if via else None, via_core_size=len(via))
        report[name] = dict(source=digest(raw), core=digest(core), bytes=len(core), objects=targets)
    return report


if __name__ == "__main__":
    print(json.dumps(compare(*(Path(p).resolve(strict=True) for p in sys.argv[1:])),
                     indent=2, sort_keys=True))
