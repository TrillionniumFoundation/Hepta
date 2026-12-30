# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Pinned source witnesses, independent structure checks, no generated code runs."""
import importlib
import json
from pathlib import Path
import sys

from support import q,need
from units_check import PINS

TOOLS = {
    "tools/generate_hia_selfhost_keyword_modules.py":"f3b8595229ce941fd41d853d04e85037e8b1304e89b3b26622c31fcc28a934a5",
    "docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json":"e2f7a2377812edd8fe500e27da70aa702ca5be16fe9510f7feb405b6e5ec84a9",
}
CONT = {"probe.py":"b65081d2f6ce75f5866294aad7850d126dc7a9893f96349a3a081fb56dea9614",
        "replay_states.py":"20dcdeb6ff794f191ae0d44e2bbe1c1a7a54d467a3e8575126dae62785dedee2",
        "transitions.py":"9cce214ca06d0d8bf70e25ff0c5d9708329837bce3f661ef3a53ef14d3deb213"}


def setup(t):
    lib = t.root/"experiments/hia_meaningful_entries"
    for name,key in PINS.items():
        t.c.pin(lib/name,key)
    sys.path.insert(0,str(lib))
    import samples
    return samples


def programs(t):
    s = setup(t)
    for name,key in TOOLS.items():
        t.c.pin(t.root/name,key)
    table = None
    for i in (480,482,486,485,458,457,189,455,554,556,557,569,227,228,373):
        idx = "h"+str(i)
        items = s.cases(t.paths[idx],t.root) if i != 455 else [s.Case("compile-size","compiler",s.TINY)]
        for f in items:
            if i == 227 and f.label not in ("version","help"):
                continue
            if i == 457:
                need(f.initial == table,"table from h458")
            n,o,w = t.call(idx,f.label,f.data,f.out,f.work,f.initial)
            if i == 458:
                need(n == 5536 and not any(o) and w == f.expected_state.ljust(len(w),b"\0"),"keywords")
                table = w[:len(f.expected_state)]
            else:
                s.check(f,n,o,w)
                if f.label == "compile-size":
                    need(n == {189:191,569:237}.get(i,223),"legacy size")
    for value in (b"A",b"sample"):
        n,o,_ = t.call("h520","wrap-"+str(len(value)),b"L"+value)
        need(n == len(value)+8 and o[:n] == q(len(value))+value,"frame")
        n,o,_ = t.call("h524","frame-"+str(len(value)),value)
        need(n == len(value)+16 and o[:n] == b"HIAFLT01"+q(len(value))+value,"transport")


def shapes(t):
    from hepta.hia_agent_assembly import assemble_program
    from hepta.hia_program import verify_program
    s = setup(t)
    path = t.root/"experiments/hia_continuation_entries"
    for name,key in CONT.items():
        t.c.pin(path/name,key)
    sys.path.insert(0,str(path))
    import probe
    for i in (161,162,163,226,249,325,328,440,471,302,224,314):
        idx = "h"+str(i)
        name = Path(t.paths[idx]).stem
        module = None
        if name not in probe.transitions.NAMES:
            key = "hia_"+name+"_native"
            t.c.pin(t.root/"hepta"/(key+".py"),probe.MODULES[key])
            module = importlib.import_module("hepta."+key)
        for f,check in probe.follow(name,module):
            n,o,w = t.call(idx,f.label,f.data,f.out,f.work,f.initial,negative=f.group == "negative")
            if i == 302 and f.label == "replace":
                # Only validate the serialized Core. Do not execute rewritten code.
                expected = assemble_program(s.V9).as_dict()
                expected["functions"][0]["blocks"][0]["ops"][0]["attrs"]["value"] = 42
                need(o[:32] == b"HIAPAT01"+q(1,0,1) and 32 < n <= len(o) and
                     json.loads(o[32:n]) == verify_program(expected).as_dict(),"edit one constant")
            elif check:
                need(i != 302,"fixed patch selection")
                check(n,o,w)
            else:
                s.check(f,n,o,w)
