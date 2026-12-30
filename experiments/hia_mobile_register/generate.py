# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Optional source authoring for the HIAREG01 mobile ABI experiment."""
from hashlib import sha256
from importlib.util import spec_from_file_location,module_from_spec
from pathlib import Path
import sys

PREFIX="""
    if n < 41:
        return BAD
    base = 24
    platform = 0
    if load_word(s, 0) == MAC_A and load_word(s, 8) == MAC_B:
        if load_word(s, 16) == MAC_END:
            platform = 1
        elif load_word(s, 16) == IOS_END:
            platform = 2
        else:
            return BAD
    else:
        if load_word(s, 0) != ANDROID_A or load_word(s, 8) != ANDROID_B:
            return BAD
        if load_word(s, 16) != ANDROID_C or byte(s, 24) != 100 or byte(s, 25) != 10:
            return BAD
        base = 26
    if n < base + 17 or n > base + 4096 or length(o) < 4096:
        return BAD
"""

END="""
            if platform == 1:
                return macho(o, s, base, size, pc + 8, 1, 13)
            if platform == 2:
                return macho(o, s, base, size, pc + 8, 2, 16)
            return wrap(s, o, base, size, pc + 8)
"""


def once(data,old,new):
    if data.count(old)!=1:
        raise ValueError(old)
    return data.replace(old,new)


def check(f,key):
    if sha256(f.read_bytes()).hexdigest()!=key:
        raise ValueError(f.name)


def generate(root):
    reg=root/"experiments/hia_register_arm64/generate.py"
    flow=root/"experiments/hia_portable_flow/author.py"
    check(reg,"7921014627898e7951550ab8f87d28ea287acdbd3432afbaac01d3831f144101")
    check(flow,"2534e7008cb6aee63e4f7bf3b3048e6ef556a6eff3ef2a5375074a9919a62883")
    spec=spec_from_file_location("reggen",reg)
    m=module_from_spec(spec)
    spec.loader.exec_module(m)
    if m.generate(root)!=(reg.parent/"assemble.hepta").read_bytes():
        raise ValueError("A64 generator")
    text=m.BODY
    a=text.index("    if n < 17")
    b=text.index("    if load_word(s, 0)")
    text=text[:a]+PREFIX.lstrip("\n")+text[b:].replace("load_word(s, 0)","load_word(s, base)")
    for i in [8,9,10]:
        text=once(text,f"byte(s, {i})",f"byte(s, base + {i})")
    text=text.replace("i == 11","i == base + 11")
    text=once(text,"i = 11","i = base + 11")
    text=once(text,"i > 74","i > base + 74")
    text=once(text,"size = i - 11","size = i - base - 11")
    text=once(text,"    pc = 64","    pc = 64\n    if platform != 0:\n        pc = 320")
    text=once(text,"            return wrap(s, o, size, pc + 8)",END.strip("\n"))
    elf=once(m.CONTAINER,"o:mutbuf, size:u64","o:mutbuf, base:u64, size:u64")
    elf=once(elf,"byte(s, 11 + i)","byte(s, base + 11 + i)")
    source=flow.read_text()
    mach=source[source.index("def macho("):].split("'''",1)[0]
    mach=once(mach,"w:mutbuf, name:u64","s:readbuf, base:u64, length_name:u64")
    mach=mach.replace("count(w, name)","length_name")
    mach=once(mach,"    write_name(o, w, name, strings + 2)",
              "    i = 0\n    while i < length_name:\n"
              "        store(o, strings + 2 + i, byte(s, base + 11 + i))\n        i = i + 1")
    tokens={"MAC_A":b"reg arm6","MAC_B":b"4-apple-","MAC_END":b"macos13\n",
            "IOS_END":b"ios16.0\n","ANDROID_A":b"reg aarc","ANDROID_B":b"h64-linu",
            "ANDROID_C":b"x-androi","APPLE_TEXT":b"__text","APPLE_SEG":b"__TEXT"}
    # Keep the A64 instruction selector and ELF wrapper unchanged.
    m.BODY=text
    m.CONTAINER="\n"+mach+elf
    for key,token in tokens.items():
        number=str(int.from_bytes(token,"little"))
        m.BODY=m.BODY.replace(key,number)
        m.CONTAINER=m.CONTAINER.replace(key,number)
    return m.generate(root)


if __name__=="__main__":
    sys.stdout.buffer.write(generate(Path(sys.argv[1]).resolve()))
