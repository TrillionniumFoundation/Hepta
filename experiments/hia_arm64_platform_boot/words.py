# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Bind the literal Lean table to one final ELF and the eleven changed-source receipts."""
from itertools import accumulate
import json
from pathlib import Path
import re
from struct import unpack_from
import sys

D = Path(__file__).resolve().parent
sys.path.insert(0,str(D))
from start import IMAGE, pin, need, digest

ROLES = ("route","nominal","task","admission","version","emit","frontend","assembler","writer","driver","windows")
SITES = ("driver",8400,"driver","windows","route","nominal","task",9004,"admission",9004,9004,"version",
         "emit","frontend",9004,"assembler","writer","assembler",8980,8980,"writer")


def check(exe,receipt):
    image = pin(exe,IMAGE)
    data = json.loads(pin(receipt,"7a101c459d889efa3e2722c0454a6778940f73adadec8597405e4adc29535371"))
    table = (D/"Calls.lean").read_text().split("def calls : ",1)[1].split("def checked ",1)[0]
    rows = [tuple(int(n,0) for n in fields) for fields in
            re.findall(r"\(([0-9]+), (0x[0-9a-f]+), ([0-9]+)\)",table)]
    sizes = [data["modules"][k]["bytes"] for k in ROLES]
    at = list(accumulate(sizes,initial=9056))
    need(at[-1] == unpack_from("<Q",image,96)[0] == 3138788,"used")
    for i,k in enumerate(ROLES):
        need(digest(image[at[i]:at[i+1]]) == data["modules"][k]["text"],k)
    actual = []
    for p in range(8192,9056,4):
        w, = unpack_from("<I",image,p)
        if w >> 26 == 37:
            which = SITES[len(actual)]
            target = which if isinstance(which,int) else at[ROLES.index(which)]
            actual.append((p,w,target))
    need(len(actual) == len(SITES) == 21 and actual == rows,"Lean table")
    for i,k in enumerate(ROLES):
        edit = data["variants"][k]
        need(edit["growth"] in (40,56) and edit["relocations"] == [p for p,w,t in actual if t > at[i]],k)
    return dict(sites=len(rows),modules=len(sizes),edits=len(data["variants"]),elf=IMAGE,
                bridge=digest(image[8192:9056]),model="forward_BL_offsets",remaining_bytes=len(image)-at[-1])


if __name__ == "__main__":
    print(json.dumps(check(*(Path(p) for p in sys.argv[1:])),sort_keys=True,indent=2))
