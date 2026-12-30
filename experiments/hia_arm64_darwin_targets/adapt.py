# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Relocate the two fixed HIA bridges into the macOS process's private storage."""
from pathlib import Path
import re
import sys


def derive(route, target):
    outer = target.split(".text\n", 1)[1]
    inner = route.split(".text\n", 1)[1]
    # This command takes one compilation request. It cannot install a Linux compiler.
    inner = inner[:inner.index("bootstrap:")]+inner[inner.index("reject:"):]
    inner = inner.replace("b.eq bootstrap", "b.eq reject")
    inner = inner.replace("    stp x19,x20,[sp,#64]", "    mov x29,sp").replace("    ldp x19,x20,[sp,#64]\n", "")
    outer = outer.replace("stp x29,x30,[sp,#-80]!",
                          "stp x29,x30,[sp,#-80]!\n    mov x29,sp\n    str x28,[sp,#72]\n    mov x28,x6")
    outer = outer.replace("    ldp x29,x30,[sp],#80", "    ldr x28,[sp,#72]\n    ldp x29,x30,[sp],#80")
    names = ["route", "nominal", "task", "admission", "version", "emit", "frontend", "assembler",
             "writer", "targets", "windows"]
    outer = outer.replace("bl source", "bl Lcompile")
    for i, name in enumerate(names):
        outer = outer.replace("bl "+name, "bl _hia_mod%02d" % i)
        inner = inner.replace("bl "+name, "bl _hia_mod%02d" % i)
    for tag in re.findall(r"^(\w+):", outer, re.M):
        outer = re.sub(r"\b"+tag+r"\b", "Louter_"+tag, outer)
    for tag in re.findall(r"^(\w+):", inner, re.M):
        inner = re.sub(r"\b"+tag+r"\b", "Linner_"+tag, inner)
    text = """.text
.globl _hia_request
.p2align 2
_hia_request:
"""+outer+"Lcompile:\n"+inner
    def adjust(match):
        reg = match[1]
        return match[0]+"\n    add "+reg+",x28,"+reg
    text, count = re.subn(r"^    movz (x\d+),#0x(?:164|175|1c7|3c8|4d0),lsl #16$", adjust, text, flags=re.M)
    if count != 14 or set(re.findall(r"_hia_mod(\d+)", text)) != {"%02d" % i for i in range(11)}:
        raise ValueError(("unexpected bridge", count))
    return ("// Copyright 2026 TrillionniumFoundation\n// SPDX-License-Identifier: Apache-2.0\n"
            "// x6 provides the staging base. HIA modules preserve x28.\n"+text)


if __name__ == "__main__":
    route, target = (Path(s).read_text() for s in sys.argv[1:])
    sys.stdout.write(derive(route, target))
