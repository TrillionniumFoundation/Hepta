# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Optional source authoring check. Ordinary bootstrap reads only two fixed diffs."""
from pathlib import Path
import difflib
import re
import runpy
import sys


def rewrite(old,key,val):
    if old.count(key) != 1:
        raise ValueError(key)
    return old.replace(key,val)


def modify(series,program,head):
    series = rewrite(series,"series(s,o) == 9","series(s,o) == 11")
    a,b = series.split("def series(")
    b,c = b.split("def triple(")
    for old,new in (("count >= 8","count >= 10"),("count != 8","count != 10"),
                    ("o,128,first","o,160,first"),("o,136,n-first","o,168,n-first"),("return 9","return 11")):
        b = rewrite(b,old,new)
    series = a+"def series("+b+"def triple("+c

    program = rewrite(program,"cursor = 8848","cursor = 9056")
    program = rewrite(program,"while i < 9:","while i < 11:")
    program = rewrite(program,"store_word(o,160,0x4790000)","store_word(o,160,0x4c00000)")
    program = rewrite(program,"0xf102427f","0xf102c27f")
    part = "def bridge(o:mutbuf,w:mutbuf) -> u64:\n"
    before,body = program.split(part)
    moved,n = re.subn(r"(?<=,)(8\d\d\d)(?=,)",lambda m:str(int(m[0])+208),body)
    if n != 164:
        raise ValueError(n)
    # cmp x1,#1MiB, b.hi to the existing assembler. The smaller requests
    # always require the explicit target selector in the platform driver.
    lines = ["    word(o,8192,0xf144003f)","    word(o,8196,0x54000668)"]
    for ins,addr,v in re.findall(r"^    (word|branch)\(o,(8\d\d\d),(\w+)\)$",head,re.M):
        here = int(addr)+8
        if here != 8192+len(lines)*4:
            raise ValueError(addr)
        if ins == "word":
            lines.append(f"    word(o,{here},{v})")
        elif v == "first":
            lines.append(f"    word(o,{here},{0x94000000+((8400-here)//4):#x})")
        else:
            index = {"second":9,"third":10}[v]
            lines.append(f"    call_to(o,w,{here},{index})")
    if len(lines) != 52:
        raise ValueError(lines)
    return series,before+part+"\n".join(lines)+"\n"+moved


def generate(root,d):
    exp = root/"experiments"
    sys.path[:0] = [str(exp/"hia_arm64_runtime_owned"),str(root),str(exp/"hia_arm64_cold_start")]
    import object_writer, route, source, seed
    fp = runpy.run_path(str(exp/"hia_arm64_fp_words/generate_fp.py"))
    base = seed.split(source.assemble(root))
    a = rewrite(route.PROGRAM,"    if n > 10:","""    if fp_header(s,0) == 1:
        return reframe(s,o)
    if n > 10:""")+fp["dialect"]()
    b = rewrite(object_writer.PROGRAM,"cursor = 8816","cursor = 8848")
    b = rewrite(b,"0x540009e8","0x54001288")
    words = (0x36f7f760,0xf94013e9,0x12007400,0xa90103e9,0xd2a0790a,0xd2800029,0xf9000149,0x17ffffa7)
    end = "    word(o,8812,0xd65f03c0)\n"
    b = rewrite(b,end,end+"".join(f"    word(o,{8816+4*i},{v:#x})\n" for i,v in enumerate(words)))
    head = runpy.run_path(str(exp/"hia_arm64_runtime_targets/combine.py"))["PROGRAM"]
    route.PROGRAM,object_writer.PROGRAM = modify(a,b,head)
    for name,index,unit in [("route",0,route),("writer",8,object_writer)]:
        new = unit.source(root)
        data = difflib.diff_bytes(difflib.unified_diff,base[index].splitlines(True),new.splitlines(True),
                                  b"a/"+name.encode(),b"b/"+name.encode(),n=0)
        delta = b"".join(data)
        if source.apply(base[index],delta) != new:
            raise ValueError(name)
        (d/(name+".patch")).write_bytes(delta)


if __name__ == "__main__":
    generate(*(Path(p).resolve(strict=True) for p in sys.argv[1:]))
