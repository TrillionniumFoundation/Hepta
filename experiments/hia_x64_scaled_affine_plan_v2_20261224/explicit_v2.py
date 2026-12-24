"""Independent experimental closed x64 scalar affine-plan v2, no old/default change."""
from pathlib import Path
import hashlib,json,os,struct,tempfile
from hepta.hia_x64_scalar_leaf_module_validation import _core,_core_result,bind_x64_leaf_module_object,_identity,_selection,_CALLEE_AND_SP
from hepta.hia_arm64_object_validation import Budget,_solver_identity,capture_regular
from hepta.hia_machine_elf import write_elf_object
from hepta.hia_program import verify_program
from hepta.artifact_publication import publish_verified,verify_published,withdraw_own_link
SCHEMA="hepta.hia.experimental.x64-scaled-affine-module-plan.v2"
PROFILE="hepta.hia.experimental.x64-scaled-affine-module-object.v2"
REG={"rax":0,"rcx":1,"rdx":2,"rsi":6,"rdi":7,"r8":8,"r9":9,"r10":10,"r11":11}
def req(ok,msg):
 if not ok:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def canon(x):return json.dumps(x,sort_keys=True,separators=(",",":"),allow_nan=False).encode()
def r(n):req(type(n) is str and n in REG,"only reviewed volatile registers");return REG[n]
def rex(d,s,i=0):return bytes([0x48|((d>>3)<<2)|((i>>3)<<1)|(s>>3)])
def modrm(m,d,s):return bytes([(m<<6)|((d&7)<<3)|(s&7)])
def instruction(row):
 req(type(row) is dict and type(row.get("op")) is str,"instruction schema")
 k=row["op"]
 if k=="ret":req(set(row)=={"op"},"ret fields");return b"\xc3"
 if k=="lea_scaled64":
  req(set(row)=={"op","dst","base","index","scale"},"lea fields")
  dst,b,i=r(row["dst"]),r(row["base"]),r(row["index"]);scale=row["scale"]
  req(type(scale) is int and scale in (1,2,4,8) and b&7!=5 and i&7!=4,"explicit SIB scale/base/index")
  return rex(dst,b,i)+b"\x8d"+modrm(0,dst,4)+bytes([((scale.bit_length()-1)<<6)|((i&7)<<3)|(b&7)])
 if k in ("imul_imm8_64","imul_imm32_64"):
  req(set(row)=={"op","dst","src","value"},"imul fields")
  d,s=r(row["dst"]),r(row["src"]);v=row["value"];width=8 if k=="imul_imm8_64" else 32
  req(type(v) is int and -(1<<(width-1))<=v<(1<<(width-1)),"exact signed immediate range")
  return rex(d,s)+bytes([0x6b if width==8 else 0x69])+modrm(3,d,s)+v.to_bytes(width//8,"little",signed=True)
 if k in ("add64","sub64","mov64"):
  req(set(row)=={"op","dst","src"},"register fields")
  d,s=r(row["dst"]),r(row["src"])
  return rex(s,d)+bytes([{"add64":1,"sub64":0x29,"mov64":0x89}[k]])+modrm(3,s,d)
 raise ValueError("unsupported explicit operation")
def decode_leaf(raw):
 # Independent total scanner over every real supplied byte, not the encoder's
 # declared instruction list. Unknown prefixes/fields, hidden tails and memory
 # or control flow are refused. No implicit read or write to data memory.
 req(type(raw) is bytes and 0<len(raw)<=1024,"bounded leaf bytes")
 regs=set(REG.values());out=[];pc=0
 def take(n):
  nonlocal pc
  req(pc+n<=len(raw),"truncated instruction")
  v=raw[pc:pc+n];pc+=n;return v
 def b():return take(1)[0]
 def reg(i):req(i in regs,"callee-save/stack register forbidden");return i
 while pc<len(raw):
  p=b()
  if p==0xc3:
   req(pc==len(raw),"terminal RET only");out.append(("ret",));break
  req(0x48<=p<=0x4f,"one required REX.W, no other prefix")
  rr,xx,bb=(p>>2)&1,(p>>1)&1,p&1
  op=b();m=b();mode=m>>6;dst=((m>>3)&7)+8*rr;lo=m&7
  if op==0x8d:
   req(mode==0 and lo==4,"only scaled base-index LEA, no memory or displacement")
   sib=b();scale=1<<(sib>>6);index=(sib>>3)&7;base=sib&7
   req(base!=5 and index!=4,"missing/RIP-relative base/index forbidden")
   out.append(("lea",reg(dst),reg(base+8*bb),reg(index+8*xx),scale))
  else:
   req(mode==3 and xx==0,"register form only")
   src=reg(lo+8*bb);dest=reg(dst)
   if op in (0x69,0x6b):
    imm=int.from_bytes(take(1 if op==0x6b else 4),"little",signed=True)
    out.append(("imul",dest,src,imm))
   elif op in (0x89,0x01,0x29):
    out.append(({0x89:"mov",0x01:"add",0x29:"sub"}[op],src,dest))
   else:raise ValueError("unreviewed opcode")
  req(len(out)<64,"instruction limit")
 req(out and out[-1]==("ret",),"explicit terminal RET")
 return tuple(out)
def checker(source,obj,timeout_ms=15000):
 _selection();budget=Budget(timeout_ms);identity=_identity(budget);own=capture_regular(Path(__file__).resolve(),2<<20,budget)
 checked,fs=_core(source,budget)
 req(all(f["returns"]==["u64"] and all(x["type"]=="u64" for x in f["params"]) for f in fs),"v2 closed u64 ABI")
 text,binding=bind_x64_leaf_module_object(obj,tuple(f["name"] for f in fs))
 import z3 as z
 solver_id=_solver_identity(z,budget);rows=[];ok=True
 for f in fs:
  e=binding["exports"][f["name"]]
  decoded=decode_leaf(text[e["offset"]:e["offset"]+e["size"]])
  ctx=z.Context();init=[z.BitVec("reg"+str(i),64,ctx=ctx) for i in range(16)]
  reg=init.copy();bv=lambda v:z.BitVecVal(v,64,ctx=ctx)
  pre=z.And((init[4]&bv(15))==bv(8),z.UGT(init[4],bv(0)),z.ULE(init[4],bv((1<<64)-9)))
  for row in decoded[:-1]:
   budget.check();op,d,*src=row
   if op=="lea":v=reg[src[0]]+reg[src[1]]*bv(src[2])
   elif op=="imul":v=reg[src[0]]*bv(src[1])
   elif op=="mov":v=reg[src[0]]
   elif op=="add":v=reg[d]+reg[src[0]]
   elif op=="sub":v=reg[d]-reg[src[0]]
   else:raise RuntimeError("unexpected independent decoder row")
   reg[d]=z.simplify(v)
  exp=_core_result(z,ctx,f,init,budget);ob=[]
  qs=[("domain",pre,"sat"),("callee_state",z.And(pre,z.Or(*(reg[i]!=init[i] for i in _CALLEE_AND_SP))),"unsat"),("result_full_u64",z.And(pre,reg[0]!=exp),"unsat")]
  for label,x,wanted in qs:
   s=z.Solver(ctx=ctx);s.set(timeout=budget.remaining_ms());s.add(x);smt=s.to_smt2();actual=str(s.check());row={"name":label,"expected":wanted,"actual":actual,"smt_sha256":sha(smt.encode()),"smt2":smt}
   if actual!=wanted:
    ok=False
    if actual=="sat":row["counterexample"]={f"reg{i}":str(s.model().eval(v,model_completion=True)) for i,v in enumerate(init)}
   ob.append(row)
  rows.append({"name":f["name"],"exact_text_sha256":e["sha256"],"decoded":[list(v) for v in decoded],"obligations":ob})
 req(_identity(budget)==identity and capture_regular(Path(__file__).resolve(),2<<20,budget)==own and _solver_identity(z,budget)==solver_id,"checker/source/solver drift")
 return {"schema":"hepta.audit.experimental.scaled-affine-supplied-object-proof.v2","ok":ok,"core_sha256":checked.sha256,
         "object_sha256":sha(obj),"entries":rows,"checker_source":own,"original_core_checker_identity":identity,"solver":solver_id,
         "scope":{"supplied_object_only":True,"producer_used":False,"re_emission_used":False,"native_execution_observed":False},"whole_abi_proved":False,"whole_isa_proved":False,"execution_authorized":False}
def build(program,out,plan_bytes,timeout_ms=15000):
 budget=Budget(timeout_ms);checked=verify_program(program);_selection()
 req(type(plan_bytes) is bytes and 0<len(plan_bytes)<=65536,"bounded immutable plan")
 def unique(x):
  d={}
  for k,v in x:req(k not in d,"duplicate key");d[k]=v
  return d
 plan=json.loads(plan_bytes,object_pairs_hook=unique)
 req(canon(plan)==plan_bytes and type(plan) is dict and set(plan)=={"schema","core_sha256","functions"} and plan["schema"]==SCHEMA and plan["core_sha256"]==checked.sha256,"explicit versioned source identity")
 _,fs=_core(checked.canonical_bytes,budget)
 funcs=plan["functions"];req(type(funcs) is dict and set(funcs)=={f["name"] for f in fs},"exact complete module plans")
 data=b"";symbols=[]
 producer=capture_regular(Path(__file__).resolve(),2<<20,budget)
 for f in fs:
  n=f["name"];rows=funcs[n];req(type(rows) is list and 1<=len(rows)<=64 and all(type(row) is dict for row in rows) and rows[-1]=={"op":"ret"} and all(row.get("op")!="ret" for row in rows[:-1]),"explicit leaf list")
  v=b"".join(instruction(row) for row in rows);req(len(v)<=1024,"leaf extent")
  symbols.append({"name":n,"offset":len(data),"size":len(v),"global":True});data+=v
 obj=write_elf_object(data,symbols,[],text_alignment=16)
 report=checker(checked.canonical_bytes,obj,timeout_ms=budget.remaining_ms())
 req(report["ok"] and report["core_sha256"]==checked.sha256 and report["object_sha256"]==sha(obj),"actual independent proof refused")
 import z3 as z
 def stable():
  req(capture_regular(Path(__file__).resolve(),2<<20,budget)==producer and _identity(budget)==report["original_core_checker_identity"] and _solver_identity(z,budget)==report["solver"],"producer/checker/solver drift")
 stable()
 dst=Path(out).absolute();req(not dst.exists() and not dst.is_symlink() and dst.parent.resolve()==dst.parent,"new confined ordinary output required")
 with tempfile.TemporaryDirectory(prefix=".scaled-affine-v2-",dir=dst.parent) as d:
  stage=Path(d)/"module.o";stage.write_bytes(obj)
  with stage.open("rb") as file:os.fsync(file.fileno())
  published=False
  try:
   receipt=publish_verified(stage,dst,obj);published=True
   stable()
   verify_published(stage,dst,obj);stable();budget.check()
  except BaseException:
   if published:withdraw_own_link(stage,dst)
   raise
 return {"schema":PROFILE,"ok":True,"object_sha256":sha(obj),"plan_sha256":sha(plan_bytes),"proof":report,
         "publication_receipt":receipt,"production_activated":False,"execution_authorized":False}
