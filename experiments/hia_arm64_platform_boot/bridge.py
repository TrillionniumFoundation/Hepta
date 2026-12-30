# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Clang reference for the startup calls only. Not used in any emitter or bootstrap."""
from struct import unpack_from
from pathlib import Path
import subprocess
import re

NAMES = ("route","nominal","task","admission","version","emit","frontend","assembler","writer","targets","windows")


def reference(root,parts):
    exp = root/"experiments"
    platform = (exp/"hia_arm64_runtime_targets/bridge.S").read_text().split(".text\n",1)[1]
    assembly = (exp/"hia_arm64_fp_words/bridge.S").read_text().split(".text\n",1)[1]
    for name in ("done","reject","source"):
        platform = re.sub(r"\b"+name+r"\b","outer_"+name,platform)
    assembly = assembly.replace("cmp x19,#144","cmp x19,#176")
    src = ".text\n    cmp x1,#256,lsl #12\n    b.hi outer_source\n"+platform+"\nouter_source:\n"+assembly
    for name,body in zip(NAMES,parts,strict=True):
        src += f"\n{name}:\n    .space {len(body)}\n"
    obj = subprocess.check_output(["clang-21","-target","aarch64-linux-gnu","-c","-x","assembler",
                                   "-","-o","-"],input=src.encode(),timeout=15)
    table, = unpack_from("<Q",obj,40)
    sections = [unpack_from("<IIQQQQIIQQ",obj,table+i*64) for i in range(unpack_from("<H",obj,60)[0])]
    code, = [r for r in sections if r[1] == 1 and r[2] == 6]
    if code[5] != 864+sum(map(len,parts)) or any(s[1] in (4,9) for s in sections):
        raise ValueError("reference length or relocation")
    return obj[code[4]:code[4]+864]
