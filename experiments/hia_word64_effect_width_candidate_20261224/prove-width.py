"""Finite exact emitted helper bytes + all-input unsigned comparator proof."""
from pathlib import Path
from hashlib import sha256
import argparse,json,struct,sys
def digest(raw):return sha256(raw).hexdigest()
def req(ok,m):
 if not ok:raise ValueError(m)
def main():
 p=argparse.ArgumentParser();p.add_argument("--compiler-root",type=Path,required=True);p.add_argument("--candidate",type=Path,required=True);p.add_argument("--pinned-z3",type=Path,required=True);p.add_argument("--output",type=Path,required=True);a=p.parse_args()
 sys.path.insert(0,str(a.compiler_root.resolve()));sys.path.insert(0,str(a.pinned_z3.resolve()))
 import z3
 from hepta.hia_agent_assembly import assemble_program
 from hepta.hia_program_runtime import _Machine,_Owner,_View
 req(z3.get_version_string()=="4.15.4","exact pinned solver")
 object_raw=(a.candidate/"object.hepta").read_bytes();req(digest(object_raw)=="6f0fe59ac3814280a9eb72f2207d615a8312dbb244b132d3c3f546630735c630","exact candidate complete object source")
 program=assemble_program(object_raw)
 def emit(t,op,other=None,result=5,phase=2):
  x=_Owner(1,bytearray(b"\xa5"*256));w=_Owner(2,bytearray(1<<20))
  for at,val in ((48,phase),(569344,0),(569352,1),(536576,t),(536584,1),(536592,t if other is None else other),(536600,1)):
   struct.pack_into("<Q",w.data,at,val)
  m=_Machine(program,100000,2<<20,None,64)
  got=m.invoke(m.functions["f22"],[_View(x,True),_View(w,True),op,2,result])
  req(got==[0],"actual helper return")
  return bytes(x.data),struct.unpack_from("<Q",w.data,56)[0],struct.unpack_from("<Q",w.data,40)[0]
 loads=bytes.fromhex("48 8b 85 e0 ff ff ff 48 8b 8d d0 ff ff ff")
 conds={345:("eq",0x94),346:("ne",0x95),347:("lt",0x92),348:("le",0x96),349:("gt",0x97),350:("ge",0x93)}
 widths={1:64,2:64,3:32,4:8};normal={1:b"",2:b"",3:bytes.fromhex("89 c0 89 c9"),4:bytes.fromhex("0f b6 c0 0f b6 c9")}
 x,y=z3.BitVecs("x y",64)
 def relation(kind,l,r):return {"eq":l==r,"ne":l!=r,"lt":z3.ULT(l,r),"le":z3.ULE(l,r),"gt":z3.UGT(l,r),"ge":z3.UGE(l,r)}[kind]
 rows=[]
 for t,w in widths.items():
  for op,(kind,cc) in conds.items():
   expected=loads+normal[t]+bytes.fromhex("48 39 c8")+bytes((0x0f,cc,0xc0))+bytes.fromhex("0f b6 c0")
   actual,n,e=emit(t,op);req(e==0 and n==len(expected) and actual==expected+b"\xa5"*(256-n),"actual HIA emitted bytes for type/op")
   size,sn,se=emit(t,op,phase=1);req(size==b"\xa5"*256 and sn==n and se==0,"actual sizing does not publish bytes")
   l,r=(x,y) if w==64 else (z3.Extract(w-1,0,x),z3.Extract(w-1,0,y))
   # The actual new MOV r32,r32 / MOVZX r32,r8 make all upper
   # operand bits zero before existing unsigned CMP/SETcc.
   ex,ey=(l,r) if w==64 else (z3.ZeroExt(64-w,l),z3.ZeroExt(64-w,r))
   # Compute actual unsigned CMP flags independently, not by copying the intended predicate.
   diff=ex-ey;ZF=diff==0;CF=z3.ULT(ex,ey)
   actual_bit={0x94:ZF,0x95:z3.Not(ZF),0x92:CF,0x96:z3.Or(CF,ZF),0x97:z3.And(z3.Not(CF),z3.Not(ZF)),0x93:z3.Not(CF)}[cc]
   solver=z3.Solver();solver.add(actual_bit!=relation(kind,l,r));req(solver.check()==z3.unsat,"all-input unsigned comparison refinement")
   rows.append({"type":t,"width":w,"op":op,"condition":kind,"actual_emitted_hex":expected.hex(),"all_input_width_refinement":"UNSAT","sizing_unchanged":True})
 for op in (345,346):
  actual,n,e=emit(5,op);k,cc=conds[op];expected=loads+bytes.fromhex("48 39 c8")+bytes((0x0f,cc,0xc0))+bytes.fromhex("0f b6 c0")
  req(e==0 and n==len(expected) and actual==expected+b"\xa5"*(256-n),"old Bool equality remains exact")
 for t,op,other,res in ((5,347,5,5),(6,345,6,5),(7,345,7,5),(3,345,4,5),(2,345,2,1)):
  actual,n,e=emit(t,op,other,res);req(e==33 and n==0 and actual==b"\xa5"*256,"actual wrong type refusal before output")
 report={"status":"PRIVATE_UNSIGNED_WIDTH_COMPARISON_HELPER_PROOF_PASS","candidate_sha256":digest(object_raw),"actual_emission_VM_cases":24,"actual_sizing_VM_cases":24,"all_input_unsat_obligations":24,"preserved_bool_cases":2,"wrong_type_refusals":5,"rows":rows,"scope":"exact compared machine fragment only, not compiler correctness or calling convention proof","ordinary_profile_changed":False,"G3_native_qualification":False}
 raw=(json.dumps(report,sort_keys=True,indent=2)+"\n").encode()
 with a.output.open("xb") as f:f.write(raw)
 print(json.dumps({"status":report["status"],"proofs":24,"actual_width_emit_and_sizing_calls":48,"report_sha256":digest(raw)},sort_keys=True))
if __name__=="__main__":main()
