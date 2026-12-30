# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Optional HIA authoring. Cold and subsequent builds use the checked HIA text."""
from hashlib import sha256
from pathlib import Path
import difflib
import inspect
import sys

HOST=["compiler","join","darwin"]
CROSS="route frontend flow buffer mutable win xreg areg wreg xcheck acheck guide rollback wbuf wmut wback".split()


def literal(text):
    return int.from_bytes(text,"little")


def names(modules):
    return b"\0"+b"".join(b"_hia_"+name.encode()+b"\0" for name in modules)


def symbols(modules,key):
    strings=names(modules)
    code=[f"def {key}(s:readbuf, o:mutbuf, start:u64) -> u64:","    at = 0"]
    for i,name in enumerate(modules):
        string_index=strings.index(b"_hia_"+name.encode()+b"\0")
        flags=string_index | (0x010f<<32)
        code.append(f"    store_word(o, start + {16*i}, {flags})")
        code.append(f"    store_word(o, start + {16*i+8}, at)")
        code.append(f"    at = at + load_word(s, {8*i+8})")
    for j in range(0,len(strings),8):
        code.append(f"    store_word(o, start + {16*len(modules)+j}, {literal(strings[j:j+8])})")
    return "\n".join(code+["    return at",""])


MACHO="""
def macho(s:readbuf, o:mutbuf) -> u64:
    if length(s) != 32 and length(s) != 136:
        return INVALID
    if length(o) < 1024:
        return NO_SPACE
    count = choose(length(s) == 32, 3, 16)
    total = 0
    at = 8
    while at < length(s):
        amount = load_word(s, at)
        if amount == 0 or amount > 786432 or (amount & 3) != 0:
            return INVALID
        total = total + amount
        at = at + 8
    fill_range(o, 0, 1024, 0)
    aligned = (total + 7) & 4294967288
    sym = aligned + 320
    strings = sym + 16 * count
    size = choose(count == 3, SHOST, SCROSS)
    store_word(o, 64, total)
    store_word(o, 80, total)
    store_word(o, 144, total)
    store_word(o, 160, sym)
    store_word(o, 216, sym | (count << 32))
    store_word(o, 224, strings | (size << 32))
    store_word(o, 248, count << 32)
    store_word(o, 256, count)
    fixed(o)
    if count == 3:
        host_names(s, o, sym - total)
    else:
        cross_names(s, o, sym - total)
    return strings + size - total

def fixed(o:mutbuf) -> u64:
"""


def generate(root,dual):
    sys.path[:0]=[str(root/"experiments/hia_a64_self"),str(root),str(dual)]
    from author import source
    if sha256((dual/"generate_dual.py").read_bytes()).hexdigest()!="453b96ff358c0f77885d850a2f69d0c505dd3c1cf4300305ddb69c4ee258b6c1":
        raise ValueError("base plan")
    from generate_dual import PLAN
    unit=PLAN.replace("    if tag == RAW:", """    if tag == META:
        return macho(s, o)
    if tag == RAW:""").replace(
        "if tag != SELF and tag != CROSS:","if tag != SELF and tag != CROSS and tag != DSELF and tag != DCROSS:").replace(
        "count = choose(tag == SELF, 3, 16)","count = choose(tag == SELF or tag == DSELF, 3, 16)").replace(
        "    return count","    return choose(tag == DSELF or tag == DCROSS, count + 32, count)")
    for key,magic in (("DSELF",b"HIAMAC01"),("DCROSS",b"HIAMAC02"),("SELF",b"HIAARM01"),
                      ("CROSS",b"HIACRA01"),("RAW",b"hia-asm."),("META",b"HIAMETA1")):
        unit=unit.replace(key,str(literal(magic)))
    unit+=MACHO.replace("SHOST",str(len(names(HOST)))).replace("SCROSS",str(len(names(CROSS))))
    # MH_OBJECT, __TEXT,__text, macOS 13, external symbol table, no relocations.
    fixed={0:0x0100000cfeedfacf,8:1<<32,16:(280<<32)|4,32:(152<<32)|25,72:320,
           88:7<<32|7,96:1,104:literal(b"__text"),120:literal(b"__TEXT"),
           152:4<<32|320,168:0x80000400,184:24<<32|50,192:13<<48|1,
           208:24<<32|2,232:80<<32|11}
    for offset,n in fixed.items():
        unit+=f"    store_word(o, {offset}, {n})\n"
    unit+="    return 0\n\n"+symbols(HOST,"host_names")+"\n"+symbols(CROSS,"cross_names")
    return source(text=unit,module="darwin_arm64")


def route(root):
    src=root/"experiments/hia_cross_native"
    if sha256((src/"route.py").read_bytes()).hexdigest()!="b6e7298d3986e408d526f5c061ccaf0753b8de3eda77482f6e3fbd7a96482b63":
        raise ValueError("router generator")
    sys.path.insert(0,str(src))
    import route
    code=inspect.getsource(route.generate)
    if code.count("host=TARGETS[0]")!=1:
        raise ValueError("host")
    scope=dict(route.generate.__globals__)
    exec(code.replace("host=TARGETS[0]","host=TARGETS[3]"),scope)
    old=route.generate(root)
    if old!=(src/"route.hepta").read_bytes():
        raise ValueError("router changed")
    new=scope["generate"](root)
    return "".join(difflib.unified_diff(old.decode().splitlines(True),new.decode().splitlines(True),
                                       "route.hepta","darwin.hepta",n=0)).encode()


if __name__=="__main__":
    root=Path(sys.argv[1]).resolve(strict=True)
    dual=Path(sys.argv[2]).resolve(strict=True)
    if sys.argv[3]=="route":
        sys.stdout.buffer.write(route(root))
    elif sys.argv[3]=="pack":
        sys.stdout.buffer.write(generate(root,dual))
    else:
        raise SystemExit(64)
