from pathlib import Path
import json,sys,subprocess
ROOT=Path(sys.argv[1]).resolve(strict=True);OUT=Path(sys.argv[2]).resolve();OUT.mkdir(exist_ok=False);sys.path.insert(0,str(ROOT))
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program_native import emit_program_machine,compile_program_machine
from hepta.hia_x64_scalar_leaf_module_validation import validate_x64_leaf_module_object
import branch_plan as bp,branch_validation as bv
D=Path(__file__).resolve().parent;p=assemble_program((D/"branch.hepta").read_bytes())
def reg(op,d,s):return {"op":op,"dst":d,"src":s}
lea={"op":"lea64","dst":"rax","base":"rdi","index":"rsi"}
plans={"branch":[reg("cmp64","rdi","rsi"),{"op":"jae8","delta":5},lea,{"op":"ret"},reg("mov64","rax","rdi"),reg("sub64","rax","rsi"),{"op":"ret"}],
       "cmov":[lea,reg("mov64","rcx","rdi"),reg("sub64","rcx","rsi"),reg("cmp64","rdi","rsi"),reg("cmovae64","rax","rcx"),{"op":"ret"}]}
report={}
for name,rows in plans.items():
 j={"schema":bv.SCHEMA,"core_sha256":p.sha256,"instructions":rows};raw=bp.canon(j)
 (OUT/(name+".plan.json")).write_bytes(raw)
 obj=OUT/(name+".o");r=bp.build(p,obj,raw);assert r["ok"];(OUT/(name+".proof.json")).write_text(json.dumps(r,sort_keys=True,indent=2)+"\n")
 old=validate_x64_leaf_module_object(p.canonical_bytes,obj.read_bytes());assert not old["ok"]
 so=OUT/(name+".so");subprocess.run(["ld","-shared","-z","noexecstack","-o",str(so),str(obj)],check=True)
 report[name]={"object_sha":bv.sha(obj.read_bytes()),"linked_sha":bv.sha(so.read_bytes()),"proof_obligations":len(r["proof"]["obligations"]),"machine_paths":r["proof"]["paths"]}
for name,rows in plans.items():
 bad=json.loads(json.dumps(rows));idx=1 if name=="branch" else 4;bad[idx]["op"]="jb8" if name=="branch" else "cmovb64"
 dest=OUT/("wrong-"+name+".o")
 try:bp.build(p,dest,bp.canon({"schema":bv.SCHEMA,"core_sha256":p.sha256,"instructions":bad}))
 except ValueError:assert not dest.exists()
 else:raise RuntimeError("wrong predicate accepted")
 # Independent supplied object mutation actually decodes legally, must produce SAT.
 original=(OUT/(name+".o")).read_bytes()
 body=b"".join(bp.emit(x) for x in rows);at=original.find(body);assert at>=64
 mutant=original[:at]+b"".join(bp.emit(x) for x in bad)+original[at+len(body):]
 proof=bv.validate(p.canonical_bytes,mutant);assert not proof["ok"] and any(o["actual"]=="sat" and o["expected"]=="unsat" for o in proof["obligations"])
 (OUT/(name+"-mutant-proof.json")).write_text(json.dumps(proof,indent=2,sort_keys=True)+"\n")
normal=emit_program_machine(p);(OUT/"ordinary.o").write_bytes(normal.object_bytes);compile_program_machine(normal,program=p,output=OUT/"ordinary.so",kind="shared",linker="ld")
(OUT/"branch.cc").write_text('extern "C" unsigned long long branch_mix(unsigned long long x,unsigned long long y) { return x<y ? x+y : x-y; }\n')
(OUT/"branch.rs").write_text('#[no_mangle] pub extern "C" fn branch_mix(x:u64,y:u64)->u64 { if x<y {x.wrapping_add(y)} else {x.wrapping_sub(y)} }\n')
subprocess.run(["g++","-O3","-shared","-fPIC",str(OUT/"branch.cc"),"-o",str(OUT/"gcc.so")],check=True)
subprocess.run([str(Path(sys.argv[3]).resolve(strict=True)),"--crate-type","cdylib","-C","opt-level=3","-C","panic=abort","--edition=2021",str(OUT/"branch.rs"),"-o",str(OUT/"rust.so")],check=True)
j={"schema":"hepta.audit.x64-branch-plan-preparation.v1","core_sha256":p.sha256,"source_sha256":bv.sha((D/"branch.hepta").read_bytes()),"alternatives":report,"wrong_predicates_refused":2,"production_activated":False}
(OUT/"preparation.json").write_text(json.dumps(j,indent=2,sort_keys=True)+"\n");print(json.dumps(j,sort_keys=True))
