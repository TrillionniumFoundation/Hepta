"""Fixed selfhost.hepta v5 B0 and isolated successor replay on Linux x86-64."""
import json
from pathlib import Path
import sys

root=Path(sys.argv[1]).resolve(strict=True)
sys.path.insert(0,str(root))
from tools import hia_plan_text as plan
from tools import qualify_hia_selfhost as test
from hepta.hia_machine_plan import VALUE_TYPES
from hepta.hia_program_native import compile_program_machine

assert sys.flags.isolated and sys.dont_write_bytecode and __debug__
source=test.SOURCE.read_bytes()
sample=test.SAMPLE.read_bytes()
assert test.digest(source)=="4e6059cf0e6c84074910fdec9ebc812af9c621afba4cd731fc94a59d9f4e616c"
assert test.digest(sample)=="74bbcc3a6e0ac0962ec32017f4d8c971c91bca0f53c3de7846d65de6194ce4ae"
b3="fef3bd6a2f5496375ef0db88975276d9a9b8ac384fe8959d69e6f8576190ee3c"
m3="a178f5032d587273d1ca154c0f9d906c62c4c567cf193720570290b39b6a8341"
core="5c9153719bad39322172d5cf914edbe7a3a016bbbc308c29ab09cac29d636d0c"
directory=Path(sys.argv[2]).resolve()
assert not directory.is_relative_to(root)
directory.mkdir(mode=0o700)
checked=plan.assemble_program(source)
exports=(("f0",test.CAPACITY),)
assert checked.sha256==core and len(checked.canonical_bytes)==1170912
data=plan.template(source,borrowed=exports)
chosen=[next((p["name"] for p in plan.definitions(b) if p["type"] in VALUE_TYPES),None)
        for f in checked.as_dict()["functions"] for b in f["blocks"]]
rows=data.decode().splitlines()
index=-1
for i,line in enumerate(rows):
    if line.startswith("block "):
        index+=1
    if line.startswith("place ") and line.split()[1]==chosen[index]:
        rows[i]="place "+chosen[index]+" rbx"
data=("\n".join(rows)+"\n").replace("move_immediate movabs\n","move_immediate mov32_if_exact\n").replace(
     "alu_immediate imm32\n","alu_immediate imm8_if_exact\n").encode()
assert data.count(b" rbx\n")==1519
(directory/"seed.hiamachine").write_bytes(data)
raw,meta=plan.build(source,data)
machine_plan=meta["machine_plan"]
mapping=meta["mapping"]
assert mapping["node_count"]==8057 and all(r["status"]=="mapped" for r in mapping["nodes"])
machine=plan.emit_program_machine(checked,machine_plan=machine_plan,foreign_buffer_exports=exports)
assert machine.object_bytes==raw
seed=directory/"seed.so"
compile_program_machine(machine,program=checked,output=seed,linker="ld",machine_plan=machine_plan)
out=dict(core=checked.sha256,source=test.digest(source),sidecar=test.digest(data),
         plan=machine.machine_plan_sha256,assigned=1519,operations=8057,object_bytes=len(raw),
         object_sha256=test.digest(raw),text_bytes=len(machine.text_bytes),seed_sha256=test.digest(seed.read_bytes()),
         stages={},programs={},negative={})
def checkpoint():
    (directory/"summary.json").write_text(json.dumps(out,sort_keys=True,indent=2)+"\n")
checkpoint()
original=prev=seed
changed=test.mutate_compiler(source)
for label in ["B1","B2","B3","M1","M2","M3"]:
    path,result=test.compile_stage(directory,label,prev,source if label[0]=="B" else changed,
                                  image_format="seed-shared" if label=="B1" else "flat-x86-64",
                                  workspace_fill=0x5a if label=="B3" else 0)
    dig=test.digest(path.read_bytes())
    out["stages"][label]=dict(size=path.stat().st_size,sha256=dig,parent=result["artifact_sha256"],
                              input=result["input_sha256"],forbidden=result["forbidden_compiler_modules_loaded"])
    checkpoint()
    if label[0]=="B":
        assert dig==b3
        original=path
    if label=="M1":
        assert dig=="1afb58eb9e8f33bf2babe029d87a7946140c618b7dc1a771b334ae94ce298f73"
    if label in ["M2","M3"]:
        assert dig==m3
    assert path.read_bytes()[:8]==bytes.fromhex("554889e54883ec"+("50" if label in ("M2","M3") else "40"))
    assert path.stat().st_size==628108
    prev=path
for name,driver,kind in [("B0",seed,"seed-shared"),("B3",original,"flat-x86-64"),("M3",prev,"flat-x86-64")]:
    path,_=test.compile_stage(directory,"sample-"+name,driver,sample,image_format=kind)
    out["programs"][name]=test.digest(path.read_bytes())
    for case in ("unknown-opcode","missing-end","duplicate-ssa","edge-type","mutable-alias","overflow-u32"):
        bad=test.invalid_sources(sample)[case]
        result,buf=test.invoke(directory,"reject-"+name+"-"+case,driver,bad,image_format=kind)
        assert result["abi_status"]==0 and result["core_u32"]==test.INVALID
        assert result["output_unchanged"] is True
        assert result["source_unchanged"] is True and not result["forbidden_compiler_modules_loaded"]
        out["negative"][name+"/"+case]=test.digest(buf)
    checkpoint()
assert out["programs"]["B0"]==out["programs"]["B3"]
print("OK",len(out["negative"]),len(out["stages"]))
