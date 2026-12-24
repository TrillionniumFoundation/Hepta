"""Actual independently proof-gated per-leaf alternatives; no automatic optimizer."""
from pathlib import Path
import hashlib,json,sys,subprocess
ROOT=Path(sys.argv[1]).resolve(strict=True);OUT=Path(sys.argv[2]).resolve();OUT.mkdir(exist_ok=False)
sys.path.insert(0,str(ROOT))
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_x64_scalar_leaf_module_plan import PLAN_SCHEMA,PROFILE,build_verified_x64_leaf_module_object
from hepta.hia_program_native import emit_program_machine,compile_program_machine
def sha(b):return hashlib.sha256(b).hexdigest()
coeffs=[3,5,10,17,63,65537]
names=[f"affine{k}" for k in coeffs]
lines=["hia-asm.v1 hepta.hia.program.v8 affine_portfolio"]
for k in coeffs:
 lines += [f"fn affine{k}(x:u64,y:u64) -> (u64) effects() entry(entry)","block entry(x:u64,y:u64)",
           f'  c:u64 = const() {{"value":{k}}}',"  product:u64 = int.mul.wrap(x,c)","  result:u64 = int.add.wrap(product,y)","  ret(result)","end"]
source=("\n".join(lines)+"\n").encode();(OUT/"affine.hepta").write_bytes(source);program=assemble_program(source)
def lea(dst,a,b):return {"op":"lea64","dst":dst,"base":a,"index":b}
def reg(op,dst,src):return {"op":op+"64","dst":dst,"src":src}
def strength(k):
 # Human/agent-supplied explicit alternative, not a compiler search.
 if k==3:a=[lea("rax","rdi","rdi"),lea("rax","rax","rdi")]
 elif k==5:a=[lea("rax","rdi","rdi"),lea("rax","rax","rax"),lea("rax","rax","rdi")]
 elif k==10:a=[lea("rcx","rdi","rdi"),lea("rax","rcx","rcx"),lea("rax","rax","rax"),lea("rax","rax","rcx")]
 elif k==17:a=[lea("rax","rdi","rdi")]+[lea("rax","rax","rax")]*3+[lea("rax","rax","rdi")]
 elif k==63:a=[lea("rax","rdi","rdi")]+[lea("rax","rax","rax")]*5+[reg("sub","rax","rdi")]
 elif k==65537:a=[lea("rax","rdi","rdi")]+[lea("rax","rax","rax")]*15+[lea("rax","rax","rdi")]
 else:raise ValueError(k)
 return a+[lea("rax","rax","rsi"),{"op":"ret"}]
def multiply(k):return [{"op":"imm64","dst":"rax","value":k},reg("mul","rax","rdi"),lea("rax","rax","rsi"),{"op":"ret"}]
def plan(table):return {"schema":PLAN_SCHEMA,"profile":PROFILE,"core_sha256":program.sha256,"functions":table}
def encode(p):return json.dumps(p,sort_keys=True,separators=(",",":")).encode()
a=plan({f"affine{k}":strength(k) for k in coeffs});b=plan({f"affine{k}":multiply(k) for k in coeffs})
rows=[]
def build(label,p):
 raw=encode(p);(OUT/(label+".plan.json")).write_bytes(raw)
 obj=OUT/(label+".o");result=build_verified_x64_leaf_module_object(program,obj,machine_plan=raw,timeout_ms=15000,timeout_seconds=60)
 assert result["ok"] and result["status"]=="verified_object_published_not_executed"
 (OUT/(label+".proof.json")).write_text(json.dumps(result,indent=2,sort_keys=True)+"\n")
 so=OUT/(label+".so");subprocess.run(["ld","-shared","-z","noexecstack","-o",str(so),str(obj)],check=True)
 return {"label":label,"plan_sha256":sha(raw),"object_sha256":sha(obj.read_bytes()),"linked_sha256":sha(so.read_bytes()),"proof_ok":True}
for label,v in (("strength",a),("multiply",b)):
 rows.append(build(label,v))
bad=json.loads(encode(a));bad["functions"]["affine5"][0]["index"]="rsi"
try:build_verified_x64_leaf_module_object(program,OUT/"wrong.o",machine_plan=encode(bad))
except ValueError:assert not (OUT/"wrong.o").exists()
else:raise RuntimeError("wrong alternative admitted")
regular=emit_program_machine(program);(OUT/"ordinary.o").write_bytes(regular.object_bytes);compile_program_machine(regular,program=program,output=OUT/"ordinary.so",kind="shared",linker="ld")
cxx="\n".join(f'extern "C" unsigned long long affine{k}(unsigned long long x,unsigned long long y) {{ return x*{k}ULL+y; }}' for k in coeffs)+"\n"
rust="\n".join(f'#[no_mangle] pub extern "C" fn affine{k}(x:u64,y:u64)->u64 {{ x.wrapping_mul({k}).wrapping_add(y) }}' for k in coeffs)+"\n"
(OUT/"affine.cc").write_text(cxx);(OUT/"affine.rs").write_text(rust)
subprocess.run(["g++","-O3","-shared","-fPIC",str(OUT/"affine.cc"),"-o",str(OUT/"gcc.so")],check=True)
rustc=Path(sys.argv[3]).resolve(strict=True)
subprocess.run([str(rustc),"--crate-type","cdylib","-C","opt-level=3","-C","panic=abort","--edition=2021",str(OUT/"affine.rs"),"-o",str(OUT/"rust.so")],check=True)
j={"schema":"hepta.audit.experimental.affine-portfolio-plan-preparation.v1","source_sha256":sha(source),"core_sha256":program.sha256,
   "coefficients":coeffs,"alternatives":rows,"wrong_plan_refused":True,"ordinary_object_sha256":sha(regular.object_bytes),
   "ordinary_linked_sha256":sha((OUT/"ordinary.so").read_bytes()),"gcc_linked_sha256":sha((OUT/"gcc.so").read_bytes()),"rust_linked_sha256":sha((OUT/"rust.so").read_bytes()),
   "gcc_version":subprocess.check_output(["g++","--version"],text=True).splitlines()[0],"rust_version":subprocess.check_output([str(rustc),"--version"],text=True).strip(),
   "all_target_executions_pending":True,"production_activated":False}
(OUT/"preparation.json").write_text(json.dumps(j,indent=2,sort_keys=True)+"\n");print(json.dumps(j,sort_keys=True))
