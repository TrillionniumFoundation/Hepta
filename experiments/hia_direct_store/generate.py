"""Generate fixed HIA framers from the original Agent Store plan."""
from pathlib import Path
from hashlib import sha256
import json
import runpy
import struct
import sys

ROOT=Path(sys.argv[1]).resolve()
GEN=runpy.run_path(str(ROOT/"experiments/hia_direct_bundle/author.py"))
PLAN="1c869c510ad64df0a0221a85365b942a7aaa01f71fe5aaeb80f60c82562b233d"
PREFIX="""
def run(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    if length(s) < 2 or length(s) > 1048576 or length(o) < 1048576:
        return 4294967295
    tag = byte(s,0)
"""


def literal(name,raw):
    code=[f"def {name}(o:mutbuf) -> u64:"]
    for i in range(0,len(raw),8):
        word=raw[i:i+8]
        if len(word)==8:
            code.append(f"    store_word(o,{i},{int.from_bytes(word,'little')})")
        else:
            code += [f"    store(o,{i+j},{v})" for j,v in enumerate(word)]
    return "\n".join(code)+f"\n    return {len(raw)}\n"


def generate(dest):
    folder=ROOT/"examples/hia_bootstrap/agent_store"
    data=(folder/"build-plan.json").read_bytes()
    if sha256(data).hexdigest()!=PLAN:
        raise ValueError("original plan")
    plan=json.loads(data)
    names=plan["units"]
    groups=plan["modules"]
    units=[]
    modules=[]
    entry=PREFIX
    helpers=""
    dependencies=set()
    serial=0

    def frame(tag,size,raw):
        nonlocal serial,entry,helpers
        if len(raw)+size>1048576 or len(tag)!=1:
            raise ValueError(tag)
        name="prefix"+str(serial)
        entry+=f"    if tag == {ord(tag)}:\n        if length(s) != {size+1}:\n            return 4294967295\n"
        entry+=f"        return move(s,o,1,{name}(o),length(s)-1)\n"
        helpers+=literal(name,raw)
        serial+=1

    for key,record in names.items():
        path=record["source"]
        dependencies.add(path)
        if "id" not in record:
            continue
        prefix=bytes.fromhex(record["input_prefix_hex"])
        need=int.from_bytes(prefix[24:32],"little")
        tag=chr(97+len(units))
        frame(tag,need,prefix)
        units.append(" ".join([tag,key,path,record["raw_sha256"],record["frame_sha256"],record["image_sha256"]]))
    # Retain the original ABI. Admission checks every module by its digest.
    manifest=bytearray(struct.pack("<8s3Q",b"HIAMSI01",1,len(groups),0))
    for i,m in enumerate(groups):
        if i!=m["role"]:
            raise ValueError("role order")
        sizes=[names[k]["image_bytes"] for k in m["units"]]
        header=struct.pack("<8s11Q",b"HIAUBPK1",1,len(sizes),0,*sizes,*([0]*(8-len(sizes))))
        tag=str(i)
        frame(tag,sum(sizes),header)
        modules.append(" ".join([tag,m["sha256"],*m["units"]]))
        manifest+=struct.pack("<64sQ32s3Q",f"module-{i}.bin".encode(),0,bytes(32),
                              m["workspace"],m["output"],m["role"])
    lengths=[names[k]["image_bytes"] for k in ("loader","owner")]+[len(manifest),names["JSON_hub"]["image_bytes"]]
    frame("R",sum(lengths),struct.pack("<8s4Q",b"HIA4PK01",*lengths))
    helpers+=literal("header",manifest)
    entry+="""
    if tag != 77 or length(s) != 161:
        return 4294967295
    i = 0
    while i < 4:
        size = decimal(s,1+i*40)
        if size < 1 or size > 1048576:
            return 4294967295
        i = i+1
"""
    for i,m in enumerate(groups):
        sha=bytes.fromhex(m["sha256"])
        for j in range(0,32,8):
            value=int.from_bytes(sha[j:j+8],"little")
            entry+=f"    if load_word(s,{9+i*40+j}) != {value}:\n        return 4294967295\n"
    entry+="""
    count = header(o)
    i = 0
    while i < 4:
        store_word(o,96+128*i,decimal(s,1+i*40))
        pos = move(s,o,9+40*i,104+128*i,32)
        i = i+1
    return count

def decimal(s:readbuf,at:u64) -> u64:
    i = 0
    n = 0
    while i < 8:
        c = byte(s,at+i)
        if c < 48 or c > 57:
            return 100000000
        n = n*10+c-48
        i = i+1
    return n
"""
    dependencies.update(("word_filter.hepta","bundle_packer.hepta"))
    fingerprint="".join(f"{sha256((folder/k).read_bytes()).hexdigest()}  {k}\n" for k in sorted(dependencies))
    (dest/"inputs.sha256").write_text(fingerprint)
    (dest/"units.list").write_text("\n".join(units)+"\n")
    (dest/"modules.list").write_text("\n".join(modules)+"\n")
    (dest/"store_frame.hepta").write_bytes(GEN["assembly"](entry+helpers+GEN["COPY"],"selfhost_exec"))
    GEN["BUDGETS"]["store"]=(64<<20,1<<20)
    (dest/"store_filter.hepta").write_bytes(GEN["filter_program"]("store"))


if __name__=="__main__":
    generate(Path(sys.argv[2]))
