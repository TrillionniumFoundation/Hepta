"""Reassemble the three exact HIA decision kernels with two explicit caller-authored plans."""
from hashlib import sha256
import json
from pathlib import Path
import struct
import subprocess as sp
import sys
import tempfile

assert __debug__ and sys.flags.isolated and sys.dont_write_bytecode
root=Path(sys.argv[1]).resolve()
base=Path(sys.argv[2]).resolve()/"tools"/"wsp-quality"
sys.path.insert(0,str(root))
from hepta.hia_assembly_source_positions import __name__ as _origins
from hepta.hia_agent_assembly import render_assembly
from hepta.hia_program import verify_program
from tools import hia_plan_text as p
def sha(b):
    return sha256(b).hexdigest()
assert sha((base/"MANIFEST.json").read_bytes())=="669a334f790fb3519d497667f2df5c6e703bd2697ca88376063c23ce02b93fc2"
files=json.loads((base/"MANIFEST.json").read_bytes())["files"]
assert len(files)==39
for name,meta in files.items():
    payload=(base/name).read_bytes()
    assert meta["sha256"]==sha(payload) and meta["bytes"]==len(payload)

def placements(fn):
    # The client picks scalar locations. All placements are rechecked by v5.
    assert len(fn["blocks"])==1
    block=fn["blocks"][0]
    start={x["name"]:0 for x in block["params"]}
    end=dict(start)
    order=[]
    for i,op in enumerate(block["ops"],1):
        for x in op["args"]:
            end[x]=i
        for q in op["out"]:
            name=q["name"]
            start[name]=end[name]=i
    for x in block["term"]["values"]:
        end[x]=len(block["ops"])+1
    slots=["r8","r9","rbx","r12","r13","r14","r15"]
    used={}
    last={}
    for key in sorted(start,key=lambda x:(start[x],end[x],x)):
        free=next((r for r in slots if last.get(r,-1)<start[key]),None)
        if free:
            used[key]=free
            last[free]=end[key]
    return used

def assemble(path,mode):
    source=(base/path).read_bytes()
    d=json.loads(source)
    program=verify_program(source)
    text=render_assembly(program)
    assert p.assemble_program(text).canonical_bytes==program.canonical_bytes
    fn,=d["functions"]
    assert fn["effects"]==[] and fn["returns"]==["u64"] and d["exports"]==[fn["name"]]
    slots=placements(fn) if mode=="placed" else {}
    data=p.template(text)
    if mode!="baseline":
        data=data.replace(b"movabs\n",b"mov32_if_exact\n").replace(b"imm32\n",b"imm8_if_exact\n")
        data=data.replace(b"scalar_select branch\n",b"scalar_select cmov_scalar\n")
    for value,reg in slots.items():
        data=data.replace(("place "+value+" stack\n").encode(),("place "+value+" "+reg+"\n").encode())
    obj,receipt=p.build(text,data)
    assert receipt["machine_plan"]["value_registers"][fn["name"]]==slots
    with tempfile.TemporaryDirectory() as folder:
        stage=Path(folder)
        (stage/"kernel.o").write_bytes(obj)
        sp.run(["/usr/bin/ld","-shared","-z","noexecstack","-o","kernel.so","kernel.o"],cwd=stage,check=True)
        linked=(stage/"kernel.so").read_bytes()
        dis=sp.check_output(["/usr/bin/objdump","-d","-w","-M","intel","-j",".text","kernel.so"],cwd=stage)
    return fn,data,obj,linked,dis,receipt

def cases():
    for path in sorted(n for n in files if n.endswith('.core.json')):
        name="WORKLOAD_NATIVE320.json" if path=="QUALITY_GATE.core.json" else "WORKLOAD.json"
        inputs=json.loads((base/Path(path).parent/name).read_bytes())["cases"]
        yield path,inputs

if __name__=="__main__":
    for path,inputs in cases():
        for mode in ("baseline","stack","placed"):
            f,plan,obj,linked,dis,r=assemble(path,mode)
            print(f["name"],mode,len(inputs),r["mapping"]["machine_text_bytes"],len(obj),
                  len(r["machine_plan"]["value_registers"][f["name"]]))
            if mode=="placed":
                Path(f["name"]+".dis").write_bytes(dis)
