"""Explicit closed branch plan emitter. Independent supplied-byte proof precedes publication."""
from pathlib import Path
import hashlib,json,os,tempfile
from . import hia_x64_acyclic_branch_validation as val
from .hia_arm64_object_validation import Budget,_solver_identity,capture_regular
from .hia_x64_scalar_leaf_module_validation import _identity,_selection
from .hia_machine_elf import write_elf_object
from .hia_program import verify_program
from .artifact_publication import publish_verified,verify_published,withdraw_own_link
R={"rax":0,"rcx":1,"rdx":2,"rsi":6,"rdi":7,"r8":8,"r9":9,"r10":10,"r11":11}
def req(x,m):
 if not x:raise ValueError(m)
def canon(x):return json.dumps(x,sort_keys=True,separators=(",",":"),allow_nan=False).encode()
def r(s):req(type(s) is str and s in R,"volatile register only");return R[s]
def rex(d,b,x=0):return bytes([0x48|((d>>3)<<2)|((x>>3)<<1)|(b>>3)])
def m(mode,d,b):return bytes([(mode<<6)|((d&7)<<3)|(b&7)])
def emit(row):
 req(type(row) is dict,"row")
 op=row.get("op")
 if op=="ret":req(set(row)=={"op"},"ret fields");return b"\xc3"
 if op in ("jb8","jae8"):
  req(set(row)=={"op","delta"} and type(row["delta"]) is int and 1<=row["delta"]<=127,"explicit positive rel8")
  return bytes([0x72 if op=="jb8" else 0x73,row["delta"]])
 if op=="lea64":
  req(set(row)=={"op","dst","base","index"},"lea fields")
  d,b,i=r(row["dst"]),r(row["base"]),r(row["index"]);req(b&7!=5 and i&7!=4,"exact SIB")
  return rex(d,b,i)+b"\x8d"+m(0,d,4)+bytes([((i&7)<<3)|(b&7)])
 req(op in ("mov64","add64","sub64","cmp64","cmovb64","cmovae64") and set(row)=={"op","dst","src"},"known register row only")
 d,s=r(row["dst"]),r(row["src"])
 if op in ("cmovb64","cmovae64"):return rex(d,s)+bytes([0x0f,0x42 if op=="cmovb64" else 0x43])+m(3,d,s)
 return rex(s,d)+bytes([{"mov64":0x89,"add64":0x01,"sub64":0x29,"cmp64":0x39}[op]])+m(3,s,d)
def build_verified_x64_acyclic_branch_object(program,out,*,machine_plan,timeout_ms=15000):
 p=verify_program(program);raw=machine_plan
 _selection();budget=Budget(timeout_ms)
 checked,f,b=val.source_graph(p.canonical_bytes)
 req(type(raw) is bytes and 0<len(raw)<=65536,"exact immutable plan")
 def unique(xs):
  d={}
  for k,v in xs:req(k not in d,"duplicate field");d[k]=v
  return d
 j=json.loads(raw,object_pairs_hook=unique)
 req(type(j) is dict and set(j)=={"schema","core_sha256","instructions"} and canon(j)==raw and j["schema"]==val.SCHEMA and j["core_sha256"]==checked.sha256,"explicit source plan")
 rows=j["instructions"];req(type(rows) is list and 1<=len(rows)<=64,"bounded instructions")
 data=b"".join(emit(r) for r in rows)
 obj=write_elf_object(data,[{"name":f["name"],"offset":0,"size":len(data),"global":True}],[],text_alignment=16)
 path=Path(__file__).absolute();checker_path=Path(val.__file__).absolute()
 req(not path.is_symlink() and not checker_path.is_symlink(),"ordinary source")
 own=capture_regular(path,2<<20,budget)
 report=val.validate_x64_acyclic_branch_object(checked.canonical_bytes,obj,timeout_ms=budget.remaining_ms())
 req(report["ok"] and report["object_sha256"]==val.sha(obj) and report["core_sha256"]==checked.sha256,"actual branch proof refused")
 import z3 as z
 def stable():
  req(capture_regular(path,2<<20,budget)==own and capture_regular(checker_path,2<<20,budget)==report["checker_source"] and _identity(budget)==report["original_core_checker_identity"] and _solver_identity(z,budget)==report["solver"],"source/checker/solver drift")
 stable();dest=Path(out).absolute()
 req(not dest.exists() and not dest.is_symlink() and dest.parent.resolve()==dest.parent,"new confined output")
 with tempfile.TemporaryDirectory(prefix=".branch-plan-",dir=dest.parent) as d:
  stage=Path(d)/"module.o";stage.write_bytes(obj)
  with stage.open("rb") as file:os.fsync(file.fileno())
  published=False
  try:
   receipt=publish_verified(stage,dest,obj);published=True;stable();verify_published(stage,dest,obj);stable();budget.check()
  except BaseException:
   if published:withdraw_own_link(stage,dest)
   raise
 return {"schema":val.SCHEMA,"ok":True,"proof":report,"publication_receipt":receipt,"plan_sha256":val.sha(raw),"object_sha256":val.sha(obj),"production_activated":False,"execution_authorized":False}
