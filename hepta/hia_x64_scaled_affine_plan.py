"""Explicit proof-gated x64 affine plan v2; no old/default route changes."""
from pathlib import Path
import hashlib, json, os, tempfile
from .hia_x64_scalar_leaf_module_validation import _core, _identity, _selection
from .hia_arm64_object_validation import Budget, _solver_identity, capture_regular
from .hia_machine_elf import write_elf_object
from .hia_program import verify_program
from .artifact_publication import publish_verified, verify_published, withdraw_own_link
from . import hia_x64_scaled_affine_validation as validator
from .hia_x64_scaled_affine_validation import SCHEMA, PROFILE

REG = {"rax":0,"rcx":1,"rdx":2,"rsi":6,"rdi":7,"r8":8,"r9":9,"r10":10,"r11":11}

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

def build_verified_x64_scaled_affine_object(program, out, *, machine_plan, timeout_ms=15000):
 plan_bytes=machine_plan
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
 path=Path(__file__).absolute(); check_path=Path(validator.__file__).absolute()
 req(not path.is_symlink() and not check_path.is_symlink(),"producer/checker source ordinary required")
 producer=capture_regular(path,2<<20,budget)
 for f in fs:
  n=f["name"];rows=funcs[n];req(type(rows) is list and 1<=len(rows)<=64 and all(type(row) is dict for row in rows) and rows[-1]=={"op":"ret"} and all(row.get("op")!="ret" for row in rows[:-1]),"explicit leaf list")
  v=b"".join(instruction(row) for row in rows);req(len(v)<=1024,"leaf extent")
  symbols.append({"name":n,"offset":len(data),"size":len(v),"global":True});data+=v
 obj=write_elf_object(data,symbols,[],text_alignment=16)
 report=validator.validate_x64_scaled_affine_object(checked.canonical_bytes,obj,timeout_ms=budget.remaining_ms())
 req(report["ok"] and report["core_sha256"]==checked.sha256 and report["object_sha256"]==sha(obj),"actual independent proof refused")
 import z3 as z
 def stable():
  req(capture_regular(path,2<<20,budget)==producer and capture_regular(check_path,2<<20,budget)==report["checker_source"] and _identity(budget)==report["original_core_checker_identity"] and _solver_identity(z,budget)==report["solver"],"producer/checker/solver drift")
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
