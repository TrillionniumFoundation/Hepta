"""Development-time author. The standalone build reads frame.hepta directly."""
from pathlib import Path
import json
import runpy
import sys

ROOT = Path(sys.argv[1]).resolve()
HERE = Path(__file__).resolve().parent
GEN = runpy.run_path(str(ROOT/"experiments/hia_direct_bundle/author.py"))
SEL = runpy.run_path(str(ROOT/"experiments/hia_wide_direct/selector.py"))
PREFIX = f"""
def enter(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    if length(s) < 2 or length(s) > 1048576 or length(o) < 1048576:
        return 4294967295
    tag = byte(s,0)
    if tag == 80:
        if length(s) < 44 or syntax(s,1) == 0 or byte(s,32) != 32 or byte(s,length(s)-1) != 10:
            return 4294967295
        if byte(s,31) != 56 and byte(s,31) != 57:
            return 4294967295
        line = 33
        while line < length(s) and byte(s,line) != 10:
            c = byte(s,line)
            if line >= 97 or (c != 95 and (c < 97 or c > 122) and (c < 48 or c > 57)):
                return 4294967295
            line = line+1
        if line == 33 or function(s,line+1) == 0 or 45+length(s)-line > length(o):
            return 4294967295
        n = move(s,o,1,0,32)
        store_word(o,n,{GEN["number"]("selfhost")})
        store(o,40,95)
        store(o,41,101)
        store(o,42,120)
        store(o,43,101)
        store(o,44,99)
        return move(s,o,line,45,length(s)-line)
"""


def generate(folder):
    parts = json.loads((HERE/"compiled.json").read_bytes())
    plan = json.loads((HERE/"products.json").read_bytes())
    source = PREFIX
    table = []
    for i, (name, row) in enumerate(sorted(plan["products"].items())):
        tag = chr(97+i)
        sizes = [parts[k]["bytes"] for k in row["components"]]
        words = [GEN["number"](row["magic"])] + (sizes if row["mode"] is None else [row["mode"]])
        if sum(sizes) + 8*len(words) > 1048576 or len(row["magic"]) != 8 or i >= 26:
            raise ValueError("frame domain")
        source += f"    if tag == {ord(tag)}:\n        if length(s) != {1+sum(sizes)}:\n            return 4294967295\n"
        for j, value in enumerate(words):
            source += f"        store_word(o,{8*j},{value})\n"
        source += f"        return move(s,o,1,{8*len(words)},length(s)-1)\n"
        table.append(" ".join([tag,name,row["packer"],row["packet"],row["sha256"],*row["components"]]))
    source += "    return 4294967295\n"+GEN["COPY"]
    source += "".join(SEL["literal"](k,v) for k,v in SEL["WORDS"].items())
    (folder/"frame.hepta").write_bytes(GEN["assembly"](source, "selfhost_exec"))
    (folder/"roles.list").write_text("\n".join(table)+"\n")
    table = [" ".join([k,v["source"],v["flat"]]) for k,v in sorted(parts.items())]
    (folder/"sources.list").write_text("\n".join(table)+"\n")
    table = [" ".join([k,v["input"],v["command"]]) for k,v in sorted(plan["commands"].items())]
    (folder/"packers.list").write_text("\n".join(table)+"\n")


if __name__=="__main__":
    generate(Path(sys.argv[2]))
