# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Recheck the .hia and .reg files on two Linux hosts. Never run their outputs."""
from pathlib import Path
import sys
import json
import subprocess

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from fragments import compile_only,digest

OTHER=[
    "experiments/hia_register_x64/saturate.reg",
    "experiments/hia_win64_coff/weighted.reg",
    "experiments/weight/hia_b49_scalar_interval_20261222_0b80/source/scalar_interval.hia",
    "experiments/weight/hia_joint_safe_filter_20261221_0b80/hia/joint_safe_filter.hia",
    "experiments/weight/pocket4_f32_hia_payload_bridge_20261221_0b80/preparation/stage.hia",
    "hia/authoring/public_extract_wait_v1/frontend_cancel_wrapper.hia",
    "hia/authoring/public_publication_async_v1/caller_cancel_wrapper.hia"
]


def run(h,rt,x,a):
    sys.path.insert(0,str(h))
    from hepta.hia_agent_assembly import assemble_program
    profiles=json.loads(subprocess.check_output([x/"hia-cross"],input=b"targets\n",timeout=10))["profiles"]
    if {k:len(profiles[k]) for k in ("reg","flow","mutable","rollback")}!=dict(
            reg=3,flow=6,mutable=6,rollback=6):
        raise ValueError("profile")
    rows=[]
    for name in OTHER:
        plan=name.endswith(".reg")
        raw=((h if plan else rt)/name).read_bytes()
        row=dict(path=name,source=digest(raw),bytes=len(raw))
        if plan:
            modes=["reg"]
        else:
            try:
                row["core"]=digest(assemble_program(raw).canonical_bytes)
            except ValueError as error:
                row["assembly_error"]=str(error).split(":",1)[0][:96]
            row["x86"]=compile_only([x/"hia"],raw)
            row["arm"]=compile_only(["qemu-aarch64",a/"hia"],raw)
            modes=[] if "core" not in row else (
                ["flow"] if b"\nexports(" in raw else ["mutable","rollback"])
        row["cross"]={}
        for mode in modes:
            for target in profiles[mode]:
                key=mode+" "+target
                request=(key+"\n").encode()+raw
                result=compile_only([x/"hia-cross"],request)
                twin=compile_only(["qemu-aarch64",a/"hia-cross"],request)
                if result!=twin:
                    raise ValueError((name,key,result,twin))
                row["cross"][key]=result
        rows.append(row)
    print(json.dumps(rows,sort_keys=True,indent=2))


if __name__=="__main__":
    run(*(Path(p).resolve(strict=True) for p in sys.argv[1:]))
