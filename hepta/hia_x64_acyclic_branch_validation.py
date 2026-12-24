"""Closed acyclic x64 integer branch proof; independent supplied-byte decoder."""
from pathlib import Path
import hashlib,json
from .hia_program import verify_program
from .hia_arm64_object_validation import Budget,_solver_identity,capture_regular
from .hia_x64_scalar_leaf_module_validation import bind_x64_leaf_module_object,_identity,_selection,_CALLEE_AND_SP
SCHEMA="hepta.hia.agent.x86_64.unsigned-acyclic-branch-plan.v1"
REGS={0,1,2,6,7,8,9,10,11}
def req(x,m):
 if not x:raise ValueError(m)
def sha(b):return hashlib.sha256(b).hexdigest()
def decode(raw):
 req(type(raw) is bytes and 0<len(raw)<=1024,"bounded complete leaf")
 pc=0;out={}
 def take(n):
  nonlocal pc
  req(pc+n<=len(raw),"truncated instruction")
  b=raw[pc:pc+n];pc+=n;return b
 def b():return take(1)[0]
 def reg(r):req(r in REGS,"callee-save/stack forbidden");return r
 while pc<len(raw):
  at=pc;p=b()
  if p==0xc3:out[at]=(pc,"ret");continue
  if p in (0x72,0x73):
   delta=int.from_bytes(take(1),"little",signed=True)
   req(delta>0,"forward conditional jump only")
   target=pc+delta;req(target<len(raw),"jump outside text")
   out[at]=(pc,"jb" if p==0x72 else "jae",target);continue
  req(0x48<=p<=0x4f,"required REX.W only")
  rr,xx,bb=(p>>2)&1,(p>>1)&1,p&1
  op=b();sub=b() if op==0x0f else None;m=b();mode=m>>6
  dst=((m>>3)&7)+8*rr;lo=m&7
  if op==0x8d:
   req(mode==0 and lo==4,"LEA base index only")
   sib=b();base=sib&7;index=(sib>>3)&7
   req(base!=5 and index!=4 and sib>>6==0,"scale-one base+index required")
   out[at]=(pc,"lea",reg(dst),reg(base+8*bb),reg(index+8*xx))
  else:
   req(mode==3 and xx==0,"register-only operation")
   rr_=reg(dst);rm=reg(lo+8*bb)
   if op in (0x89,0x01,0x29,0x39):
    out[at]=(pc,{0x89:"mov",0x01:"add",0x29:"sub",0x39:"cmp"}[op],rm,rr_)
   elif op==0x0f and sub in (0x42,0x43):
    out[at]=(pc,"cmovb" if sub==0x42 else "cmovae",rr_,rm)
   else:raise ValueError("unreviewed opcode")
  req(len(out)<=64,"instruction budget")
 req(1<=len(out)<=64,"bounded instruction count")
 for at,(nextpc,op,*a) in out.items():
  if op in ("jb","jae"):req(a[0] in out,"jump into middle of instruction")
  if op!="ret":req(nextpc in out,"fallthrough outside extent")
 return out

def source_graph(raw):
 req(type(raw) is bytes,"immutable canonical source")
 p=verify_program(raw);req(p.canonical_bytes==raw and p.structured_bytes is None,"exact primitive Core")
 d=p.as_dict();f=d["functions"]
 req(d["schema"]=="hepta.hia.program.v8" and len(f)==1,"one primitive v8 export")
 f=f[0];req(p.scalar_entrypoints==frozenset([f["name"]]) and not f["effects"] and f["returns"]==["u64"]
            and len(f["params"])==2 and all(x["type"]=="u64" for x in f["params"]),"closed u64 ABI")
 blocks={b["id"]:b for b in f["blocks"]};req(len(blocks)==len(f["blocks"]) and 1<=len(blocks)<=8,"bounded CFG")
 visited=set();active=set()
 def walk(n):
  req(n not in active and n in blocks,"acyclic source graph")
  if n in visited:return
  active.add(n);block=blocks[n]
  req(len(block["ops"])<=32 and all(v["type"]=="u64" for v in block["params"]),"source block bound")
  for op in block["ops"]:
   req(op["op"] in ("int.add.wrap","int.sub.wrap","compare.lt","compare.ge","const") and len(op["out"])==1,"closed source ops")
   req(op["out"][0]["type"]==("bool" if op["op"].startswith("compare.") else "u64"),"exact source value type")
  term=block["term"]
  if term["op"]=="branch":
   for key in ("then","else"):walk(term[key]["target"])
  elif term["op"]!="ret":raise ValueError("branch or return only")
  active.remove(n);visited.add(n)
 walk(f["entry"]);req(visited==set(blocks),"no unreachable source")
 return p,f,blocks

def core_result(z,ctx,f,blocks,init,budget):
 bv=lambda n:z.BitVecVal(n,64,ctx=ctx)
 def evaluate(name,args,depth):
  budget.check();req(depth<=8,"source path bound")
  b=blocks[name];req(len(args)==len(b["params"]),"source argument arity")
  env={p["name"]:a for p,a in zip(b["params"],args)}
  for op in b["ops"]:
   k=op["op"]
   if k=="const":v=bv(op["attrs"]["value"])
   else:
    x,y=(env[n] for n in op["args"])
    v=x+y if k=="int.add.wrap" else x-y if k=="int.sub.wrap" else z.ULT(x,y) if k=="compare.lt" else z.UGE(x,y)
   env[op["out"][0]["name"]]=z.simplify(v)
  t=b["term"]
  if t["op"]=="ret":return env[t["values"][0]]
  def edge(k):return evaluate(t[k]["target"],[env[x] for x in t[k]["args"]],depth+1)
  return z.If(env[t["cond"]],edge("then"),edge("else"))
 return z.simplify(evaluate(f["entry"],[init[7],init[6]],0))

