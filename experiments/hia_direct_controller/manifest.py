"""Author the native v26 manifest command for this exact release."""
from pathlib import Path
import json
import runpy
import sys

ROOT=Path(sys.argv[1]).resolve()
HERE=Path(__file__).resolve().parent
GEN=runpy.run_path(str(ROOT/"experiments/hia_direct_bundle/author.py"))
ENCODE="""
def digit(x:u64) -> u64:
    if x < 10:
        return x+48
    return x+87

def hexadecimal(s:readbuf,o:mutbuf,source:u64,dest:u64) -> u64:
    i = 0
    while i < 32:
        v = byte(s,source+i)
        store(o,dest+2*i,digit(v >> 4))
        store(o,dest+2*i+1,digit(v & 15))
        i = i+1
    return dest+64
"""


def literal(name,text):
    raw=text.encode("ascii")
    lines=[f"def {name}(o:mutbuf, at:u64) -> u64:"]
    for i in range(0,len(raw),8):
        part=raw[i:i+8]
        if len(part)==8:
            lines.append(f"    store_word(o,at+{i},{int.from_bytes(part,'little')})")
        else:
            lines.extend(f"    store(o,at+{i+j},{v})" for j,v in enumerate(part))
    lines.append(f"    return at+{len(raw)}")
    return "\n".join(lines)+"\n"


def generate(out):
    prior=json.loads((HERE/"original.json").read_bytes())["files"]
    products=json.loads((HERE/"products.json").read_bytes())["products"]
    names=sorted(prior)
    pins={k:products[k]["sha256"] if k in products else prior[k] for k in names}
    if len(pins)!=19 or set(prior)-set(products)!={"HIA_AGENT_NATIVE_TOOL_CATALOG.json"}:
        raise ValueError("roles")
    (out/"members.list").write_text("\n".join(names)+"\n")
    text=json.dumps(dict(schema="hepta.hia.mcp.controller.v26",files=pins),sort_keys=True,separators=(",",":"))+"\n"
    program=["def run(s:readbuf,o:mutbuf,w:mutbuf) -> u32:",
             f"    if length(s) != {32*len(names)} or length(o) < {len(text)}:",
             "        return 4294967295"]
    encoders=[]
    for i,name in enumerate(names):
        raw=bytes.fromhex(pins[name])
        for j in range(0,32,8):
            value=int.from_bytes(raw[j:j+8],"little")
            program += [f"    if load_word(s,{32*i+j}) != {value}:","        return 4294967295"]
    program.append("    n = 0")
    for i,name in enumerate(names):
        prefix=('{"files":{' if i==0 else '",')+json.dumps(name)+':"'
        encoders.append(literal(f"key{i}",prefix))
        program.append(f"    n = key{i}(o,n)")
        program.append(f"    n = hexadecimal(s,o,{32*i},n)")
    encoders.append(literal("finish",'"},"schema":"hepta.hia.mcp.controller.v26"}\n'))
    program.append("    return finish(o,n)")
    raw=GEN["assembly"]("\n".join(program)+"\n"+ENCODE+"".join(encoders),"selfhost_exec")
    (out/"manifest.hepta").write_bytes(raw)


if __name__=="__main__":
    generate(Path(sys.argv[2]))