def machine_paths(z,ctx,decoded,init,budget):
 seen=set();out=[]
 def run(pc,reg,cf,path,depth):
  budget.check();req(depth<=64,"machine path bound");seen.add(pc)
  nextpc,op,*a=decoded[pc];r=list(reg)
  if op=="ret":out.append((path,r));req(len(out)<=64,"path count");return
  if op in ("jb","jae"):
   req(cf is not None,"conditional before known flags")
   c=cf if op=="jb" else z.Not(cf)
   run(a[0],r,cf,z.And(path,c),depth+1);run(nextpc,r,cf,z.And(path,z.Not(c)),depth+1);return
  d,x=a[:2]
  if op=="lea":r[d]=z.simplify(r[x]+r[a[2]])
  elif op=="mov":r[d]=r[x]
  elif op=="cmp":cf=z.ULT(r[d],r[x])
  elif op=="sub":cf=z.ULT(r[d],r[x]);r[d]=z.simplify(r[d]-r[x])
  elif op=="add":
   value=r[d]+r[x];cf=z.ULT(value,r[d]);r[d]=z.simplify(value)
  elif op in ("cmovb","cmovae"):
   req(cf is not None,"cmov before known flags")
   r[d]=z.If(cf if op=="cmovb" else z.Not(cf),r[x],r[d])
  else:raise ValueError("unreviewed path")
  run(nextpc,r,cf,path,depth+1)
 run(0,init,None,z.BoolVal(True,ctx=ctx),0)
 req(seen==set(decoded),"hidden unreachable instruction bytes")
 return out

def _validate(source,obj,*,timeout_ms=15000):
 _selection();budget=Budget(timeout_ms);ident=_identity(budget);path=Path(__file__).absolute();req(not path.is_symlink(),"ordinary checker source")
 own=capture_regular(path,2<<20,budget)
 p,f,blocks=source_graph(source);text,binding=bind_x64_leaf_module_object(obj,(f["name"],));e=binding["exports"][f["name"]]
 decoded=decode(text[e["offset"]:e["offset"]+e["size"]])
 import z3 as z
 solver_id=_solver_identity(z,budget);ctx=z.Context();regs=[z.BitVec("reg"+str(i),64,ctx=ctx) for i in range(16)]
 bv=lambda n:z.BitVecVal(n,64,ctx=ctx)
 pre=z.And((regs[4]&bv(15))==bv(8),z.UGT(regs[4],bv(0)),z.ULE(regs[4],bv((1<<64)-9)))
 expected=core_result(z,ctx,f,blocks,regs,budget)
 paths=machine_paths(z,ctx,decoded,regs,budget);rows=[]
 queries=[("entry-domain",pre,"sat"),("machine-path-cover",z.And(pre,z.Not(z.Or(*(q for q,_ in paths)))),"unsat")]
 for i,(q,r) in enumerate(paths):
  queries += [(f"path-{i}-domain",z.And(pre,q),"sat"),
              (f"path-{i}-rax",z.And(pre,q,r[0]!=expected),"unsat"),
              (f"path-{i}-callee-sp",z.And(pre,q,z.Or(*(r[k]!=regs[k] for k in _CALLEE_AND_SP))),"unsat")]
  for j,(other,_) in enumerate(paths[:i]):queries.append((f"path-{i}-{j}-disjoint",z.And(pre,q,other),"unsat"))
 ok=True
 for name,q,wanted in queries:
  s=z.Solver(ctx=ctx);s.set(timeout=budget.remaining_ms());s.add(q);smt=s.to_smt2();actual=str(s.check())
  row={"name":name,"expected":wanted,"actual":actual,"smt2":smt,"sha256":sha(smt.encode())}
  if wanted!=actual:
   ok=False
   if actual=="sat":row["counterexample"]={f"reg{i}":str(s.model().eval(v,model_completion=True)) for i,v in enumerate(regs)}
  rows.append(row);budget.check()
 req(_identity(budget)==ident and capture_regular(path,2<<20,budget)==own and _solver_identity(z,budget)==solver_id,"checker identity drift")
 return {"schema":"hepta.hia.x86_64.acyclic-branch-supplied-object-proof.v1","ok":ok,"core_sha256":p.sha256,
         "object_sha256":sha(obj),"paths":len(paths),"decoded":{str(k):list(v) for k,v in decoded.items()},"obligations":rows,
         "checker_source":own,"original_core_checker_identity":ident,"solver":solver_id,"producer_used":False,"execution_authorized":False,"whole_abi_proved":False,"whole_isa_proved":False}


def validate_x64_acyclic_branch_object(source, object_bytes, *, timeout_ms=15000):
    """Unsupported or refuted byte streams never authorize publication."""
    try:
        return _validate(source, object_bytes, timeout_ms=timeout_ms)
    except ValueError as error:
        return {"schema": "hepta.hia.x86_64.acyclic-branch-supplied-object-proof.v1",
                "ok": False, "status": "refused", "error": str(error),
                "object_sha256": sha(object_bytes) if type(object_bytes) is bytes else None,
                "execution_authorized": False}
